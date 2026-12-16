"""Batch 8 robustness for 8.3 (description only, written after scoring; not a test)."""
import json, math, os, sys, datetime as dt
import numpy as np
sys.argv = ["x", "helpers"]; __file__ = os.path.abspath("batch08.py")
src = open("batch08.py").read().split("P81, P82 = plan81(), plan82()")[0]; exec(src)
spy = {x[0]: x[3] for x in load("SPY")}; efa = load("EFA"); ev = []; ot = []
for i in range(1, len(efa)):
    d, d0 = efa[i][0], efa[i - 1][0]
    if d.year < 2002 or d not in spy or d0 not in spy:
        continue
    v = (efa[i][3] / efa[i - 1][3] - spy[d] / spy[d0]) * 1e4
    (ev if d in FOMC else ot).append((d, v))
def w(a, b):
    a, b = np.array(a), np.array(b); se = math.sqrt(a.var(ddof=1)/len(a) + b.var(ddof=1)/len(b)); return round(float(a.mean()-b.mean()), 2), round(float((a.mean()-b.mean())/se), 2), len(a)
o = [v for _, v in ot]; out = {}
out["all"] = w([v for _, v in ev], o)
out["2002-2013"] = w([v for d, v in ev if d.year < 2014], [v for d, v in ot if d.year < 2014])
out["2014-2026"] = w([v for d, v in ev if d.year >= 2014], [v for d, v in ot if d.year >= 2014])
out["without |x| >= 100 bp"] = w([v for _, v in ev if abs(v) < 100], o)
out["median FOMC bp"] = float(np.median([v for _, v in ev])); out["share FOMC > 0"] = float(np.mean([v > 0 for _, v in ev]))
json.dump(out, open("batch08_robustness.json", "w"), indent=1); print(out)
