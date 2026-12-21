"""Program 4 batch 1 scorer (batch01.md). Prints nothing until all five tests are recorded."""
from intraday import *   # noqa
bp = 1e4
ret = lambda s, d, t0, t1: (at(s, d, t1) if t1 != "16:00" else c16(s, d)) / at(s, d, t0) - 1
fmt = lambda x: f"{x[0]:+.2f} bp, t {x[1]:+.2f}, n {x[2]}"

# ---- 1.1 FOMC-day pairs after the statement
SY = ["XLY", "XLP", "EFA", "SPY", "SLV", "GLD", "SPHB", "SPLV", "XLK", "XLU"]
common = sorted(set.intersection(*[set(full(s)) for s in SY]))
prev = {d: common[i - 1] for i, d in enumerate(common) if i}
fomc = set(events("fomc"))
PAIRS = [("EFA", "SPY"), ("SLV", "GLD"), ("SPHB", "SPLV"), ("XLK", "XLU")]


def split(f):
    ev, ot = [], []
    for d in common:
        v = f(d)
        if v is not None:
            (ev if d in fomc else ot).append(v * bp)
    return wt(ev, ot)


sp = lambda a, b, t0: (lambda d: ret(a, d, t0, "16:00") - ret(b, d, t0, "16:00"))
basket = lambda d: sum(ret(a, d, "14:00", "16:00") - ret(b, d, "14:00", "16:00") for a, b in PAIRS) / 4
pre = lambda d: (at("XLY", d, "14:00") / c16("XLY", prev[d]) - at("XLP", d, "14:00") / c16("XLP", prev[d])) if d in prev else None
three("1.1", "FOMC-day XLY-XLP gain is earned after the 14:00 statement (14:00-16:00, FOMC minus other days)",
      split(sp("XLY", "XLP", "14:00")), split(basket), split(sp("XLY", "XLP", "14:30")), "prior 16:00 to 14:00: " + fmt(split(pre)))


# ---- 1.2 where the metals night return sits
def night(sym):
    fs = full(sym); B = bars(sym); ah, dark, pm = [], [], []
    for d0, d1 in zip(fs[:-1], fs[1:]):
        p16 = c16(sym, d0)
        late = [k for k in B[d0] if "16:00" <= k < "20:00"]; pL = B[d0][max(late)][1] if late else p16
        early = [k for k in B[d1] if k < "09:30"]; pF = B[d1][min(early)][0] if early else B[d1]["09:30"][0]
        ah.append((pL / p16 - 1) * bp); dark.append((pF / pL - 1) * bp); pm.append((B[d1]["09:30"][0] / pF - 1) * bp)
    return np.array(ah), np.array(dark), np.array(pm)


g, s = night("GLD"), night("SLV")
three("1.2", "gold overnight gain is earned while the US market is dark (last print to first print)",
      mt(g[1]), mt(s[1]), mt(g[1] - g[0] - g[2]),
      f"GLD after-hours {fmt(mt(g[0]))}; pre-market {fmt(mt(g[2]))}; SLV after-hours {fmt(mt(s[0]))}; pre-market {fmt(mt(s[2]))}")


# ---- 1.3 half-hour momentum, earlier sample
def hhm(sym, lo, hi, cost=0.0):
    fs = full(sym); out = []
    for d0, d1 in zip(fs[:-1], fs[1:]):
        if lo <= d1 <= hi:
            m = at(sym, d1, "10:00") / c16(sym, d0) - 1
            if m != 0:
                out.append((np.sign(m) * (c16(sym, d1) / at(sym, d1, "15:30") - 1)) * bp - cost)
    return mt(out)


L0, L1 = dt.date(2016, 1, 1), dt.date(2023, 10, 31)
three("1.3", "half-hour momentum (variation of T-427): sign(prior close to 10:00) x 15:30-16:00, 2016-01 to 2023-10",
      hhm("SPY", L0, L1), hhm("QQQ", L0, L1), hhm("IWM", L0, L1),
      f"SPY net of 2 bp {fmt(hhm('SPY', L0, L1, 2.0))}; SPY 2023-11 to 2026-11 gross {fmt(hhm('SPY', dt.date(2023, 11, 1), END))}")


# ---- 1.4 month-end last hour
def monthend(a, b, T, k=1):
    fs = sorted(set(full(a)) & set(full(b))); last = {}
    bym = {}
    for d in fs:
        bym.setdefault((d.year, d.month), []).append(d)
    ms = sorted(bym); out = []
    for m0, m1 in zip(ms[:-1], ms[1:]):
        if len(bym[m1]) < 5:
            continue
        p, d = bym[m0][-1], bym[m1][-k]
        m = (at(a, d, T) / c16(a, p)) - (at(b, d, T) / c16(b, p))
        r = (c16(a, d) / at(a, d, T)) - (c16(b, d) / at(b, d, T))
        if m != 0:
            out.append(-np.sign(m) * r * bp)
    return mt(out)


three("1.4", "month-end last-hour rebalancing: the month's leader (SPY vs TLT) gives back from 15:00 to 16:00",
      monthend("SPY", "TLT", "15:00"), monthend("EFA", "IEF", "15:00"), monthend("SPY", "TLT", "14:00"),
      "second-to-last session (placebo day): " + fmt(monthend("SPY", "TLT", "15:00", 2)))


# ---- 1.5 drift after a release's first reaction
def drift(sym, days, cost=0.0):
    fs = full(sym); B = bars(sym); pv = {d: fs[i - 1] for i, d in enumerate(fs) if i}; out = []
    for d in days:
        if d not in B or "09:30" not in B[d] or "15:30" not in B[d] or d not in pv:
            continue
        e = [k for k in B[d] if k < "08:30"]; p0 = B[d][max(e)][1] if e else c16(sym, pv[d])
        o = B[d]["09:30"][0]; re = o / p0 - 1
        if re != 0:
            out.append(np.sign(re) * (c16(sym, d) / o - 1) * bp - cost)
    return mt(out)


cpi, es = events("cpi"), events("employment-situation")
other = [d for d in full("TLT") if d not in set(cpi) | set(es)]
three("1.5", "drift after a macro release's first reaction (08:30 reaction sign x 09:30-16:00)",
      drift("TLT", cpi), drift("TLT", es), drift("SPY", cpi),
      f"TLT CPI net of 2 bp {fmt(drift('TLT', cpi, 2.0))}; TLT non-release days {fmt(drift('TLT', other))}")
finish(1)
