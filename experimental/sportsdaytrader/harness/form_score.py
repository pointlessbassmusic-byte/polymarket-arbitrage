"""SDT-031 arm 1.   python3 form_score.py hist4 [more directories]   (default: the unread month)"""
import sys

import explore_form as F
from hist_score import fee, stats

HALF = 1791417600                                             # 2026-10-08T00:00Z


def line(name, X):
    n, m, t, p = stats([x for _, x in X])
    a, b = stats([x for s, x in X if s < HALF]), stats([x for s, x in X if s >= HALF])
    print(f"{name:34s} n {n:5d} {100*m:+6.2f}c t {t:+5.2f}  halves {100*a[1]:+6.2f} ({a[0]}) {100*b[1]:+6.2f} ({b[0]})")


def bets(D, need, bid=False, voids=True):
    """Voids count at what they paid (registry amendment, before the month was read)."""
    for t, q, w, f, n, lg in D:
        if not voids and w not in (0.0, 1.0):
            continue
        g = f["resid10"]
        if abs(g) >= need:
            a, o, v = (q[0], q[1], w) if g > 0 else (q[1], q[0], 1 - w)
            yield (t, v - (1 - o) if bid else v - a - fee(a)), lg


if __name__ == "__main__":
    F.DIRS = tuple(sys.argv[1:]) or ("hist4",)
    D = [d for d in F.feats(F.load("tt"), "tt") if d[4] >= 5]
    b, s = F.fit(D, ["price", "resid10"])
    print(f"matches {len(D)}  form coefficient {b[1]:+.3f}  t {b[1]/s[1]:+.2f}   price coefficient {b[0]:.2f}")
    for need in (.75, .5, 1.0):
        line(f"gap {need}+ at the ask", [x for x, _ in bets(D, need)])
        line(f"gap {need}+ at the bid, all filled", [x for x, _ in bets(D, need, True)])
    line("gap 0.75+ at the ask, voids left out", [x for x, _ in bets(D, .75, voids=False)])
    print("voids", sum(d[2] not in (0.0, 1.0) for d in D), "of", len(D))
    for lg in sorted({d[5] for d in D}):
        line("  " + lg, [x for x, g in bets(D, .75) if g == lg])
