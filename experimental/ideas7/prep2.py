"""Program 7 batch 2: extra snapshot columns (sales, high, low, recent) at month ends. python3 prep2.py CSV_DIR"""
import csv, gzip, json, os, sys
from prep import slot, D, SRC
from batch08 import co
memo, out, sal, ok = {}, {}, {}, {}; keep = lambda s: ok[s] if s in ok else ok.setdefault(s, co(s))
H = None
for r in csv.reader(open(os.path.join(SRC, "eps_estimate.csv"))):
    if H is None:
        H = {k: i for i, k in enumerate(r)}; print(r); continue
    p = r[H["period"]]
    if p not in ("Current Year", "Current Quarter") or not r[H["consensus"]]:
        continue
    d = r[H["date"]]; m = memo[d] if d in memo else memo.setdefault(d, slot(d))
    if m is None:
        continue
    s = r[H["act_symbol"]]; k = (m, s, "Y" if p == "Current Year" else "Q"); o = out.get(k)
    if o is None or d > o[0]:
        f = lambda c: float(r[H[c]]) if r[H[c]] else None; out[k] = (d, f("consensus"), f("recent"), f("high"), f("low"))
H = None
for r in csv.reader(open(os.path.join(SRC, "sales_estimate.csv"))):
    if H is None:
        H = {k: i for i, k in enumerate(r)}; continue
    p = r[H["period"]]
    if p not in ("Current Year", "Next Year") or not r[H["consensus"]]:
        continue
    d = r[H["date"]]; m = memo[d] if d in memo else memo.setdefault(d, slot(d))
    if m is None:
        continue
    k = (m, r[H["act_symbol"]], p[0]); o = sal.get(k)
    if o is None or d > o[0]:
        sal[k] = (d, r[H["period_end_date"]], float(r[H["consensus"]]))
json.dump({"eps": [[*k, *v[1:]] for k, v in out.items() if keep(k[1])], "sales": [[*k, *v[1:]] for k, v in sal.items() if keep(k[1])]}, gzip.open(os.path.join(D, "month_ends2.json.gz"), "wt")); print("eps rows", len(out), "sales rows", len(sal))
