"""Municipal closed-end funds, price and published net asset value by day (T-1073 and T-1076 to T-1080).

    python3 -m mandel.data.muni_funds list     the fund list from the Nasdaq Trader symbol directory, its hash to the ledger
    python3 -m mandel.data.muni_funds fetch    Yahoo daily bars and distributions for each fund and its X...X NAV symbol

The list is written and hashed before any price is read. Yahoo rows stay on this machine (in_git=False)."""

from __future__ import annotations

import hashlib
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import httpx

from mandel.data.market_history import YAHOO_LICENCE, Throttle, event_rows, history_rows, parse_daily, parse_events, yahoo_chart

LIST_URL = "https://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt"
LIST = Path(__file__).parent / "muni_fund_list_2026-12-27.json"
PRICES, NAVS = "muni-cef-prices-2026-12-27", "muni-cef-navs-2026-12-27"
KEEP = re.compile(r"\bmuni|municipal|tax[- ]?(free|exempt)|\bAMT\b", re.I)
DROP = re.compile(r"taxable|build america|preferred|\bnotes?\b|\bETF\b|\bETN\b|warrant|rights?\b", re.I)


def funds(text: str) -> list[dict]:
    """NYSE and NYSE American names that mark a municipal or tax-free fund, taxable ones out. ETFs carry their own flag."""
    lines = text.splitlines()
    head = lines[0].split("|")
    out = []
    for ln in lines[1:]:
        r = dict(zip(head, ln.split("|")))
        name = r.get("Security Name", "")
        if r.get("Exchange") in ("N", "A") and r.get("ETF") == "N" and r.get("Test Issue") == "N" and KEEP.search(name) and not DROP.search(name):
            out.append({"symbol": r["ACT Symbol"], "name": name, "exchange": r["Exchange"]})
    return sorted(out, key=lambda x: x["symbol"])


def nav_symbol(sym: str) -> str:
    return f"X{sym}X"


def download(c, start: int = 0, end: int = 1798329600) -> dict:
    """{bundle: (rows, symbols without an answer, symbols read)}; the end is exclusive, 2026-12-27 unless told otherwise."""
    th, out = Throttle(0.25), {}
    syms = [f["symbol"] for f in json.loads(LIST.read_text())["funds"]]

    def one(s):
        res, info = yahoo_chart(s, {"period1": start, "period2": end, "interval": "1d", "events": "div|split"}, c, th)
        return s, res, info

    for name, names in ((PRICES, syms), (NAVS, [nav_symbol(s) for s in syms])):
        rows, lost = [], []
        with ThreadPoolExecutor(4) as ex:
            for s, res, info in ex.map(one, names):
                bars = parse_daily(res) if res else []
                if not bars:
                    lost.append(f"{s}: {info.get('error')}")
                    continue
                rows += history_rows(s, bars) + event_rows(s, parse_events(res))
        out[name] = (rows, lost, len(names) - len(lost))
    return out


def main() -> None:
    from mandel.archive import Archive
    from mandel.ledger import Ledger

    with httpx.Client(timeout=30, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0"}) as c:
        if sys.argv[1] == "list":
            text = c.get(LIST_URL).raise_for_status().text
            rows = funds(text)
            LIST.write_text(json.dumps({"source": LIST_URL, "stamp": text.strip().splitlines()[-1].split("|")[0], "funds": rows}, indent=0) + "\n")
            h = hashlib.sha256(LIST.read_bytes()).hexdigest()
            Ledger().append("note.recorded", {"what": "municipal closed-end fund list fixed before any return is read (T-1073, T-1076 to T-1080)", "file": LIST.name, "sha256": h, "funds": len(rows)}, actor="mandel")
            print(len(rows), h)
            return
        arch = Archive()
        for name, (rows, lost, n) in download(c).items():
            arch.store(name, "data", rows, f"mandel.data.muni_funds fetch: Yahoo v8 chart, 1d, events div|split, for the funds in {LIST.name}; no answer: {'; '.join(lost) or 'none'}. {YAHOO_LICENCE}",
                       tags=("yahoo", "municipal", "closed-end"), in_git=False)
            print(name, len(rows), "rows;", n, "symbols; lost", lost)


if __name__ == "__main__":
    main()
