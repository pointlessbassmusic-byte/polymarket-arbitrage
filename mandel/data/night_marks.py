"""Quote marks through the night for T-1060 (QQQ, IWM) and T-1061 (GLD, SLV; miners beside them), Alpaca SIP, free plan.

One derived row per (session, fund), basis points only: the last valid quote at or before 19:55 the evening before and at
or before 09:25, the first at or after 04:15 and 08:00, each as m = 1e4 x log(mid / official close of the session before),
with its spread and its age in seconds. The 09:31 mark is already stored (alpaca-quote-rows). No price is kept.
Marks are fixed here before any fetch. Resumable: a session is written once.  python3 -m mandel.data.night_marks OUT.jsonl"""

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

from mandel.data.alpaca_quotes import DATA, ET, _iso, _ts, mid, spread_bp, valid

FUNDS = ("QQQ", "IWM", "GLD", "SLV", "GDX", "GDXJ", "SIL")
MARKS = (("1955", -1, 19, 55, "before", 20), ("0415", 0, 4, 15, "after", 20), ("0800", 0, 8, 0, "after", 10), ("0925", 0, 9, 25, "before", 3))
JUDGED = FUNDS[:4]                                      # the miners are a reported extra: they get the short window only
MAX_AGE = 120


class Pace:
    def __init__(self, per_minute: float):
        self.gap, self.next, self.lock, self.calls = 60 / per_minute, 0.0, threading.Lock(), 0

    def wait(self):
        with self.lock:
            now = time.monotonic()
            at = max(now, self.next)
            self.next, self.calls = at + self.gap, self.calls + 1
        time.sleep(max(0.0, at - now))


def pick(quotes: list, at: datetime, side: str):
    """The last valid quote at or before ``at``, or the first at or after it; None without one."""
    ok = [(t, q) for q in quotes or [] if valid(q) for t in (_ts(q),) if (t <= at if side == "before" else t >= at)]
    return (max if side == "before" else min)(ok, key=lambda x: x[0]) if ok else None


def reduce(hit, at: datetime, close: float):
    if not hit:
        return None
    t, q = hit
    return {"m": round(1e4 * math.log(mid(q) / close), 3), "spread": round(spread_bp(q), 3), "age": round(abs((t - at).total_seconds()), 2)}


class Reader:
    def __init__(self, pace: Pace):
        self.c, self.pace = httpx.Client(timeout=60), pace

    def get(self, **q) -> dict:
        for last in (False, False, True):
            self.pace.wait()
            try:
                r = self.c.get(f"{DATA}/v2/stocks/quotes", params={"feed": "sip", **q})
            except httpx.TransportError:
                if last:
                    raise
                time.sleep(5)
                continue
            if r.status_code >= 500 and not last:
                time.sleep(5)
                continue
            r.raise_for_status()                                          # 401, 403 and 429 end the run
            return r.json()

    def quotes(self, syms, lo: datetime, hi: datetime) -> dict:
        got, q = {}, {"symbols": ",".join(syms), "start": _iso(lo), "end": _iso(hi), "limit": 10000}
        while True:
            d = self.get(**q)
            for s, x in (d.get("quotes") or {}).items():
                got.setdefault(s, []).extend(x)
            if not d.get("next_page_token"):
                return got
            q["page_token"] = d["next_page_token"]

    def mark(self, at: datetime, side: str, width: int) -> dict:
        """Every fund in a short window; the funds with nothing there are asked for once more out to the age limit."""
        out, need = {}, list(FUNDS)
        for w in (width, MAX_AGE):
            if need:
                w = timedelta(seconds=w)
                got = self.quotes(need, *((at - w, at) if side == "before" else (at, at + w)))
                out.update({s: pick(got.get(s), at, side) for s in need})
                need = [s for s in need if out[s] is None and s in JUDGED]
        return out


def session(reader: Reader, prev: str, day: str, closes: dict) -> list:
    rows = {s: {"d": day, "p": prev, "s": s} for s in FUNDS if closes[s].get(prev)}
    for name, back, h, m, side, width in MARKS:
        d = date.fromisoformat(prev if back else day)
        at = datetime(d.year, d.month, d.day, h, m, tzinfo=ET)
        got = reader.mark(at, side, width)
        for s, r in rows.items():
            r[name] = reduce(got[s], at, closes[s][prev])
    return list(rows.values())


def run(out: Path, first: str, last: str, per_minute: float = 150, workers: int = 4) -> None:
    from mandel.archive import Archive
    from mandel.experiments.batch6c_cal import _daily
    a = Archive()
    closes = {s: dict(zip(*_daily(a, f"daily-history-{s}", "close"))) for s in FUNDS}
    days = sorted(closes["QQQ"])
    done = {json.loads(x)["d"] for x in out.read_text().splitlines()} if out.exists() else set()
    todo = [(p, d) for p, d in zip(days, days[1:]) if first <= d <= last and d not in done]
    pace, lock, local, t0 = Pace(per_minute), threading.Lock(), threading.local(), time.time()

    def one(pd):
        if not hasattr(local, "r"):
            local.r = Reader(pace)
        rows = session(local.r, *pd, closes)
        with lock, out.open("a") as f:
            f.write("".join(json.dumps(r) + "\n" for r in rows))
        return pd[1]
    with ThreadPoolExecutor(workers) as ex:
        for i, d in enumerate(ex.map(one, todo)):
            if i % 100 == 0:
                print(d, i + 1, "of", len(todo), pace.calls, "calls", round(time.time() - t0), "s", flush=True)
    print("complete", len(todo), pace.calls, flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else "2018-01-02", sys.argv[3] if len(sys.argv) > 3 else "2026-12-18")
