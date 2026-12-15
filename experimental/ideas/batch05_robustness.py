"""Batch 5 robustness for 5.4 (description only, written after scoring; not a test, not in BH)."""
import datetime as dt, json, math, os
import numpy as np
import batch05 as B   # re-runs batch05 scoring prints; record() skips ids already present
fx, fxd, fomc = B.fx, B.fxd, B.fomc
res = {}
def split(lo, hi, ccy=None, trim=None):
    ev, ot = [], []
    for i in range(1, len(fxd)):
        a, b = fxd[i - 1], fxd[i]
        if not (lo <= b.year <= hi):
            continue
        ks = [ccy] if ccy else [k for k in fx[a] if k in fx[b]]
        c = [math.log(fx[b][k] / fx[a][k]) * 1e4 for k in ks if k in fx[a] and k in fx[b]]
        if not c:
            continue
        (ev if b in fomc else ot).append(float(np.mean(c)))
    if trim:
        ev = [x for x in ev if abs(x) < trim]
    d, t = B.welch(ev, ot)
    return {"diff_bp": round(d, 2), "t": round(t, 2), "n": len(ev)}
res["all"] = split(1999, 2026)
res["1999-2012"] = split(1999, 2012); res["2013-2026"] = split(2013, 2026)
res["excluding 2008-2009"] = None
ev, ot = [], []
res["without |move| >= 100 bp"] = split(1999, 2026, trim=100)
for k in sorted({k for d in fxd for k in fx[d]}):
    res["ccy " + k] = split(1999, 2026, ccy=k)
res.pop("excluding 2008-2009")
json.dump(res, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "batch05_robustness.json"), "w"), indent=1)
for k, v in res.items():
    print(k, v)
