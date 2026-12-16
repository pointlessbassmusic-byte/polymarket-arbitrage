"""Program 2 batch 1 robustness for 1.1 (description only, after scoring)."""
import json, sys
import numpy as np
src = open("batch01.py").read().split("rows = []")[0]; exec(src)
fset = set(FOMC)
xy = pair("XLY", "XLP"); spy = {x[0]: x[3] for x in load("SPY")}; s = load("SPY"); sr = {s[i][0]: (s[i][3] / s[i - 1][3] - 1) * 1e4 for i in range(1, len(s))}
ds = [d for d in xy if d in sr and d.year >= 1999]
beta = float(np.polyfit([sr[d] for d in ds], [xy[d] for d in ds], 1)[0]); out = {"beta_to_spy": round(beta, 2)}
for lab, f in (("all", lambda d: True), ("to 2015", lambda d: d.year <= 2015), ("2016 on", lambda d: d.year >= 2016)):
    for h, g in (("", lambda d: xy[d]), (" beta-hedged", lambda d: xy[d] - beta * sr[d])):
        ev = [g(d) for d in ds if d in fset and f(d)]; ot = [g(d) for d in ds if d not in fset and f(d)]
        m, t = welch(ev, ot); out[lab + h] = [round(m, 1), round(t, 2), len(ev)]
ev = [xy[d] for d in ds if d in fset]
out["without |x| >= 150 bp"] = [round(x, 2) for x in welch([v for v in ev if abs(v) < 150], [xy[d] for d in ds if d not in fset])]
out["corr with basket on FOMC days"] = round(float(np.corrcoef([xy[d] for d in ds if d in fset and d in basket], [basket[d] for d in ds if d in fset and d in basket])[0, 1]), 2)
json.dump(out, open("batch01_robustness.json", "w"), indent=1); print(out)
