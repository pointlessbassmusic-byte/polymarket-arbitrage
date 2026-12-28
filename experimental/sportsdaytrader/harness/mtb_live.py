"""Development, clean check of explore_mtb.py: recorded live score and book (data/paper/ticks.jsonl, from 2026-12-21). At the first look with one set each
and at most 2 points of the deciding 10-point tie-break played, how does the price do against the winner? Winner from the last recorded score."""
import json
import re
from collections import Counter, defaultdict

from common import DATA
from hist_score import fee, stats

G, C = defaultdict(list), Counter()
for line in (DATA / "paper" / "ticks.jsonl").open():
    d = json.loads(line)
    s = [(int(a), int(b)) for a, b in re.findall(r"(\d+)-(\d+)", re.sub(r":\S+", "", d["score"] or ""))]
    if len(s) == 3:
        G[d["slug"]].append((d["t"], s, d["bid"], d["ask"], d["lg"], d["score"]))
X = defaultdict(list)
for k, v in G.items():
    top = max(max(x[1][2]) for x in v)
    a, b = v[-1][1][2]
    if top < 8:
        C["full set or unfinished"] += 1
        continue
    if max(a, b) < 10 or abs(a - b) < 2:
        C["tie-break, winner not recorded"] += 1
        continue
    C["tie-break, winner known"] += 1
    z = next((x for x in v if sum(x[1][2]) <= 2 and x[2] and x[3] and x[3] - x[2] <= .08), None)
    if not z:
        C["  but no book at the start"] += 1
        continue
    C[z[4]] += 1
    y, mid = float(a > b), (z[2] + z[3]) / 2
    for nm, f in (("favourite", mid >= .5), ("underdog", mid < .5)):
        buy, m, w = (z[3], mid, y) if f else (1 - z[2], 1 - mid, 1 - y)
        for lab, ok in (("all", 1), ("fav 60c+", max(mid, 1 - mid) >= .6), ("fav 70c+", max(mid, 1 - mid) >= .7)):
            if ok:
                X[f"{lab:9s} {nm}"].append((w - m, w - buy - fee(buy)))
print(dict(C))
for k in sorted(X):
    m, n = (stats([x[i] for x in X[k]]) for i in (0, 1))
    print(f"{k:20s} n {m[0]:4d} v middle {100*m[1]:+6.2f}c t {m[2]:+5.2f} | bought {100*n[1]:+6.2f}c t {n[2]:+5.2f}")
