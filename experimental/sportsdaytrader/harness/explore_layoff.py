"""Development (tennis singles, prices 2026-09-23 to 12-21): is a player back after a long gap between listed matches mispriced against an active one?
Gap = days since the player's previous listed match; last dates come from match lists only (from 2026-07-01, prices of those months unread).
Active = played within 10 days. Bought two minutes before the start: ask with the fee, and bid without (ignores whether it would fill)."""
import json
from collections import defaultdict

import explore_tired as T
from common import DATA

if __name__ == "__main__":
    last, X = {}, defaultdict(list)
    old = []
    for line in (DATA / "hist5" / "matches.jsonl").open():
        m = json.loads(line)
        if m["sport"] == "tennis" and " vs. " in (m["title"] or "") and "/" not in m["title"] and m["fin"]:
            old.append((m["fin"], [x.strip().lower() for x in m["title"].split(" vs. ", 1)]))
    for f, ps in sorted(old):
        for p in ps:
            last[p] = max(f, last.get(p, 0))
    for r in T.load(("hist4", "hist2", "hist")):
        gap = [(r["t"] - last[p]) / 86400 if p in last else None for p in r["p"]]
        for p in r["p"]:
            last[p] = max(r["fin"], last.get(p, 0))
        if not r["q"] or r["w"] is None or r["fin"] - r["t"] < 1800:
            continue
        for lo, hi, nm in ((21, 45, "21-45 days"), (45, 999, "45+ days"), (None, None, "never listed")):
            hit = [(g is None) if lo is None else (g is not None and lo <= g < hi) for g in gap]
            act = [g is not None and g <= 10 for g in gap]
            for i in (0, 1):
                if hit[i] and act[1 - i]:
                    for who, first in (("returning", i == 0), ("active", i == 1)):
                        a, o = (r["q"][1], r["q"][2]) if first else (r["q"][2], r["q"][1])
                        y = r["w"] if first else 1 - r["w"]
                        x = (r["t"], y - (a + 1 - o) / 2, y - a - T.fee(a), y - (1 - o))
                        X[f"{nm}: back {who}"].append(x)
                        X[f"{nm}: back {who}, {'fav' if a > .5 else 'dog'}"].append(x)
    for k in sorted(X):
        T.show(k, X[k])
    print("variants", T.N[0])
