"""Program 2 batch 6 scorer (batch06.md)."""
import datetime as dt
import numpy as np
exec(open("batch01.py").read().split("rows = []")[0])
FS = set(FOMC); rows = []
rel_days = {dt.date.fromisoformat(x["value"]["day"]) for f in ("macro-release-cpi", "macro-release-employment-situation") for x in rows_of(f)}
gdp = {dt.date.fromisoformat(x["value"]["day"]) for x in rows_of("macro-release-gdp")}


def add(rid, label, a, b, sign=1):
    m, t = welch(a, b)
    rows.append({"id": rid, "idea": label, "stat": f"difference {m:+.1f} bp, t {t:+.2f}, {len(a)} / {len(b)}", "p": p_from_t(sign * t), "own_pass": sign * t >= 2})


# 6.1
def presser(d):
    return d.month in ((1, 4, 6, 11) if d.year <= 2012 else (3, 6, 9, 12))
m = [f for f in FOMC if 2011 <= f.year <= 2018 and f in basket]
add("6.1", "basket on press-conference FOMC meetings minus statement-only, 2011-2018", [basket[f] for f in m if presser(f)], [basket[f] for f in m if not presser(f)])
# 6.2
def excess(y0, y1):
    oth = np.mean([v for d, v in basket.items() if y0 <= d.year <= y1 and d not in FS])
    return [basket[f] - oth for f in FOMC if y0 <= f.year <= y1 and f in basket]
add("6.2", "basket FOMC-day excess, 2011-2026 minus 1999-2010", excess(2011, 2026), excess(1999, 2010))
# 6.3
quiet = [v for d, v in basket.items() if d not in FS and d not in rel_days and d not in gdp]
add("6.3", "basket on GDP release days (no FOMC) vs no-event days", [basket[d] for d in gdp if d in basket and d not in FS], quiet)
# 6.4
rmw = {dt.date.fromisoformat(x["value"]["day"]): x["value"]["RMW"] * 100 for x in rows_of("french-ff5-daily") if x["value"]["day"] >= "1994"}
add("6.4", "RMW on FOMC days (lower)", [v for d, v in rmw.items() if d in FS], [v for d, v in rmw.items() if d not in FS], sign=-1)
# 6.5
xy = {d: v for d, v in pair("XLY", "XLP").items() if d.year >= 1999}
add("6.5", "XLY minus XLP on CPI and payroll days (no FOMC) vs no-event days", [v for d, v in xy.items() if d in rel_days and d not in FS],
    [v for d, v in xy.items() if d not in rel_days and d not in FS and d not in gdp])
for r in rows:
    print(r["id"], r["stat"], f"p {r['p']:.3f}", "PASS" if r["own_pass"] else "fail")
a = record(6, rows)
print("program 2 tests", a["n_tests"], "BH rank", a["bh_cutoff_rank"], "| joint", a["joint_n"], a["joint_cutoff_rank"], "| recommended", [t["id"] for t in a["tests"] if t["recommend"]])
