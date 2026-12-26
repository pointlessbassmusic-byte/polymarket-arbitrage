"""Development search for new rules on the real-time books. Dev = matches first seen before CUT; the rest is the check set.
Not a verdict: anything found here is registered and then judged on matches that start later."""
import json
import math
import sys
from bisect import bisect_left
from collections import defaultdict

from common import DATA

CUT = 1798156800                                              # 2026-12-25T00:00Z
FEE = 0.0695
fee = lambda p: FEE * p * (1 - p)
O = json.loads((DATA / "explore" / "outcomes.json").read_text())


def load():
    M = defaultdict(list)
    for l in (DATA / "rt" / "ticks.jsonl").open():
        r = json.loads(l)
        M[r["slug"]].append(r)
    return M


def show(name, X, key="ret"):
    """X: list of (slug, t0, value). Clustered by match."""
    out = []
    for lab, f in (("dev", lambda t: t < CUT), ("chk", lambda t: t >= CUT)):
        g = defaultdict(list)
        for s, t, v in X:
            if f(t):
                g[s].append(v)
        n = sum(map(len, g.values()))
        if len(g) < 8:
            out.append(f"{lab} n{n:5d}/{len(g):4d}    --         ")
            continue
        m = sum(map(sum, g.values())) / n
        se = math.sqrt(sum((sum(v) - m * len(v)) ** 2 for v in g.values())) / n
        out.append(f"{lab} n{n:5d}/{len(g):4d} {100*m:+6.2f}c t{m/se if se else 0:+5.2f}")
    print(f"{name:46s}", " | ".join(out))


def main():
    M = load()
    print("matches", len(M), "with result", sum(s in O for s in M))
    sp = {s: v[0]["sport"] for s, v in M.items()}
    two = lambda r: r["bid"] and r["ask"] and 0 < r["ask"] - r["bid"] <= 0.031
    for sport in ("tennis", "tt"):
        print("\n=====", sport)
        S = {s: [r for r in v if two(r)] for s, v in M.items() if sp[s] == sport}
        S = {s: v for s, v in S.items() if len(v) >= 3}
        print("-- spread mean %.4f" % (sum(r["ask"] - r["bid"] for v in S.values() for r in v) / sum(map(len, S.values()))))
        print("-- A: every tick, buy the side at its ask in band, hold to settlement")
        for lo, hi in ((.03, .1), (.1, .2), (.2, .35), (.35, .5), (.5, .65), (.65, .8), (.8, .9), (.9, .97)):
            X = []
            for s, v in S.items():
                if s not in O:
                    continue
                for r in v:
                    for a, w in ((r["ask"], O[s]), (1 - r["bid"], 1 - O[s])):
                        if lo <= a < hi:
                            X.append((s, v[0]["t"], w - a - fee(a)))
            show(f"hold {lo:.2f}-{hi:.2f}", X)
        print("-- B: move over last ~60 s; follow it at the ask, sell at the bid h s later (net of two fees)")
        for mv in (.05, .10, .20):
            for h in (60, 180, 420):
                F, G, N = [], [], []
                for s, v in S.items():
                    T = [r["t"] for r in v]
                    last = 0
                    for i, r in enumerate(v):
                        j = bisect_left(T, r["t"] - 75)
                        if j >= i or r["t"] < last:
                            continue
                        d = (r["ask"] + r["bid"] - v[j]["ask"] - v[j]["bid"]) / 2
                        if abs(d) < mv:
                            continue
                        k = bisect_left(T, r["t"] + h)
                        if k < len(v) and T[k] - T[i] < h + 120:
                            e = v[k]
                            eb, ea = e["bid"], e["ask"]
                        elif s in O:
                            eb = ea = O[s]
                        else:
                            continue
                        last = r["t"] + h
                        up = eb - fee(eb) - r["ask"] - fee(r["ask"])
                        dn = r["bid"] - fee(r["bid"]) - ea - fee(ea)
                        F.append((s, v[0]["t"], up if d > 0 else dn))
                        G.append((s, v[0]["t"], dn if d > 0 else up))
                        N.append((s, v[0]["t"], ((eb + ea) - (r["ask"] + r["bid"])) / 2 * (1 if d > 0 else -1)))
                show(f"follow {mv:.2f} h{h}", F)
                show(f"fade   {mv:.2f} h{h}", G)
                show(f"  mid drift (no cost)", N)
        print("-- C: resting bid at the best bid, filled only if a book within 45 s has the ask at or under it; no fee")
        for lo, hi in ((.05, .2), (.2, .4), (.4, .6), (.6, .8), (.8, .95)):
            H, K = [], []
            for s, v in S.items():
                for i in range(len(v) - 1):
                    r, n = v[i], v[i + 1]
                    if n["t"] - r["t"] > 45:
                        continue
                    for b, na, nm, w in ((r["bid"], n["ask"], (n["bid"] + n["ask"]) / 2, O.get(s)),
                                         (1 - r["ask"], 1 - n["bid"], 1 - (n["bid"] + n["ask"]) / 2, None if s not in O else 1 - O[s])):
                        if lo <= b < hi and na <= b + 1e-9:
                            K.append((s, v[0]["t"], nm - b))
                            if w is not None:
                                H.append((s, v[0]["t"], w - b))
            show(f"rest {lo:.2f}-{hi:.2f} hold", H)
            show(f"  mark at that book's mid", K)


main()
