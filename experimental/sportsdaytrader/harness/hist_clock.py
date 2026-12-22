"""What moment does a row of the venue's minute price history describe?

Compares /v1/price-history (ask of each side per minute) with this session's own current order books
(data/rt/ticks.jsonl, content time known to about a second) at shifts of -60 to +60 s. Public reads.
"""
import json
import time
from bisect import bisect_right
from collections import defaultdict

from common import DATA, US_GATEWAY, session

B = defaultdict(list)
for line in (DATA / "rt" / "ticks.jsonl").open():
    r = json.loads(line)
    if r["bid"] is not None and r["ask"] is not None:
        B[r["slug"]].append((r["asof"], r["ask"], round(1 - r["bid"], 4)))
H = {}
for s, v in B.items():
    r = session().get(f"{US_GATEWAY}/v1/price-history", timeout=20, params={
        "symbol": s, "timestamp.startTimestamp": int(v[0][0]) - 600, "timestamp.endTimestamp": int(v[-1][0]) + 600, "fidelity": 1})
    r.raise_for_status()
    H[s] = [(h["timestamp"], h.get("longPrice"), h.get("shortPrice")) for h in r.json()["history"]]
    time.sleep(1)
print("matches", len(B), "books", sum(map(len, B.values())))
print("shift: history row stamped T compared with the book at T + shift")
for shift in range(-60, 61, 10):
    n = same = 0
    err = 0.0
    for s, v in B.items():
        t = [x[0] for x in v]
        for T, lp, sp in H[s]:
            i = bisect_right(t, T + shift) - 1
            j = min((k for k in (i, i + 1) if 0 <= k < len(v)), key=lambda k: abs(t[k] - T - shift))
            if abs(t[j] - T - shift) > 4 or lp is None or sp is None:
                continue
            n += 1
            e = abs(lp - v[j][1]) + abs(sp - v[j][2])
            same += e < .0051
            err += e / 2
    print(f"  {shift:+4d} s  n {n:>3}  exact {same / max(n, 1):.0%}  mean error {100 * err / max(n, 1):.1f}c")
