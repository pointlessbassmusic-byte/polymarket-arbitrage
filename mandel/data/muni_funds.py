"""Municipal closed-end funds, price and published net asset value by day (T-1073 and T-1076 to T-1080).

    python3 -m mandel.data.muni_funds list     the fund list from the Nasdaq Trader symbol directory, its hash to the ledger
    ... list-others, fetch-others              the same for every other closed-end fund (T-1133)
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


OTHER_URLS = (LIST_URL, "https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt")
OTHER_LIST = Path(__file__).parent / "other_cef_list_2026-12-27.json"
OTHER_PRICES, OTHER_NAVS = "other-cef-prices-2026-12-27", "other-cef-navs-2026-12-27"
FUNDLIKE = re.compile(r"\bfunds?\b|\btrust\b|\bincome\b|beneficial interest|opportunit", re.I)
NOT_COMMON = re.compile(r"preferred|\bnotes?\b|\bETN\b|warrant|\brights?\b|\bunits?\b|debenture|depositary", re.I)


def others(texts: list[str], municipal: set) -> list[dict]:
    """Every other listed common share whose name reads like a fund, at most three letters (longer symbols have no X...X NAV symbol).
    Which of them are closed-end funds is settled by whether Yahoo has a NAV series, not by hand."""
    out = {}
    for text in texts:
        lines = text.splitlines()
        head = lines[0].split("|")
        for ln in lines[1:]:
            r = dict(zip(head, ln.split("|")))
            sym, name = r.get("ACT Symbol") or r.get("Symbol") or "", r.get("Security Name", "")
            if r.get("ETF") == "N" and r.get("Test Issue") == "N" and re.fullmatch(r"[A-Z]{1,3}", sym) and sym not in municipal and FUNDLIKE.search(name) and not NOT_COMMON.search(name):
                out[sym] = {"symbol": sym, "name": name}
    return [out[k] for k in sorted(out)]


def nav_symbol(sym: str) -> str:
    return f"X{sym}X"


def download(c, start: int = 0, end: int = 1798329600, which: Path = LIST, bundles: tuple = (PRICES, NAVS)) -> dict:
    """{bundle: (rows, symbols without an answer, symbols read)}; the end is exclusive, 2026-12-27 unless told otherwise."""
    th, out = Throttle(0.25), {}
    syms = [f["symbol"] for f in json.loads(which.read_text())["funds"]]

    def one(s):
        res, info = yahoo_chart(s, {"period1": start, "period2": end, "interval": "1d", "events": "div|split"}, c, th)
        return s, res, info

    for name, names in ((bundles[1], [nav_symbol(s) for s in syms]), (bundles[0], syms)):
        if name == bundles[0]:
            names = [s for s in syms if nav_symbol(s) not in gone]            # no NAV series: not a fund this rule can read
        rows, lost = [], []
        with ThreadPoolExecutor(4) as ex:
            for s, res, info in ex.map(one, names):
                bars = parse_daily(res) if res else []
                if not bars:
                    lost.append(f"{s}: {info.get('error')}")
                    continue
                rows += history_rows(s, bars) + event_rows(s, parse_events(res))
        gone = {x.split(":")[0] for x in lost}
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
        if sys.argv[1] == "list-others":
            texts = [c.get(u).raise_for_status().text for u in OTHER_URLS]
            rows = others(texts, {f["symbol"] for f in json.loads(LIST.read_text())["funds"]})
            OTHER_LIST.write_text(json.dumps({"source": OTHER_URLS, "stamp": [t.strip().splitlines()[-1].split("|")[0] for t in texts], "funds": rows}, indent=0) + "\n")
            h = hashlib.sha256(OTHER_LIST.read_bytes()).hexdigest()
            Ledger().append("note.recorded", {"what": "candidate list of other closed-end funds fixed before any return is read (T-1133)", "file": OTHER_LIST.name, "sha256": h, "names": len(rows)}, actor="mandel")
            print(len(rows), h)
            return
        arch = Archive()
        which, bundles = (OTHER_LIST, (OTHER_PRICES, OTHER_NAVS)) if sys.argv[1] == "fetch-others" else (LIST, (PRICES, NAVS))
        for name, (rows, lost, n) in download(c, which=which, bundles=bundles).items():
            arch.store(name, "data", rows, f"mandel.data.muni_funds fetch: Yahoo v8 chart, 1d, events div|split, for the funds in {which.name}; no answer: {len(lost)} symbols, {', '.join(x.split(":")[0] for x in lost)[:3000] or 'none'}. {YAHOO_LICENCE}",
                       tags=("yahoo", "closed-end"), in_git=False)
            print(name, len(rows), "rows;", n, "symbols; no answer", len(lost), sorted({x.split(":", 1)[1] for x in lost})[:4])


if __name__ == "__main__":
    main()
