"""Program 2 batch 8 robustness (description only, after scoring; not tests)."""
import json
import numpy as np
exec(open("batch08.py").read().split("rows = []")[0])
spy = {x[0]: x for x in ohlc("SPY", 2000)}
spy_low = {d for d, x in spy.items() if x[1] > x[2] and (x[3] - x[2]) / (x[1] - x[2]) < 0.2}
ex, ds = [], []
for s in ("XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"):
    e, d = ibs_excess(s, 2000); ex += e; ds += d
ex = np.array(ex); ds = np.array(ds); out = {}
for lab, mask in (("all", np.ones(len(ex), bool)), ("2000-2012", np.array([d.year <= 2012 for d in ds])), ("2013-2026", np.array([d.year >= 2013 for d in ds])),
                  ("SPY IBS >= 0.2 that day (sector-specific signal)", np.array([d not in spy_low for d in ds])),
                  ("SPY IBS < 0.2 that day", np.array([d in spy_low for d in ds]))):
    m, t, G = cluster_t(ex[mask], ds[mask]); out[lab] = [round(m, 2), round(t, 2), int(mask.sum())]
out["net of 2 bp round trip, all"] = round(float(ex.mean()) - 2, 2)
def idx(name):
    return {dt.date.fromisoformat(x["value"]["day"]): x["value"]["close"] for x in rows_of(name) if x["value"].get("close")}


vix = idx("cboe-VIX-history")
for name, y0 in (("cboe-OVX-history", 2010), ("cboe-VXTLT-history", 2008)):
    o = idx(name); d_ = sorted(d for d in o if d in vix); lr = np.array([math.log(o[d] / vix[d]) for d in d_]); P = []
    i = 252
    while i + 20 < len(d_):
        if d_[i].year >= y0:
            w = lr[i - 252:i]; P.append((d_[i].year, (lr[i] - w.mean()) / w.std(ddof=1), lr[i + 20] - lr[i]))
        i += 20
    for lab, f in (("first half", lambda y: y <= 2017), ("second half", lambda y: y >= 2018)):
        S = [p for p in P if f(p[0])]; out[f"{name} {lab}"] = [round(v, 3) for v in ols_slope_t([p[2] for p in S], [p[1] for p in S])]
json.dump(out, open("batch08_robustness.json", "w"), indent=1)
for k, v in out.items():
    print(k, v)
