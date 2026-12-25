"""Batch 30, 2026-12-25: T-1042, the streak reversal on 5-minute up/down windows (Polymarket US lists them on eight coins).

Direction only, on Coinbase minutes. Boundary value = (open + high + low + close) / 4 of the minute that ends at the
boundary (T-983's stand-in for the venue's 60-second mean), as whole numbers so a tie is a tie. A tie settles Up, the
venue's rule. A candle is stamped by its start, so the minute stamped B - 60 is the one that ends at boundary B."""

from __future__ import annotations

import numpy as np

from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch6_surf import _out

COINS = ("BTC-USD", "ETH-USD", "SOL-USD", "XRP-USD", "DOGE-USD")
MONTHS = tuple(f"2026-{m:02d}" for m in range(1, 13))
LO, SPLIT, HI = 1767225600, 1780272000, 1797811200          # 2026-01-01, 2026-06-01, 2026-12-21 (exclusive), UTC
MIN_N = 20_000
SCALE = 1e8


def boundary_values(minutes: dict, step: int, how: str, lo: int = LO, hi: int = HI) -> dict:
    """{boundary time: value} for boundaries in [lo, hi]. ``minutes``: {start: (open, high, low, close)}."""
    out = {}
    for b in range(lo, hi + 1, step):
        m = minutes.get(b - 60)
        if m:
            out[b] = sum(round(x * SCALE) for x in m) if how == "avg4" else round(m[3] * SCALE)
    return out


def streak_calls(values: dict, step: int, lo: int = LO, hi: int = HI) -> list:
    """[(window start, streak length before it, 1 if it reversed else 0)]; an unscored window breaks the streak."""
    out, prev, run = [], None, 0
    for t in range(lo, hi, step):
        a, b = values.get(t), values.get(t + step)
        if a is None or b is None:
            prev, run = None, 0
            continue
        up = b >= a
        if run:
            out.append((t, run, int(up != prev)))
        run = run + 1 if up == prev else 1
        prev = up
    return out


def share(calls: list) -> dict:
    """calls: [(t, reversed)] pooled over coins -> mean over window times, with a day-clustered t against one half."""
    by_t: dict = {}
    for t, y in calls:
        by_t.setdefault(t, []).append(y)
    if len(by_t) < 2:
        return {"n_calls": len(calls), "n_times": len(by_t)}
    x = {t: float(np.mean(v)) - 0.5 for t, v in by_t.items()}
    m = float(np.mean(list(x.values())))
    day: dict = {}
    for t, v in x.items():
        day[t // 86400] = day.get(t // 86400, 0.0) + (v - m)
    g = len(day)
    se = float(np.sqrt(sum(v * v for v in day.values()) * g / max(g - 1, 1)) / len(x))
    return {"n_calls": len(calls), "n_times": len(x), "days": g, "share": m + 0.5, "se": se, "t": m / se if se else 0.0}


def table(calls: dict) -> dict:
    """calls: {coin: streak_calls}. The judged cell (3 or more) and what is reported beside it."""
    pool = [(t, k, y) for c in calls.values() for t, k, y in c]
    pick = lambda f: share([(t, y) for t, k, y in pool if f(t, k)])
    return {"streak3plus": pick(lambda t, k: k >= 3), "jan_may": pick(lambda t, k: k >= 3 and t < SPLIT), "jun_dec": pick(lambda t, k: k >= 3 and t >= SPLIT),
            "streak3": pick(lambda t, k: k == 3), "streak4": pick(lambda t, k: k == 4), "streak5plus": pick(lambda t, k: k >= 5), "streak1or2": pick(lambda t, k: k <= 2),
            "by_coin": {c: share([(t, y) for t, k, y in v if k >= 3]) for c, v in calls.items()}}


def _minutes(archive, coin: str) -> dict:
    out = {}
    for ym in MONTHS:
        for r in archive.load(f"coinbase-1m-{coin}-{ym}"):
            v = r.get("value") or {}
            p = tuple(float(v.get(k) or 0) for k in ("open", "high", "low", "close"))
            if v.get("t") and min(p) > 0:
                out[int(v["t"])] = p
    return out


NEED = [f"coinbase-1m-{c}-{m}" for c in COINS for m in MONTHS]


def b30_updown5_streak(archive):
    miss = _need(archive, NEED)
    if miss:
        return _out({"missing": miss[:5], "n_missing": len(miss)}, 0, "inconclusive", f"not archived: {len(miss)} one-minute bundles (rule 9)")
    calls: dict = {(300, "avg4"): {}, (300, "close"): {}, (900, "avg4"): {}, (900, "close"): {}}
    for coin in COINS:
        mins = _minutes(archive, coin)
        for (step, how), d in calls.items():
            d[coin] = streak_calls(boundary_values(mins, step, how), step)
    res = {f"{step // 60}m_{how}": table(d) for (step, how), d in calls.items()}
    m = res["5m_avg4"]
    a, h1, h2 = m["streak3plus"], m["jan_may"], m["jun_dec"]
    n = a["n_times"]
    ok = a["share"] >= 0.52 and a["t"] >= 3 and min(h1["share"], h2["share"]) >= 0.51
    v = "inconclusive" if n < MIN_N else "supported" if ok else "not_supported"
    pc = lambda x: f"{100 * x['share']:.2f}%"
    return _out(res, n, v,
                f"5-minute windows, {n} window times after a streak of three or more: the next one reversed {pc(a)} of the time (t {a['t']:.1f} against 50%); January to May {pc(h1)}, June to December {pc(h2)}; "
                f"streak 3 {pc(m['streak3'])}, 4 {pc(m['streak4'])}, 5 or more {pc(m['streak5plus'])}; on minute closes {pc(res['5m_close']['streak3plus'])}. "
                f"15-minute windows on the same data {pc(res['15m_avg4']['streak3plus'])} (closes {pc(res['15m_close']['streak3plus'])}). Direction only: no venue price or fill is in this")


HARNESSES = {"b30_updown5_streak": b30_updown5_streak}
THEORY_MAP = {"T-1042": "b30_updown5_streak"}
BUNDLES = {"b30_updown5_streak": NEED}
