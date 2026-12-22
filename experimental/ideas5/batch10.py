"""Program 5 batch 10 scorer (batch10.md): split-sample event scan. Mechanical: discovery 2016-2020, confirmation 2021-2026."""
from intraday5 import *   # noqa
import intraday5, datetime as dt, calendar
bp = 1e4; Y21 = dt.date(2021, 1, 1); LO = dt.date(2016, 1, 4)
spy = full("SPY"); S = set(spy); pos = {d: i for i, d in enumerate(spy)}
allw = [LO + dt.timedelta(n) for n in range((END - LO).days + 1)]
hol = {d for d in allw if d.weekday() < 5 and d not in bars("SPY")}      # weekday with no SPY bar at all


def third_friday(y, m):
    c = [d for d in calendar.Calendar().itermonthdates(y, m) if d.month == m and d.weekday() == 4]; return c[2]


def sess_on_or_before(d):
    while d not in S and d >= LO:
        d -= dt.timedelta(1)
    return d if d in S else None


ym = [(y, m) for y in range(2016, 2027) for m in range(1, 13)]
E = {}
E["E1 monthly option expiry"] = {sess_on_or_before(third_friday(y, m)) for y, m in ym}
E["E2 Monday of expiry week"] = set()
for y, m in ym:
    tf = third_friday(y, m); wk = [tf - dt.timedelta(k) for k in range(4, -1, -1)]; w = [d for d in wk if d in S]
    if w:
        E["E2 Monday of expiry week"].add(w[0])
E["E3 VIX expiry"] = set()
for y, m in ym:
    ny, nm = (y, m + 1) if m < 12 else (y + 1, 1); d = third_friday(ny, nm) - dt.timedelta(30)
    d = sess_on_or_before(d)
    if d:
        E["E3 VIX expiry"].add(d)
fo = [d for d in events("fomc") if d in pos]
E["E4 session before FOMC"] = {spy[pos[d] - 1] for d in fo if pos[d] > 0}
E["E5 session after FOMC"] = {spy[pos[d] + 1] for d in fo if pos[d] + 1 < len(spy)}
E["E6 CPI day"] = set(events("cpi")); E["E7 jobs day"] = set(events("employment-situation")); E["E8 GDP day"] = set(events("gdp"))
E["E9 session before a holiday"] = {d for d in spy if (d + dt.timedelta(1)) in hol or (d.weekday() == 4 and (d + dt.timedelta(3)) in hol)}
E["E10 session after a holiday"] = {d for d in spy if (d - dt.timedelta(1)) in hol or (d.weekday() == 0 and (d - dt.timedelta(3)) in hol)}
auc = {}
for x in arch("treasury-auctions"):
    v = x["value"]
    if x["kind"] != "auction-result" or v.get("inflation_index_security") != "No" or v.get("floating_rate") != "No":
        continue
    if v.get("closing_time_comp") != "01:00 PM" or v.get("security_type") not in ("Note", "Bond"):
        continue
    auc.setdefault(dt.date.fromisoformat(v["auction_date"]), set()).add(int(v["security_term"].split("-Year")[0]))
E["E11 long-bond auction day"] = {d for d, ys in auc.items() if any(y >= 9 for y in ys)}
E = {k: {d for d in v if d and LO <= d <= END} for k, v in E.items()}

SER = {"SPY": ("SPY", None), "TLT": ("TLT", None), "GLD": ("GLD", None), "XLY-XLP": ("XLY", "XLP"), "IWM-SPY": ("IWM", "SPY")}
PART = {"SPY": ("QQQ", None), "TLT": ("IEF", None), "GLD": ("SLV", None), "XLY-XLP": ("SPHB", "SPLV"), "IWM-SPY": ("XLK", "XLU")}
COST = {"SPY": 0.3, "TLT": 1.1, "GLD": 0.9, "XLY-XLP": 2.5, "IWM-SPY": 1.0}
_c = {}


def one(sym):
    if sym not in _c:
        fs = full(sym); B = bars(sym); out = {}
        for d0, d in zip(fs[:-1], fs[1:]):
            o = B[d]["09:30"][0]; out[d] = ((o / c16(sym, d0) - 1) * bp, (c16(sym, d) / o - 1) * bp)
        _c[sym] = out
    return _c[sym]


def series(pair):
    a = one(pair[0])
    if pair[1] is None:
        return a
    b = one(pair[1]); return {d: (a[d][0] - b[d][0], a[d][1] - b[d][1]) for d in a if d in b}


def split(x, ev, w, lo, hi):
    e = [v[w] for d, v in x.items() if lo <= d < hi and d in ev]; o = [v[w] for d, v in x.items() if lo <= d < hi and d not in ev]
    return e, o


cells = 0; cands = []; n = 0
for en, ev in E.items():
    for sn, pair in SER.items():
        if en.startswith("E11") and sn == "TLT":
            continue
        x = series(pair)
        for w, wn in ((0, "night"), (1, "day")):
            cells += 1
            e, o = split(x, ev, w, LO, Y21)
            if len(e) < 8:
                continue
            d1, t1 = welch(e, o)
            if abs(t1) >= 2:
                cands.append((en, sn, w, wn, d1, t1, len(e)))
for en, sn, w, wn, d1, t1, n1 in cands:
    n += 1; sg = 1 if t1 > 0 else -1; x = series(SER[sn]); ev = E[en]
    e, o = split(x, ev, w, Y21, END + dt.timedelta(1)); d2, t2 = welch(e, o)
    px_ = series(PART[sn]); e3, o3 = split(px_, ev, w, LO, END + dt.timedelta(1)); d3, t3 = welch(e3, o3)
    ef, of = split(x, ev, w, LO, END + dt.timedelta(1))
    three(f"10.{n}", f"event scan: {en}, {sn}, {wn} window, {'higher' if sg > 0 else 'lower'} than other sessions (A 2021-2026 confirmation, B 2016-2020 discovery, C partner fund)",
          (sg * d2, sg * t2, len(e)), (sg * d1, sg * t1, n1), (sg * d3, sg * t3, len(e3)),
          f"event-session mean, all years {np.mean(ef):+.2f} bp against {np.mean(of):+.2f} bp on other sessions; signed mean net of {COST[sn]} bp: {sg * np.mean(ef) - COST[sn]:+.2f} bp; events all years {len(ef)}")
print("cells scanned", cells, "| candidates from 2016-2020", len(cands), "| event counts", {k.split()[0]: len(v) for k, v in E.items()})
if intraday5._i.rows:
    finish(10)
