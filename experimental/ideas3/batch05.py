"""Program 3 batch 5 scorer (batch05.md)."""
import datetime as dt, gzip, json, math, os
from collections import defaultdict
import numpy as np
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "batch03.py")).read().split("# 3.1 witching")[0])   # rd, three, rows, load, arch, mt
src4 = open(os.path.join(HERE, "batch04.py")).read()
exec(src4[src4.index("# option chain"):src4.index("three(\"4.2\"")])     # chain, close, settle_px, entries, pick_expiry, nearest

# ---------- index changes ----------
px = defaultdict(dict)
for r in rd("alpaca_sp500changes.jsonl.gz"):
    px[r["s"]][dt.date.fromisoformat(r["d"])] = r["c"]
spyc = px["SPY"]; cal = sorted(spyc); ixc = {d: i for i, d in enumerate(cal)}
ev = [x["value"] for x in arch("wikipedia-sp500-changes") if x["value"]["effective_date"] >= "2016-01-01"]


def eff_index(e):
    d = dt.date.fromisoformat(e["effective_date"])
    t = next((c for c in cal if c >= d), None)
    return ixc[t] if t else None


def window(sym, i0, i1):
    """sym minus SPY return from cal[i0] close to cal[i1] close, in bp; None if missing."""
    if i0 < 0 or i1 >= len(cal):
        return None
    a, b = cal[i0], cal[i1]; s = px.get(sym, {})
    if a in s and b in s and s[a] > 0:
        return ((s[b] / s[a]) - (spyc[b] / spyc[a])) * 1e4
    return None


def leg(side, o0, o1, y0, y1):
    out = []
    for e in ev:
        sym = e.get(side + "_ticker"); i = eff_index(e)
        if not sym or i is None or not (y0 <= cal[i].year <= y1):
            continue
        v = window(sym, i + o0, i + o1)
        if v is not None:
            out.append(v)
    return mt(out)


neg = lambda r: (r[0], -r[1], r[2])
three("5.1", "added stocks run up before the effective date (t-5 to t-1, vs SPY)", leg("added", -5, -1, 2021, 2026), leg("added", -5, -1, 2016, 2020), neg(leg("removed", -5, -1, 2016, 2026)), 1)
three("5.2", "removed stocks rebound after the effective date (t to t+5, vs SPY)", leg("removed", 0, 5, 2021, 2026), leg("removed", 0, 5, 2016, 2020), neg(leg("added", 0, 5, 2016, 2026)), 1)


def del_minus_add(h):
    out = []
    for e in ev:
        a, r_ = e.get("added_ticker"), e.get("removed_ticker"); i = eff_index(e)
        if not a or not r_ or i is None or not (2016 <= cal[i].year <= 2025):
            continue
        va, vr = window(a, i, i + h), window(r_, i, i + h)
        if va is not None and vr is not None:
            out.append(vr - va)
    return mt(out)


# ---------- 5.3 slope momentum, fresh ----------
def ylds(name):
    return {dt.date.fromisoformat(x["value"]["day"]): x["value"]["value"] for x in arch(name) if x["value"].get("value") is not None}


y10, y2, y5 = ylds("fred-DGS10"), ylds("fred-DGS2"), ylds("fred-DGS5")


def slope_mom(a, b, y0, y1):
    ds = sorted(set(a) & set(b)); s = np.array([a[d] - b[d] for d in ds]); X, Y = [], []
    i = 250
    while i + 20 < len(ds):
        if y0 <= ds[i].year <= y1:
            w = s[i - 250:i]; X.append((s[i] - w.mean()) / w.std(ddof=1)); Y.append((s[i + 20] - s[i]) * 100)
        i += 20
    bb, t = ols_slope_t(Y, X); return bb, t, len(X)


def steepener():
    ief, tlt = {x[0]: x[3] for x in load("IEF")}, {x[0]: x[3] for x in load("TLT")}
    ds = sorted(set(y10) & set(y2) & set(ief) & set(tlt)); s = np.array([y10[d] - y2[d] for d in ds]); out = []
    i = 250
    while i + 20 < len(ds):
        if ds[i].year >= 2003:
            w = s[i - 250:i]
            if (s[i] - w.mean()) / w.std(ddof=1) > 0:
                a, b = ds[i], ds[i + 20]
                out.append(((ief[b] / ief[a] - 1) / 7.5 - (tlt[b] / tlt[a] - 1) / 17) * 1e4)
        i += 20
    return mt(out)


three("5.3", "Treasury slope momentum (reversed 4.5) on fresh data", slope_mom(y10, y2, 1977, 1989), slope_mom(y5, y2, 1990, 2026), steepener(), 1)


# ---------- 5.4 weekly puts at real quotes ----------
def weekly_put(otm, y0, y1):
    wk = defaultdict(list)
    for q in sorted(chain):
        wk[q.isocalendar()[:2]].append(q)
    out = []
    for k, qs in sorted(wk.items()):
        q = qs[0]
        if not (y0 <= q.year <= y1) or q not in close:
            continue
        e = pick_expiry(q, 10, 7, 14)
        if not e:
            continue
        rows_ = [v for v in chain[q] if dt.date.fromisoformat(v["expiry"]) == e]; S = close[q]
        p = nearest(rows_, "put", S * (1 - otm)); ST = settle_px(e)
        if not p or ST is None or not p["bid"]:
            continue
        out.append((p["bid"] - max(p["strike"] - ST, 0)) / p["strike"] * 1e4)
    return mt(out)


three("5.4", "weekly SPY puts (2% OTM, 7-14 DTE) at real bids earn a positive cash-secured return", weekly_put(0.02, 2022, 2026), weekly_put(0.02, 2019, 2021), weekly_put(0.01, 2022, 2026), 1)
three("5.5", "deleted stocks beat added stocks over the following year", del_minus_add(250), del_minus_add(125), del_minus_add(60), 1)
a = record(5, rows)
for r in rows:
    print(r["id"], r["stat"], f"p {r['p']:.4f}", "PASS" if r["own_pass"] else "fail")
print("program 3 tests", a["n_tests"], "BH rank", a["bh_cutoff_rank"], "| joint", a["joint_n"], a["joint_cutoff_rank"], "| recommended", [t["id"] for t in a["tests"] if t["recommend"]])
