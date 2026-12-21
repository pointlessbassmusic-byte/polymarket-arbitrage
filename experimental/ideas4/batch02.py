"""Program 4 batch 2 scorer (batch02.md). Prints nothing until all five tests are recorded."""
from intraday import *   # noqa
bp = 1e4
fmt = lambda x: f"{x[0]:+.2f} bp, t {x[1]:+.2f}, n {x[2]}"
neg = lambda x: (-x[0], -x[1], x[2])          # a negative claim, signed so the claimed direction is positive
L0, L1 = dt.date(2016, 1, 1), dt.date(2023, 10, 31)


# ---- 2.1 rest-of-day momentum into the last half hour
def rod(sym, lo, hi, cost=0.0):
    fs = full(sym); out = []
    for d0, d1 in zip(fs[:-1], fs[1:]):
        if lo <= d1 <= hi:
            p = at(sym, d1, "15:30"); m = p / c16(sym, d0) - 1
            if m != 0:
                out.append(np.sign(m) * (c16(sym, d1) / p - 1) * bp - cost)
    return mt(out)


three("2.1", "rest-of-day momentum (variation of T-699): sign(prior close to 15:30) x 15:30-16:00, 2016-01 to 2023-10",
      rod("SPY", L0, L1), rod("QQQ", L0, L1), rod("IWM", L0, L1),
      f"SPY net of 2 bp {fmt(rod('SPY', L0, L1, 2.0))}; SPY 2023-11 to 2026-11 gross {fmt(rod('SPY', dt.date(2023, 11, 1), END))}")

# ---- 2.2 auction day
auc = {}
for x in arch("treasury-auctions"):
    v = x["value"]
    if x["kind"] != "auction-result" or v.get("inflation_index_security") != "No" or v.get("floating_rate") != "No":
        continue
    if v.get("closing_time_comp") != "01:00 PM" or v.get("security_type") not in ("Note", "Bond"):
        continue
    y = int(v["security_term"].split("-Year")[0])
    auc.setdefault(dt.date.fromisoformat(v["auction_date"]), set()).add(y)
longd = {d for d, ys in auc.items() if any(y >= 9 for y in ys)}           # 9y8m..10y, 19y10m..20y, 29y..30y
beltd = {d for d, ys in auc.items() if any(y in (6, 7, 9, 10) for y in ys)}   # 7-year and 10-year (with reopenings)


def aday(sym, days, t0, t1):
    ev, ot = [], []
    for d in full(sym):
        r = ((c16(sym, d) if t1 == "16:00" else at(sym, d, t1)) / at(sym, d, t0) - 1) * bp
        (ev if d in days else ot).append(r)
    return wt(ev, ot)


three("2.2", "supply is absorbed inside the auction day: TLT 13:00-16:00 on 10/20/30-year auction days minus other days",
      aday("TLT", longd, "13:00", "16:00"), aday("IEF", beltd, "13:00", "16:00"), neg(aday("TLT", longd, "09:30", "13:00")),
      "TLT 13:00 to 13:30 alone: " + fmt(aday("TLT", longd, "13:00", "13:30")))


# ---- 2.3 the opening print
def first_half(sym, lo, hi):
    return mt([(at(sym, d, "10:00") / bars(sym)[d]["09:30"][0] - 1) * bp for d in full(sym) if lo <= d <= hi])


def night_to(sym, T):
    fs = full(sym)
    return mt([((at(sym, d1, T) if T != "09:30" else bars(sym)[d1]["09:30"][0]) / c16(sym, d0) - 1) * bp for d0, d1 in zip(fs[:-1], fs[1:])])


A0 = dt.date(2016, 1, 1)
three("2.3", "GLD's opening print is rich: 09:30 open to 10:00 is negative",
      neg(first_half("GLD", dt.date(2021, 1, 1), END)), neg(first_half("GLD", A0, dt.date(2020, 12, 31))), neg(first_half("SLV", A0, END)),
      f"SPY {fmt(first_half('SPY', A0, END))}; TLT {fmt(first_half('TLT', A0, END))}; GLD night to the open {fmt(night_to('GLD', '09:30'))}, to 10:00 {fmt(night_to('GLD', '10:00'))}")


# ---- 2.4 pre-market volume and the gap
def gapvol(sym):
    fs = full(sym); B = bars(sym); pm = [sum(v[2] for k, v in B[d].items() if k < "09:30") for d in fs]
    hi, lo = [], []
    for i in range(250, len(fs)):
        w = sorted(pm[i - 250:i]); d = fs[i]; o = B[d]["09:30"][0]; g = o / c16(sym, fs[i - 1]) - 1
        if g == 0:
            continue
        s = np.sign(g) * (c16(sym, d) / o - 1) * bp
        if pm[i] > w[166]:
            hi.append(s)
        elif pm[i] < w[83]:
            lo.append(s)
    return wt(hi, lo), mt(hi), mt(lo)


gs, gi, gt = gapvol("SPY"), gapvol("IWM"), gapvol("TLT")
three("2.4", "a gap on heavy pre-market volume continues, on thin volume it does not (high minus low third)",
      gs[0], gi[0], gt[0], f"SPY high {fmt(gs[1])}, low {fmt(gs[2])}; IWM high {fmt(gi[1])}, low {fmt(gi[2])}; TLT high {fmt(gt[1])}, low {fmt(gt[2])}")


# ---- 2.5 first hour sets the day
def fh(sym, cost=0.0):
    out = []
    for d in full(sym):
        a = at(sym, d, "10:30"); m = a / bars(sym)[d]["09:30"][0] - 1
        if m != 0:
            out.append(np.sign(m) * (at(sym, d, "15:30") / a - 1) * bp - cost)
    return mt(out)


three("2.5", "the first hour sets the day: sign(09:30-10:30) x 10:30-15:30", fh("SPY"), fh("QQQ"), fh("TLT"),
      f"SPY net of 2 bp {fmt(fh('SPY', 2.0))}; GLD {fmt(fh('GLD'))}")
finish(2)
