"""Batch 5 scorer (batch05.md)."""
import bisect, datetime as dt, gzip, json, math, os
from collections import defaultdict
import numpy as np
from lib import *   # noqa
from recency import load, ROOT   # noqa: E402
D = os.path.join(ROOT, "mandel/archive/data")


def rows_of(name):
    with gzip.open(os.path.join(D, name + ".jsonl.gz"), "rt") as f:
        for l in f:
            yield json.loads(l)


def welch(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    se = math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return float(a.mean() - b.mean()), float((a.mean() - b.mean()) / se)


out = [{"id": "4.2-note", "idea": "correction: 4.2 and 4.3 duplicate failed registry theories X-ef7cb82d and X-54b93ca1; parked, not funded",
        "stat": "see batch04.md correction", "p": None, "own_pass": False}]

# ---------- 5.1 ----------
mom = {x["value"]["day"]: x["value"]["Mom"] for x in rows_of("french-momentum-daily")}
mkt = {x["value"]["day"]: x["value"]["Mkt-RF"] + x["value"]["RF"] for x in rows_of("french-ff3-daily")}
mm, mk = defaultdict(lambda: 1.0), defaultdict(lambda: 1.0)
for d, v in mom.items():
    mm[d[:7]] *= 1 + v / 100
for d, v in mkt.items():
    mk[d[:7]] *= 1 + v / 100
months = sorted(set(mm) & set(mk)); bear, oth, rec = [], [], []
for i in range(24, len(months)):
    cum = np.prod([mk[m] for m in months[i - 24:i]]) - 1
    r = (mm[months[i]] - 1) * 100
    (bear if cum < 0 else oth).append(r); rec.append((months[i], cum < 0, r))
d51, t51 = welch(bear, oth)
late = [x for x in rec if x[0] >= "1990"]
dl, tl = welch([x[2] for x in late if x[1]], [x[2] for x in late if not x[1]])
out.append({"id": "5.1", "idea": "momentum returns lower after a negative 24-month market (Daniel-Moskowitz)",
            "stat": f"bear - other {d51:+.2f}% a month, t {t51:+.2f}, {len(bear)} bear / {len(oth)} other; 1990 on {dl:+.2f}% t {tl:+.2f} ({sum(1 for x in late if x[1])} bear)",
            "p": p_from_t(-t51), "own_pass": t51 <= -2})

# ---------- FX ----------
fx = defaultdict(dict)
for x in rows_of("fx-spot-g10"):
    v = x["value"]
    if v.get("usd_per_unit"):
        fx[dt.date.fromisoformat(v["day"])][v["ccy"]] = v["usd_per_unit"]
fxd = sorted(fx)


def usd_change(a, b):
    """mean log change in USD per unit across currencies quoted on both days (positive = dollar weaker)."""
    c = [math.log(fx[b][k] / fx[a][k]) for k in fx[a] if k in fx[b]]
    return float(np.mean(c)) * 1e4 if c else None


# 5.2
spy, efa = load("SPY"), load("EFA"); ef = {x[0]: x[3] for x in efa}
bym = defaultdict(list)
for i, x in enumerate(spy):
    bym[(x[0].year, x[0].month)].append(i)
ks = sorted(bym); S, Y = [], []
for j in range(1, len(ks) - 1):
    idx = bym[ks[j]]; prev = bym[ks[j - 1]][-1]
    if len(idx) < 8:
        continue
    d0, d4 = spy[prev][0], spy[idx[-5]][0]
    if d0 not in ef or d4 not in ef:
        continue
    s = (spy[idx[-5]][3] / spy[prev][3]) - (ef[d4] / ef[d0])
    fm = [d for d in fxd if (d.year, d.month) == ks[j]]
    a = max((d for d in fxd if d <= d4), default=None)
    if not fm or a is None or a >= fm[-1]:
        continue
    y = usd_change(a, fm[-1])
    if y is not None:
        S.append(s * 100); Y.append(y)
b52, t52 = ols_slope_t(Y, S)
out.append({"id": "5.2", "idea": "month-end FX hedge rebalancing: US over foreign stocks -> dollar weaker at month end",
            "stat": f"slope {b52:+.2f} bp of USD per 1% outperformance, t {t52:+.2f}, {len(S)} months", "p": p_from_t(t52), "own_pass": t52 >= 2})

# 5.3
amt = defaultdict(float)
for x in rows_of("treasury-auctions"):
    v = x["value"]
    if x["kind"] != "auction-result" or v.get("inflation_index_security") == "Yes":
        continue
    t = v["security_term"]
    if v["security_type"] in ("Note", "Bond") and t.startswith(("9-Year", "10-Year", "19-Year", "20-Year", "29-Year", "30-Year")):
        try:
            iss = dt.date.fromisoformat(v["issue_date"]); amt[(iss.year, iss.month)] += float(v["offering_amt"])
        except (TypeError, ValueError):
            pass
ief = load("IEF"); last = {}
for i in range(1, len(ief)):
    last[(ief[i][0].year, ief[i][0].month)] = (ief[i][3] / ief[i - 1][3] - 1) * 1e4
last.pop(max(last))
allm = sorted(amt); Z, R = [], []
for ym in sorted(last):
    prev = [amt[m] for m in allm if m < ym][-12:]
    if len(prev) == 12 and ym in amt:
        Z.append(amt[ym] / np.mean(prev) - 1); R.append(last[ym])
b53, t53 = ols_slope_t(R, Z)
out.append({"id": "5.3", "idea": "more long Treasury issuance -> stronger IEF month-end last session",
            "stat": f"slope {b53:+.1f} bp per +100% issuance, t {t53:+.2f}, {len(Z)} months", "p": p_from_t(t53), "own_pass": t53 >= 2})

# 5.4
fomc = set()
for x in rows_of("fomc-meetings"):
    v = x["value"]
    if v.get("scheduled") and not v.get("future"):
        fomc.add(dt.date.fromisoformat(v["decision_day"]))
ev, ot = [], []
for i in range(1, len(fxd)):
    c = usd_change(fxd[i - 1], fxd[i])
    if c is None:
        continue
    (ev if fxd[i] in fomc else ot).append(c)
d54, t54 = welch(ev, ot)
out.append({"id": "5.4", "idea": "dollar weakens in the 24 h before the FOMC statement (noon to noon)",
            "stat": f"FOMC - other {d54:+.1f} bp, t {t54:+.2f}, {len(ev)} meetings", "p": p_from_t(t54), "own_pass": t54 >= 2})

# 5.5
cpi = {dt.date.fromisoformat(x["value"]["day"]) for x in rows_of("macro-release-cpi")}
tlt = load("TLT"); ds = [x[0] for x in tlt]; pre, oth = [], []
pre_idx = {ds.index(d) - 1 for d in cpi if d in set(ds) and ds.index(d) >= 2}
for i in range(1, len(tlt)):
    (pre if i in pre_idx else oth).append((tlt[i][3] / tlt[i - 1][3] - 1) * 1e4)
d55, t55 = welch(pre, oth)
out.append({"id": "5.5", "idea": "TLT weaker the session before CPI",
            "stat": f"pre-CPI - other {d55:+.1f} bp, t {t55:+.2f}, {len(pre)} releases", "p": p_from_t(-t55), "own_pass": t55 <= -2})

for r in out:
    print(r["id"], r["stat"], "" if r["p"] is None else f"p {r['p']:.3f}", "PASS" if r["own_pass"] else "fail")
allr = record(5, out)
print("tests", allr["n_tests"], "BH rank", allr["bh_cutoff_rank"], "recommended", [t["id"] for t in allr["tests"] if t["recommend"]])
