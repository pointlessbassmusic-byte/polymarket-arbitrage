"""Development (2026-10-23 to 12-21): is a table-tennis player's NEXT match slow to price the result of the one that just ended?
At `fin` + d minutes, back (or oppose) the player whose previous match beat its pre-match price by at least s. 'result' holds to the end;
'close' marks at the mid two minutes before the start. fee paid on entry. M1 = to 11-21, M2 = from 11-22. Every row is a variant."""
import json
from collections import defaultdict

from common import DATA
from hist_score import at, fee, stats

CUT = 1795305600
N = [0]


def load(dirs=("hist2", "hist")):
    R = []
    for d in dirs:
        for line in (DATA / d / "prices-tt.jsonl").open():
            m = json.loads(line)
            if " vs. " not in (m["title"] or "") or m["long"] not in (0.0, 1.0) or not m["fin"]:
                continue
            h = [r for r in m["h"] if r[1] and r[2] and 0 < r[1] + r[2] - 1 <= .05 + 1e-9]
            a, b = (x.strip().lower() for x in m["title"].split(" vs. ", 1))
            R.append({"t": m["start"], "fin": m["fin"], "p": (a, b), "w": m["long"], "h": h, "q": at(h, m["start"] - 120)})
    return sorted(R, key=lambda r: r["t"])


def pairs(R):
    """(previous match, next match, side in each) for the same player, next start 5 to 110 minutes after the previous finish."""
    H = defaultdict(list)
    for r in R:
        for i in (0, 1):
            H[r["p"][i]].append((r, i))
    for L in H.values():
        for (p, i), (n, j) in zip(L, L[1:]):
            if p["q"] and n["q"] and 300 <= n["t"] - p["fin"] <= 6600:
                yield p, n, i, j


def side(q, j):
    """ask, mid, bid of player j."""
    a, o = (q[1], q[2]) if j == 0 else (q[2], q[1])
    return a, (a + 1 - o) / 2, 1 - o


if __name__ == "__main__":
    P = list(pairs(load()))
    print("pairs", len(P))
    for d in (1, 3, 10):
        for s in (0.0, .5, .7):
            for still in (False, True):
                X = []
                for p, n, i, j in P:
                    now = p["fin"] + 60 * d
                    if now > n["t"] - 180:
                        continue
                    q, q0 = at(n["h"], now), at(n["h"], p["t"])
                    if not q:
                        continue
                    won = p["w"] if i == 0 else 1 - p["w"]
                    sur = won - side(p["q"], i)[1]
                    if abs(sur) < s:
                        continue
                    k = j if sur > 0 else 1 - j
                    if still and (not q0 or side(q, k)[1] - side(q0, k)[1] > .005):
                        continue
                    a, m, b = side(q, k)
                    y = n["w"] if k == 0 else 1 - n["w"]
                    X.append((n["t"], y - m, y - a - fee(a), side(n["q"], k)[1] - m))
                N[0] += 1
                o = []
                for f in (lambda t: t < CUT, lambda t: t >= CUT):
                    Z = [x for x in X if f(x[0])]
                    if len(Z) < 20:
                        o.append(f"n{len(Z):5d}")
                        continue
                    l, g, c = (stats([x[z] for x in Z]) for z in (1, 2, 3))
                    o.append(f"n{l[0]:5d} lean {100*l[1]:+5.2f} t{l[2]:+5.2f} net {100*g[1]:+6.2f} t{g[2]:+5.2f} close {100*c[1]:+5.2f} t{c[2]:+5.2f}")
                print(f"+{d:2d}m surprise {s:.1f} {'price unmoved' if still else 'any':13s} " + " | ".join(o))
    print("variants", N[0])
