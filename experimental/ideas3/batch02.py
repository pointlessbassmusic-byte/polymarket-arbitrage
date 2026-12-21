"""Program 3 batch 2 scorer (batch02.md)."""
import datetime as dt, gzip, json, math, os
from collections import defaultdict
import numpy as np
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "batch01.py")).read().split("fri = lambda")[0])   # helpers: rd, three, rows, load
from recency import ROOT   # noqa: E402
UTC = dt.timezone.utc


def arch(name):
    return [json.loads(l) for l in gzip.open(os.path.join(ROOT, "mandel/archive/data", name + ".jsonl.gz"), "rt")]


def mt(x):
    x = np.asarray(x, float); return float(x.mean()), float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))), len(x)


# 2.1 reversed short volume, fresh era (reuse 1.3's svr_test, positive claim)
src1 = open(os.path.join(HERE, "batch01.py")).read()
exec(src1[src1.index("# 1.3 ETF short-volume"):src1.index("three(\"1.3\"")])
EQ = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY", "IWM", "QQQ", "EFA"]; BM = ["TLT", "IEF", "GLD", "SLV"]
three("2.1", "reversed 1.3 on a fresh era: ETF short-volume ratio z leads HIGHER 5-session returns (2019-2021)",
      svr_test(EQ + BM, dt.date(2019, 1, 1), dt.date(2021, 12, 31)), svr_test(EQ, dt.date(2019, 1, 1), dt.date(2021, 12, 31)), svr_test(BM, dt.date(2019, 1, 1), dt.date(2021, 12, 31)), 1)


# hourly crypto
def hourly(product):
    h = {}
    for c in rd(f"coinbase_{product}_1h.jsonl.gz"):
        if c["o"] > 0:
            h[c["t"]] = (c["o"], c["c"])
    return h


def funding(product, d0, d1):
    h = hourly(product); by = defaultdict(dict)
    for t, (o, c) in h.items():
        s = dt.datetime.fromtimestamp(t, UTC)
        if d0 <= s.date() <= d1:
            by[s.date()][s.hour] = c / o - 1
    out = []
    for d, x in by.items():
        if len(x) >= 22:
            ends = [x[k] for k in (23, 7, 15) if k in x]        # bars STARTING 23:00, 07:00, 15:00 end at 00:00, 08:00, 16:00
            rest = [v for k, v in x.items() if k not in (23, 7, 15)]
            if len(ends) == 3:
                out.append((np.mean(ends) - np.mean(rest)) * 1e4)
    return mt(out)


three("2.2", "perp funding settlement hours (ending 00/08/16 UTC) weaker than other hours", funding("BTC-USD", dt.date(2022, 1, 1), dt.date(2026, 9, 30)),
      funding("BTC-USD", dt.date(2019, 1, 1), dt.date(2021, 12, 31)), funding("ETH-USD", dt.date(2024, 1, 1), dt.date(2026, 9, 30)), -1)


def gap(product, d0, d1):
    h = hourly(product); px = {t: c for t, (o, c) in h.items()}   # close of bar starting at t = price at t + 1h
    X, Y = [], []
    d = d0
    while d <= d1:
        if d.weekday() == 4:
            f = int(dt.datetime(d.year, d.month, d.day, 21, tzinfo=UTC).timestamp())          # bar 21:00-22:00, close = Fri 22:00
            su = f + 2 * 86400; mo = su + 86400
            if f in px and su in px and mo in px:
                X.append((px[su] / px[f] - 1) * 100); Y.append((px[mo] / px[su] - 1) * 100)
        d += dt.timedelta(1)
    b, t = ols_slope_t(Y, X); return b, t, len(X)


three("2.3", "CME weekend gap fill: Monday reverses the weekend move", gap("BTC-USD", dt.date(2022, 1, 1), dt.date(2026, 9, 30)),
      gap("BTC-USD", dt.date(2019, 1, 1), dt.date(2021, 12, 31)), gap("ETH-USD", dt.date(2024, 1, 1), dt.date(2026, 9, 30)), -1)
# 2.4 bill auction concession
dtb3 = {dt.date.fromisoformat(x["value"]["day"]): x["value"]["value"] for x in arch("fred-DTB3") if x["value"].get("value") is not None}
dd = sorted(dtb3); auc = []
for b in rd("fiscal_bills.jsonl.gz"):
    if b["security_term"] == "13-Week" and b["high_investment_rate"] not in (None, "null"):
        a = dt.date.fromisoformat(b["auction_date"]); p = [x for x in dd if x < a][-1:] if dd else []
        if p:
            auc.append((a, (float(b["high_investment_rate"]) - dtb3[p[0]]) * 100))
auc.sort()


def conc(sym, y0, y1):
    px = load(sym); ds = [x[0] for x in px]; ix = {d: i for i, d in enumerate(ds)}; top, rest = [], []
    for k in range(104, len(auc)):
        a, c = auc[k]
        if not (y0 <= a.year <= y1) or a not in ix or ix[a] + 5 >= len(px):
            continue
        thr = np.percentile([z[1] for z in auc[k - 104:k]], 90); i = ix[a]
        r = (px[i + 5][3] / px[i][3] - 1) * 1e4
        (top if c > thr else rest).append(r)
    m, t = welch(top, rest); return m, t, len(top)


three("2.4", "13-week bill auction concession (top decile) leads weaker SPY over 5 sessions", conc("SPY", 2008, 2026), conc("SPY", 1994, 2007), conc("QQQ", 2008, 2026), -1)
# 2.5 withheld taxes
wh = {}
for r in rd("fiscal_withheld.jsonl.gz"):
    d = dt.date.fromisoformat(r["date"])
    if d not in wh and r["amt"] not in (None, "null"):
        wh[d] = float(r["amt"])
wd = sorted(wh); rel = sorted(dt.date.fromisoformat(x["value"]["day"]) for x in arch("macro-release-employment-situation"))
dgs2 = {dt.date.fromisoformat(x["value"]["day"]): x["value"]["value"] for x in arch("fred-DGS2") if x["value"].get("value") is not None}


def window_sum(end, n=20):
    p = [d for d in wd if d < end][-n:]
    return sum(wh[d] for d in p) if len(p) == n else None


sur = {}
g = []
for r_ in rel:
    if r_.year < 2007:
        continue
    a = window_sum(r_); b = window_sum(r_ - dt.timedelta(days=364))
    if a and b:
        g.append((r_, a / b - 1))
for k in range(12, len(g)):
    sur[g[k][0]] = g[k][1] - np.mean([z[1] for z in g[k - 12:k]])


def rel_test(kind, y0=2008):
    X, Y = [], []
    if kind == "DGS2":
        dk = sorted(dgs2)
        for d, s in sur.items():
            if d.year >= y0 and d in dgs2:
                p = [x for x in dk if x < d]
                if p:
                    X.append(s * 100); Y.append((dgs2[d] - dgs2[p[-1]]) * 100)
    else:
        px = load(kind); ix = {x[0]: i for i, x in enumerate(px)}
        for d, s in sur.items():
            if d.year >= y0 and d in ix and ix[d] > 0:
                i = ix[d]; X.append(s * 100); Y.append((px[i][3] / px[i - 1][3] - 1) * 1e4)
    b, t = ols_slope_t(Y, X); return b, t, len(X)


A = rel_test("TLT"); B = rel_test("DGS2"); C = rel_test("SPY")
three("2.5", "withheld-tax growth surprise leads TLT down on payroll day", A, (B[0], -B[1], B[2]), (C[0], -C[1], C[2]), -1)
# 2.5 B and C are positive claims; their t is sign-flipped so the shared negative-claim check applies.
a = record(2, rows)
for r in rows:
    print(r["id"], r["stat"], f"p {r['p']:.4f}", "PASS" if r["own_pass"] else "fail")
print("program 3 tests", a["n_tests"], "BH rank", a["bh_cutoff_rank"], "| joint", a["joint_n"], a["joint_cutoff_rank"], "| recommended", [t["id"] for t in a["tests"] if t["recommend"]])
