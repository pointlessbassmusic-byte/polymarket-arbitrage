"""Program 2 batch 4 scorer (batch04.md)."""
import sys
import numpy as np
src = open("batch03.py").read(); exec(src.split("# 3.1")[0]); exec(src[src.index("def monthly_last"):src.index("d10, d2, r10")])
rows = []
d10, r10 = monthly_last("fred-DGS10"), monthly_last("fred-DFII10")
be = {k: d10[k] - r10[k] for k in d10 if k in r10}
lead(be, rel("USO", "SPY"), 2006, "4.1", "breakeven rise leads USO minus SPY next month")
lead(be, rel("XLE", "SPY"), 2003, "4.2", "breakeven rise leads XLE minus SPY next month")
lead(be, rel("GLD", "SPY"), 2005, "4.3", "breakeven rise leads GLD minus SPY next month")
sys.argv = sys.argv[:1] + ["none"]
import kalshi_cb as K   # noqa: E402
import kalshi_macro as KM   # noqa: E402
from p2_kalshi import bars   # noqa: E402
sys.path.insert(0, P1)
from overlooked import beta_ppf   # noqa: E402
r44, c44, r45 = [], [], []
for k, e in KM.events().items():
    T = e["D"] - 24 * 3600; last = {}
    for t, a, b, m in bars(e):
        if t <= T and a is not None and b is not None:
            last[m["ticker"]] = (a, b, m)
    if e["series"] in ("KXCPI", "KXCPICORE"):
        for a, b, m in last.values():
            mid = (a + b) / 2
            if 0.05 <= mid <= 0.20 and a - b < 0.05:
                na = 1 - b
                r44.append((1.0 if m["result"] == "no" else 0.0) / (na + K.fee(na)) - 1); c44.append(k)
    elif e["series"] == "PAYROLLS" and last:
        a, b, m = max(last.values(), key=lambda z: (z[0] + z[1]) / 2)
        if 0.60 <= (a + b) / 2 <= 0.90 and a - b < 0.05:
            r45.append((1.0 if m["result"] == "yes" else 0.0) / (a + K.fee(a)) - 1)
for rid, r, c, lab in (("4.4", r44, c44, "Kalshi CPI longshots (mid 0.05-0.20 at D-24h, book gate): buy NO"),
                       ("4.5", r45, list(range(len(r45))), "Kalshi payroll favourite (mid 0.60-0.90 at D-24h, book gate): buy YES")):
    L = sum(1 for v in r if v < 0)
    if len(r) < 3:
        rows.append({"id": rid, "idea": lab, "stat": f"{len(r)} buys", "p": None, "own_pass": False}); continue
    m, t, G = cluster_t(r, c)
    rows.append({"id": rid, "idea": lab, "stat": f"return {m*100:+.2f}% per $, t {t:+.2f}, {len(r)} buys / {G} clusters, {L} losses",
                 "p": p_from_t(t) if L else None, "own_pass": (t >= 2) if L else False})
for r in rows:
    print(r["id"], r["stat"], "" if r["p"] is None else f"p {r['p']:.3f}", "PASS" if r["own_pass"] else "fail")
a = record(4, rows)
print("program 2 tests", a["n_tests"], "BH rank", a["bh_cutoff_rank"], "| joint", a["joint_n"], a["joint_cutoff_rank"], "| recommended", [t["id"] for t in a["tests"] if t["recommend"]])
