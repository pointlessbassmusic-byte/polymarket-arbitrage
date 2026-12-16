"""Batch 9 robustness for 9.3 (description only, written after scoring; not a test)."""
import json, math, os, sys
import numpy as np
sys.argv = ["x", "helpers"]; __file__ = os.path.abspath("batch09.py")
src = open("batch09.py").read().split("P94 = plan94()")[0]; exec(src)
a = load("SLV"); b = {x[0]: x[3] for x in load("GLD")}; ev, ot = [], []
for i in range(1, len(a)):
    d, d0 = a[i][0], a[i - 1][0]
    if d.year < 2006 or d not in b or d0 not in b:
        continue
    (ev if d in FOMC else ot).append((d, (a[i][3] / a[i - 1][3] - b[d] / b[d0]) * 1e4))
def w(x, y):
    x, y = np.array(x), np.array(y); se = math.sqrt(x.var(ddof=1)/len(x) + y.var(ddof=1)/len(y)); return [round(float(x.mean()-y.mean()), 1), round(float((x.mean()-y.mean())/se), 2), len(x)]
O = [v for _, v in ot]; out = {}
out["all"] = w([v for _, v in ev], O)
out["2006-2015"] = w([v for d, v in ev if d.year < 2016], [v for d, v in ot if d.year < 2016])
out["2016-2026"] = w([v for d, v in ev if d.year >= 2016], [v for d, v in ot if d.year >= 2016])
out["without |x| >= 200 bp"] = w([v for _, v in ev if abs(v) < 200], O)
out["median FOMC bp"] = round(float(np.median([v for _, v in ev])), 1); out["share > 0"] = round(float(np.mean([v > 0 for _, v in ev])), 2)
json.dump(out, open("batch09_robustness.json", "w"), indent=1); print(out)
