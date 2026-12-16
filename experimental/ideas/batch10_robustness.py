"""Batch 10 robustness for the FOMC-day pair passes (8.3, 9.3, 10.1, 10.2): halves and the market's own move.
Description only, written after scoring; not tests."""
import json, math, sys
import numpy as np
sys.argv = ["x", "none"]
src = open("batch10.py").read().split("rows = []")[0]; exec(src)
spy = {x[0]: x[3] for x in load("SPY")}
def series(a_sym, b_sym, y0):
    a = load(a_sym); b = {x[0]: x[3] for x in load(b_sym)}; out = []
    for i in range(1, len(a)):
        d, d0 = a[i][0], a[i - 1][0]
        if d.year < y0 or d not in b or d0 not in b or d not in spy or d0 not in spy:
            continue
        out.append((d, (a[i][3] / a[i - 1][3] - b[d] / b[d0]) * 1e4, (spy[d] / spy[d0] - 1) * 1e4))
    return out
def w(ev, ot):
    ev, ot = np.array(ev), np.array(ot); se = math.sqrt(ev.var(ddof=1)/len(ev) + ot.var(ddof=1)/len(ot)); return [round(float(ev.mean()-ot.mean()), 1), round(float((ev.mean()-ot.mean())/se), 2), len(ev)]
out = {}
for name, a, b, y0 in (("8.3 EFA-SPY", "EFA", "SPY", 2002), ("9.3 SLV-GLD", "SLV", "GLD", 2006), ("10.1 SPHB-SPLV", "SPHB", "SPLV", 2011), ("10.2 XLK-XLU", "XLK", "XLU", 1999)):
    s = series(a, b, y0)
    X = np.array([z[2] for z in s]); Y = np.array([z[1] for z in s]); beta = float(np.polyfit(X, Y, 1)[0])   # pair's beta to SPY, full sample
    res = {"beta_to_spy": round(beta, 2)}
    for lab, f in (("all", lambda d: True), ("to 2015", lambda d: d.year <= 2015), ("2016 on", lambda d: d.year >= 2016)):
        ev = [z for z in s if z[0] in FOMC and f(z[0])]; ot = [z for z in s if z[0] not in FOMC and f(z[0])]
        res[lab] = w([z[1] for z in ev], [z[1] for z in ot])
        res[lab + " beta-hedged"] = w([z[1] - beta * z[2] for z in ev], [z[1] - beta * z[2] for z in ot])
    out[name] = res
s = series("SPY", "SPY", 1999)
spyfomc = [(spy[d] / spy[d0] - 1) for d, d0 in []]
json.dump(out, open("batch10_robustness.json", "w"), indent=1)
for k, v in out.items():
    print(k, v)
