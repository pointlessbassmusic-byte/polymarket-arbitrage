"""Batch 54, 2026-12-29: T-1187, does our final-30-seconds formula beat plain spot against the strike on real settlements? Written before any score.

It checks the formula behind T-976 and T-977, whose server results are on the branch unread. A 15-minute market settles on the mean of 60 index values,
so with 30 s left half of it is fixed. A(t) is the venue's own index candle, already a trailing 60-value mean. Binance's value at second s is the close
stamped s-1. Readings fixed here: prices in dollars, not logs; sigma is the root mean square of 5-second changes over the hour before the look, over
root 5; a window counts only when it can be scored at 30 s; a tie is Up; no price and no cost anywhere."""

from __future__ import annotations

import math
from statistics import NormalDist

import numpy as np

from mandel.data.binance_seconds import BACK, NAME, SETTLED
from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch40_own_ideas import clustered
from mandel.experiments.batch6_surf import _out

NEED, LOOKS, COINS = [SETTLED, NAME], (60, 45, 30, 20, 10, 5), ("btc", "eth", "sol", "xrp")
cdf = NormalDist().cdf


def chances(close, end: int, A: dict, strike: float, n: int, shift: int = 0) -> tuple | None:
    """(exact, shortcut, shortcut with the exact sd) with n of the 60 values still to come. A: {second: trailing 60-value mean}."""
    t = end - 1 - n
    a = A.get(t)
    B = lambda s: close[s - 1 - shift - (end - BACK)]                      # Binance at second s: the candle that ended at s
    if a is None:
        return None
    d5 = [B(t - 5 * i) - B(t - 5 * i - 5) for i in range(720 - (n > 40) * 12)]
    sig = math.sqrt(sum(x * x for x in d5) / len(d5) / 5)
    if sig <= 0:
        return None
    mean = a + n / 60 * (B(t) - sum(B(s) for s in range(t - 59, t - 59 + n)) / n)
    basis = sum(B(s) for s in range(t - 59, t + 1)) / 60 - a
    sd = sig * math.sqrt(n * (n + 1) * (2 * n + 1) / 6) / 60
    gap = B(t) - basis - strike
    return cdf((mean - strike) / sd), cdf(gap / (sig * math.sqrt(n))), cdf(gap / sd)


def brier(rows: list, i: int, j: int) -> dict:
    """Brier of chance i less that of chance j, clustered by day; rows [(day, up, chances)]."""
    x = np.array([(p[i] - u) ** 2 - (p[j] - u) ** 2 for _, u, p in rows])
    r = clustered(x, np.array([d for d, _, _ in rows]))
    se = abs(r["mean"] / r["t"]) if r["t"] else 0.0
    return {"n": len(x), "difference": r["mean"], "se": se, "high95": r["mean"] + 1.96 * se, "t": r["t"], "brier": [float(np.mean([(p[k] - u) ** 2 for _, u, p in rows])) for k in (i, j)]}


def windows(archive) -> tuple:
    S = {(r["value"]["coin"], r["value"]["end"]): r["value"]["close"] for r in archive.load(NAME)}
    out, ties = [], 0
    for r in archive.load(SETTLED):
        v = r.get("value", r)
        k = (v.get("asset"), v.get("end"))
        if v.get("status") != "settled" or k not in S or not v.get("candles") or not v.get("settlement") or not v.get("price_to_beat"):
            continue
        s, b = float(v["settlement"]), float(v["price_to_beat"])
        ties += s == b
        out.append((v["asset"], v["end"], int(s >= b), b, {int(x[0]): float(x[4]) for x in v["candles"]}, S[k]))
    return out, ties


def b54_partial_average(archive):
    if miss := _need(archive, NEED):
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {miss} (rule 9)")
    W, ties = windows(archive)
    f = lambda n, shift=0, w=W: [(e // 86400, u, p) for c, e, u, b, A, S in w if (p := chances(S, e, A, b, n, shift))]
    R = {n: f(n) for n in LOOKS}
    J = brier(R[30], 0, 1)
    coin = {c: brier(f(30, 0, [w for w in W if w[0] == c]), 0, 1)["difference"] for c in COINS}
    res = {"judged_30s": J, "by_coin": coin, "ties": ties, "windows": len(W), "by_seconds_left": {n: brier(R[n], 0, 1) for n in LOOKS}, "against_the_shortcut_with_the_exact_sd": {n: brier(R[n], 0, 2) for n in LOOKS},
           "binance_one_second_later": brier(f(30, -1), 0, 1), "binance_one_second_earlier": brier(f(30, 1), 0, 1)}
    ok = J["difference"] <= -0.004 and J["high95"] < 0 and max(coin.values()) < 0
    return _out(res, J["n"], "inconclusive" if J["n"] < 1500 else "supported" if ok else "not_supported", f"with 30 s left the exact chance scores {J['brier'][0]:.4f} and spot against strike {J['brier'][1]:.4f} on {J['n']} real settlements: {J['difference']:+.4f} (upper end {J['high95']:+.4f}); by coin "
                + ", ".join(f"{c} {x:+.4f}" for c, x in coin.items()) + f"; {ties} ties. Checks the formula only, no price")


HARNESSES = {"b54_partial_average": b54_partial_average}
THEORY_MAP = {"T-1187": "b54_partial_average"}
BUNDLES = {"b54_partial_average": NEED}
