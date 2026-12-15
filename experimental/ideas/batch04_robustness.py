"""Batch 4 robustness (description only, written after scoring; does not change any verdict or enter BH)."""
import sys, gzip, json, os, bisect, datetime as dt
from collections import defaultdict
import numpy as np
from lib import cluster_t
from recency import load, ROOT
out = {}
A = {"10": {}, "30": {}}
for l in gzip.open(os.path.join(ROOT, "mandel/archive/data/treasury-auctions.jsonl.gz"), "rt"):
    x = json.loads(l)
    if x["kind"] != "auction-result" or x["value"].get("inflation_index_security") == "Yes":
        continue
    v = x["value"]; t = v["security_term"]
    fam = "10" if v["security_type"] == "Note" and t.startswith(("9-Year", "10-Year")) else "30" if v["security_type"] == "Bond" and t.startswith(("29-Year", "30-Year")) else None
    if fam:
        A[fam][dt.date.fromisoformat(v["auction_date"])] = 1
for sym, fam in (("IEF", "10"), ("TLT", "30")):
    r = load(sym); ds = [x[0] for x in r]; o = []
    for d in sorted(A[fam]):
        i = bisect.bisect_left(ds, d)
        if i >= len(ds) or ds[i] != d or i < 5 or i + 5 >= len(ds):
            continue
        p = lambda j: r[j][3]
        o.append((d, (p(i + 3) / p(i - 1) - 1) * 1e4 - (p(i - 1) / p(i - 5) - 1) * 1e4, (p(i + 3) / p(i - 1) - 1) * 1e4))
    for lab, s in (("all", o), ("2002-2013", [x for x in o if x[0].year < 2014]), ("2014-2026", [x for x in o if x[0].year >= 2014])):
        m, t, G = cluster_t([x[1] for x in s], [(x[0].year, x[0].month) for x in s])
        m2, t2, _ = cluster_t([x[2] for x in s], [(x[0].year, x[0].month) for x in s])
        out[f"{sym} nominal only, {lab}"] = {"n": len(s), "post_minus_pre_bp": m, "t_month_cluster": t, "post_only_bp": m2, "post_only_t": t2}
for sym in ("TLT", "AGG", "MBB"):
    r = load(sym); last = {}
    for i in range(1, len(r)):
        last[(r[i][0].year, r[i][0].month)] = (r[i][3] / r[i - 1][3] - 1) * 1e4
    last.pop(max(last))
    for lab, f in (("all", lambda y: True), ("to 2013", lambda y: y < 2014), ("2014 on", lambda y: y >= 2014)):
        q = [v for k, v in last.items() if k[1] % 3 == 0 and f(k[0])]; ot = [v for k, v in last.items() if k[1] % 3 and f(k[0])]
        se = (np.var(q, ddof=1) / len(q) + np.var(ot, ddof=1) / len(ot)) ** .5
        out[f"4.1 {sym} {lab}"] = {"diff_bp": float(np.mean(q) - np.mean(ot)), "t": float((np.mean(q) - np.mean(ot)) / se), "n_q": len(q)}
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "batch04_robustness.json"), "w"), indent=1)
for k, v in out.items():
    print(k, {a: round(b, 2) if isinstance(b, float) else b for a, b in v.items()})
