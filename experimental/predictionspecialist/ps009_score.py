"""PS-009 score: does the previous 15-minute window's outcome say anything the book has not priced, 3 minutes into
the next window? First 190 blocks of the PS-004 pull only (the PS-005 hold-out is not read). Scored once."""
import json
import random
from collections import defaultdict

import ps004_analyse as a

SERIES = a.GROUPS["A"]
mk = {s: json.loads((a.OUT / f"{s}_markets.json").read_text()) for s in SERIES}
by_close = {}
for s in SERIES:
    for m in mk[s]:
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
used = {c for ch in blocks[:190] for c in ch}
cand = {}
for line in (a.OUT / "candles.jsonl").read_text().splitlines():
    r = json.loads(line)
    cand[r["ticker"]] = {k[0]: k for k in r["c"]}
rows = {"cont": [], "rev": []}
cov = defaultdict(int)
for s in SERIES:
    res = {int(a.ts(m["close_time"])): m["result"] for m in mk[s]}
    for m in mk[s]:
        close = int(a.ts(m["close_time"]))
        if close not in used:
            continue
        prev = res.get(close - 900)
        if prev not in ("yes", "no") or m["result"] not in ("yes", "no"):
            cov["no_prev_or_result"] += 1
            continue
        k = cand.get(m["ticker"], {}).get(close - 720)
        if not k or k[1] is None or k[2] is None:
            cov["no_candle"] += 1
            continue
        bid, ask = float(k[1]), float(k[2])
        for name, side in (("cont", prev), ("rev", "no" if prev == "yes" else "yes")):
            p = ask if side == "yes" else round(1 - bid, 4)
            if not 0.05 <= p <= 0.95:
                cov[f"{name}_price_out_of_band"] += 1
                continue
            win = m["result"] == side
            rows[name].append(dict(series=s, p=p, win=win, close=close, r100=100 * win - 100 * p - a.fee100(p), r1=100 * win - 100 * p - a.fee1(p)))
print("coverage", dict(cov))
for name in ("cont", "rev"):
    x = rows[name]
    print(f"\n{name.upper()}: ", a.fmt(a.stat(x)))
    print("  first half :", a.fmt(a.stat([r for r in x if r["close"] < a.HALF])))
    print("  second half:", a.fmt(a.stat([r for r in x if r["close"] >= a.HALF])))
    for s in SERIES:
        print(f"  {s:10s}:", a.fmt(a.stat([r for r in x if r["series"] == s])))
agree = sum(r["win"] for r in rows["cont"]) / max(len(rows["cont"]), 1)
print(f"\nraw continuation rate (entries in band): {agree:.4f}")
