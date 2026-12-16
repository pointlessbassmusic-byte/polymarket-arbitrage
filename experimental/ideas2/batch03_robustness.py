"""Program 2 batch 3 robustness for 3.4 (description only, after scoring; not a test)."""
"""Program 2 batch 3 scorer (batch03.md)."""
import datetime as dt, json, math
from collections import defaultdict
import numpy as np
src = open("batch01.py").read().split("PAIRS = [")[0]; exec(src)   # helpers: rows_of, welch, load, record, p_from_t, ...
rows = []


def mt(x):
    x = np.asarray(x, float); return float(x.mean()), float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))), len(x)


def mom(monthly, y0, top):
    """monthly: {ym: {name: return}}; long top, short bottom by t-12..t-2."""
    ks = sorted(monthly); out = []
    for j in range(12, len(ks)):
        if ks[j][0] < y0:
            continue
        names = [n for n in monthly[ks[j]] if all(n in monthly[ks[i]] for i in range(j - 12, j - 1))]
        if len(names) < 2 * top:
            continue
        past = {n: np.prod([1 + monthly[ks[i]][n] for i in range(j - 12, j - 1)]) for n in names}
        o = sorted(names, key=lambda n: past[n])
        out.append(np.mean([monthly[ks[j]][n] for n in o[-top:]]) - np.mean([monthly[ks[j]][n] for n in o[:top]]))
    return out


def monthly_last(name):
    out = {}
    for x in rows_of(name):
        v = x["value"]
        if v.get("value") is not None:
            out[(int(v["day"][:4]), int(v["day"][5:7]))] = v["value"]
    return out


def rel(a_sym, b_sym):
    out = {}
    for s in (a_sym, b_sym):
        r = load(s); last = {}
        for x in r:
            last[(x[0].year, x[0].month)] = x[3]
        ks = sorted(last)
        out[s] = {ks[i]: last[ks[i]] / last[ks[i - 1]] - 1 for i in range(1, len(ks) - 1)}
    return {k: out[a_sym][k] - out[b_sym][k] for k in out[a_sym] if k in out[b_sym]}


def lead(sig, target, y0, rid, label):
    ks = sorted(sig); X, Y = [], []
    for i in range(1, len(ks)):
        m0, m1 = ks[i - 1], ks[i]
        nxt = (m1[0] + (m1[1] == 12), m1[1] % 12 + 1)
        if m1[0] >= y0 and nxt in target:
            X.append(sig[m1] - sig[m0]); Y.append(target[nxt] * 100)
    b, t = ols_slope_t(Y, X)
    rows.append({"id": rid, "idea": label, "stat": f"slope {b:+.2f}% per 1 pt, t {t:+.2f}, {len(X)} months", "p": p_from_t(t), "own_pass": t >= 2})



import json
d10, r10 = monthly_last("fred-DGS10"), monthly_last("fred-DFII10")
sig = {k: d10[k] - r10[k] for k in d10 if k in r10}; tgt = rel("DBC", "SPY"); dbc = rel("DBC", "DBC")
ks = sorted(sig); P = []
for i in range(1, len(ks)):
    m0, m1 = ks[i-1], ks[i]; nxt = (m1[0] + (m1[1] == 12), m1[1] % 12 + 1)
    if m1[0] >= 2006 and nxt in tgt:
        P.append((m1, sig[m1] - sig[m0], tgt[nxt] * 100))
out = {}
for lab, f in (("all", lambda k: True), ("2006-2015", lambda k: k[0] <= 2015), ("2016-2026", lambda k: k[0] >= 2016), ("excluding 2008-2009", lambda k: k[0] not in (2008, 2009))):
    S = [p for p in P if f(p[0])]; out[lab] = [round(v, 3) for v in ols_slope_t([p[2] for p in S], [p[1] for p in S])] + [len(S)]
X = np.array([p[1] for p in P]); Y = np.array([p[2] for p in P])
out["sign rule: DBC-SPY next month when breakevens rose minus fell (%)"] = round(float(Y[X > 0].mean() - Y[X <= 0].mean()), 2)
out["share of months breakevens rose"] = round(float((X > 0).mean()), 2)
json.dump(out, open("batch03_robustness.json", "w"), indent=1); print(out)
