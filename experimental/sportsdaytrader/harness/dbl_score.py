"""SDT-032 on the unread matches (data/dbl)."""
from collections import defaultdict

import explore_day as D
from hist_score import fee, stats


def line(name, X):
    a = stats([x[1] - x[2] - fee(x[2]) for x in X])
    l = stats([x[1] - x[3] for x in X])
    b = stats([x[1] - x[4] for x in X])
    print(f"{name:30s} n {a[0]:4d}  at the ask net {100*a[1]:+6.2f}c t {a[2]:+5.2f}   lean over mid {100*l[1]:+6.2f}c t {l[2]:+5.2f} p {l[3]:.3f}   at the bid, all filled {100*b[1]:+6.2f}c")


if __name__ == "__main__":
    R = [r for r in D.load("tennis", ("dbl",)) if r["t"] < 1792713600]          # before 2026-10-23T00:00Z
    P = [r for r in R if r["q"] and r["q"][1] != r["q"][2] and .5 <= max(r["q"][1:]) < .97]
    print("matches", len(R), "priced favourites", len(P), "voids or fractions", sum(r["w"] not in (0.0, 1.0) for r in P))
    f = lambda Z: [D.back(r, r["q"][1] > r["q"][2]) for r in Z]
    line("SDT-032 favourites", f(P))
    for k in ("atpdb", "wtadb"):
        line("  " + k, f([r for r in P if r["lg"] == k]))
    for lo, hi in ((.5, .6), (.6, .7), (.7, .8), (.8, .97)):
        line(f"  {lo}-{hi}", f([r for r in P if lo <= max(r["q"][1:]) < hi]))
    line("  before 2026-10-01", f([r for r in P if r["t"] < 1790812800]))
    line("  from 2026-10-01", f([r for r in P if r["t"] >= 1790812800]))
