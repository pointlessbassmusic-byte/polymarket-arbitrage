"""`weekend-gap-index-futures`: when the index futures reopen on Sunday
evening away from Friday's close, does Monday's session carry the gap
on or take it back?

Written before any price was fetched. Kalshi's index perps (US500, US
Tech 100) keep futures hours: their hourly candles show no weekend
session, a close at 22:00 UTC on Friday and a reopen on Sunday evening.
So the weekend gap on the perp is the futures' own reopening gap, and
Kalshi's own history (ten weekends) is too short to test it. The test
runs on the futures the perps track.

    gap      first price of the session after a break of two or more
             calendar days / last close before it - 1
    trade    only when |gap| >= 0.30%; entered at that open, closed at
             that session's close; FADE is against the gap, FOLLOW with it
    cost     10 bp a round trip (Kalshi perp: 4 bp a side and a 1 to 2 bp spread)
    skipped  breaks that start in the eight days before the third Friday
             of March, June, September and December or on it (Yahoo's
             continuous series changes contract there, which is not a gap)

    python -m cryptobot.weekend_gap_study fetch --scratch <dir>
    python -m cryptobot.weekend_gap_study run --scratch <dir>
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import statistics
from pathlib import Path

from .stock_reversal_study import tstat

UTC = dt.timezone.utc
SYMBOLS = {"US500": "ES=F", "USTECH100": "NQ=F"}
START, END = "2001-01-01", "2026-12-18"
COST, MIN_GAP = 0.0010, 0.0030
RECENT_FROM = 2017
MIN_TRADES, T_BAR = 150, 2.5
MAX_GAP = 0.08                       # a larger "gap" is a bad print or a contract change, not a weekend


def fetch(scratch: Path) -> dict:
    import httpx
    scratch.mkdir(parents=True, exist_ok=True)
    p1 = int(dt.datetime.fromisoformat(START).replace(tzinfo=UTC).timestamp())
    p2 = int((dt.datetime.fromisoformat(END) + dt.timedelta(days=1)).replace(tzinfo=UTC).timestamp())
    out = {}
    with httpx.Client(timeout=30, headers={"User-Agent": "Mozilla/5.0"}) as c:
        for name, sym in SYMBOLS.items():
            r = c.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}", params={"period1": p1, "period2": p2, "interval": "1d"})
            r.raise_for_status()
            res = r.json()["chart"]["result"][0]
            q = res["indicators"]["quote"][0]
            rows = {}
            for t, o, cl in zip(res["timestamp"], q["open"], q["close"]):
                if o and cl:
                    rows[dt.datetime.fromtimestamp(t, UTC).date().isoformat()] = (float(o), float(cl))
            (scratch / f"gap_{name}.json").write_text(json.dumps([[d, o, cl] for d, (o, cl) in sorted(rows.items())]))
            out[name] = len(rows)
    return out


def load(scratch: Path) -> dict:
    return {n: json.loads((scratch / f"gap_{n}.json").read_text()) for n in SYMBOLS}


def roll_window(d: dt.date) -> bool:
    """True from eight days before the third Friday of a quarter month to that Friday."""
    if d.month not in (3, 6, 9, 12):
        return False
    first = dt.date(d.year, d.month, 1)
    third_friday = first + dt.timedelta(days=(4 - first.weekday()) % 7 + 14)
    return third_friday - dt.timedelta(days=8) <= d <= third_friday


def gaps(rows: list) -> list[dict]:
    out = []
    for (d0, _, c0), (d1, o1, c1) in zip(rows, rows[1:]):
        a, b = dt.date.fromisoformat(d0), dt.date.fromisoformat(d1)
        if (b - a).days < 3 or roll_window(a):        # Friday to Monday is three days: two or more closed days
            continue
        gap = o1 / c0 - 1
        if abs(gap) > MAX_GAP or gap == 0.0:
            continue
        out.append({"date": d1, "gap": gap, "session": c1 / o1 - 1})
    return out


def summarize(gs: list[dict]) -> dict:
    big = [g for g in gs if abs(g["gap"]) >= MIN_GAP]
    fade = [(-1 if g["gap"] > 0 else 1) * g["session"] for g in big]
    res = {"breaks": len(gs), "n": len(big), "mean_abs_gap": statistics.fmean(abs(g["gap"]) for g in gs) if gs else 0.0}
    if len(big) < 4:
        return res
    xs, ys = [g["gap"] for g in gs], [g["session"] for g in gs]
    mx, my = statistics.fmean(xs), statistics.fmean(ys)
    res["slope"] = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    h = len(big) // 2
    for name, sign in (("FADE", 1), ("FOLLOW", -1)):
        net = [sign * f - COST for f in fade]
        recent = [x for x, g in zip(net, big) if int(g["date"][:4]) >= RECENT_FROM]
        res[name] = {"net": statistics.fmean(net), "t": tstat(net), "hit": sum(x > 0 for x in net) / len(net),
                     "half1": statistics.fmean(net[:h]), "half2": statistics.fmean(net[h:]),
                     "recent": statistics.fmean(recent) if recent else 0.0, "n_recent": len(recent)}
    res["gross_fade"] = statistics.fmean(fade)
    res["up"] = statistics.fmean(g["session"] for g in big if g["gap"] > 0) if any(g["gap"] > 0 for g in big) else 0.0
    res["down"] = statistics.fmean(g["session"] for g in big if g["gap"] < 0) if any(g["gap"] < 0 for g in big) else 0.0
    res["n_up"] = sum(g["gap"] > 0 for g in big)
    return res


def candidate(s: dict, side: str) -> bool:
    c = s.get(side)
    return bool(c and s["n"] >= MIN_TRADES and c["net"] > 0 and c["t"] >= T_BAR and c["half1"] > 0 and c["half2"] > 0 and c["recent"] > 0)


def verdict(res: dict) -> str:
    if any(candidate(s, side) for s in res.values() for side in ("FADE", "FOLLOW")):
        return "CANDIDATE"
    if all("FADE" in s and s["FADE"]["net"] < 0 and s["FOLLOW"]["net"] < 0 for s in res.values()):
        return "KILLED"
    return "inconclusive"


def run(data: dict) -> dict:
    return {n: summarize(gaps(rows)) for n, rows in data.items()}


def render(res: dict) -> str:
    o = [f"weekend-gap-index-futures: reopening gap of {MIN_GAP:.2%} or more, traded open to close of that session; {COST * 1e4:.0f} bp a round trip"]
    for name, s in res.items():
        o.append(f"  {name}: {s['breaks']} weekend and holiday breaks, mean |gap| {s['mean_abs_gap'] * 1e4:.0f} bp; {s['n']} with a gap of {MIN_GAP:.2%} or more")
        if "FADE" not in s:
            continue
        o.append(f"      session after a gap up {s['up'] * 1e4:+.1f} bp (x{s['n_up']}), after a gap down {s['down'] * 1e4:+.1f} bp (x{s['n'] - s['n_up']}); "
                 f"slope of the session on the gap {s['slope']:+.3f}; fading grosses {s['gross_fade'] * 1e4:+.1f} bp")
        for side in ("FADE", "FOLLOW"):
            c = s[side]
            o.append(f"      {side:6s}: net {c['net'] * 1e4:+.1f} bp a trade (t {c['t']:+.1f}), hit {c['hit']:.0%}, halves {c['half1'] * 1e4:+.1f} / {c['half2'] * 1e4:+.1f}, "
                     f"since {RECENT_FROM} {c['recent'] * 1e4:+.1f} x{c['n_recent']}")
    o.append(f"verdict by the registered rule: {verdict(res)}")
    return "\n".join(o)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("fetch", "run"))
    ap.add_argument("--scratch", type=Path, required=True)
    a = ap.parse_args(argv)
    if a.cmd == "fetch":
        print(fetch(a.scratch))
        return 0
    print(render(run(load(a.scratch))))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
