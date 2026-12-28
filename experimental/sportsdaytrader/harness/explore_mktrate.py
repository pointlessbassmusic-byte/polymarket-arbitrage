"""Development (prices 2026-09-23 to 12-21, all already read): a strength for each player built from the market's own earlier pre-start prices.
Point in time: a match moves the strengths once it has finished, by K times the gap between its log-odds and the strengths' (the result is not used).
Then where today's price differs from the strengths by D or more, buy the player the strengths prefer ('back to usual') or the one the price now prefers
('with the change'), two minutes before the start: middle price, ask with the fee, bid without. Second block is from 11-22. Every row is a variant."""
import heapq
import math
import sys
from collections import defaultdict

import explore_tired as T
from explore_nextmatch import load, side

lg = lambda p: math.log(p / (1 - p))
sg = lambda x: 1 / (1 + math.exp(-x))


def run(R, K, need=5):
    S, n, Q, out = defaultdict(float), defaultdict(int), [], []
    for i, r in enumerate(R):
        while Q and Q[0][0] <= r["t"] - 120:
            _, _, a, b, x = heapq.heappop(Q)
            e = K * (x - (S[a] - S[b]))
            S[a] += e; S[b] -= e; n[a] += 1; n[b] += 1
        if not r["q"] or r["fin"] < r["t"]:
            continue
        a, b = r["p"]
        m = min(.98, max(.02, side(r["q"], 0)[1]))
        if min(n[a], n[b]) >= need:
            out.append((r, m, sg(S[a] - S[b])))
        heapq.heappush(Q, (r["fin"], i, a, b, lg(m)))
    return out


if __name__ == "__main__":
    for sp in ("tt", "tennis"):
        D = ("hist4", "hist2", "hist")
        R = [r for r in (load(D) if sp == "tt" else T.load(D)) if r["w"] is not None]
        for K in (.1, .3):
            O = run(R, K)
            for d in (.03, .06, .10, .15):
                for how in ("back to usual", "with the change"):
                    X = []
                    for r, m, s in O:
                        if abs(s - m) < d:
                            continue
                        j = int(s < m) if how == "back to usual" else int(s > m)
                        a, mid, b = side(r["q"], j)
                        y = r["w"] if j == 0 else 1 - r["w"]
                        X.append((r["t"], y - mid, y - a - T.fee(a), y - b))
                    T.show(f"{sp} K{K} {d:.2f}+ {how}", X)
    print("variants", T.N[0])
