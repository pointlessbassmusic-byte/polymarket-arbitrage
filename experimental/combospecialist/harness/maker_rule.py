"""Description, not a test: how well does 'fair value at the leg asks + tier-1 fee' predict the payouts read off the app?
Each row is one slip: name, leg prices as shown, latent correlation (None = not measured), payout, group."""
import os, sys
import numpy as np
from statistics import NormalDist
sys.path.insert(0, os.path.dirname(__file__))
from copula import both
from fees import pmus_combo_taker
from check_quote import CRYPTO_R, NBA_FIT, solve_r
def net(c):
    lo, hi = 0.0, c
    for _ in range(50):
        m = (lo + hi) / 2
        if m + pmus_combo_taker(m, 0.11) < c: lo = m
        else: hi = m
    return lo
def four(p):
    C = ["btc", "eth", "sol", "xrp"]; R = np.eye(4)
    for i in range(4):
        for j in range(i + 1, 4): R[i, j] = R[j, i] = CRYPTO_R[f"{C[i]}-{C[j]}"]
    z = np.random.default_rng(13).standard_normal((1_000_000, 4)) @ np.linalg.cholesky(R).T
    return float((z < np.array([NormalDist().inv_cdf(x) for x in p])).all(1).mean())
Q = [("BTC Up + ETH Up, mid-window", (.39, .42), .884, 2.83, "related"),
     ("Lakers half spreads, in play", (.81, .51), None, 2.44, "related"),
     ("Wizards win + win 2nd half", (.49, .54), .62, 2.13, "related"),
     ("Wizards win + game Over", (.52, .45), 0, 3.90, "unrelated"),
     ("four coins Up, mid-window", (.78, .71, .72, .75), "4", 1.56, "related"),
     ("Wizards 1st-half + game spread", (.57, .50), .707, 2.39, "related"),
     ("game Over + 1st-half Under", (.47, .55), solve_r(*NBA_FIT["fh_under+game_over"]), 5.72, "related"),
     ("Desai + Jakupovic, in play", (.21, .92), 0, 4.84, "unrelated"),
     ("Milovanova + Patil, in play", (.80, .09), 0, 15.50, "unrelated"),
     ("Miklukha + Kocvara, in play", (.77, .96), 0, 1.37, "unrelated"),
     ("Afanasjevs + Tuna", (.70, .21), 0, 6.37, "unrelated"),
     ("Afanasjevs + Di Vita", (.70, .80), 0, 1.69, "unrelated"),
     ("Tuna + Gschiel", (.21, .92), 0, 4.92, "unrelated"),
     ("Di Vita + Gschiel", (.80, .92), 0, 1.33, "unrelated"),
     ("Tuna + Ugel", (.21, .09), 0, 38.74, "unrelated"),
     ("Di Vita + Ugel", (.80, .09), 0, 10.52, "unrelated")]
print(f"{len(Q)} slips with both legs and a payout\n\n| slip | group | app payout | maker's price net of fee | rule at leg asks | predicted payout | net / rule |\n|---|---|---|---|---|---|---|")
for n, p, r, x, g in Q:
    a = net(1 / x)
    if r is None: print(f"| {n} | {g} | {x:.2f}x | {a:.4f} | not measured | | |"); continue
    f = four(p) if r == "4" else both(p[0], p[1], r) if r else p[0] * p[1]
    print(f"| {n} | {g} | {x:.2f}x | {a:.4f} | {f:.4f} | {1/(f+pmus_combo_taker(f,0.11)):.2f}x | {a/f:.3f} |")
