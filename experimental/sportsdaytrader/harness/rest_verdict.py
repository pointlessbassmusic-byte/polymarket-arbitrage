"""SDT-030 arm 2 verdict for one sport: the first 200 filled orders in the order their results came in.   python3 rest_verdict.py tt
B = result minus last pre-start mid on arm 1, voids at what they paid (registry seq 65); its error is added to C's. Refuses under 200."""
import json
import math
import sys

import rest_paper
from hist_score import stats
from rest_score import orders, rows

if __name__ == "__main__":
    sp = sys.argv[1]
    F = [o for o in rest_paper.orders() if o["sport"] == sp and o["filled"] > 0]
    if len(F) < 200:
        sys.exit(f"{sp}: {len(F)} of 200 filled orders")
    F = sorted(F[:200], key=lambda o: o["start"])
    A = list(orders(rows(sp)))
    out = {}
    for nm, Z in (("all", A), ("orders the price fell to", [o for o in A if o["hit"]])):
        n, b, t, _ = stats([o["v"] - o["mid"] for o in Z])
        out[nm] = b, abs(b / t) if t else 0
        print(f"B {nm:28s} n {n} {100*b:+.2f}c t {t:+.2f}")
    b, sb = out["all"]
    R = []
    for nm, X in (("all 200", F), ("half 1", F[:100]), ("half 2", F[100:])):
        n, c, tc, _ = stats([o["C"] for o in X])
        sc = abs(c / tc) if tc else 0
        R.append((c + b, (c + b) / math.hypot(sc, sb)))
        print(f"{nm:8s} C {100*c:+.2f}c (t {tc:+.2f})  C + B {100*(c+b):+.2f}c t {R[-1][1]:+.2f}")
    n, r, tr, _ = stats([o["value"] - o["px"] for o in F])
    print(f"settled return per share, equal orders {100*r:+.2f}c t {tr:+.2f}; dollars {sum(o['pnl'] for o in F):+.2f}, won {sum(o['value'] > .5 for o in F)}")
    m, t = R[0]
    print("by the registered bars:", "FAIL" if m <= 0 else "PASS" if t >= 2 and R[1][0] > 0 and R[2][0] > 0 and r > 0 else "INCONCLUSIVE")
