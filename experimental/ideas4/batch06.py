"""Program 4 batch 6 scorer (batch06.md). Prints nothing until all five tests are recorded."""
from intraday import *   # noqa
bp = 1e4
fmt = lambda x: f"{x[0]:+.2f} bp, t {x[1]:+.2f}, n {x[2]}"
neg = lambda x: (-x[0], -x[1], x[2])
SY = ["XLY", "XLP", "EFA", "SPY", "SLV", "GLD", "SPHB", "SPLV", "XLK", "XLU"]
common = sorted(set.intersection(*[set(full(s)) for s in SY])); prev = {d: common[i - 1] for i, d in enumerate(common) if i}
fomc = set(events("fomc")); PAIRS = [("EFA", "SPY"), ("SLV", "GLD"), ("SPHB", "SPLV"), ("XLK", "XLU")]
o930 = lambda s, d: bars(s)[d]["09:30"][0]


def P(s, d, T):
    return c16(s, prev[d]) if T == "prev" else (o930(s, d) if T == "09:30" else (c16(s, d) if T == "16:00" else at(s, d, T)))


pair = lambda a, b, d, t0, t1: (P(a, d, t1) / P(a, d, t0) - P(b, d, t1) / P(b, d, t0)) * bp
bask = lambda d, t0, t1: sum(pair(a, b, d, t0, t1) for a, b in PAIRS) / 4


def split(f, y0=2016, y1=2026):
    ev, ot = [], []
    for d in common:
        if d in prev and y0 <= d.year <= y1:
            (ev if d in fomc else ot).append(f(d))
    return wt(ev, ot)


three("6.1", "T-858 basket earns its FOMC-day gain before the statement (prior close to 14:00, FOMC minus other days)",
      split(lambda d: bask(d, "prev", "14:00")), split(lambda d: bask(d, "prev", "14:00"), 2016, 2020), split(lambda d: bask(d, "prev", "14:00"), 2021, 2026))


def paired(sess, night, days_ev):
    ev = [d for d in common if d in prev and d in days_ev]; ot = [d for d in common if d in prev and d not in days_ev]
    ms, mn = np.mean([sess(d) for d in ot]), np.mean([night(d) for d in ot])
    return mt([(sess(d) - ms) - (night(d) - mn) for d in ev])


three("6.2", "the pre-statement FOMC gain is earned in the session (XLY-XLP 09:30 to 14:00), not overnight",
      split(lambda d: pair("XLY", "XLP", d, "09:30", "14:00")), split(lambda d: bask(d, "09:30", "14:00")),
      paired(lambda d: pair("XLY", "XLP", d, "09:30", "14:00"), lambda d: pair("XLY", "XLP", d, "prev", "09:30"), fomc),
      "XLY-XLP overnight part, FOMC minus other: " + fmt(split(lambda d: pair("XLY", "XLP", d, "prev", "09:30"))))

# ---- 6.3 short-maturity auctions
auc = {}
for x in arch("treasury-auctions"):
    v = x["value"]
    if x["kind"] != "auction-result" or v.get("inflation_index_security") != "No" or v.get("floating_rate") != "No":
        continue
    if v.get("closing_time_comp") != "01:00 PM" or v.get("security_type") not in ("Note", "Bond"):
        continue
    auc.setdefault(dt.date.fromisoformat(v["auction_date"]), set()).add(int(v["security_term"].split("-Year")[0]))
longish = {d for d, ys in auc.items() if any(y >= 6 for y in ys)}                    # 7-year and longer (with reopenings)
short = {d for d, ys in auc.items() if d not in longish and any(y in (1, 2, 3, 4, 5) for y in ys)}   # 2y, 3y, 5y incl. reopenings
anyauc = set(auc)


def aday(sym, t0, t1):
    ev, ot = [], []
    for d in full(sym):
        r = ((c16(sym, d) if t1 == "16:00" else at(sym, d, t1)) / (o930(sym, d) if t0 == "09:30" else at(sym, d, t0)) - 1) * bp
        if d in short:
            ev.append(r)
        elif d not in anyauc:
            ot.append(r)
    return wt(ev, ot)


three("6.3", "2/3/5-year auction days show the auction-day pattern (IEF 13:00-16:00 minus no-auction days)",
      aday("IEF", "13:00", "16:00"), neg(aday("IEF", "09:30", "13:00")), aday("TLT", "13:00", "16:00"))


# ---- 6.4 turn of month, day session, other funds
def tomday(sym):
    fs = full(sym); me = [a for a, b in zip(fs[:-1], fs[1:]) if (a.year, a.month) != (b.year, b.month)]; ix = {d: k for k, d in enumerate(fs)}; T = set()
    for d in me:
        T.update(fs[ix[d]:ix[d] + 4])
    ev = [(c16(sym, d) / o930(sym, d) - 1) * bp for d in fs if d in T]; ot = [(c16(sym, d) / o930(sym, d) - 1) * bp for d in fs if d not in T]
    return wt(ev, ot)


three("6.4", "turn-of-month gain is a day-session gain on other funds (IWM 09:30-16:00, TOM minus other sessions)", tomday("IWM"), tomday("EFA"), tomday("XLK"))


# ---- 6.5 bond month end: session before 15:00 or overnight
def bme(sym):
    fs = full(sym); pv = {d: fs[i - 1] for i, d in enumerate(fs) if i}
    me = {a for a, b in zip(fs[:-1], fs[1:]) if (a.year, a.month) != (b.year, b.month)}
    sess = lambda d: (at(sym, d, "15:00") / o930(sym, d) - 1) * bp; night = lambda d: (o930(sym, d) / c16(sym, pv[d]) - 1) * bp
    ds = [d for d in fs if d in pv]; ev = [d for d in ds if d in me]; ot = [d for d in ds if d not in me]
    A = wt([sess(d) for d in ev], [sess(d) for d in ot]); ms, mn = np.mean([sess(d) for d in ot]), np.mean([night(d) for d in ot])
    return A, mt([(sess(d) - ms) - (night(d) - mn) for d in ev]), wt([night(d) for d in ev], [night(d) for d in ot])


i, t = bme("IEF"), bme("TLT")
three("6.5", "bond month-end gain is earned in the session before 15:00 (IEF 09:30-15:00, month-end minus other days)", i[0], t[0], i[1],
      "IEF overnight part, month-end minus other: " + fmt(i[2]))
finish(6)
