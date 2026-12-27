"""Batch 42, 2026-12-27: T-1054, does the next window go against a big run more often than against a small one? Written before any number was read.

T-1054 runs at 15 minutes, as its registration says when its 5-minute gate (T-1051) has not passed: T-1051 needs a second exchange's minutes and is
unread. Bars, terciles, samples and scoring are the registered ones. Readings fixed here: the usual move is the root mean square of the 96 fifteen-minute
returns (one day, as 288 five-minute ones are) that ended before the run began, all 96 needed; the size is the log move from the run's start to its end over
that and the square root of the run length; the judged cells pool BTC 2023 to 2025 with the five coins in 2026, each call one count, and are clustered by UTC
day; the lower bound of the difference comes from 2,000 draws of whole days. The 5-minute rows are left unread."""

from __future__ import annotations

import numpy as np

from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch30_updown5 import boundary_values
from mandel.experiments.batch32_updown_horizons import BTC, NEED, Y26, _samples
from mandel.experiments.batch6_surf import _out

STEP, BACK, Y23, DRAWS, SEED = 900, 96, 1672531200, 2000, 42


def sized_calls(v: dict, lo: int, hi: int, step: int = STEP) -> list:
    """[(window start, run length, size of the run, 1 if the window went against it)] for runs of three or more."""
    out, prev, run = [], None, 0
    for t in range(lo, hi, step):
        a, b = v.get(t), v.get(t + step)
        if a is None or b is None:
            prev, run = None, 0
            continue
        up = b >= a
        if run >= 3:
            s = t - run * step
            w = [v.get(s - k * step) for k in range(BACK + 1)]
            if None not in w:
                vol = float(np.sqrt(np.mean(np.diff(np.log(np.array(w, dtype=float))) ** 2)))
                if vol > 0:
                    out.append((t, run, abs(float(np.log(a / v[s]))) / (vol * run ** 0.5), int(up != prev)))
        run = run + 1 if up == prev else 1
        prev = up
    return out


def terciles(rows: list, cuts) -> dict:
    """rows: (t, size, reversed). Share in each third and top less bottom, day-clustered t against 50%, day-block interval of the difference."""
    t, z, y = (np.array(x) for x in zip(*rows))
    g = np.searchsorted(cuts, z, side="right")
    _, d = np.unique(t // 86400, return_inverse=True)
    n = np.array([np.bincount(d, g == k, d.max() + 1) for k in range(3)])
    s = np.array([np.bincount(d, (g == k) * y, d.max() + 1) for k in range(3)])
    p = s.sum(1) / n.sum(1)
    se = np.sqrt(((s - p[:, None] * n) ** 2).sum(1)) / n.sum(1)
    rng = np.random.default_rng(SEED)
    b = np.array([s[:, i].sum(1) / n[:, i].sum(1) for i in (rng.integers(n.shape[1], size=n.shape[1]) for _ in range(DRAWS))])
    lo, hi = np.quantile(b[:, 2] - b[:, 0], [0.025, 0.975])
    return {"n": len(rows), "n_by_third": n.sum(1).astype(int).tolist(), "share": p.tolist(), "t": ((p - 0.5) / se).tolist(), "top_less_bottom": float(p[2] - p[0]), "low95": float(lo), "high95": float(hi)}


def b42_run_size(archive):
    miss = _need(archive, NEED)
    if miss:
        return _out({"missing": miss[:5], "n_missing": len(miss)}, 0, "inconclusive", f"not archived: {len(miss)} one-minute bundles (rule 9)")
    S, res = _samples(archive), {}
    for how in ("avg4", "close"):
        C = {coin: sized_calls(boundary_values(m, STEP, how, lo, hi), lo, hi) for coin, m, lo, hi in S}
        cuts = np.quantile([z for t, _, z, _ in C[BTC] if t < Y23], [1 / 3, 2 / 3])
        old = [(t, z, y, k) for t, k, z, y in C[BTC] if Y23 <= t < Y26]
        new = {c: [(t, z, y, k) for t, k, z, y in v if t >= Y26] for c, v in C.items()}
        pool = old + [r for v in new.values() for r in v]
        f = lambda rows: terciles([r[:3] for r in rows], cuts)
        res[how] = {"cuts": cuts.tolist(), "all": f(pool), "btc_2023_2025": f(old), "five_coins_2026": f([r for v in new.values() for r in v])}
        if how == "avg4":
            res["by_coin_2026"] = {c: f(v) for c, v in new.items()}
            res["by_run"] = {n: f([r for r in pool if a <= r[3] <= b]) for n, a, b in (("3", 3, 3), ("4", 4, 4), ("5 or more", 5, 999))}
    a, o, w = (res["avg4"][k] for k in ("all", "btc_2023_2025", "five_coins_2026"))
    ok = a["share"][2] >= 0.525 and a["t"][2] >= 3 and a["top_less_bottom"] >= 0.01 and a["low95"] > 0 and min(o["top_less_bottom"], w["top_less_bottom"]) > 0 and min(o["share"][2], w["share"][2]) > 0.5
    pc = lambda d: " / ".join(f"{100 * x:.1f}%" for x in d["share"])
    return _out(res, a["n"], "inconclusive" if a["n"] < 20000 else "supported" if ok else "not_supported",
                f"15-minute windows after a run of three or more, reversal share for small, middle and big runs: {pc(a)} (big t {a['t'][2]:.1f}); big less small {100 * a['top_less_bottom']:+.2f} points ({100 * a['low95']:+.2f} to {100 * a['high95']:+.2f}). "
                f"BTC 2023 to 2025 {pc(o)}; five coins in 2026 {pc(w)}; on closes {pc(res['close']['all'])}. Direction only: no price or fill is in this")


HARNESSES = {"b42_run_size": b42_run_size}
THEORY_MAP = {"T-1054": "b42_run_size"}
BUNDLES = {"b42_run_size": NEED}
