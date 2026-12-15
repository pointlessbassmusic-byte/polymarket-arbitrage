"""Batch 1 scorer (batch01.md)."""
import json, os, sys
import numpy as np
from lib import *   # noqa
sys.argv = sys.argv[:1] + ["none"]
import kalshi_cb as K           # noqa: E402
from p2_kalshi import bars      # noqa: E402

ev = K.events()
HOLDW = ("maintain", "hold", "no change", "unchanged")


def is_hold(m):
    t = " ".join(str(m.get(k, "")) for k in ("yes_sub_title", "subtitle", "title")).lower()
    return m["ticker"].rsplit("-", 1)[-1] in ("H0", "HOLD", "T0") or any(w in t for w in HOLDW)


def mids_at(bb, T):
    last = {}
    for t, a, b, m in bb:
        if t <= T and a is not None and b is not None:
            last[m["ticker"]] = ((a + b) / 2, a, b, m)
    return last


gated = []; fav48 = []; longs = []
for key, e in ev.items():
    bb = bars(e)
    by_t = {}
    for t, a, b, m in bb:
        by_t.setdefault(t, []).append((a, b, m))
    fire = None
    for t in sorted(by_t):
        for a, b, m in by_t[t]:
            if a is not None and b is not None and (a + b) / 2 >= 0.90 and a - b < 0.05:
                fire = (t, a, b, m); break
        if fire:
            break
    if fire:
        t, a, b, m = fire; c = a + K.fee(a); won = m["result"] == "yes"
        others = [(x[0] + x[1]) / 2 for x in by_t[t] if x[2]["ticker"] != m["ticker"] and x[0] is not None and x[1] is not None]
        gated.append({"bank": e["bank"], "group": e["group"], "won": int(won), "r": (1 / c - 1) if won else -1.0, "hold": is_hold(m),
                      "runner": max(others) if others else 0.0, "vol": e["vol"]})
    m48 = mids_at(bb, e["D"] - 48 * 3600); m72 = mids_at(bb, e["D"] - 72 * 3600)
    if m48:
        tk, (mid, a, b, m) = max(m48.items(), key=lambda z: z[1][0])
        if 0.50 <= mid <= 0.95 and tk in m72:
            fav48.append({"won": int(m["result"] == "yes"), "mid48": mid, "d": mid - m72[tk][0]})
        for tk2, (mid2, a2, b2, m2) in m48.items():
            if 0.02 <= mid2 <= 0.15:
                pno = 1 - b2; c = pno + K.fee(pno); no_won = m2["result"] == "no"
                longs.append({"event": e["event"], "r": (1 / c - 1) if no_won else -1.0})

rows = []
def fis(rows_, cond):
    a = sum(1 - x["won"] for x in rows_ if cond(x)); b = sum(x["won"] for x in rows_ if cond(x))
    c = sum(1 - x["won"] for x in rows_ if not cond(x)); d = sum(x["won"] for x in rows_ if not cond(x))
    return a, a + b, c, c + d, fisher_greater(a, b, c, d)

a, n1, c, n2, p = fis(gated, lambda x: not x["hold"])
rows.append({"id": "1.1", "idea": "hold vs move buckets (move loses more)", "stat": f"move lost {a}/{n1}, hold {c}/{n2}", "p": p, "own_pass": p is not None and p < 0.05})
a, n1, c, n2, p = fis(gated, lambda x: x["runner"] >= 0.05)
rows.append({"id": "1.2", "idea": "runner-up mid >= 0.05 loses more", "stat": f"strong runner-up lost {a}/{n1}, weak {c}/{n2}", "p": p, "own_pass": p is not None and p < 0.05})
sl, t = ols_slope_t([x["won"] - x["mid48"] for x in fav48], [x["d"] for x in fav48])
rows.append({"id": "1.3", "idea": "late momentum: mid change D-72h to D-48h predicts outcome beyond mid48", "stat": f"slope {sl:+.3f}, t {t:+.2f}, n {len(fav48)}", "p": p_from_t(t), "own_pass": sl > 0 and t >= 2})
m, t, G = cluster_t([x["r"] for x in longs], [x["event"] for x in longs])
rows.append({"id": "1.4", "idea": "buy NO on central-bank longshots (mid 0.02-0.15) at D-48h", "stat": f"mean {m*100:+.2f}% per $, t {t:+.2f}, {len(longs)} buckets, {G} meetings", "p": p_from_t(t), "own_pass": m > 0 and t >= 2})
med = float(np.median([x["vol"] for x in gated]))
a, n1, c, n2, p = fis(gated, lambda x: x["vol"] <= med)
rows.append({"id": "1.5", "idea": "low-volume meetings lose more (volume confirmation)", "stat": f"low volume lost {a}/{n1}, high {c}/{n2}", "p": p, "own_pass": p is not None and p < 0.05})
gs = {"n": len(gated), "losses": sum(1 - x["won"] for x in gated), "mean_r": float(np.mean([x["r"] for x in gated]))}
allr = record(1, [dict(r, context={"gated_fires_all_banks": gs}) for r in rows])
for r in allr["tests"]:
    print(r["id"], "own", r["own_pass"], "BH", r["bh_survives"], "|", r["idea"], "|", r["stat"], "| p", None if r["p"] is None else round(r["p"], 4))
print("gated fires, all banks:", gs)
