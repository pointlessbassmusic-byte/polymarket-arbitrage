"""Batch 46, 2026-12-27: what a dry spell of streaks means (T-1134, T-1135). Written before any number was read; the samples, boundary values and
scoring are batch 42's. Dryness of a day = the share of its 96 fifteen-minute windows that open after three or more windows one way, with the sign turned, so
the top third is the driest. For T-1134 it is measured on the 96 windows that ended before the run began, all needed. Direction only: no price is in this."""

from __future__ import annotations

import numpy as np

from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch30_updown5 import boundary_values
from mandel.experiments.batch32_updown_horizons import BTC, NEED, Y26, _samples
from mandel.experiments.batch42_run_size import BACK, STEP, Y23, terciles
from mandel.experiments.batch6_surf import _out

BLOCK, DRAWS, SEED = 20, 5000, 46


def opens(v: dict, lo: int, hi: int) -> dict:
    """window start -> (run length before it, whether that run was up, whether this window is up), over unbroken minutes."""
    out, prev, run = {}, None, 0
    for t in range(lo, hi, STEP):
        a, b = v.get(t), v.get(t + STEP)
        if a is None or b is None:
            prev, run = None, 0
            continue
        up = b >= a
        out[t] = (run, prev, up)
        run = run + 1 if up == prev else 1
        prev = up
    return out


def dry_calls(O: dict) -> list:
    """[(window start, minus the share of streak windows in the day before the run began, 1 if the window went against the run)]."""
    out = []
    for t, (run, prev, up) in O.items():
        if run >= 3:
            s = t - run * STEP
            w = [O.get(s - k * STEP) for k in range(1, BACK + 1)]
            if None not in w:
                out.append((t, -sum(x[0] >= 3 for x in w) / BACK, int(up != prev)))
    return out


def day_shares(O: dict) -> dict:
    g: dict = {}
    for t, (run, _, _) in O.items():
        g.setdefault(t // 86400, []).append(run >= 3)
    return {d: float(np.mean(x)) for d, x in g.items() if len(x) == BACK}


def carry(days: dict) -> dict:
    """Correlation of a day's share with the next day's, 95% interval from blocks of 20 day-pairs, and what follows the driest fifth of days."""
    p = np.array([(days[d], days[d + 1]) for d in sorted(days) if d + 1 in days])
    if len(p) < 100:
        return {"n": len(p)}
    rng, r = np.random.default_rng(SEED), lambda q: float(np.corrcoef(q[:, 0], q[:, 1])[0, 1])
    k = len(p) // BLOCK
    b = [r(p[(rng.integers(len(p) - BLOCK, size=k)[:, None] + np.arange(BLOCK)).ravel()]) for _ in range(DRAWS)]
    dry = p[:, 0] <= np.quantile(p[:, 0], 0.2)
    lo, hi = np.quantile(b, [0.025, 0.975])
    return {"n": len(p), "r": r(p), "low95": float(lo), "high95": float(hi), "mean_share": float(p[:, 0].mean()), "driest_fifth": float(p[dry, 0].mean()), "day_after": float(p[dry, 1].mean())}


def _all(archive):
    return {c: opens(boundary_values(m, STEP, "avg4", lo, hi), lo, hi) for c, m, lo, hi in _samples(archive)}


def b46_dry_reversal(archive):
    if miss := _need(archive, NEED):
        return _out({"missing": miss[:5]}, 0, "inconclusive", f"not archived: {len(miss)} one-minute bundles (rule 9)")
    C = {c: dry_calls(O) for c, O in _all(archive).items()}
    cuts = np.quantile([z for t, z, _ in C[BTC] if t < Y23], [1 / 3, 2 / 3])
    old, new = [r for r in C[BTC] if Y23 <= r[0] < Y26], [r for v in C.values() for r in v if r[0] >= Y26]
    a, o, w = (terciles(x, cuts) for x in (old + new, old, new))
    res = {"cuts": (-cuts).tolist(), "all": a, "btc_2023_2025": o, "five_coins_2026": w}
    ok = a["top_less_bottom"] >= 0.01 and a["low95"] > 0 and min(o["top_less_bottom"], w["top_less_bottom"]) > 0
    pc = lambda d: " / ".join(f"{100 * x:.1f}%" for x in d["share"])
    return _out(res, a["n"], "inconclusive" if a["n"] < 20000 else "supported" if ok else "not_supported",
                f"reversal share after a run of three or more, by the day before it, from many streaks to few: {pc(a)}; driest less richest {100 * a['top_less_bottom']:+.2f} points ({100 * a['low95']:+.2f} to {100 * a['high95']:+.2f}); BTC 2023 to 2025 {pc(o)}, five coins in 2026 {pc(w)}")


def b46_dry_carry(archive):
    if miss := _need(archive, NEED):
        return _out({"missing": miss[:5]}, 0, "inconclusive", f"not archived: {len(miss)} one-minute bundles (rule 9)")
    R = {c: carry(day_shares(O)) for c, O in _all(archive).items()}
    a = R[BTC]
    v = "inconclusive" if a["n"] < 1500 else "supported" if -0.10 < a["low95"] and a["high95"] < 0.10 else "not_supported" if a["low95"] > 0.10 or a["high95"] < -0.10 else "inconclusive"
    return _out(R, a["n"], v, f"bitcoin's share of streak windows, one day against the next: correlation {a['r']:+.3f} ({a['low95']:+.3f} to {a['high95']:+.3f}) over {a['n']} days; mean {100 * a['mean_share']:.1f}%, driest fifth {100 * a['driest_fifth']:.1f}%, "
                f"the day after those {100 * a['day_after']:.1f}%")


HARNESSES = {"b46_dry_reversal": b46_dry_reversal, "b46_dry_carry": b46_dry_carry}
THEORY_MAP = {"T-1134": "b46_dry_reversal", "T-1135": "b46_dry_carry"}
BUNDLES = {k: NEED for k in HARNESSES}
