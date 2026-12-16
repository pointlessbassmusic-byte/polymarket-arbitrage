"""Program 2 batch 2 scorer (batch02.md)."""
import datetime as dt, sys
import numpy as np
src = open("batch01.py").read().split("rows = []")[0]; exec(src)   # helpers: rows_of, welch, FOMC, basket, cal, idx, record
sys.argv = sys.argv[:1] + ["none"]
import kalshi_cb as K   # noqa: E402
from p2_kalshi import bars   # noqa: E402
fset = set(FOMC); rows = []


def diff(group, rest, label, rid, y0=1999, sign=1):
    a = [basket[d] for d in group if d in basket and d.year >= y0]; b = [basket[d] for d in rest if d in basket and d.year >= y0]
    m, t = welch(a, b)
    rows.append({"id": rid, "idea": label, "stat": f"difference {m:+.1f} bp, t {t:+.2f}, {len(a)} / {len(b)}", "p": p_from_t(sign * t), "own_pass": sign * t >= 2})


# 2.1 SEP
sep = [d for d in FOMC if d.month in (3, 6, 9, 12)]; non = [d for d in FOMC if d.month not in (3, 6, 9, 12)]
diff(sep, non, "T-858 basket: SEP FOMC meetings minus other meetings", "2.1", y0=2007)
# 2.2 other central banks
ev = K.events(); other = set()
for e in ev.values():
    if e["bank"] in ("ECB", "BoE", "BoJ", "BoC", "RBA"):
        other.add(dt.date.fromisoformat(e["date"]))
allcb = {dt.date.fromisoformat(e["date"]) for e in ev.values()}
excl = fset | {cal[idx[f] + 1] for f in FOMC if f in idx and idx[f] + 1 < len(cal)}
grp = [d for d in other if d not in excl]
quiet = [d for d in basket if d.year >= 2022 and d not in allcb and d not in excl]
diff(grp, quiet, "T-858 basket on ECB/BoE/BoJ/BoC/RBA decision days (Kalshi cache)", "2.2", y0=2022)
# 2.3 Kalshi Fed uncertainty
U, Y = [], []
for e in ev.values():
    if e["bank"] != "Fed":
        continue
    d = dt.date.fromisoformat(e["date"]); T = e["D"] - 48 * 3600; last = {}
    for t, a, b, m in bars(e):
        if t <= T and a is not None and b is not None:
            last[m["ticker"]] = (a + b) / 2
    if last and d in basket:
        U.append(1 - max(last.values())); Y.append(basket[d])
b23, t23 = ols_slope_t(Y, U)
rows.append({"id": "2.3", "idea": "T-858 basket on FOMC days vs Kalshi pre-meeting uncertainty (1 - favourite mid at D-48h)",
             "stat": f"slope {b23:+.1f} bp per unit, t {t23:+.2f}, {len(U)} meetings", "p": p_from_t(t23), "own_pass": t23 >= 2})
# 2.4 VIX
vix = {dt.date.fromisoformat(x["value"]["day"]): x["value"]["close"] for x in rows_of("cboe-VIX-history")}
vd = sorted(vix); prevv = {}
for f in FOMC:
    p = [x for x in vd if x < f]
    if p:
        prevv[f] = vix[p[-1]]
med = float(np.median([prevv[f] for f in prevv if f.year >= 1999]))
diff([f for f in prevv if prevv[f] > med], [f for f in prevv if prevv[f] <= med], "T-858 basket: FOMC days with high VIX minus low VIX", "2.4")
# 2.5 cuts
dff = {dt.date.fromisoformat(x["value"]["day"]): x["value"]["value"] for x in rows_of("fred-DFF") if x["value"].get("value") is not None}
dd = sorted(dff)
def near(d, k):
    c = [x for x in dd if (x - d).days * (1 if k > 0 else -1) >= abs(k)]
    return dff[c[0] if k > 0 else c[-1]] if c else None
cut = [f for f in FOMC if near(f, 5) is not None and near(f, -5) is not None and near(f, 5) - near(f, -5) <= -0.15]
diff(cut, [f for f in FOMC if f not in set(cut)], "T-858 basket: FOMC cut days minus other FOMC days", "2.5")

for r in rows:
    print(r["id"], r["stat"], f"p {r['p']:.3f}", "PASS" if r["own_pass"] else "fail")
a = record(2, rows)
print("program 2 tests", a["n_tests"], "BH rank", a["bh_cutoff_rank"], "| joint", a["joint_n"], a["joint_cutoff_rank"], "| recommended", [t["id"] for t in a["tests"] if t["recommend"]])
