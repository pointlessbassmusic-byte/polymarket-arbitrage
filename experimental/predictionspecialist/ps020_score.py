"""PS-020 scorer: same-second Kalshi vs Polymarket US BTC 15-minute books. Statistic as registered; this file only parses.
Usage: ps020_score.py            (run once, when the 24 hours end)"""
import json
import math
import os
from datetime import datetime
from collections import Counter
from pathlib import Path

OUT = Path(os.environ.get("PS_DATA_DIR", "ps_data")) / "ps020"


def kfee(p):
    return math.ceil(7 * 100 * p * (1 - p) - 1e-9) / 10000


def best(side):  # Kalshi lists bids in ascending price: the best bid is the last level
    lv = [(float(p), float(q)) for p, q in (side or []) if float(q) > 0]
    return max(lv) if lv else None


rows, drop = [], Counter()
for l in (OUT / "polls.jsonl").read_text().splitlines():
    r = json.loads(l)
    k, p = r["k"], r["p"]
    if k.get("err") or p.get("err"):
        drop["read failed"] += 1
        continue
    ob = (k.get("j") or {}).get("orderbook_fp") or {}
    yb, nb = best(ob.get("yes_dollars")), best(ob.get("no_dollars"))
    if not yb or not nb or not p["bids"] or not p["offers"]:
        drop["one-sided"] += 1
        continue
    if not p.get("tt"):                                   # rows before the 2026-12-22 amendment: the book cannot be dated
        drop["undated (before amendment)"] += 1
        continue
    age = k["sent"] - datetime.fromisoformat(p["tt"][:26].rstrip("Z") + "+00:00").timestamp()
    if not (-2.0 <= age <= 2.0):
        drop["Polymarket US copy older than 2 s"] += 1
        continue
    t0 = min(k["sent"], p["sent"])
    if max(k["got"], p["got"]) - t0 > 2.0:
        drop["slow"] += 1
        continue
    kb, kbq, ka, kaq = yb[0], yb[1], 1 - nb[0], nb[1]
    pb, pbq = float(p["bids"][0][0]), float(p["bids"][0][1])
    pa, paq = float(p["offers"][0][0]), float(p["offers"][0][1])
    o = dict(t=r["t"], w=r["w"], sep=abs(k["got"] - p["got"]), md=(pb + pa) / 2 - (kb + ka) / 2, ks=ka - kb, ps=pa - pb)
    for name, th in (("f11", 0.11), ("f0695", 0.0695), ("f0695r", 0.0695 * 0.3)):
        g1 = 1 - (ka + 1 - pb) - kfee(ka) - th * pb * (1 - pb)   # YES Kalshi + NO Polymarket US
        g2 = 1 - (pa + 1 - kb) - kfee(kb) - th * pa * (1 - pa)   # YES Polymarket US + NO Kalshi
        o[name] = max(g1, g2)
        o[name + "_size"] = min(kaq, pbq) if g1 >= g2 else min(kbq, paq)
    rows.append(o)
n = len(rows)
print("valid polls", n, "windows", len({r["w"] for r in rows}), "dropped", dict(drop), "STOP file", (OUT / "STOP").exists())
if n:
    mu = sum(r["md"] for r in rows) / n
    sd = math.sqrt(sum((r["md"] - mu) ** 2 for r in rows) / n)
    print(f"mid difference (Polymarket US - Kalshi): mean {100*mu:+.2f}c sd {100*sd:.2f}c; spread Kalshi {100*sum(r['ks'] for r in rows)/n:.2f}c Polymarket US {100*sum(r['ps'] for r in rows)/n:.2f}c; max read separation {max(r['sep'] for r in rows):.2f}s")
    for f in ("f11", "f0695", "f0695r"):
        s = f + "_size"
        hit = [r for r in rows if r[f] >= 0.01]
        h10 = [r for r in hit if r[s] >= 10]
        line = (f"  {f}: g>0 {sum(r[f] > 0 for r in rows)} ({100*sum(r[f] > 0 for r in rows)/n:.2f}%)  g>=1c {len(hit)} ({100*len(hit)/n:.2f}%)"
                f"  g>=1c & size>=10 {len(h10)} ({100*len(h10)/n:.2f}%)  & size>=100 {sum(r[s] >= 100 for r in hit)}  max g {100*max(r[f] for r in rows):.1f}c  windows with a gap {len({r['w'] for r in h10})}")
        print(line)
        if f == "f11" and hit:
            ts = {r["t"] for r in hit}
            runs = sorted(sum(1 for i in range(100) if all(t + 120 * j in ts for j in range(i + 1))) for t in ts if t - 120 not in ts)
            print("    gap sizes (c):", sorted(round(100 * r[f], 1) for r in hit)[-15:], " sizes:", sorted(round(r[s]) for r in hit)[:15], " run lengths:", Counter(runs))
            for lo, hi in ((0, 0.25), (0.25, 0.75), (0.75, 2.01)):
                sub = [r for r in rows if lo <= r["sep"] < hi]
                if sub:
                    print(f"    read separation {lo}-{hi}s: n {len(sub)} g>=1c {100*sum(r[f] >= 0.01 for r in sub)/len(sub):.2f}%")
    v = 100 * len([r for r in rows if r["f11"] >= 0.01 and r["f11_size"] >= 10]) / n
    print(f"PRIMARY: {v:.2f}% of valid polls (bar 1%), mid-difference sd {100*sd:.2f}c (bar < 3c), minimum n {'met' if n >= 400 and len({r['w'] for r in rows}) >= 60 else 'NOT met'}")
