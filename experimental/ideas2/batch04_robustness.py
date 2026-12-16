"""Program 2 batch 4 robustness for 4.1 (description only, after scoring; not a test)."""
import json
import numpy as np
_b3 = open("batch03.py").read(); exec(_b3.split("# 3.1")[0]); exec(_b3[_b3.index("def monthly_last"):_b3.index("d10, d2, r10")])
d10, r10 = monthly_last("fred-DGS10"), monthly_last("fred-DFII10")
be = {k: d10[k] - r10[k] for k in d10 if k in r10}; uso = rel("USO", "SPY"); dbc = rel("DBC", "SPY")
ks = sorted(be); P = []
for i in range(1, len(ks)):
    m0, m1 = ks[i - 1], ks[i]; nxt = (m1[0] + (m1[1] == 12), m1[1] % 12 + 1)
    if m1[0] >= 2006 and nxt in uso:
        P.append((m1, be[m1] - be[m0], uso[nxt] * 100, dbc.get(nxt)))
out = {}
for lab, f in (("2006-2015", lambda k: k[0] <= 2015), ("2016-2026", lambda k: k[0] >= 2016), ("excluding 2008-2009", lambda k: k[0] not in (2008, 2009))):
    S = [p for p in P if f(p[0])]; out[lab] = [round(v, 2) for v in ols_slope_t([p[2] for p in S], [p[1] for p in S])] + [len(S)]
both = [p for p in P if p[3] is not None]
out["corr of next-month USO-SPY and DBC-SPY"] = round(float(np.corrcoef([p[2] for p in both], [p[3] * 100 for p in both])[0, 1]), 2)
json.dump(out, open("batch04_robustness.json", "w"), indent=1); print(out)
