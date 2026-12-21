"""Program 3 batch 3 scorer (batch03.md)."""
import datetime as dt, gzip, json, math, os
from collections import defaultdict
import numpy as np
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "batch01.py")).read().split("fri = lambda")[0])   # rd, three, rows, load, welch...
from recency import ROOT   # noqa: E402
arch = lambda n: [json.loads(l) for l in gzip.open(os.path.join(ROOT, "mandel/archive/data", n + ".jsonl.gz"), "rt")]


def mt(x):
    x = np.asarray(x, float); return float(x.mean()), float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))), len(x)


def rets(sym):
    r = load(sym); return {r[i][0]: (r[i][3] / r[i - 1][3] - 1) * 1e4 for i in range(1, len(r))}


# 3.1 witching reversal
def witch(sym, y0, y1):
    r = load(sym); ds = [x[0] for x in r]; ix = {d: i for i, d in enumerate(ds)}; X, Y = [], []
    for y in range(y0, y1 + 1):
        for m in (3, 6, 9, 12):
            fr = [dt.date(y, m, d) for d in range(15, 22) if dt.date(y, m, d).weekday() == 4][0]
            if fr in ix and ix[fr] + 1 < len(r) and ix[fr] > 0:
                i = ix[fr]; X.append((r[i][3] / r[i - 1][3] - 1) * 1e4); Y.append((r[i + 1][3] / r[i][3] - 1) * 1e4)
    b, t = ols_slope_t(Y, X); return b, t, len(X)


three("3.1", "quad-witching Monday reverses Friday", witch("SPY", 2005, 2026), witch("SPY", 1994, 2004), witch("QQQ", 2005, 2026), -1)
# 3.2 Treasury cash days
cash = defaultdict(float)
for b in rd("fiscal_bills.jsonl.gz"):
    a = num(b["total_accepted"]) / 1e9
    if b["maturity_date"]:
        cash[dt.date.fromisoformat(b["maturity_date"])] += a
    if b["issue_date"]:
        cash[dt.date.fromisoformat(b["issue_date"])] -= a
for x in arch("treasury-auctions"):
    if x["kind"] != "auction-result":
        continue
    v = x["value"]
    try:
        a = float(v.get("total_accepted") or v.get("offering_amt")) / 1e9
    except (TypeError, ValueError):
        continue
    if v.get("maturity_date"):
        cash[dt.date.fromisoformat(v["maturity_date"])] += a
    if v.get("issue_date"):
        cash[dt.date.fromisoformat(v["issue_date"])] -= a
spyd = [x[0] for x in load("SPY")]
dgs10 = {dt.date.fromisoformat(x["value"]["day"]): x["value"]["value"] for x in arch("fred-DGS10") if x["value"].get("value") is not None}
cal = sorted(set(spyd) | set(dgs10))


def cash_days(y0, y1):
    """15th (or next business day) and last business day of each month: day -> net cash z (trailing 24 such days)."""
    days = []
    for y in range(y0 - 2, y1 + 1):
        for m in range(1, 13):
            mid = next((d for d in cal if d >= dt.date(y, m, 15)), None)
            nxt = dt.date(y + (m == 12), m % 12 + 1, 1)
            eom = max((d for d in cal if dt.date(y, m, 1) <= d < nxt), default=None)
            for d in (mid, eom):
                if d:
                    # cash dated on a non-business day settles on this business day
                    prev = max((c for c in cal if c < d), default=d - dt.timedelta(5))
                    v = sum(cash.get(prev + dt.timedelta(k), 0.0) for k in range(1, (d - prev).days + 1))
                    days.append((d, v))
    days.sort(); out = {}
    for k in range(24, len(days)):
        h = np.array([z[1] for z in days[k - 24:k]])
        if h.std(ddof=1) > 0 and y0 <= days[k][0].year <= y1:
            out[days[k][0]] = (days[k][1] - h.mean()) / h.std(ddof=1)
    return out


def reg(z, series):
    X = [z[d] for d in z if d in series]; Y = [series[d] for d in z if d in series]
    b, t = ols_slope_t(Y, X); return b, t, len(X)


dk = sorted(dgs10); dy = {dk[i]: (dgs10[dk[i]] - dgs10[dk[i - 1]]) * 100 for i in range(1, len(dk))}
zA = cash_days(2003, 2026); zB = cash_days(1990, 2002)
B = reg(zB, dy)
three("3.2", "Treasury net cash days (15th, month end) lift IEF", reg(zA, rets("IEF")), (B[0], -B[1], B[2]), reg(zA, rets("TLT")), 1)
# B: yields should FALL, so its t is sign-flipped for the shared positive-claim check.


# 3.3 roll window
def roll(sym, y0, y1):
    r = load(sym); by = defaultdict(list)
    for i in range(1, len(r)):
        by[(r[i][0].year, r[i][0].month)].append(i)
    ev, ot = [], []
    for k, idx in by.items():
        if not (y0 <= k[0] <= y1):
            continue
        for j, i in enumerate(idx):
            v = (r[i][3] / r[i - 1][3] - 1) * 1e4
            (ev if 4 <= j <= 8 else ot).append(v)     # business days 5-9 of the month (0-based 4..8)
    m, t = welch(ev, ot); return m, t, len(ev)


three("3.3", "oil roll window (business days 5-9) weaker for USO", roll("USO", 2006, 2026), roll("CL-F", 2001, 2005), roll("DBC", 2006, 2026), -1)


# 3.4 gold festival season
def season(sym, y0, y1):
    r = load(sym); last = {}
    for x in r:
        last[(x[0].year, x[0].month)] = x[3]
    ks = sorted(last); ev, ot = [], []
    for i in range(1, len(ks) - 1):
        if y0 <= ks[i][0] <= y1:
            v = (last[ks[i]] / last[ks[i - 1]] - 1) * 100
            (ev if ks[i][1] in (8, 9, 10, 11) else ot).append(v)
    m, t = welch(ev, ot); return m, t, len(ev)


three("3.4", "gold festival season (Aug-Nov) stronger for GLD", season("GLD", 2005, 2026), season("GC-F", 2001, 2004), season("SLV", 2006, 2026), 1)


# 3.5 crypto volume shocks
def vshock(product, d0, d1):
    h = sorted((c["t"], c["o"], c["c"], c["v"]) for c in rd(f"coinbase_{product}_1h.jsonl.gz"))
    pos = {x[0]: i for i, x in enumerate(h)}; out = []
    for i in range(168, len(h) - 24):
        t, o, c, v = h[i]
        d = dt.datetime.fromtimestamp(t, dt.timezone.utc).date()
        if not (d0 <= d <= d1) or o <= 0:
            continue
        w = np.array([z[3] for z in h[i - 168:i]])
        if w.std() > 0 and (v - w.mean()) / w.std() > 3 and h[i + 24][0] - t == 24 * 3600:
            s = 1 if c >= o else -1
            out.append(s * (h[i + 24][2] / c - 1) * 1e4)
    return mt(out)


three("3.5", "crypto hourly volume shocks reverse over the next 24 h", vshock("BTC-USD", dt.date(2022, 1, 1), dt.date(2026, 9, 30)),
      vshock("BTC-USD", dt.date(2019, 1, 1), dt.date(2021, 12, 31)), vshock("ETH-USD", dt.date(2024, 1, 1), dt.date(2026, 9, 30)), -1)
a = record(3, rows)
for r in rows:
    print(r["id"], r["stat"], f"p {r['p']:.4f}", "PASS" if r["own_pass"] else "fail")
print("program 3 tests", a["n_tests"], "BH rank", a["bh_cutoff_rank"], "| joint", a["joint_n"], a["joint_cutoff_rank"], "| recommended", [t["id"] for t in a["tests"] if t["recommend"]])
