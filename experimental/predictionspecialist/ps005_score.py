"""PS-005 score: the m=5, ask 0.95-0.99 cell of PS-004 on the held-out blocks only (positions 190+ of the seeded
shuffle). Scored once. Prints nothing about any other cell."""
import json
import random

import ps004_analyse as a

SERIES = a.GROUPS["A"]
by_close = {}
for s in SERIES:
    for m in json.loads((a.OUT / f"{s}_markets.json").read_text()):
        by_close.setdefault(int(a.ts(m["close_time"])), []).append(m["ticker"])
allc = sorted(by_close)
blocks, i = [], 0
while i < len(allc):  # identical to ps004_fetch.py
    ch = [allc[i]]
    while i + len(ch) < len(allc) and allc[i + len(ch)] - ch[0] <= 150 * 60 and len(ch) < 11:
        ch.append(allc[i + len(ch)])
    blocks.append(ch)
    i += len(ch)
random.Random(20261221).shuffle(blocks)
hold = {c for ch in blocks[190:] for c in ch}
used = {c for ch in blocks[:190] for c in ch}
assert not hold & used
rows = [e for s in SERIES for e in a.entries(s) if e["cov"] is None and e["lead"] == 5 and int(e["close"]) in hold]
have = {int(r["close"]) for r in rows}
print("held-out blocks", len(blocks) - 190, "close times", len(hold), "close times with an entry", len(have))
print("PS-005 (m=5, ask 0.95-0.99, held-out):", a.fmt(a.stat(rows)))
print("  one-contract fee ceiling:", a.fmt(a.stat(rows, "r1")))
