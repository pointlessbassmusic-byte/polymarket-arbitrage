"""Second look at two leads of explore_hist.py. Same split; every row counts as a variant."""
import sys
from collections import defaultdict
from explore_hist import N, show, sides
from hist_score import MID, at, fee, rows, stats
def rest(M, w, off, lo, hi, lg=None, keep=0, strict=True, tick=0.0):
    X = []
    for m in M:
        if lg and m["lg"] not in lg: continue
        t0 = m["start"] - 60 * w; r = at(m["h"], t0)
        if not r or r[0] < m["start"] - 7260: continue
        for a, o, L in sides(r):
            if not a > o: continue
            b = round(1 - o - off, 4)
            if not lo <= b < hi: continue
            k = 1 if L else 2
            if strict and not any(t0 < q[0] <= m["start"] + 60 * keep and q[k] <= b - tick + 1e-9 for q in m["h"]): continue
            X.append((m["start"], (m["long"] if L else 1 - m["long"]) - b))
    return X
def fade(M, mv, back, side=None, lo=.04, hi=.96, at_=0, mx=1):
    X = []
    for m in M:
        t = m["start"] - 60 * at_; r, q = at(m["h"], t), at(m["h"], t - 60 * back)
        if not r or not q: continue
        d = (r[1] - r[2] - q[1] + q[2]) / 2
        if not mv <= abs(d) < mx: continue
        for a, o, L in sides(r):
            if (d > 0) == bool(L) or not lo < a < hi or a == o: continue
            if side and (a > o) != (side == "fav"): continue
            X.append((m["start"], (m["long"] if L else 1 - m["long"]) - a - fee(a)))
    return X
if __name__ == "__main__":
    T = list(rows("tennis")); P = list(rows("tt"))
    print("tennis spread at start", sum((r := at(m["h"], m["start"])) and r[1] + r[2] - 1 or 0 for m in T) / len(T), "tt", sum((r := at(m["h"], m["start"])) and r[1] + r[2] - 1 or 0 for m in P) / len(P))
    print("-- tennis: resting buy on the favourite at its bid")
    for w in (120, 90, 60, 30, 15): show(f"{w} min out, strict", rest(T, w, 0, .5, .95)); show(f"   every order filled", rest(T, w, 0, .5, .95, strict=False))
    show("90 min, must trade 1c through", rest(T, 90, 0, .5, .95, tick=.01)); show("90 min, left in 10 min after the start", rest(T, 90, 0, .5, .95, keep=10))
    for b in ((.5, .6), (.6, .7), (.7, .8), (.8, .95)): show(f"90 min, bid {b[0]}-{b[1]}", rest(T, 90, 0, *b))
    for lg in ("atp", "atpdb", "itfme", "itfwo", "utr"): show(f"90 min, {lg}", rest(T, 90, 0, .5, .95, (lg,)))
    for w in (90, 30): show(f"tt {w} min, every order filled", rest(P, w, 0, .5, .95, strict=False))
    print("-- fade a late move (buy at the ask at the start)")
    for M, s in ((P, "tt"), (T, "tennis")):
        for mv in (.08, .10, .12, .15, .20):
            for back in (30, 60, 110): show(f"{s} fade {mv}+ over {back} min", fade(M, mv, back))
        for side in ("fav", "dog"): show(f"{s} fade 0.08+ / 60, now the {side}", fade(M, .08, 60, side)); show(f"{s} fade 0.12+ / 60, now the {side}", fade(M, .12, 60, side))
    for a in (5, 10, 20): show(f"tt fade 0.10+ / 60 seen {a} min before", fade(P, .10, 60, at_=a))
    print("variants", N[0])
