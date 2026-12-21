"""Program 3 batch 4 scorer (batch04.md)."""
import datetime as dt, gzip, json, math, os
from collections import defaultdict
import numpy as np
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "batch03.py")).read().split("# 3.1 witching")[0])   # rd, three, rows, load, arch, mt
src3 = open(os.path.join(HERE, "batch03.py")).read()
exec(src3[src3.index("# 3.5 crypto volume shocks"):src3.index("three(\"3.5\"")])          # vshock()
# 4.1: continuation is the claim, so the sign is +1
three("4.1", "reversed 3.5 on fresh data: crypto volume shocks continue over 24 h", vshock("SOL-USD", dt.date(2022, 1, 1), dt.date(2026, 9, 30)),
      vshock("BTC-USD", dt.date(2016, 1, 1), dt.date(2018, 12, 31)), vshock("ETH-USD", dt.date(2021, 1, 1), dt.date(2023, 12, 31)), 1)

# option chain
chain = defaultdict(list)
for x in arch("dolt-chain-SPY"):
    v = x["value"]
    if v.get("bid") is not None and v.get("ask") is not None and not v.get("stale"):
        chain[dt.date.fromisoformat(v["quote_date"])].append(v)
spy = load("SPY"); close = {x[0]: x[2] for x in spy}; sd = sorted(close)
END = dt.date(2026, 9, 30)


def settle_px(e):
    p = [d for d in sd if d <= e]
    return close[p[-1]] if p and (e - p[-1]).days <= 4 else None


def entries(rule):
    by = defaultdict(list)
    for q in sorted(chain):
        by[(q.year, q.month)].append(q)
    out = []
    for k, qs in sorted(by.items()):
        q = qs[0] if rule == "first" else min(qs, key=lambda d: abs(d.day - 15))
        out.append(q)
    return out


def pick_expiry(q, target, lo, hi):
    ex = {dt.date.fromisoformat(v["expiry"]) for v in chain[q]}
    ok = [e for e in ex if lo <= (e - q).days <= hi and e <= END]
    return min(ok, key=lambda e: abs((e - q).days - target)) if ok else None


def nearest(rows, typ, K):
    c = [v for v in rows if v["type"] == typ]
    return min(c, key=lambda v: abs(v["strike"] - K)) if c else None


def put_spread(rule, o1, o2):
    out = []
    for q in entries(rule):
        if q not in close:
            continue
        e = pick_expiry(q, 30, 21, 45)
        if not e:
            continue
        rows_ = [v for v in chain[q] if dt.date.fromisoformat(v["expiry"]) == e]; S = close[q]
        a = nearest(rows_, "put", S * (1 - o1)); b = nearest(rows_, "put", S * (1 - o2)); ST = settle_px(e)
        if not a or not b or ST is None or a["strike"] <= b["strike"]:
            continue
        credit = a["bid"] - b["ask"]; width = a["strike"] - b["strike"]
        if credit <= 0 or credit >= width:
            continue
        pnl = credit - max(a["strike"] - ST, 0) + max(b["strike"] - ST, 0)
        out.append(pnl / (width - credit))
    return mt(out)


three("4.2", "real-quote SPY bull put spread (5%/10% OTM, ~30 DTE) earns a positive return on max loss",
      put_spread("first", 0.05, 0.10), put_spread("mid", 0.05, 0.10), put_spread("first", 0.03, 0.08), 1)


def straddle(rule, target, lo, hi):
    out = []
    for q in entries(rule):
        if q not in close:
            continue
        e = pick_expiry(q, target, lo, hi)
        if not e:
            continue
        rows_ = [v for v in chain[q] if dt.date.fromisoformat(v["expiry"]) == e]; S = close[q]
        strikes = sorted({v["strike"] for v in rows_ if v["type"] == "put"} & {v["strike"] for v in rows_ if v["type"] == "call"}, key=lambda k: abs(k - S))
        if not strikes:
            continue
        K = strikes[0]; p = [v for v in rows_ if v["type"] == "put" and v["strike"] == K][0]; c = [v for v in rows_ if v["type"] == "call" and v["strike"] == K][0]
        ST = settle_px(e); prem = p["bid"] + c["bid"]
        if ST is None or prem <= 0:
            continue
        out.append((prem - abs(ST - K)) / prem)
    return mt(out)


three("4.3", "real-quote SPY short ATM straddle (~30 DTE) earns a positive return on premium",
      straddle("first", 30, 21, 45), straddle("mid", 30, 21, 45), straddle("first", 14, 7, 21), 1)


def skew(rule, horizon):
    X, Y = [], []
    qs = entries(rule); spyd = [x[0] for x in spy]; ix = {d: i for i, d in enumerate(spyd)}; adj = {x[0]: x[3] for x in spy}
    for j, q in enumerate(qs):
        e = pick_expiry(q, 30, 21, 45)
        if not e or q not in ix:
            continue
        rows_ = [v for v in chain[q] if dt.date.fromisoformat(v["expiry"]) == e and v.get("delta") is not None and v.get("iv")]
        p = [v for v in rows_ if v["type"] == "put"]; c = [v for v in rows_ if v["type"] == "call"]
        if not p or not c:
            continue
        pv = min(p, key=lambda v: abs(v["delta"] + 0.25)); cv = min(c, key=lambda v: abs(v["delta"] - 0.25))
        if horizon == "month":
            if j + 1 >= len(qs) or qs[j + 1] not in adj:
                continue
            r = adj[qs[j + 1]] / adj[q] - 1
        else:
            i = ix[q]
            if i + 10 >= len(spy):
                continue
            r = spy[i + 10][3] / spy[i][3] - 1
        X.append((pv["iv"] - cv["iv"]) * 100); Y.append(r * 100)
    b, t = ols_slope_t(Y, X); return b, t, len(X)


three("4.4", "traded 25-delta skew predicts SPY's next-month return (positive)", skew("first", "month"), skew("mid", "month"), skew("first", "10d"), 1)
# 4.5 slope reversion
def ylds(name):
    return {dt.date.fromisoformat(x["value"]["day"]): x["value"]["value"] for x in arch(name) if x["value"].get("value") is not None}


y10, y2, y20 = ylds("fred-DGS10"), ylds("fred-DGS2"), ylds("fred-DGS20")


def slope_rev(a, b, y0, y1):
    ds = sorted(set(a) & set(b)); s = np.array([a[d] - b[d] for d in ds]); X, Y = [], []
    i = 250
    while i + 20 < len(ds):
        if y0 <= ds[i].year <= y1:
            w = s[i - 250:i]; X.append((s[i] - w.mean()) / w.std(ddof=1)); Y.append((s[i + 20] - s[i]) * 100)
        i += 20
    bb, t = ols_slope_t(Y, X); return bb, t, len(X)


three("4.5", "Treasury 10y-2y slope reverts over 20 days", slope_rev(y10, y2, 2002, 2026), slope_rev(y10, y2, 1990, 2001), slope_rev(y20, y10, 2002, 2026), -1)
a = record(4, rows)
for r in rows:
    print(r["id"], r["stat"], f"p {r['p']:.4f}", "PASS" if r["own_pass"] else "fail")
print("program 3 tests", a["n_tests"], "BH rank", a["bh_cutoff_rank"], "| joint", a["joint_n"], a["joint_cutoff_rank"], "| recommended", [t["id"] for t in a["tests"] if t["recommend"]])
