"""Search on the 30-day minute history. Dev = started before 2026-12-07, check = after. Every printed row is a variant."""
import json, math, sys
from bisect import bisect_right
from collections import defaultdict
from hist_score import MID, at, fee, rows, stats
N = [0]
def show(name, X):
    N[0] += 1
    a, b = stats([x for s, x in X if s < MID]), stats([x for s, x in X if s >= MID])
    flag = " <<<" if min(a[0], b[0]) >= 100 and a[2] > 1.3 and b[2] > 1.3 else ""
    print(f"{name:58s} dev n{a[0]:5d} {100*a[1]:+6.2f}c t{a[2]:+5.2f} | chk n{b[0]:5d} {100*b[1]:+6.2f}c t{b[2]:+5.2f}{flag}")
def sides(r): return ((r[1], r[2], 1), (r[2], r[1], 0))        # ask, other side's ask, is long
def main(sport):
    M = list(rows(sport)); print("=====", sport, len(M))
    print("-- F1 resting buy order at the favourite's or underdog's bid minus off, placed w min before the start; filled only when that side's ask falls to it before the start; no fee; held")
    for w in (90, 30):
        for off in (0, .02):
            for who in ("fav", "dog"):
                X = []
                for m in M:
                    r = at(m["h"], m["start"] - 60 * w)
                    if not r or r[0] < m["start"] - 7200 - 60: continue
                    for a, o, L in sides(r):
                        if (a > o) != (who == "fav") or a == o: continue
                        b = round(1 - o - off, 4)
                        if not .05 < b < .95: continue
                        if any(m["start"] - 60 * w < q[0] <= m["start"] and q[1 if L else 2] <= b + 1e-9 for q in m["h"]):
                            X.append((m["start"], (m["long"] if L else 1 - m["long"]) - b))
                show(f"rest {who} {w} min out, {off} under the bid", X)
    print("-- F2 pre-start move over the last hour; follow or fade at the start, held")
    for mv in (.03, .06, .10):
        F, G = [], []
        for m in M:
            r, q = at(m["h"], m["start"]), at(m["h"], m["start"] - 3600)
            if not r or not q: continue
            d = (r[1] - r[2] - q[1] + q[2]) / 2
            if abs(d) < mv: continue
            for a, o, L in sides(r):
                if not .04 < a < .96: continue
                (F if (d > 0) == bool(L) else G).append((m["start"], (m["long"] if L else 1 - m["long"]) - a - fee(a)))
        show(f"follow a {mv} move", F); show(f"fade a {mv} move", G)
    print("-- F3 resting buy D under the favourite's start price, in play, filled when its ask gets there; no entry fee; then hold / resting sell U above")
    for D in (.10, .20, .30, .40):
        for U in (None, .05, .10, .20):
            for lo, hi in ((.5, .65), (.65, .9)):
                X = []
                for m in M:
                    r = at(m["h"], m["start"])
                    if not r: continue
                    for a, o, L in sides(r):
                        if not (a > o and lo <= a < hi): continue
                        b = round((a + 1 - o) / 2 - D, 2)
                        if b < .05: continue
                        k = 1 if L else 2; i = next((i for i, q in enumerate(m["h"]) if q[0] > m["start"] and q[k] <= b), None)
                        if i is None: continue
                        v = m["long"] if L else 1 - m["long"]
                        if U and any(1 - q[3 - k] >= b + U for q in m["h"][i + 1:]): v = b + U
                        X.append((m["start"], v - b))
                show(f"dip {D} fav {lo}-{hi} sell {'+' + str(U) if U else 'hold'}", X)
    print("-- F4 longshot bias by tour and by hour, at the start")
    for lg in sorted({m["lg"] for m in M}):
        for who in ("fav", "dog"):
            X = []
            for m in M:
                if m["lg"] != lg: continue
                r = at(m["h"], m["start"])
                if r:
                    for a, o, L in sides(r):
                        if a != o and (a > o) == (who == "fav") and .04 < a < .96: X.append((m["start"], (m["long"] if L else 1 - m["long"]) - a - fee(a)))
            show(f"{lg} {who}", X)
    for h in range(0, 24, 6):
        X = []
        for m in M:
            if h <= m["start"] % 86400 // 3600 < h + 6 and (r := at(m["h"], m["start"])):
                for a, o, L in sides(r):
                    if a > o and .04 < a < .96: X.append((m["start"], (m["long"] if L else 1 - m["long"]) - a - fee(a)))
        show(f"favourite, start hour {h}-{h+6} UTC", X)
    print("-- F5 in play, price first reaches a level after the start; buy it at the next minute's ask; held")
    for lv in (.10, .20, .30, .70, .80, .90, .95):
        X = []
        for m in M:
            for k in (1, 2):
                r0 = at(m["h"], m["start"])
                if not r0: continue
                up = lv > .5
                if (r0[k] >= lv) if up else (r0[k] <= lv): continue
                s = next((q for q in m["h"] if q[0] > m["start"] and ((q[k] >= lv) if up else (q[k] <= lv))), None)
                if not s: continue
                q = at(m["h"], s[0] + 60); a = q[k]
                if .03 < a < .985: X.append((m["start"], (m["long"] if k == 1 else 1 - m["long"]) - a - fee(a)))
        show(f"first touch of {lv}", X)
    print("-- F6 in-play jump of J in 3 min; follow at the next minute; sell at that side's bid h min later / hold")
    for J in (.15, .30):
        for h in (5, 15, None):
            F, G = [], []
            for m in M:
                T = [q[0] for q in m["h"]]; i = 0; hit = None
                for q in m["h"]:
                    if q[0] <= m["start"]: continue
                    p = at(m["h"], q[0] - 180)
                    if p and p[0] >= 0 and abs(q[1] - q[2] - p[1] + p[2]) / 2 >= J: hit = (q, (q[1] - q[2]) > (p[1] - p[2])); break
                if not hit: continue
                q = at(m["h"], hit[0][0] + 60)
                for a, o, L in sides(q):
                    if not .05 < a < .95: continue
                    v = m["long"] if L else 1 - m["long"]
                    if h:
                        e = at(m["h"], q[0] + 60 * h + 60)
                        if e[0] + 60 < m["h"][-1][0]: bd = 1 - e[2 if L else 1]; v = bd - fee(bd)
                    (F if bool(L) == hit[1] else G).append((m["start"], v - a - fee(a)))
            show(f"follow jump {J} for {h or 'end'}", F); show(f"fade jump {J} for {h or 'end'}", G)
    print("variants", N[0])
if __name__ == "__main__":
    main(sys.argv[1])
