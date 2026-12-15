"""P5 (PREREGISTRATION_P5.md @ 5fc1fe6): walk-forward dollars per $100, v2 weighting against v2.2. Writes results/P5.json once."""
import datetime as dt, json, math, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from recency import overnight, preholiday, tom, month_end   # noqa: E402


def tom_net(sym):
    xs = tom(sym); out = []; prev = None
    for d, r in xs:
        first = prev is None or (d - prev).days > 5
        out.append((d, r - (2.0 if first else 0.0))); prev = d
    return out


RULES = {"overnight QQQ": overnight("QQQ"), "overnight IWM": overnight("IWM"),
         "pre-holiday IWM": [(d, r - 2.0) for d, r in preholiday("IWM")],
         "turn of month SPY": tom_net("SPY"), "IEF month end": [(d, r - 2.0) for d, r in month_end("IEF")]}


def dd(x):
    x = np.asarray(x, float)
    return float(x.mean() / x.std(ddof=1)) if len(x) > 2 and x.std(ddof=1) > 0 else 0.0


def weights(Y):
    start = dt.date(Y, 1, 1); fwd0 = start - dt.timedelta(days=365); ten = start - dt.timedelta(days=3653)
    w2, w22 = {}, {}
    for k, xs in RULES.items():
        hist = [r for d, r in xs if d < start]
        ins = [r for d, r in xs if d < fwd0]; fw = [r for d, r in xs if fwd0 <= d < start]
        if len(ins) < 20:
            w2[k] = w22[k] = 0.0; continue
        dis, dfw, m = dd(ins), dd(fw), len(fw)
        dfull, d10 = dd(hist), dd([r for d, r in xs if ten <= d < start])
        frec = min(1.0, max(0.0, d10 / dfull)) if dfull > 0 else 0.0
        w2[k] = (30 * 0.31 * dis + m * dfw) / (30 + m) * frec
        n0 = max(30.0, 1 / (0.0558 * abs(dis)) ** 2) if dis else 30.0
        w22[k] = (n0 * 0.44 * dis + m * dfw) / (n0 + m)
    return w2, w22


def year_dollars(shares, Y, end=None):
    tot = 0.0
    for k, xs in RULES.items():
        s = shares.get(k, 0.0)
        if s:
            tot += s * 100 * sum(r for d, r in xs if d.year == Y and (end is None or d <= end)) / 1e4
    return tot


def split(w):
    pos = {k: max(0.0, v) for k, v in w.items()}; t = sum(pos.values())
    return {k: v / t for k, v in pos.items()} if t > 0 else {}


rows = []
for Y in range(2008, 2027):
    w2, w22 = weights(Y)
    end = dt.date(2026, 9, 30) if Y == 2026 else None
    s2, s22, se = split(w2), split(w22), {k: 0.2 for k in RULES}
    rows.append({"year": Y, "v2": year_dollars(s2, Y, end), "v22": year_dollars(s22, Y, end), "equal": year_dollars(se, Y, end),
                 "shares_v2": {k: round(v, 3) for k, v in s2.items()}, "shares_v22": {k: round(v, 3) for k, v in s22.items()}})
test = [r for r in rows if r["year"] <= 2025]
diff = np.array([r["v22"] - r["v2"] for r in test])
t = float(diff.mean() / (diff.std(ddof=1) / math.sqrt(len(diff))))
mean = lambda k: float(np.mean([r[k] for r in test]))
sharpe = lambda k: float(np.mean([r[k] for r in test]) / np.std([r[k] for r in test], ddof=1))
v = "ADOPT" if diff.mean() > 0 and t >= 2 else ("FORWARD" if diff.mean() > 0 else "REJECT")
out = {"test_years": [2008, 2025], "mean_dollars_per_100_per_year": {"v2": mean("v2"), "v22": mean("v22"), "equal": mean("equal")},
       "yearly_sharpe": {"v2": sharpe("v2"), "v22": sharpe("v22"), "equal": sharpe("equal")},
       "paired_diff_mean": float(diff.mean()), "paired_diff_t": t, "years_v22_ahead": int((diff > 0).sum()), "verdict": v, "years": rows,
       "scored_at": dt.datetime.now(dt.timezone.utc).isoformat(), "preregistration": "experimental/web2/PREREGISTRATION_P5.md @ 5fc1fe6"}
p = os.path.join(HERE, "results", "P5.json")
if not os.path.exists(p):
    json.dump(out, open(p, "w"), indent=1)
print({k: out[k] for k in ("mean_dollars_per_100_per_year", "yearly_sharpe", "paired_diff_mean", "paired_diff_t", "years_v22_ahead", "verdict")})
for r in rows:
    print(r["year"], f"v2 {r['v2']:+7.2f}  v2.2 {r['v22']:+7.2f}  equal {r['equal']:+7.2f}", r["shares_v22"])
