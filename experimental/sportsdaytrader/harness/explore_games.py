"""Development (2026-09-23 to 12-21): tennis singles, does a rating built from GAMES won (not only matches) add to the pre-start price?
Point in time: a match rates players only once finished. Fit on 10-15..11-21, check on 11-22..12-21. Price two minutes before the start; ask with fee."""
import heapq
import math

from collections import defaultdict
from explore_tired import load
from hist_score import fee, stats
import re

FIT0, CUT = 1792022400, 1795305600
lg = lambda p: math.log(p / (1 - p))
sg = lambda x: 1 / (1 + math.exp(-max(-30, min(30, x))))


def share(score):
    """games won by the first player, by the second (a match tie-break counts as one game)."""
    a = b = 0
    for x, y in re.findall(r"(\d+)-(\d+)", score or ""):
        x, y = int(x), int(y)
        if max(x, y) >= 10:
            x, y = int(x > y), int(y > x)
        a, b = a + x, b + y
    return a, b


def run(R, K, mode, nmin):
    E, n, D, done, i = defaultdict(float), defaultdict(int), [], [], 0
    for r in R:
        while done and done[0][0] <= r["t"] - 120:
            _, _, m = heapq.heappop(done)
            a, b = m["p"]
            x, z = share(m["score"])
            if x + z < 8 or m["w"] not in (0.0, 1.0):
                continue
            y = m["w"] if mode == "wins" else sg(lg(max(.05, min(.95, x / (x + z)))) * 3.5)
            d = K * (y - sg(E[a] - E[b])) * (1 + 6 / (1 + min(n[a], n[b])))
            E[a] += d
            E[b] -= d
            n[a] += 1
            n[b] += 1
        i += 1
        heapq.heappush(done, (max(r["fin"], r["t"] + 1800), i, r))
        a, b = r["p"]
        if r["q"] and r["w"] in (0.0, 1.0) and min(n[a], n[b]) >= nmin and r["t"] >= FIT0:
            D.append((r["t"], E[a] - E[b], 1 - r["q"][2], r["q"][1], r["w"]))
    return D


def fit(D):
    b = [1.0, 0.0]
    for _ in range(25):
        g, H = [0, 0], [[1e-6, 0], [0, 1e-6]]
        for _, d, bi, ak, y in D:
            x = (lg((bi + ak) / 2), d)
            p = sg(b[0] * x[0] + b[1] * x[1])
            for i in (0, 1):
                g[i] += (y - p) * x[i]
                for j in (0, 1):
                    H[i][j] += p * (1 - p) * x[i] * x[j]
        det = H[0][0] * H[1][1] - H[0][1] * H[1][0]
        b = [b[0] + (H[1][1] * g[0] - H[0][1] * g[1]) / det, b[1] + (H[0][0] * g[1] - H[1][0] * g[0]) / det]
    return b, math.sqrt(H[0][0] / det)


if __name__ == "__main__":
    R, v = load(("hist4", "hist2", "hist")), 0
    print("matches", len(R))
    for mode in ("wins", "games"):
        for K in (.1, .3):
            for nmin in (4, 10):
                D = [x for x in run(R, K, mode, nmin) if 0.02 < (x[2] + x[3]) / 2 < .98]
                dev, chk = [x for x in D if x[0] < CUT], [x for x in D if x[0] >= CUT]
                (b, s), (c, sc) = fit(dev), fit(chk)
                mid = lambda x: (x[2] + x[3]) / 2
                ll = lambda f: sum(math.log(f(x) if x[4] else 1 - f(x)) for x in chk) / len(chk)
                print(f"{mode:5s} K{K} n>={nmin:2d} fit n{len(dev):5d} rating {b[1]:+.3f} t{b[1]/s:+.2f} | check n{len(chk):5d} rating {c[1]:+.3f} t{c[1]/sc:+.2f}"
                      f" log-loss gain x1000 {1000*(ll(lambda x: sg(b[0]*lg(mid(x))+b[1]*x[1]))-ll(mid)):+.2f}")
                for th in (0.0, .02):
                    o = []
                    for Z in (dev, chk):
                        V = []
                        for x in Z:
                            f = sg(b[0] * lg(mid(x)) + b[1] * x[1])
                            for a, q, w in ((x[3], f, x[4]), (1 - x[2], 1 - f, 1 - x[4])):
                                if q - a - fee(a) >= th:
                                    V.append(w - a - fee(a))
                        n, m, t, _ = stats(V)
                        o.append(f"n{n:5d} {100*m:+6.2f}c t{t:+5.2f}")
                    v += 1
                    print(f"        buy when the edge is {100*th:.0f}c+ after the fee: " + " | ".join(o))
    print("variants", v)
