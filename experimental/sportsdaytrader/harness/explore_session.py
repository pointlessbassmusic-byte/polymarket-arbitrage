"""Development (2026-09-23 to 12-21, all prices already read): table tennis, does a player's day so far say more than the price?
From matches that finished in the 10 hours before the start: how many, games played, minutes since the last one, and an earlier meeting the same day.
Bought two minutes before the start: middle price, ask with the fee, and bid without. Second block is from 11-22."""
from collections import defaultdict

import explore_tired as T
from explore_nextmatch import load, side

if __name__ == "__main__":
    H, X = defaultdict(list), defaultdict(list)
    for r in load(("hist4", "hist2", "hist")):
        q = r["q"]
        D = [[m for m in H[p][-12:] if m["fin"] <= r["t"] - 120 and r["t"] - m["fin"] < 36000] for p in r["p"]]
        for p in r["p"]:
            H[p].append(r)
        if not q or r["fin"] - r["t"] < 300:
            continue

        def back(name, j):
            a, mid, b = side(q, j)
            y = r["w"] if j == 0 else 1 - r["w"]
            for nm in (name, f"{name}, {'fav' if mid > .5 else 'dog'}"):
                X[nm].append((r["t"], y - mid, y - a - T.fee(a), y - b))
        n = [len(d) for d in D]
        d = n[0] - n[1]
        if abs(d) >= 1:
            back("fewer matches today, 1+", int(d > 0))
        if abs(d) >= 2:
            back("fewer matches today, 2+", int(d > 0))
        if min(n) == 0 and max(n) >= 2:
            back("first match v 2+ played", int(n[1] == 0))
        if max(n) >= 5 and min(n) <= 3:
            back("3 or fewer v 5+ played", int(n[1] <= 3))
        if min(n) >= 1:
            g = [r["t"] - max(m["fin"] for m in z) for z in D]
            if max(g) >= 3600 and min(g) <= 1500:
                back("rested 60+ v 25- minutes", int(g[1] > g[0]))
        met = [m for m in D[0] if set(m["p"]) == set(r["p"])]
        if met:
            m = met[-1]
            back("rematch today: earlier winner", 0 if (m["w"] == 1) == (m["p"][0] == r["p"][0]) else 1)
        if min(n) >= 2:
            s = [sum((m["w"] == 1) == (m["p"][0] == p) for m in z) / len(z) for p, z in zip(r["p"], D)]
            if abs(s[0] - s[1]) >= .6:
                back("much better results today", int(s[1] > s[0]))
    for k in sorted(X):
        T.show(k, X[k])
    print("variants", T.N[0])
