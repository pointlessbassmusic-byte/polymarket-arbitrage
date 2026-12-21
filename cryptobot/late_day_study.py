"""`late-day-momentum-etf`: the first half hour's direction traded in the
last half hour, on SPY and QQQ. Written before any bar was pulled.

Per session: r_open = 10:00 price / prior session's 16:00 price - 1 (the
close of the 09:55 five-minute bar over the prior 15:55 bar's close);
r_last = 16:00 / 15:30 - 1 (15:55 bar close over 15:25 bar close).
Trade sign(r_open) x r_last, less 2 bp. Variant: only when |r_open| is
above its trailing 60-session median.

    python -m cryptobot.late_day_study --cache state/late_day --fetch   # needs the Alpaca key
"""
from __future__ import annotations

import argparse
import asyncio
import datetime as dt
import math
import pickle
import statistics
from pathlib import Path
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
SYMBOLS = ("SPY", "QQQ")
START = dt.datetime(2020, 8, 1, tzinfo=dt.timezone.utc)
END = dt.datetime(2026, 12, 19, tzinfo=dt.timezone.utc)
COST = 0.0002
MEDIAN_WINDOW = 60
VARIANTS = ("all days", "big open")


async def fetch(cache: Path) -> None:
    from .data.alpaca import AlpacaData
    d = AlpacaData()
    if not d.has_key:
        raise RuntimeError("CRYPTOBOT_ALPACA_KEY_ID / CRYPTOBOT_ALPACA_SECRET_KEY are not set")
    cache.mkdir(parents=True, exist_ok=True)
    try:
        d.retries_429 = 12                                # wait out the rate limit (shared with the desk's own bots)
        for s in SYMBOLS:
            if (cache / f"{s}_5m.pkl").exists():
                print(f"{s}: already pulled", flush=True)
                continue
            bars = await d.bars(s, "5Min", START, END)
            (cache / f"{s}_5m.pkl").write_bytes(pickle.dumps(bars))
            print(f"{s}: {len(bars)} five-minute bars", flush=True)
    finally:
        await d.close()


def sessions(bars) -> list[dict]:
    """bars: objects with .ts (bar start, epoch s) and .close -> one row per
    full session with the three prices the rule needs."""
    by_day: dict = {}
    for b in bars:
        t = dt.datetime.fromtimestamp(b.ts, ET)
        if t.weekday() < 5:
            by_day.setdefault(t.date(), {})[t.strftime("%H:%M")] = b.close
    out, prev_close = [], None
    for day in sorted(by_day):
        d = by_day[day]
        p10, p1530, p16 = d.get("09:55"), d.get("15:25"), d.get("15:55")
        if p10 and p1530 and p16 and prev_close:
            out.append({"day": day, "r_open": p10 / prev_close - 1, "r_last": p16 / p1530 - 1})
        if p16:                       # a half day has no 15:55 bar: it neither trades nor sets the prior close
            prev_close = p16
        else:
            prev_close = None
    return out


def trades(rows: list[dict], variant: str) -> list[dict]:
    out, hist = [], []
    for r in rows:
        ok = r["r_open"] != 0
        if variant == "big open":
            ok = ok and len(hist) >= MEDIAN_WINDOW and abs(r["r_open"]) > statistics.median(hist[-MEDIAN_WINDOW:])
        if ok:
            out.append({"day": r["day"], "net": math.copysign(1.0, r["r_open"]) * r["r_last"] - COST})
        hist.append(abs(r["r_open"]))
    return out


def summarize(ts: list[dict]) -> dict:
    if len(ts) < 30:
        return {"n": len(ts)}
    xs = [t["net"] for t in ts]
    sd = statistics.stdev(xs)
    half = len(ts) // 2
    by_year: dict = {}
    for t in ts:
        by_year.setdefault(t["day"].year, []).append(t["net"])
    return {"n": len(ts), "mean_bp": statistics.fmean(xs) * 1e4, "t": statistics.fmean(xs) / sd * math.sqrt(len(xs)) if sd else 0.0,
            "hit": statistics.fmean(1.0 if x > 0 else 0.0 for x in xs),
            "half1_bp": statistics.fmean(xs[:half]) * 1e4, "half2_bp": statistics.fmean(xs[half:]) * 1e4,
            "by_year": {y: statistics.fmean(v) * 1e4 for y, v in sorted(by_year.items())}}


def slope(rows: list[dict]) -> tuple[float, float]:
    x = [r["r_open"] for r in rows]
    y = [r["r_last"] for r in rows]
    if len(x) < 30:
        return 0.0, 0.0
    mx, my = statistics.fmean(x), statistics.fmean(y)
    sxx = sum((a - mx) ** 2 for a in x)
    b = sum((a - mx) * (c - my) for a, c in zip(x, y)) / sxx if sxx else 0.0
    res = [c - my - b * (a - mx) for a, c in zip(x, y)]
    se = math.sqrt(sum(e * e for e in res) / (len(x) - 2) / sxx) if sxx else 0.0
    return b, (b / se if se else 0.0)


def passes(s: dict) -> str:
    """Written before any bar was pulled: candidate if net >= +1.5 bp at
    t >= 2.5 over >= 500 trades, both halves positive, >= 5 of 7 years positive."""
    if s.get("n", 0) < 30:
        return "too few"
    years_pos = sum(1 for v in s["by_year"].values() if v > 0)
    if s["mean_bp"] >= 1.5 and s["t"] >= 2.5 and s["n"] >= 500 and s["half1_bp"] > 0 and s["half2_bp"] > 0 and years_pos >= 5:
        return "CANDIDATE"
    return "negative" if s["mean_bp"] < 0 else "inconclusive"


def run(bars_by_symbol: dict) -> dict:
    res = {}
    for sym, bars in bars_by_symbol.items():
        rows = sessions(bars)
        b, t = slope(rows)
        res[sym] = {"sessions": len(rows), "slope": b, "slope_t": t,
                    "variants": {v: summarize(trades(rows, v)) for v in VARIANTS}}
        for v in VARIANTS:
            res[sym]["variants"][v]["verdict"] = passes(res[sym]["variants"][v])
        vs = [res[sym]["variants"][v]["verdict"] for v in VARIANTS]
        res[sym]["verdict"] = "candidate" if "CANDIDATE" in vs else "killed" if all(x == "negative" for x in vs) else "inconclusive"
    return res


def render(res: dict) -> str:
    o = ["late-day momentum (sign of prior close -> 10:00, traded 15:30 -> 16:00 ET; 2 bp a round trip; Alpaca IEX 5-minute bars)"]
    for sym, r in res.items():
        o.append(f"  {sym}: {r['sessions']} sessions; r_last on r_open slope {r['slope']:+.3f} (t {r['slope_t']:+.1f})")
        for v, s in r["variants"].items():
            if s.get("n", 0) < 30:
                o.append(f"    {v:9s} n {s.get('n', 0)}: too few")
                continue
            o.append(f"    {v:9s} n {s['n']:4d}: net {s['mean_bp']:+.1f} bp a trade (t {s['t']:+.1f}), hit {s['hit']:.0%}, "
                     f"halves {s['half1_bp']:+.1f} / {s['half2_bp']:+.1f}; by year "
                     + ", ".join(f"{y} {m:+.1f}" for y, m in s["by_year"].items()) + f" -> {s['verdict']}")
        o.append(f"  {sym} verdict: {r['verdict']}")
    return "\n".join(o)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--cache", type=Path, required=True)
    ap.add_argument("--fetch", action="store_true")
    a = ap.parse_args(argv)
    if a.fetch:
        asyncio.run(fetch(a.cache))
    bars = {s: pickle.loads((a.cache / f"{s}_5m.pkl").read_bytes()) for s in SYMBOLS if (a.cache / f"{s}_5m.pkl").exists()}
    if not bars:
        print(f"no bars in {a.cache}: run with --fetch (needs the Alpaca keys)")
        return 1
    print(render(run(bars)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
