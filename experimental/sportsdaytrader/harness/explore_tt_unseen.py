"""Development (2026-09-23 to 12-21, all prices already read): table tennis, back a regular against a player with few or no earlier listed matches,
or one back after days off. Counts come from match lists from 2026-07-01 (no prices of those months). Two minutes before the start; ask with fee."""
from collections import defaultdict

import explore_tired as T
from hist_score import at
from rematch_score import matches, prices

if __name__ == "__main__":
    P = prices(("hist4", "hist2", "hist"))
    C, last, X = defaultdict(int), {}, defaultdict(list)
    for r in matches(("hist5", "hist4", "hist2", "hist")):
        c = [C[p] for p in r["p"]]
        g = [(r["t"] - last[p]) / 86400 if p in last else None for p in r["p"]]
        for p in r["p"]:
            C[p] += 1
            last[p] = max(r["fin"], last.get(p, 0))
        q = at([x for x in P.get(r["slug"], []) if x[1] and x[2] and 0 < x[1] + x[2] - 1 <= .05 + 1e-9], r["t"] - 120)
        if not q or r["fin"] - r["t"] < 300:
            continue
        for j in (0, 1):                                   # j = the regular
            k = 1 - j
            if c[j] < 30 or g[j] is None or g[j] > 7:
                continue
            names = [n for n, ok in (("opponent never listed", c[k] == 0), ("opponent 1-9 matches", 1 <= c[k] < 10), ("opponent 10-29 matches", 10 <= c[k] < 30),
                                     ("opponent back after 7-20 days", c[k] >= 10 and 7 <= g[k] < 21), ("opponent back after 21+ days", c[k] >= 10 and g[k] >= 21)) if ok]
            a, o = q[1 + j], q[2 - j]
            y = r["w"] if j == 0 else 1 - r["w"]
            for n in names:
                for nm in (n, f"{n}, regular is {'fav' if a + 1 - o > 1 else 'dog'}"):
                    X[nm].append((r["t"], y - (a + 1 - o) / 2, y - a - T.fee(a), y - (1 - o)))
    for k in sorted(X):
        T.show(k, X[k])
    print("variants", T.N[0])
