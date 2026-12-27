"""T-1065: does the overnight venue's QQQ lag the Nasdaq future? Derived rows in basis points only; no price is kept.

Fixed 2026-12-27 before any gap was computed. Nights: evenings of a session followed by a session on the next calendar day (Monday to Thursday),
from 2024-08-05, as far as Yahoo's hourly futures bars go. Weeks of a quarterly expiry (third Friday of March, June, September, December) and the
week before are dropped. Base: the last valid SIP quote in the 60 s before 19:00 ET over the future's open at 19:00. Marks 21:00 to 02:00 ET. At
mark t: implied = base x open of the bar stamped t, less the dividend if the next day is the ex-date; signal quote = last valid boats quote in the 60 s
before t; gap = 1e4 x log(mid / implied). It triggers when |gap| > half-spread + 2 bp. Then: buy the ask if the fund is below, sell the bid if above, at the
first valid quote from t+60 s, out at the opposite side of the first valid quote from t+60 min, each within 10 minutes or the trade is dropped and
counted. zero = the same with entry at the signal quote itself: an upper bound only.  python3 -m mandel.data.night_lag OUT.jsonl"""

from __future__ import annotations

import json
import math
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta
from pathlib import Path

import httpx

from mandel.data.alpaca_quotes import ET, _iso, _ts, mid, spread_bp, valid
from mandel.data.night_marks import Pace, Reader, pick

PAIRS, FIRST, LAST = {"QQQ": "NQ=F", "SPY": "ES=F"}, "2024-08-05", "2026-12-23"
MARKS, MARGIN_BP, STALE_S, LATE_S = ((21, 0), (22, 0), (23, 0), (0, 1), (1, 1), (2, 1)), 2.0, 60, 600


def roll_week(d: date) -> bool:
    if d.month not in (3, 6, 9, 12):
        return False
    first = date(d.year, d.month, 1)
    third = first + timedelta(days=(4 - first.weekday()) % 7 + 14)
    return third - timedelta(days=11) <= d <= third                    # Monday of the week before, to expiry Friday


def nights(sessions, first: str = FIRST, last: str = LAST) -> list:
    s = sorted(sessions)
    return [a for a, b in zip(s, s[1:]) if first <= a <= last and date.fromisoformat(b) - date.fromisoformat(a) == timedelta(days=1) and not roll_week(date.fromisoformat(a))]


def trade(side: int, a: dict, b: dict) -> float:
    """bp earned: in at the ask and out at the bid when long, the reverse when short."""
    return round(1e4 * (math.log(b["bp"] / a["ap"]) if side > 0 else math.log(a["bp"] / b["ap"])), 3)


def signal(q: dict, implied: float) -> tuple:
    """(gap in bp, half-spread in bp, +1 buy / -1 sell / 0 nothing)."""
    gap, half = 1e4 * math.log(mid(q) / implied), spread_bp(q) / 2
    return round(gap, 3), round(half, 3), 0 if abs(gap) <= half + MARGIN_BP else -1 if gap > 0 else 1


def night(get, d: str, s: str, bars: dict, div: float) -> list:
    """The six marks of one evening for one fund; a missing piece is written as why."""
    day = date.fromisoformat(d)
    last = lambda at, feed: pick(get(symbols=s, start=_iso(at - timedelta(seconds=STALE_S)), end=_iso(at), sort="desc", limit=50, feed=feed).get("quotes", {}).get(s), at, "before")

    def first(at):
        for w in (5, LATE_S):
            hit = pick(get(symbols=s, start=_iso(at), end=_iso(at + timedelta(seconds=w)), limit=50, feed="boats").get("quotes", {}).get(s), at, "after")
            if hit:
                return hit[1]
    t0 = datetime(day.year, day.month, day.day, 19, tzinfo=ET)
    base = last(t0, "sip") if bars.get(int(t0.timestamp())) else None
    if base is None:
        return [{"d": d, "s": s, "h": None, "why": "no base"}]
    out = []
    for h, add in MARKS:
        x = day + timedelta(days=add)
        at, r = datetime(x.year, x.month, x.day, h, tzinfo=ET), {"d": d, "s": s, "h": h}
        bar = bars.get(int(at.timestamp()))
        q = last(at, "boats") if bar else None
        if q is None:
            out.append({**r, "why": "no fresh quote" if bar else "no future"})
            continue
        g, half, side = signal(q[1], mid(base[1]) * bar / bars[int(t0.timestamp())] - div)
        r.update(gap=g, half=half, side=side, age=round((at - _ts(q[1])).total_seconds(), 2), base_half=round(spread_bp(base[1]) / 2, 2))
        if side:
            a, b = first(at + timedelta(seconds=60)), first(at + timedelta(minutes=60))
            r.update({"net": trade(side, a, b), "zero": trade(side, q[1], b), "mid": round(side * 1e4 * math.log(mid(b) / mid(a)), 3)} if a and b else {"why": "no entry or exit"})
        out.append(r)
    return out


def futures(c, sym: str) -> dict:
    r = c.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}", params={"interval": "60m", "range": "730d"})
    r.raise_for_status()
    x = r.json()["chart"]["result"][0]
    return {t: float(o) for t, o in zip(x["timestamp"], x["indicators"]["quote"][0]["open"]) if o and t % 3600 == 0}


def dividends(c, sym: str) -> tuple:
    """({ex-date: amount}, the sessions this fund traded)."""
    r = c.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}", params={"interval": "1d", "range": "5y", "events": "div"})
    r.raise_for_status()
    x, iso = r.json()["chart"]["result"][0], lambda t: datetime.fromtimestamp(t, ET).date().isoformat()
    return {iso(v["date"]): float(v["amount"]) for v in x.get("events", {}).get("dividends", {}).values()}, {iso(t) for t in x["timestamp"]}


def main(out: Path, per_minute: float = 150, workers: int = 6) -> None:
    with httpx.Client(timeout=60, headers={"User-Agent": "Mozilla/5.0"}) as c:
        F = {s: futures(c, f) for s, f in PAIRS.items()}
        D = {s: dividends(c, s) for s in PAIRS}
    done = {(r["d"], r["s"]) for r in map(json.loads, out.read_text().splitlines())} if out.exists() else set()
    todo = [(d, s) for d in nights(D["QQQ"][1]) for s in PAIRS if (d, s) not in done]
    pace, lock, t0 = Pace(per_minute), threading.Lock(), time.time()
    rd = Reader(pace)

    def one(x):
        d, s = x
        rows = night(rd.get, d, s, F[s], D[s][0].get((date.fromisoformat(d) + timedelta(days=1)).isoformat(), 0.0))
        with lock, out.open("a") as f:
            f.write("".join(json.dumps(r) + "\n" for r in rows))
    with ThreadPoolExecutor(workers) as ex:
        for i, _ in enumerate(ex.map(one, todo)):
            if i % 50 == 0:
                print(i + 1, "of", len(todo), pace.calls, "calls", round(time.time() - t0), "s", flush=True)
    print("complete", len(todo), pace.calls, flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
