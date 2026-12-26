"""Development: does a player rating from stored results add to the pre-start price? Point in time: only earlier matches rate a player."""
import json
import math
from collections import defaultdict

from common import DATA

R = {}
for l in (DATA / "tt" / "results.jsonl").open():
    r = json.loads(l)
    R[r["id"]] = r
P = {}
for l in (DATA / "tt_pre2" / "matches.jsonl").open():
    m = json.loads(l)
    if m.get("px") in (0.0, 1.0) and m.get("l") and m["l"]["ask"] - m["l"]["bid"] <= 0.05:
        P[m["id"]] = m
rows = sorted(R.values(), key=lambda r: r["t"] or 0)
print("results", len(rows), "priced", len(P), "joined", sum(i in R for i in P), "players", len({r['a'] for r in rows} | {r['b'] for r in rows}))
lg = lambda p: math.log(p / (1 - p))
sg = lambda x: 1 / (1 + math.exp(-max(-30, min(30, x))))


def pts(score):
    a = b = 0
    for g in score.split(","):
        x, y = g.strip().split("-")
        a += int(x); b += int(y)
    return a, b


def run(K, mode):
    E, n, D = defaultdict(float), defaultdict(int), []
    for r in rows:
        a, b = r["a"], r["b"]
        d = E[a] - E[b]
        if r["id"] in P and n[a] >= 15 and n[b] >= 15:
            m = P[r["id"]]
            D.append((m["start"], d, m["l"]["bid"], m["l"]["ask"], m["px"]))
        if mode == "win":
            y = float(r["a_won"]); e = sg(d)
        else:                                                 # share of points, on a steeper scale
            x, z = pts(r["score"]); y = sg(lg(max(.05, min(.95, x / (x + z)))) * 7); e = sg(d)
        E[a] += K * (y - e); E[b] -= K * (y - e)
        n[a] += 1; n[b] += 1
    return D


def fit(D):
    """win ~ b1 logit(mid) + b2 rating diff, no intercept."""
    b = [1.0, 0.0]
    for _ in range(30):
        g = [0, 0]; H = [[1e-6, 0], [0, 1e-6]]
        for _, d, bi, ak, y in D:
            x = (lg((bi + ak) / 2), d); p = sg(b[0] * x[0] + b[1] * x[1])
            for i in (0, 1):
                g[i] += (y - p) * x[i]
                for j in (0, 1):
                    H[i][j] += p * (1 - p) * x[i] * x[j]
        det = H[0][0] * H[1][1] - H[0][1] * H[1][0]
        b = [b[0] + (H[1][1] * g[0] - H[0][1] * g[1]) / det, b[1] + (H[0][0] * g[1] - H[1][0] * g[0]) / det]
    return b, math.sqrt(H[0][0] / det)


CUT = 1798156800
for mode in ("win", "pts"):
    for K in (0.1, 0.2, 0.35):
        D = run(K, mode)
        dev, chk = [x for x in D if x[0] < CUT], [x for x in D if x[0] >= CUT]
        ll = lambda D, f: sum(math.log(f(x) if x[4] else 1 - f(x)) for x in D) / len(D)
        b, se = fit(dev)
        c, sc = fit(chk)
        mid = lambda x: (x[2] + x[3]) / 2
        print(f"{mode} K{K} dev n{len(dev)} rating coef {b[1]:+.3f} t{b[1]/se:+.2f} price coef {b[0]:.2f} | chk n{len(chk)} coef {c[1]:+.3f} t{c[1]/sc:+.2f} "
              f"| check log-loss gain x1000 {1000*(ll(chk, lambda x: sg(b[0]*lg(mid(x))+b[1]*x[1]))-ll(chk, mid)):+.2f}")
        for th in (.02, .05):
            for lab, Z in (("dev", dev), ("chk", chk)):
                V = []
                for x in Z:
                    f = sg(b[0] * lg(mid(x)) + b[1] * x[1])
                    for a, q, w in ((x[3], f, x[4]), (1 - x[2], 1 - f, 1 - x[4])):
                        c_ = a + .0695 * a * (1 - a)
                        if q - c_ >= th:
                            V.append(w - c_)
                if len(V) > 5:
                    m = sum(V) / len(V); s = math.sqrt(sum((v - m) ** 2 for v in V) / (len(V) - 1) / len(V))
                    print(f"     edge>={th} {lab} n{len(V)} {100*m:+.2f}c t{m/s:+.2f}")
