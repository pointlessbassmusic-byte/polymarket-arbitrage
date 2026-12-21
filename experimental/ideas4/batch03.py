"""Program 4 batch 3 scorer (batch03.md). Prints nothing until all five tests are recorded."""
from intraday import *   # noqa
bp = 1e4
fmt = lambda x: f"{x[0]:+.2f} bp, t {x[1]:+.2f}, n {x[2]}"
neg = lambda x: (-x[0], -x[1], x[2])
px = lambda s, d, T: c16(s, d) if T == "16:00" else at(s, d, T)


def month_ends(fs):
    return {a for a, b in zip(fs[:-1], fs[1:]) if (a.year, a.month) != (b.year, b.month)}


# ---- 3.1 bond month end by hour
def me_hour(sym):
    fs = full(sym); me = month_ends(fs); ev, ot, pre_ev, pre_ot = {}, [], {}, []
    for d0, d in zip(fs[:-1], fs[1:]):
        last = (c16(sym, d) / at(sym, d, "15:00") - 1) * bp; pre = (at(sym, d, "15:00") / c16(sym, d0) - 1) * bp
        if d in me:
            ev[d] = last; pre_ev[d] = pre
        else:
            ot.append(last); pre_ot.append(pre)
    A = wt(list(ev.values()), ot)
    paired = mt([(ev[d] - np.mean(ot)) - (pre_ev[d] - np.mean(pre_ot)) for d in ev])
    q = [v for d, v in ev.items() if d.month in (3, 6, 9, 12)]; nq = [v for d, v in ev.items() if d.month not in (3, 6, 9, 12)]
    return A, paired, wt(q, nq), wt(list(pre_ev.values()), pre_ot)


i, t = me_hour("IEF"), me_hour("TLT")
three("3.1", "bond month-end gain is earned in the last hour (IEF 15:00-16:00, month-end minus other days)", i[0], t[0], i[1],
      f"IEF quarter-end minus other month-ends, last hour {fmt(i[2])}; IEF prior close to 15:00, month-end minus other {fmt(i[3])}")


# ---- 3.2 equity night by segment
def night(sym):
    fs = full(sym); B = bars(sym); ah, dark, pm = [], [], []
    for d0, d1 in zip(fs[:-1], fs[1:]):
        p16 = c16(sym, d0)
        late = [k for k in B[d0] if "16:00" <= k < "20:00"]; pL = B[d0][max(late)][1] if late else p16
        early = [k for k in B[d1] if k < "09:30"]; pF = B[d1][min(early)][0] if early else B[d1]["09:30"][0]
        ah.append((pL / p16 - 1) * bp); dark.append((pF / pL - 1) * bp); pm.append((B[d1]["09:30"][0] / pF - 1) * bp)
    return np.array(ah), np.array(dark), np.array(pm)


q, w, s = night("QQQ"), night("IWM"), night("SPY")
three("3.2", "QQQ night gain is earned while the US market is dark (last print to first print)", mt(q[1]), mt(w[1]), mt(q[1] - q[0] - q[2]),
      f"QQQ after-hours {fmt(mt(q[0]))}, pre-market {fmt(mt(q[2]))}; IWM after-hours {fmt(mt(w[0]))}, pre-market {fmt(mt(w[2]))}; SPY dark {fmt(mt(s[1]))}")


# ---- 3.3 release reaction carried to pairs
def reaction_sign(d):
    B = bars("TLT"); fs = full("TLT")
    if d not in B or "09:30" not in B[d] or d not in PV:
        return 0
    e = [k for k in B[d] if k < "08:30"]; p0 = B[d][max(e)][1] if e else c16("TLT", PV[d])
    return np.sign(B[d]["09:30"][0] / p0 - 1)


_ft = full("TLT"); PV = {d: _ft[k - 1] for k, d in enumerate(_ft) if k}


def carry(days, a, b):
    ok = set(full(a)) & set(full(b)) & set(_ft); out = []
    for d in days:
        if d in ok:
            sg = reaction_sign(d)
            if sg != 0:
                out.append(sg * ((c16(a, d) / bars(a)[d]["09:30"][0]) - (c16(b, d) / bars(b)[d]["09:30"][0])) * bp)
    return mt(out)


cpi, es = events("cpi"), events("employment-situation")
other = [d for d in _ft if d not in set(cpi) | set(es)]
three("3.3", "a release's bond reaction carries into XLY-XLP for the day (sign of TLT reaction x pair 09:30-16:00)",
      carry(cpi, "XLY", "XLP"), carry(es, "XLY", "XLP"), carry(cpi, "SPHB", "SPLV"), "non-release days: " + fmt(carry(other, "XLY", "XLP")))


# ---- 3.4 the 15:00 settlement
def slope(sym, t0, t1, t2):
    X, Y = [], []
    for d in full(sym):
        X.append((at(sym, d, t1) / at(sym, d, t0) - 1) * bp); Y.append((px(sym, d, t2) / at(sym, d, t1) - 1) * bp)
    return np.array(X), np.array(Y)


def sl(sym, t0="14:30", t1="15:00", t2="15:30"):
    X, Y = slope(sym, t0, t1, t2); b, t = ols_slope_t(list(Y), list(X)); return float(b), float(t), len(X)


def interaction(sym):
    X1, Y1 = slope(sym, "14:30", "15:00", "15:30"); X0, Y0 = slope(sym, "13:30", "14:00", "14:30")
    y = np.r_[Y1, Y0]; D = np.r_[np.ones(len(X1)), np.zeros(len(X0))]; x = np.r_[X1, X0]
    M = np.c_[np.ones(len(y)), D, x, x * D]; beta = np.linalg.lstsq(M, y, rcond=None)[0]; e = y - M @ beta
    XtX = np.linalg.inv(M.T @ M); V = XtX @ (M.T * e ** 2) @ M @ XtX * len(y) / (len(y) - 4)
    return float(beta[3]), float(beta[3] / math.sqrt(V[3, 3])), len(y)


three("3.4", "pressure into the 15:00 Treasury futures settlement reverses (slope of 15:00-15:30 on 14:30-15:00, TLT)",
      neg(sl("TLT")), neg(sl("IEF")), neg(interaction("TLT")), f"SPY slope {sl('SPY')[0]:+.3f}, t {sl('SPY')[1]:+.2f}")


# ---- 3.5 turn of month by night and day
def tom(sym):
    fs = full(sym); B = bars(sym); me = month_ends(fs); ix = {d: k for k, d in enumerate(fs)}; T = set()
    for d in me:
        T.update(fs[ix[d]:ix[d] + 4])
    nv, no, dv, do, pair = [], [], [], [], []
    for d0, d in zip(fs[:-1], fs[1:]):
        n = (B[d]["09:30"][0] / c16(sym, d0) - 1) * bp; dy = (c16(sym, d) / B[d]["09:30"][0] - 1) * bp
        if d in T:
            nv.append(n); dv.append(dy)
        else:
            no.append(n); do.append(dy)
    return wt(nv, no), mt([(a - np.mean(no)) - (b - np.mean(do)) for a, b in zip(nv, dv)]), wt(dv, do)


a, b = tom("SPY"), tom("QQQ")
three("3.5", "turn-of-month gain is earned overnight (SPY night into TOM sessions minus other nights)", a[0], b[0], a[1],
      f"SPY day (09:30-16:00) TOM minus other {fmt(a[2])}; QQQ day {fmt(b[2])}")
finish(3)
