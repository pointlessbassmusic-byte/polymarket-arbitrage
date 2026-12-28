"""Development only: a waiting order below the ask instead of buying at once, for the SDT-034 surge bet. Months already read; no fee on a waiting order.
Counted as filled when a later minute's ask is at least 1c below the order (a touch is not a fill).   python3 explore_surge_rest.py"""
from collections import defaultdict

from explore_rise import stats
from explore_surge_exit import entries, fee

E = list(entries())
print(len(E), "bets")
buy = lambda q, v: v - q - fee(q)


def row(name, X):
    n, m, t, _ = stats([x for _, x in X])
    g = defaultdict(list)
    for d, x in X:
        g[d].append(x)
    print(f"{name:46s} n {n:3d} net {100*m:+6.2f}c t {t:+5.2f} total ${sum(x for _, x in X):+6.2f} | " + "  ".join(f"{d} {100*sum(x)/len(x):+.1f}" for d, x in g.items()))


row("buy at the ask", [(d, buy(q, v)) for d, q, _, _, v, _ in E])
for off in (.01, .03, .05, .1):
    for mins in (3, 10):
        F, U, M = [], [], []
        for d, q, _, _, v, A in E:
            lim = round(q - off, 2)
            late = [a for s, a in A[1:] if s <= 60 * mins]
            if lim >= .03 and any(a <= lim - .01 + 1e-9 for a in late):
                F.append((d, v - lim)); M.append((d, v - lim))
            else:
                U.append((d, buy(q, v)))
                a = late[-1] if late else q                           # not filled: take the ask standing when the order lapses
                M.append((d, buy(a, v) if a < .97 else 0.))
        row(f"order {100*off:.0f}c lower, {mins} min: filled", F)
        row("    missed ones, had they been bought at once", U)
        row("    order, then buy at the ask if unfilled", M)
