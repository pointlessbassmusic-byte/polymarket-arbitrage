"""Live three-way books of esoccer matches about to start: does a set cost under its payout, and for how many shares? Public reads."""
import json
import time
from datetime import datetime, timezone

import hist_pull as H
from hist_score import fee
from rest_paper import read

iso = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
S = {s["sport"]: s["series"] for s in H.get("/v1/sports")["sports"] if s["sport"].startswith("ebattlesef") and s.get("series")}
now, sets = time.time(), []
for lg, sid in S.items():
    for e in H.get("/v1/events", seriesId=sid, limit=60, startTimeMin=iso(now - 600), startTimeMax=iso(now + 7200)).get("events", []):
        m = [x["slug"] for x in e.get("markets") or [] if "DRAWABLE" in (x.get("sportsMarketTypeV2") or "")]
        if len(m) == 3:
            sets.append((e["startTime"], e["title"], m))
sets.sort()
print("sets", len(sets))
Y, n2 = [], 0
for st, title, ms in sets[:45]:
    B = []
    for s in ms:
        time.sleep(.3)
        B.append(read(s))
    if any(b["bid"] is None or b["ask"] is None for b in B):
        n2 += 1
        continue
    y = sum(b["ask"] + fee(b["ask"]) for b in B)
    n = sum(1 - b["bid"] + fee(b["bid"]) for b in B)
    Y.append((y, n, min(b["A"][b["ask"]] for b in B), min(b["B"][b["bid"]] for b in B), st[11:16], title, [(b["bid"], b["ask"], round(b["v"])) for b in B], round(max(b["t"] for b in B) - min(b["t"] for b in B))))
print("one-sided", n2)
if Y:
    print(f"all yes: mean {sum(y[0] for y in Y)/len(Y):.3f} min {min(y[0] for y in Y):.3f}; all no (pays 2): mean {sum(y[1] for y in Y)/len(Y):.3f} min {min(y[1] for y in Y):.3f}")
    for y in sorted(Y)[:4] + sorted(Y, key=lambda z: z[1])[:4]:
        print(f"yes {y[0]:.3f} x{y[2]:.0f}  no {y[1]:.3f} x{y[3]:.0f}  {y[4]} {y[5][:60]} {y[6]} read within {y[7]} s")
