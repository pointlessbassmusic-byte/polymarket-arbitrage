"""Program 5 batch 1 scorer (batch01.md). Prints nothing until all five tests are recorded."""
from intraday5 import *   # noqa
import datetime as dt
bp = 1e4
E = ["SPY", "QQQ", "IWM", "EFA", "XLY", "XLP", "XLK", "XLU", "SPHB", "SPLV"]
fmt = lambda x: f"{x[0]:+.2f} bp, t {x[1]:+.2f}, n {x[2]}"
neg = lambda x: (-x[0], -x[1], x[2])
Y21 = dt.date(2021, 1, 1)


def nd(sym, days=None):
    """{d: (night bp, day bp)} over consecutive full sessions of sym (or of the given common list)."""
    fs = days or full(sym); B = bars(sym); out = {}
    for d0, d in zip(fs[:-1], fs[1:]):
        o = B[d]["09:30"][0]
        out[d] = ((o / c16(sym, d0) - 1) * bp, (c16(sym, d) / o - 1) * bp)
    return out


common = sorted(set.intersection(*[set(full(s)) for s in E]))
ND = {s: nd(s, common) for s in E}
days = common[1:]


def ls(signal, payoff, flip=1):
    out = {}
    for d in days:
        r = sorted(E, key=lambda s: signal(s, d))
        lo, hi = r[:3], r[-3:]
        out[d] = flip * (np.mean([payoff(s, d) for s in lo]) - np.mean([payoff(s, d) for s in hi]))
    return out


def eras(x, cost):
    a = [v for d, v in x.items() if d >= Y21]; b = [v for d, v in x.items() if d < Y21]
    return mt(a), mt(b), mt([v - cost for v in x.values()])


# 1.1
x = ls(lambda s, d: ND[s][d][0], lambda s, d: ND[s][d][1])
xb = ls(lambda s, d: ND[s][d][0] - ND["SPY"][d][0] if s != "SPY" else 0.0, lambda s, d: ND[s][d][1])
A, B_, C = eras(x, 4)
by = "; ".join(f"{y} {np.mean([v for d, v in x.items() if d.year == y]):+.1f}" for y in range(2016, 2027))
three("1.1", "fund-level tug of war: long the 3 weakest nights, short the 3 strongest, open to close (C net of 4 bp)", A, B_, C,
      f"night minus SPY night as the signal, 2016-2026 gross {fmt(mt(list(xb.values())))}; gross all years {fmt(mt(list(x.values())))}; by year (bp): {by}; common sessions {len(days)}")

# 1.2
def r1530(s, d):
    return (at(s, d, "15:30") / bars(s)[d]["09:30"][0] - 1) * bp
def last(s, d):
    return (c16(s, d) / at(s, d, "15:30") - 1) * bp
m = ls(r1530, last, flip=-1)
A, B_, C = eras(m, 6)
three("1.2", "fund-level intraday momentum: long the 3 strongest to 15:30, short the 3 weakest, 15:30 to 16:00 (C net of 6 bp)", A, B_, C,
      f"gross all years {fmt(mt(list(m.values())))}")

# 1.3
def gaps(sym):
    x = nd(sym); ds = sorted(x); lo_ev, hi_ev, ot = [], [], []
    for i in range(250, len(ds)):
        w = [x[k][0] for k in ds[i - 250:i]]; n, dy = x[ds[i]]
        if n <= np.quantile(w, 0.2):
            lo_ev.append(dy)
        else:
            ot.append(dy)
        if n >= np.quantile(w, 0.8):
            hi_ev.append(dy)
    return lo_ev, hi_ev, ot
s_lo, s_hi, s_ot = gaps("SPY"); q_lo, q_hi, q_ot = gaps("QQQ")
three("1.3", "large down gaps are bought back in the session (SPY day after a lowest-fifth night, minus other days)",
      wt(s_lo, s_ot), wt(q_lo, q_ot), mt([v - 2 for v in s_lo]),
      f"SPY day after a highest-fifth night: {fmt(mt(s_hi))}; SPY day after a lowest-fifth night, gross: {fmt(mt(s_lo))}; other days {fmt(mt(s_ot))}")

# 1.4
def lead(pred, lo=None, hi=None):
    P = nd(pred); S = nd("SPY"); ds = [d for d in sorted(set(P) & set(S)) if (lo is None or d >= lo) and (hi is None or d < hi)]
    return ds, np.array([P[d][0] for d in ds]), np.array([S[d][1] for d in ds]), np.array([S[d][0] for d in ds])
def slope(pred, lo=None, hi=None):
    ds, xn, yd, _ = lead(pred, lo, hi); b, t = ols_slope_t(yd, xn); return (b, t, len(ds))
ds, xn, yd, sn = lead("TLT")
rule = [np.sign(a) * b - 2 for a, b in zip(xn, yd) if a != 0]
X = np.column_stack([np.ones_like(xn), xn, sn]); bb = np.linalg.lstsq(X, yd, rcond=None)[0]; e = yd - X @ bb
XtXi = np.linalg.inv(X.T @ X); V = XtXi @ (X.T * e ** 2) @ X @ XtXi * len(yd) / (len(yd) - 3)
three("1.4", "the bond night leads the stock day (slope of SPY open-to-close on TLT night; C: sign rule net of 2 bp)",
      slope("TLT", lo=Y21), slope("TLT", hi=Y21), mt(rule),
      f"IEF night slope 2016-2026: {slope('IEF')[0]:+.3f}, t {slope('IEF')[1]:+.2f}; TLT slope controlling for SPY's night: {bb[1]:+.3f}, t {bb[1] / math.sqrt(V[1, 1]):+.2f}; sign rule gross {np.mean(rule) + 2:+.2f} bp")

# 1.5
def own(sym, lo=None, hi=None):
    x = nd(sym); ds = [d for d in sorted(x) if (lo is None or d >= lo) and (hi is None or d < hi)]
    b, t = ols_slope_t([x[d][1] for d in ds], [x[d][0] for d in ds]); return (b, t, len(ds))
x = nd("GLD"); ds = sorted(x); r = []
for i in range(250, len(ds)):
    w = [x[k][0] for k in ds[i - 250:i]]; n, dy = x[ds[i]]
    if n >= np.quantile(w, 0.8):
        r.append(-dy - 2)
    elif n <= np.quantile(w, 0.2):
        r.append(dy - 2)
three("1.5", "a strong metal night is given back in the session (slope of GLD day on GLD night, negative; C: fifths rule net of 2 bp)",
      neg(own("GLD", lo=Y21)), neg(own("SLV")), mt(r),
      f"GLD slope 2016-2020: {own('GLD', hi=Y21)[0]:+.3f}, t {own('GLD', hi=Y21)[1]:+.2f}; fifths rule gross {np.mean(r) + 2:+.2f} bp")
finish(1)
