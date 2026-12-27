"""Development follow-up to explore_layoff.py: back the active player (listed within 10 days) against one with no listed match in the previous W days.
Robustness by lookback, league and month, how the opponent's name relates to earlier names, and a resting buy with real fill conditions."""
import json
from collections import Counter, defaultdict

import explore_tired as T
from common import DATA
from hist_score import at, stats


def rows(W, dirs=("hist4", "hist2", "hist"), old="hist5"):
    last, lg = {}, {}
    ev = []
    for d in (old,) + tuple(dirs):
        for line in (DATA / d / "matches.jsonl").open():
            m = json.loads(line)
            if m["sport"] == "tennis":
                lg[m["slug"]] = m["lg"]
            if d == old and m["sport"] == "tennis" and " vs. " in (m["title"] or "") and "/" not in m["title"] and m["fin"]:
                ev.append((m["fin"], [x.strip().lower() for x in m["title"].split(" vs. ", 1)]))
    for f, ps in sorted(ev):
        for p in ps:
            last[p] = max(f, last.get(p, 0))
    fam = Counter(p.split()[-1] for p in last)
    for r in T.load(dirs):
        gap = [(r["t"] - last[p]) / 86400 if p in last else 999 for p in r["p"]]
        for p in r["p"]:
            last[p] = max(r["fin"], last.get(p, 0))
        if r["h"] and r["w"] is not None and r["fin"] - r["t"] >= 1800:
            for i in (0, 1):
                if gap[i] >= W and gap[1 - i] <= 10:
                    yield r, 1 - i, fam[r["p"][i].split()[-1]] > 0


def pr(name, x):
    n, m, t, _ = stats(x)
    print(f"{name:44s} n {n:5d} {100*m:+6.2f}c t {t:+5.2f}")


if __name__ == "__main__":
    for W in (45, 60, 80, 998):
        G = defaultdict(list)
        for r, k, known in rows(W):
            q, y = r["q"], r["w"] if k == 0 else 1 - r["w"]
            if q:
                a, b = q[1 + k], 1 - q[2 - k]
                G["all, against the mid"].append(y - (a + b) / 2)
                G["all, ask and fee"].append(y - a - T.fee(a))
                if W == 998:
                    import time
                    G["  mid, month " + time.strftime("%m", time.gmtime(r["t"]))].append(y - (a + b) / 2)
                    G[f"  mid, opponent surname {'seen' if known else 'new'}"].append(y - (a + b) / 2)
                    for lo, hi in ((0, .3), (.3, .5), (.5, .7), (.7, .85), (.85, 1)):
                        if lo <= a < hi:
                            G[f"  ask, price {lo}-{hi}"].append(y - a - T.fee(a))
            for mins in (90, 20):
                c = at(r["h"], r["t"] - 60 * mins)
                if c and .05 <= 1 - c[2 - k] <= .95:
                    px = 1 - c[2 - k]
                    low = min((z[1 + k] for z in r["h"] if r["t"] - 60 * mins < z[0] <= r["t"] - 120), default=9)
                    G[f"rest T-{mins} touch"].append(y - px) if low <= px + 1e-9 else G[f"rest T-{mins} unfilled"].append(y - px)
                    if low <= px - .01 + 1e-9:
                        G[f"rest T-{mins} through"].append(y - px)
        print("== opponent unseen for", W, "days")
        for g in sorted(G):
            pr(g, G[g])
