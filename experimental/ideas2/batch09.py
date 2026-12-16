"""Program 2 batch 9 scorer (batch09.md)."""
import datetime as dt, math
from collections import defaultdict
import numpy as np
exec(open("batch01.py").read().split("FOMC = sorted")[0])
from recency import preholiday   # noqa: E402
SECS = ("XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY")
rows = []


def on_minus_day(sym, y0):
    r = load(sym); out = {}
    for i in range(1, len(r)):
        d, o, c, a = r[i]; _, o0, c0, a0 = r[i - 1]
        if d.year < y0 or o <= 0:
            continue
        f = (a / c) / (a0 / c0)
        out[d] = ((o / c0 * f - 1) - (c / o - 1)) * 1e4
    return out


def tstat(x):
    x = np.asarray(x, float); return float(x.mean()), float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))), len(x)


# 9.1
per = defaultdict(list)
for s in SECS:
    for d, v in on_minus_day(s, 2000).items():
        per[d].append(v)
m, t, n = tstat([np.mean(v) for v in per.values()])
rows.append({"id": "9.1", "idea": "overnight minus intraday on sector SPDRs (variation of T-549)", "stat": f"{m:+.2f} bp a day, t {t:+.2f}, {n} days", "p": p_from_t(t), "own_pass": t >= 2})
# 9.2
mon = defaultdict(list)
for s in SECS:
    r = load(s); last = {}
    for x in r:
        last[(x[0].year, x[0].month)] = x[3]
    ks = sorted(last)
    for i in range(1, len(ks) - 1):
        mon[ks[i]].append(last[ks[i]] / last[ks[i - 1]] - 1)
win = [np.mean(v) * 100 for k, v in mon.items() if k[1] in (11, 12, 1, 2, 3, 4)]; summ = [np.mean(v) * 100 for k, v in mon.items() if k[1] in (5, 6, 7, 8, 9, 10)]
m, t = welch(win, summ)
rows.append({"id": "9.2", "idea": "Halloween on sector SPDRs (variation of T-548)", "stat": f"Nov-Apr minus May-Oct {m:+.2f}% a month, t {t:+.2f}, {len(win)} / {len(summ)}", "p": p_from_t(t), "own_pass": t >= 2})
# 9.3
pre = set(); allv = defaultdict(list)
for s in SECS:
    pre |= {d for d, _ in preholiday(s)}
    r = load(s)
    for i in range(1, len(r)):
        allv[r[i][0]].append((r[i][3] / r[i - 1][3] - 1) * 1e4)
dm = {d: np.mean(v) for d, v in allv.items() if d.year >= 1999}
m, t = welch([v for d, v in dm.items() if d in pre], [v for d, v in dm.items() if d not in pre])
rows.append({"id": "9.3", "idea": "pre-holiday on sector SPDRs (variation of T-349)", "stat": f"pre-holiday - other {m:+.1f} bp, t {t:+.2f}, {sum(1 for d in dm if d in pre)} days", "p": p_from_t(t), "own_pass": t >= 2})
# 9.4
efa = load("EFA"); agg = {x[0]: x[3] for x in load("AGG")}
by = defaultdict(list)
for i, x in enumerate(efa):
    by[(x[0].year, x[0].month)].append(i)
sig, oth = [], []
ks = sorted(by)
for j in range(1, len(ks) - 1):
    idx = by[ks[j]]; p0 = by[ks[j - 1]][-1]
    if len(idx) < 6 or ks[j][0] < 2004:
        continue
    t3 = idx[-4]; d0, d3 = efa[p0][0], efa[t3][0]
    if d0 not in agg or d3 not in agg:
        continue
    lead = (efa[t3][3] / efa[p0][3] - 1) - (agg[d3] / agg[d0] - 1)
    last2 = (efa[idx[-1]][3] / efa[idx[-3]][3] - 1) * 1e4
    (sig if lead > 0.02 else oth).append(last2)
m, t = welch(sig, oth)
rows.append({"id": "9.4", "idea": "month-end rebalancing EFA vs AGG (variation of T-345)", "stat": f"signal - other {m:+.1f} bp, t {t:+.2f}, {len(sig)} / {len(oth)}", "p": p_from_t(-t), "own_pass": t <= -2})
# 9.5
m, t, n = tstat(list(on_minus_day("GLD", 2005).values()))
rows.append({"id": "9.5", "idea": "overnight minus intraday on GLD (variation of T-549)", "stat": f"{m:+.2f} bp a day, t {t:+.2f}, {n} days", "p": p_from_t(t), "own_pass": t >= 2})
for r in rows:
    assert r["p"] == r["p"] and "nan" not in r["stat"], r
    print(r["id"], r["stat"], f"p {r['p']:.3f}", "PASS" if r["own_pass"] else "fail")
a = record(9, rows)
print("program 2 tests", a["n_tests"], "BH rank", a["bh_cutoff_rank"], "| joint", a["joint_n"], a["joint_cutoff_rank"], "| recommended", [t["id"] for t in a["tests"] if t["recommend"]])
