"""Program 2 batch 5 scorer (batch05.md)."""
import datetime as dt
import numpy as np
_b3 = open("batch03.py").read(); exec(_b3.split("# 3.1")[0]); exec(_b3[_b3.index("def monthly_last"):_b3.index("d10, d2, r10")])
FS = set(FOMC); rows = []


def day_test(series, y0, y1, rid, label, sign):
    ev = [v for d, v in series.items() if y0 <= d.year <= y1 and d in FS]
    ot = [v for d, v in series.items() if y0 <= d.year <= y1 and d not in FS]
    m, t = welch(ev, ot)
    rows.append({"id": rid, "idea": label, "stat": f"FOMC - other {m:+.1f} bp, t {t:+.2f}, {len(ev)} meetings", "p": p_from_t(sign * t), "own_pass": sign * t >= 2})


ind = {}
for x in rows_of("french-industry49-daily"):
    v = x["value"]; ind[dt.date.fromisoformat(v["day"])] = v
ok = lambda v, ks: all(v.get(k) is not None and v[k] > -99 for k in ks)
tech = {d: (np.mean([v["Hardw"], v["Chips"]]) - v["Util"]) * 100 for d, v in ind.items() if ok(v, ("Hardw", "Chips", "Util"))}
cyc = ("Rtail", "Autos", "Meals", "Fun"); dfn = ("Food", "Hshld", "Beer", "Smoke")
disc = {d: (np.mean([v[k] for k in cyc]) - np.mean([v[k] for k in dfn])) * 100 for d, v in ind.items() if ok(v, cyc + dfn)}
day_test(tech, 1994, 1998, "5.1", "fresh era 1994-98: tech (Hardw, Chips) minus utilities on FOMC days", 1)
day_test(disc, 1994, 1998, "5.2", "fresh era 1994-98: discretionary minus staples industries on FOMC days", 1)
bab = {dt.date.fromisoformat(x["value"]["day"]): x["value"]["bab_usa"] * 1e4 for x in rows_of("aqr-bab-daily") if x["value"].get("bab_usa") is not None}
day_test(bab, 1994, 2026, "5.3", "BAB on FOMC days (lower)", -1)
mom = {dt.date.fromisoformat(x["value"]["day"]): x["value"]["Mom"] * 100 for x in rows_of("french-momentum-daily")}
day_test(mom, 1994, 2026, "5.4", "momentum factor on FOMC days (lower)", -1)
d10, r10 = monthly_last("fred-DGS10"), monthly_last("fred-DFII10")
be = {k: d10[k] - r10[k] for k in d10 if k in r10}; cl = rel("CL-F", "SPY")
ks = sorted(be); X, Y = [], []
for i in range(1, len(ks)):
    m0, m1 = ks[i - 1], ks[i]; nxt = (m1[0] + (m1[1] == 12), m1[1] % 12 + 1)
    if (2003, 1) <= m1 <= (2005, 12) and nxt in cl:
        X.append(be[m1] - be[m0]); Y.append(cl[nxt] * 100)
b, t = ols_slope_t(Y, X)
rows.append({"id": "5.5", "idea": "fresh window 2003-05: breakeven rise leads oil futures minus SPY next month", "stat": f"slope {b:+.2f}% per 1 pt, t {t:+.2f}, {len(X)} months",
             "p": p_from_t(t), "own_pass": t >= 2})
for r in rows:
    print(r["id"], r["stat"], f"p {r['p']:.3f}", "PASS" if r["own_pass"] else "fail")
a = record(5, rows)
print("program 2 tests", a["n_tests"], "BH rank", a["bh_cutoff_rank"], "| joint", a["joint_n"], a["joint_cutoff_rank"], "| recommended", [t["id"] for t in a["tests"] if t["recommend"]])
