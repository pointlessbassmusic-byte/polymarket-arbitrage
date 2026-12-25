"""T-1062: have the night prints that began on 2026-12-06 entered Yahoo's daily open? One row per fund and session, in basis
points only (no price is stored): y_a Yahoo open against the listing exchange's cross, f_a first SIP trade of the trade date
(from 20:00 ET the evening before) against the cross, y_f Yahoo open against that first trade, hi and lo Yahoo's extremes
against the 09:30-16:00 range. Needs the Alpaca data key (free plan). Refetch: python3 -m mandel.data.night_open_check NAME"""

from __future__ import annotations

import math
import sys
import time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import httpx

from mandel.data.alpaca_quotes import DATA, SYMBOLS
from mandel.live.prints import _parse, primary_auctions

ET = ZoneInfo("America/New_York")
FUNDS = SYMBOLS + ("QQQM", "SPYM", "GLDM")
SINCE, START, END = "2026-12-07", "2026-09-08", "2026-12-24T22:00:00Z"
UA = {"User-Agent": "Mozilla/5.0"}


def bp(a: float, b: float) -> float:
    return 1e4 * math.log(a / b)


def row(fund: str, day: str, yahoo: dict, cross: float, first, regular) -> dict:
    out = {"fund": fund, "day": day, "y_a": bp(yahoo["open"], cross)}
    if first:
        out.update(f_a=bp(first, cross), y_f=bp(yahoo["open"], first))
    if regular:
        out.update(hi=bp(yahoo["high"], regular[0]), lo=bp(yahoo["low"], regular[1]))
    return out


def _yahoo(c: httpx.Client, fund: str) -> dict:
    r = c.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{fund}", params={"range": "6mo", "interval": "1d"}, headers=UA)
    r.raise_for_status()
    q = r.json()["chart"]["result"][0]
    x = q["indicators"]["quote"][0]
    days, whole = [datetime.fromtimestamp(t, ET).strftime("%Y-%m-%d") for t in q["timestamp"]], _parse(r.json())
    return {d: {k: x[k][i] for k in ("open", "high", "low")} for i, d in enumerate(days) if d in whole}


def collect(interval: float = 0.45) -> list:
    c = httpx.Client(timeout=30)

    def pages(path: str, key: str, **q):
        while True:
            time.sleep(interval)
            r = c.get(f"{DATA}/v2/stocks/{path}", params={"feed": "sip", "limit": 10000, **q})
            r.raise_for_status()                                       # a refusal ends the run
            yield r.json()
            q["page_token"] = r.json().get("next_page_token")
            if not q["page_token"] or q.get("limit") == 1:
                return
    names = ",".join(FUNDS)
    cross: dict = {}
    for p in pages("auctions", "auctions", symbols=names, start=START, end=END):
        for f, days in primary_auctions(p).items():
            cross.setdefault(f, {}).update({d: v["open"] for d, v in days.items() if "open" in v})
    days = sorted(set().union(*cross.values()))
    after, days = [d for d in days if d >= SINCE], [d for d in days if d < SINCE][-60:] + [d for d in days if d >= SINCE]
    regular: dict = {}
    for p in pages("bars", "bars", symbols=names, timeframe="30Min", start=days[0], end=END, adjustment="raw"):
        for f, bars in (p.get("bars") or {}).items():
            for b in bars:
                t = datetime.fromisoformat(b["t"].replace("Z", "+00:00")).astimezone(ET)
                if (9, 30) <= (t.hour, t.minute) < (16, 0):
                    h, lo = regular.get((f, t.strftime("%Y-%m-%d")), (0.0, math.inf))
                    regular[f, t.strftime("%Y-%m-%d")] = max(h, b["h"]), min(lo, b["l"])
    first: dict = {}
    utc = lambda t: t.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    for d in after:
        at = datetime.fromisoformat(d).replace(tzinfo=ET)
        for f in FUNDS:
            for p in pages("trades", "trades", symbols=f, start=utc(at - timedelta(hours=4)), end=utc(at + timedelta(hours=9, minutes=30)), limit=1, sort="asc"):
                got = (p.get("trades") or {}).get(f)
                if got:
                    first[f, d] = got[0]["p"]
    out = []
    for f in FUNDS:
        y = _yahoo(c, f)
        time.sleep(1)
        out += [row(f, d, y[d], cross[f][d], first.get((f, d)), regular.get((f, d))) for d in days if d in y and d in cross.get(f, {})]
    return out


def store(name: str) -> int:
    from mandel.archive import Archive
    now = datetime.now(timezone.utc).isoformat()
    rows = [{"value": r, "observed_at": r["day"], "available_at": now} for r in collect()]
    Archive().store(name, kind="data", rows=rows, tags=["night-prints", "derived"], in_git=False, recipe="python3 -m mandel.data.night_open_check " + name,
                  schema="value = {fund, day, y_a, f_a, y_f, hi, lo} in basis points; see mandel/data/night_open_check.py")
    return len(rows)


if __name__ == "__main__":
    print(store(sys.argv[1]), "rows")
