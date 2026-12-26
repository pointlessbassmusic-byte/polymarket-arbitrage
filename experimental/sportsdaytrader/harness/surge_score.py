"""SDT-034 arm 1.   python3 surge_score.py hist4"""
import sys

from explore_rise import FEE, stats
from explore_target import load


def bets(rows, lo, hi, k):
    for a, h, y in rows:
        L = a[1] < a[2]
        p, v, o = (a[1], y, 2) if L else (a[2], 1 - y, 1)
        t = round(p * k, 2)
        if not lo <= p < hi or t > .95:
            continue
        i = next((i for i, r in enumerate(h) if 1 - r[o] >= t - 1e-9), None)
        if i is None or i + 1 >= len(h) or h[i + 1][0] - h[i][0] > 180 or not .05 <= h[i + 1][o] <= .95:
            continue
        net = lambda q: 1 - v - q - FEE * q * (1 - q)
        yield net(h[i + 1][o]), h[i + 1][o]


def firsts(rows, lo, hi):
    for a, h, y in rows:
        L = a[1] < a[2]
        p, v, q = (a[1], y, a[2]) if L else (a[2], 1 - y, a[1])
        if lo <= p < hi:
            yield 1 - v - q - FEE * q * (1 - q), q


def show(name, X):
    X = list(X); n, m, t, _ = stats([x[0] for x in X])
    print(f"{name:42s} n {n:4d} net {100*m:+6.2f}c t {t:+5.2f} mean paid {sum(x[1] for x in X)/max(1,len(X)):.3f}")


if __name__ == "__main__":
    for d in sys.argv[1:] or ["hist4"]:
        R = list(load(d, "tt")); print(d, len(R), "matches")
        show("JUDGED longshot 5-20c, x1.5", bets(R, .05, .2, 1.5))
        show("shown x1.25", bets(R, .05, .2, 1.25)); show("shown x2", bets(R, .05, .2, 2))
        show("shown longshot 20-30c, x1.5", bets(R, .2, .3, 1.5))
        show("shown same favourites at the first price", firsts(R, .05, .2))
