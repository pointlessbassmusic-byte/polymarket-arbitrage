"""T-1075: one session's official closes and NAVs of XMPT, the ten CEFMX funds and MUB, kept as a local-only bundle.

    python3 -m mandel.data.muni_january_record 2026-12-30

A NAV counts as posted when Yahoo's X<ticker>X answer carries it for that session: as a daily bar, or, on the evening itself, in the
header with that day's stamp while the bar is still empty (seen 2026-12-30). `how` says which; the bar is the one to score. No order, no verdict."""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import httpx

from mandel.archive import Archive
from mandel.data import market_history as M

TEN = ("NEA", "MHD", "NAD", "MQY", "NZF", "NVG", "BTT", "NMZ", "NUV", "MYI")
SHEET = "https://index-docs.vettafi.com/Factsheets/CEFMX%20Factsheet.pdf"
NY = ZoneInfo("America/New_York")


def bar_of(res, day: str):
    """The bar of one New York date out of a Yahoo chart answer, or None."""
    for b in M.parse_daily(res) if res else []:
        if datetime.fromtimestamp(b["t"], NY).date().isoformat() == day:
            return b
    return None


def price_of(res, day: str):
    """(price, "bar" or "header") of one New York date, or (None, None)."""
    if b := bar_of(res, day):
        return b["close"], "bar"
    m = (res or {}).get("meta") or {}
    if m.get("regularMarketTime") and m.get("regularMarketPrice") and datetime.fromtimestamp(m["regularMarketTime"], NY).date().isoformat() == day:
        return m["regularMarketPrice"], "header"
    return None, None


def capture(day: str) -> dict:
    rows, note = [], {}
    names = [(s, "close") for s in ("XMPT", "MUB", *TEN)] + [(f"X{s}X", "nav") for s in TEN]
    with httpx.Client(timeout=30, follow_redirects=True, headers={"User-Agent": "Mozilla/5.0"}) as c:
        th = M.Throttle(M.YAHOO_INTERVAL)
        for sym, kind in names:
            res, info = M.yahoo_chart(sym, {"range": "5d", "interval": "1d", "events": "div|split"}, c, th)
            now, (price, how), meta = datetime.now(timezone.utc).isoformat(), price_of(res, day), (res or {}).get("meta") or {}
            last = [datetime.fromtimestamp(x["t"], NY).date().isoformat() for x in M.parse_daily(res)] if res else []
            stamp = meta.get("regularMarketTime")
            v = {"symbol": sym, "of": sym[1:-1] if kind == "nav" else sym, "day": day, "posted": price is not None, "price": price, "how": how, "newest_day": last[-1] if last else None,
                 "venue_time": stamp and datetime.fromtimestamp(stamp, timezone.utc).isoformat(), "read_at": now, "error": info.get("error"), "dividends": (res or {}).get("events", {}).get("dividends")}
            rows.append({"key": f"{sym}|{day}", "kind": kind, "source": "yahoo", "observed_at": f"{day}T21:00:00+00:00", "available_at": now, "value": v})
            note[sym] = v
        try:                                               # a refusal is final: one request, nothing tried in its place
            r = c.get(SHEET)
            ok = r.status_code == 200 and r.content[:4] == b"%PDF"
            sheet = {"status": r.status_code, "sha256": hashlib.sha256(r.content).hexdigest() if ok else None, "bytes": len(r.content), "last_modified": r.headers.get("last-modified")}
        except httpx.HTTPError as exc:
            sheet = {"status": None, "error": type(exc).__name__}
    rows.append({"key": f"CEFMX-sheet|{day}", "kind": "document", "source": "vettafi", "observed_at": f"{day}T21:00:00+00:00", "available_at": datetime.now(timezone.utc).isoformat(), "value": sheet})
    return {"rows": rows, "note": note, "sheet": sheet}


def main(day: str) -> None:
    got = capture(day)
    Archive().store(f"t1075-closes-navs-{day}", kind="data", rows=got["rows"], recipe=f"python3 -m mandel.data.muni_january_record {day} (Yahoo daily charts, five days back)",
                    tags=["yahoo", "muni", "T-1075"], schema={"value": "symbol, of, day, posted, price, how, newest_day, venue_time, read_at"}, in_git=False)
    for s, v in got["note"].items():
        print(s, v["how"], v["price"], v["newest_day"], v["venue_time"], v["error"] or "")
    print(json.dumps(got["sheet"]))


if __name__ == "__main__":
    main(sys.argv[1])
