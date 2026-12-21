"""Program 3 batch 6 scorer (batch06.md)."""
import datetime as dt, gzip, json, math, os
from collections import defaultdict
import numpy as np
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "batch03.py")).read().split("# 3.1 witching")[0])   # rd, three, rows, load, arch, mt
src4 = open(os.path.join(HERE, "batch04.py")).read()
exec(src4[src4.index("# option chain"):src4.index("three(\"4.2\"")])     # chain, close, settle_px, entries, pick_expiry, nearest

# ---------- stock panel ----------
raw = defaultdict(dict)
for r in rd("alpaca_sp500changes.jsonl.gz"):
    raw[r["s"]][r["d"]] = r["c"]
cal = sorted(raw["SPY"]); di = {d: i for i, d in enumerate(cal)}
syms = sorted(s for s in raw if s != "SPY")
P = np.full((len(cal), len(syms)), np.nan)
for j, s in enumerate(syms):
    for d, c in raw[s].items():
        if d in di and c > 0:
            P[di[d], j] = c
spy = np.array([raw["SPY"][d] for d in cal])
with np.errstate(invalid="ignore", divide="ignore"):
    R = P[1:] / P[:-1] - 1                    # daily returns, row k = cal[k+1]
rs = spy[1:] / spy[:-1] - 1
me = [i for i in range(len(cal) - 1) if cal[i][:7] != cal[i + 1][:7]]      # month-end indices


def signals(i):
    """signals at month-end index i (uses data up to and including cal[i])."""
    out = {}
    if i < 251:
        return None
    w = P[i - 249:i + 1]                                   # 250 closes
    with np.errstate(invalid="ignore"):
        out["hi52"] = np.where(np.isnan(w).sum(0) <= 10, P[i] / np.nanmax(w, 0), np.nan)
        d60 = R[i - 60:i]; out["vol"] = np.where(np.isnan(d60).sum(0) <= 5, np.nanstd(d60, 0, ddof=1), np.nan)
        prev = [k for k in me if k < i]; m0 = prev[-1] if prev else i - 21
        dm = R[m0:i]; out["max"] = np.where(np.isnan(dm).sum(0) <= 2, np.nanmax(dm, 0), np.nan)
        d250 = R[i - 250:i]; x = rs[i - 250:i]; xm = x - x.mean()
        ok = np.isnan(d250).sum(0) <= 25
        cov = np.nansum((d250 - np.nanmean(d250, 0)) * xm[:, None], 0) / (~np.isnan(d250)).sum(0).clip(1)
        out["beta"] = np.where(ok, cov / xm.var(), np.nan)
    return out


def ls(sig, long_high, adj, y0, y1):
    out = []
    for a, b in zip(me[:-1], me[1:]):
        y = int(cal[b][:4])
        if not (y0 <= y <= y1):
            continue
        s = signals(a)
        if s is None:
            continue
        with np.errstate(invalid="ignore", divide="ignore"):
            nxt = P[b] / P[a] - 1
        if adj:
            nxt = nxt - s["beta"] * (spy[b] / spy[a] - 1)
        v = s[sig]; ok = ~np.isnan(v) & ~np.isnan(nxt)
        if ok.sum() < 50:
            continue
        idx = np.where(ok)[0]; order = idx[np.argsort(v[idx])]; q = len(order) // 5
        lo, hi = nxt[order[:q]].mean(), nxt[order[-q:]].mean()
        out.append(((hi - lo) if long_high else (lo - hi)) * 100)
    return mt(out)


three("6.1", "52-week-high momentum on the index-change stock set (long near high, short far)", ls("hi52", True, False, 2021, 2026), ls("hi52", True, False, 2017, 2020), ls("hi52", True, True, 2017, 2026), 1)
three("6.2", "low minus high volatility, beta-removed, on the index-change stock set", ls("vol", False, True, 2021, 2026), ls("vol", False, True, 2017, 2020), ls("vol", False, False, 2017, 2026), 1)
three("6.3", "MAX (lottery) effect: low minus high prior-month maximum daily return", ls("max", False, False, 2021, 2026), ls("max", False, False, 2017, 2020), ls("max", False, True, 2017, 2026), 1)


# ---------- options at real quotes ----------
def legs(q):
    if q not in close:
        return None
    e = pick_expiry(q, 30, 21, 45)
    if not e:
        return None
    rows_ = [v for v in chain[q] if dt.date.fromisoformat(v["expiry"]) == e]; ST = settle_px(e)
    return (rows_, close[q], ST) if ST is not None else None


def condor(rule, o1, o2):
    out = []
    for q in entries(rule):
        L = legs(q)
        if not L:
            continue
        rows_, S, ST = L
        sp, lp = nearest(rows_, "put", S * (1 - o1)), nearest(rows_, "put", S * (1 - o2))
        sc, lc = nearest(rows_, "call", S * (1 + o1)), nearest(rows_, "call", S * (1 + o2))
        if not all((sp, lp, sc, lc)) or sp["strike"] <= lp["strike"] or lc["strike"] <= sc["strike"]:
            continue
        credit = sp["bid"] + sc["bid"] - lp["ask"] - lc["ask"]; width = max(sp["strike"] - lp["strike"], lc["strike"] - sc["strike"])
        if credit <= 0 or credit >= width:
            continue
        pay = -max(sp["strike"] - ST, 0) + max(lp["strike"] - ST, 0) - max(ST - sc["strike"], 0) + max(ST - lc["strike"], 0)
        out.append((credit + pay) / (width - credit))
    return mt(out)


three("6.4", "SPY iron condor at real quotes (5%/10% wings, ~30 DTE): return on max loss", condor("first", 0.05, 0.10), condor("mid", 0.05, 0.10), condor("first", 0.03, 0.08), 1)


def pw_minus_bw(rule, otm):
    out = []
    for q in entries(rule):
        L = legs(q)
        if not L:
            continue
        rows_, S, ST = L
        p = nearest(rows_, "put", S * (1 - otm)); c = nearest(rows_, "call", S * (1 + otm))
        if not p or not c or not p["bid"] or not c["bid"]:
            continue
        pw = (p["bid"] - max(p["strike"] - ST, 0)) / p["strike"]
        bw = (min(ST, c["strike"]) + c["bid"] - S) / S
        out.append((pw - bw) * 1e4)
    return mt(out)


three("6.5", "put-write minus buy-write at real quotes (SPY, ~30 DTE)", pw_minus_bw("first", 0.0), pw_minus_bw("mid", 0.0), pw_minus_bw("first", 0.02), 1)
a = record(6, rows)
for r in rows:
    print(r["id"], r["stat"], f"p {r['p']:.4f}", "PASS" if r["own_pass"] else "fail")
print("program 3 tests", a["n_tests"], "BH rank", a["bh_cutoff_rank"], "| joint", a["joint_n"], a["joint_cutoff_rank"], "| recommended", [t["id"] for t in a["tests"] if t["recommend"]])
