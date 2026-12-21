"""Program 3 batch 1 scorer (batch01.md). Three-part bar: A meets its bar, B and C point the same way at |t| >= 1."""
import datetime as dt, gzip, json, math, os
from collections import defaultdict
from zoneinfo import ZoneInfo
import numpy as np
from lib3 import *   # noqa
from recency import load   # noqa: E402
D = os.path.join(HERE, "data"); ET = ZoneInfo("America/New_York")
rd = lambda n: [json.loads(l) for l in gzip.open(os.path.join(D, n), "rt")]
num = lambda s: float(s) if s not in (None, "", "null") else 0.0
rows = []


def weekly_close(sym):
    """last close of each Friday-ending week -> {friday: adjclose}"""
    out = {}
    for d, o, c, a in load(sym):
        fri = d + dt.timedelta(days=(4 - d.weekday()) % 7)
        out[fri] = a
    return out


def lead_test(sig, sym, y0, y1):
    px = weekly_close(sym); ks = sorted(px); X, Y = [], []
    for i in range(len(ks) - 1):
        w, w1 = ks[i], ks[i + 1]
        if y0 <= w.year <= y1 and w in sig and (w1 - w).days == 7:
            X.append(sig[w]); Y.append((px[w1] / px[w] - 1) * 100)
    b, t = ols_slope_t(Y, X)
    return b, t, len(X)


def zscore(weekly):
    ks = sorted(weekly); out = {}
    for i in range(52, len(ks)):
        h = np.array([weekly[ks[j]] for j in range(i - 52, i)])
        if h.std(ddof=1) > 0:
            out[ks[i]] = (weekly[ks[i]] - h.mean()) / h.std(ddof=1)
    return out


def three(rid, idea, A, B, C, sign):
    """A, B, C = (stat, t, n); sign -1 for a negative claim."""
    ok = bool(sign * A[1] >= 2 and sign * B[1] >= 1 and sign * C[1] >= 1)
    rows.append({"id": rid, "idea": idea, "stat": f"A {A[0]:+.3f} t {A[1]:+.2f} n {A[2]} | B {B[0]:+.3f} t {B[1]:+.2f} n {B[2]} | C {C[0]:+.3f} t {C[1]:+.2f} n {C[2]}",
                 "p": p_from_t(sign * A[1]), "p_B": p_from_t(sign * B[1]), "p_C": p_from_t(sign * C[1]), "own_pass": ok})


fri = lambda d: d + dt.timedelta(days=(4 - d.weekday()) % 7)
# 1.1 bills
iss, mat = defaultdict(float), defaultdict(float)
for b in rd("fiscal_bills.jsonl.gz"):
    a = num(b["total_accepted"])
    if b["issue_date"]:
        iss[fri(dt.date.fromisoformat(b["issue_date"]))] += a / 1e9
    if b["maturity_date"]:
        mat[fri(dt.date.fromisoformat(b["maturity_date"]))] += a / 1e9
wk = sorted(set(iss) | set(mat)); net = {w: iss[w] - mat[w] for w in wk if dt.date(1985, 1, 1) <= w <= dt.date(2026, 10, 2)}
zb = zscore(net)
three("1.1", "net bill issuance (z) leads SPY next week (negative)", lead_test(zb, "SPY", 2003, 2026), lead_test(zb, "SPY", 1994, 2002), lead_test(zb, "QQQ", 2003, 2026), -1)
# 1.2 TGA
NAMES = {"Federal Reserve Account": (dt.date(2005, 1, 1), dt.date(2021, 9, 30)), "Treasury General Account (TGA)": (dt.date(2021, 10, 1), dt.date(2022, 4, 15)),
         "Treasury General Account (TGA) Closing Balance": (dt.date(2022, 4, 18), dt.date(2030, 1, 1))}
bal = {}
for r in rd("fiscal_tga.jsonl.gz"):
    a = r["account_type"]; d = dt.date.fromisoformat(r["record_date"])
    if a in NAMES and NAMES[a][0] <= d <= NAMES[a][1]:
        v = r["close_today_bal"] if r["close_today_bal"] not in (None, "null") else None
        if v is not None:
            bal[d] = float(v) / 1000          # $ billions
wbal = {}
for d in sorted(bal):
    wbal[fri(d)] = bal[d]
wks = sorted(wbal); dtga = {wks[i]: wbal[wks[i]] - wbal[wks[i - 1]] for i in range(1, len(wks)) if (wks[i] - wks[i - 1]).days == 7}
zt = zscore(dtga)
three("1.2", "weekly TGA build (z) leads SPY next week (negative)", lead_test(zt, "SPY", 2015, 2026), lead_test(zt, "SPY", 2006, 2014), lead_test(zt, "QQQ", 2015, 2026), -1)


# 1.4 BTC ETF fixing hour
def fix_hour(product, d0, d1):
    by = defaultdict(dict)
    for c in rd(f"coinbase_{product}_1h.jsonl.gz"):
        t = dt.datetime.fromtimestamp(c["t"], dt.timezone.utc).astimezone(ET)
        if d0 <= t.date() <= d1 and c["o"] > 0:
            by[t.date()][t.hour] = c["c"] / c["o"] - 1
    out = []
    for d, h in by.items():
        if 15 in h and len(h) >= 20:
            others = [v for k, v in h.items() if k != 15]
            out.append((h[15] - np.mean(others)) * 1e4)
    return out


def mt(x):
    x = np.asarray(x, float); return float(x.mean()), float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))), len(x)


a = fix_hour("BTC-USD", dt.date(2024, 1, 11), dt.date(2026, 9, 30)); b = fix_hour("BTC-USD", dt.date(2022, 1, 1), dt.date(2024, 1, 10))
dAB, tAB = welch(a, b); c = fix_hour("ETH-USD", dt.date(2024, 7, 23), dt.date(2026, 9, 30))
three("1.4", "BTC 15:00-16:00 ET hour (ETF NAV strike) minus other hours, ETF era", mt(a), (dAB, tAB, len(b)), mt(c), 1)
# 1.5 tax dates
spy = load("SPY"); cal = [x[0] for x in spy]


def tax_days(y0, y1):
    s = set()
    for y in range(y0, y1 + 1):
        for m in (4, 6, 9, 12):
            d = next((x for x in cal if x >= dt.date(y, m, 15)), None)
            if d:
                i = cal.index(d); s.add(d)
                if i + 1 < len(cal):
                    s.add(cal[i + 1])
    return s


def day_test(sym, y0, y1):
    r = load(sym); td = tax_days(y0, y1); ev, ot = [], []
    for i in range(1, len(r)):
        if y0 <= r[i][0].year <= y1:
            (ev if r[i][0] in td else ot).append((r[i][3] / r[i - 1][3] - 1) * 1e4)
    m, t = welch(ev, ot); return m, t, len(ev)


td = tax_days(2006, 2026); bd = sorted(bal); ch = {bd[i]: bal[bd[i]] - bal[bd[i - 1]] for i in range(1, len(bd))}
evc = [v for d, v in ch.items() if d in td]; otc = [v for d, v in ch.items() if d not in td]
mB, tB = welch(evc, otc)
three("1.5", "tax-payment days (15th of Apr/Jun/Sep/Dec and next session): SPY weaker", day_test("SPY", 1994, 2026), (mB, -tB, len(evc)), day_test("QQQ", 1999, 2026), -1)

# 1.3 ETF short-volume ratio (FINRA)
sv = defaultdict(dict)
for r in rd("finra_shortvol.jsonl.gz"):
    if r["total"] > 0:
        sv[r["sym"]][dt.date.fromisoformat(r["date"])] = r["short"] / r["total"]
SV_SYMS = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY", "TLT", "IEF", "GLD", "SLV", "IWM", "QQQ", "EFA"]


def svr_test(syms, d0, d1):
    X, Y, C = [], [], []
    for s in syms:
        px = load(s); ds = [x[0] for x in px]; ix = {d: i for i, d in enumerate(ds)}
        ser = sv.get(s, {}); sd = sorted(d for d in ser if d in ix)
        for k in range(60, len(sd)):
            d = sd[k]
            if not (d0 <= d <= d1):
                continue
            h = np.array([ser[sd[j]] for j in range(k - 60, k)]); i = ix[d]
            if h.std(ddof=1) > 0 and i + 5 < len(px):
                X.append((ser[d] - h.mean()) / h.std(ddof=1)); Y.append((px[i + 5][3] / px[i][3] - 1) * 1e4); C.append(d)
    b, _ = ols_slope_t(Y, X)
    # cluster-robust t on the slope via date clusters: regress demeaned products
    X = np.array(X); Y = np.array(Y); xm = X - X.mean(); e = Y - Y.mean() - b * xm
    g = defaultdict(float)
    for xi, ei, c in zip(xm, e, C):
        g[c] += xi * ei
    se = math.sqrt(sum(v * v for v in g.values())) / (xm ** 2).sum()
    return b, b / se, len(X)


three("1.3", "ETF short-volume ratio z (not SPY) leads 5-session return (negative)", svr_test(SV_SYMS, dt.date(2024, 1, 1), dt.date(2026, 9, 30)),
      svr_test(SV_SYMS, dt.date(2022, 1, 1), dt.date(2023, 12, 31)), svr_test(["TLT", "IEF", "GLD", "SLV"], dt.date(2024, 1, 1), dt.date(2026, 9, 30)), -1)
# note: B for 1.5 is the mechanism (TGA rises on those days); its t is sign-flipped so that the shared negative-claim check applies.
for r in rows:
    print(r["id"], r["stat"], f"p {r['p']:.4f}", "PASS" if r["own_pass"] else "fail")
a = record(1, rows)
print("program 3 tests", a["n_tests"], "BH rank", a["bh_cutoff_rank"], "| joint", a["joint_n"], a["joint_cutoff_rank"], "| recommended", [t["id"] for t in a["tests"] if t["recommend"]])
