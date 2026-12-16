"""Program 2 batch 7 scorer (batch07.md)."""
import datetime as dt, math
import numpy as np
_b3 = open("batch03.py").read(); exec(_b3.split("# 3.1")[0])
rows = []
SECS = ("XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY")
sec = {}
for s in SECS:
    r = load(s); last = {}
    for x in r:
        last[(x[0].year, x[0].month)] = x[3]
    ks = sorted(last)
    for i in range(1, len(ks) - 1):
        sec.setdefault(ks[i], {})[s] = last[ks[i]] / last[ks[i - 1]] - 1
ks = sorted(sec); spread = {}
for j in range(12, len(ks)):
    names = [n for n in sec[ks[j]] if all(n in sec[ks[i]] for i in range(j - 12, j - 1))]
    if len(names) >= 6:
        past = {n: np.prod([1 + sec[ks[i]][n] for i in range(j - 12, j - 1)]) for n in names}
        o = sorted(names, key=lambda n: past[n])
        spread[ks[j]] = (np.mean([sec[ks[j]][n] for n in o[-3:]]) - np.mean([sec[ks[j]][n] for n in o[:3]])) * 100
prev = lambda ym: (ym[0] - (ym[1] == 1), (ym[1] - 2) % 12 + 1)


def split_test(rid, label, flag, y0):
    hi = [v for k, v in spread.items() if k[0] >= y0 and flag.get(prev(k)) is True]
    lo = [v for k, v in spread.items() if k[0] >= y0 and flag.get(prev(k)) is False]
    m, t = welch(hi, lo)
    rows.append({"id": rid, "idea": label, "stat": f"high - low {m:+.2f}% a month, t {t:+.2f}, {len(hi)} / {len(lo)}", "p": p_from_t(t), "own_pass": t >= 2})


# 7.1 DSPX at month end vs trailing 12-month median of month-end values
ds = {}
for x in rows_of("cboe-DSPX-history"):
    d = dt.date.fromisoformat(x["value"]["day"]); ds[(d.year, d.month)] = x["value"]["close"]
dk = sorted(ds); f71 = {}
for i in range(12, len(dk)):
    f71[dk[i]] = ds[dk[i]] > np.median([ds[dk[j]] for j in range(i - 12, i)])
split_test("7.1", "sector momentum after high implied dispersion (DSPX above 12-month median)", f71, 2015)
# 7.2 realised cross-sectional sd
cs = {k: float(np.std(list(v.values()), ddof=1)) for k, v in sec.items() if len(v) >= 6}
ck = sorted(cs); f72 = {}
for i in range(36, len(ck)):
    f72[ck[i]] = cs[ck[i]] > np.median([cs[ck[j]] for j in range(i - 36, i)])
split_test("7.2", "sector momentum after high realised sector dispersion", f72, 2002)
# 7.3 / 7.4 CPI days
cpi = {dt.date.fromisoformat(x["value"]["day"]) for x in rows_of("macro-release-cpi")}
for rid, sym, y0 in (("7.3", "BTC-USD", 2015), ("7.4", "GLD", 2005)):
    r = load(sym); ev, ot = [], []
    for i in range(1, len(r)):
        if r[i][0].year < y0:
            continue
        v = (r[i][3] / r[i - 1][3] - 1) * 1e4
        (ev if r[i][0] in cpi else ot).append(v)
    m, t = welch(ev, ot)
    rows.append({"id": rid, "idea": f"{sym} drift on CPI release days", "stat": f"CPI - other {m:+.1f} bp, t {t:+.2f}, {len(ev)} days", "p": p_from_t(t), "own_pass": t >= 2})
# 7.5 USO Wednesdays
r = load("USO"); ev, ot = [], []
for i in range(1, len(r)):
    if r[i][0].year < 2006 or r[i][0].weekday() > 4:
        continue
    v = (r[i][3] / r[i - 1][3] - 1) * 1e4
    (ev if r[i][0].weekday() == 2 else ot).append(v)
m, t = welch(ev, ot)
rows.append({"id": "7.5", "idea": "USO on Wednesdays (EIA report)", "stat": f"Wed - other {m:+.1f} bp, t {t:+.2f}, {len(ev)} days", "p": p_from_t(t), "own_pass": t >= 2})
for r_ in rows:
    print(r_["id"], r_["stat"], f"p {r_['p']:.3f}", "PASS" if r_["own_pass"] else "fail")
a = record(7, rows)
print("program 2 tests", a["n_tests"], "BH rank", a["bh_cutoff_rank"], "| joint", a["joint_n"], a["joint_cutoff_rank"], "| recommended", [t["id"] for t in a["tests"] if t["recommend"]])
