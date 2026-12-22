"""Robustness check of test 6.1 after a peer replication (optionsdesk OD-014, 2026-12-22). Reads only; records nothing.
Compares the registered estimator (cluster-robust t on the trade mean) with stricter ones."""
import os, numpy as np
MY = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(MY, "batch06.py")).read().split("\na, sk = run(")[0]
ns = {"__file__": os.path.join(MY, "batch06.py")}; exec(src, ns)
a, _ = ns["run"](30, 21, 45, 0.05, 0.10)
def show(tag, rows):
    r = np.array([z["ret"] for z in rows]); cl = [(z["e"].year, z["e"].month) for z in rows]
    m, t, g = ns["cluster_t"](list(r), cl)
    cm = {}
    for v, c in zip(r, cl): cm.setdefault(c, []).append(v)
    means = np.array([np.mean(v) for v in cm.values()]); tm = means.mean() / (means.std(ddof=1) / len(means) ** .5)
    # by entry month too (overlap runs across expiry months)
    qm = {}
    for z in rows: qm.setdefault((z["q"].year, z["q"].month), []).append(z["ret"])
    q = np.array([np.mean(v) for v in qm.values()]); tq = q.mean() / (q.std(ddof=1) / len(q) ** .5)
    # quarter clusters
    m2, t2, g2 = ns["cluster_t"](list(r), [(z["e"].year, (z["e"].month - 1) // 3) for z in rows])
    print(f"{tag}: n {len(r)} mean {r.mean():+.4f} | registered cluster t {t:.2f} ({g} clusters) | expiry-month means {means.mean():+.4f} t {tm:.2f} | entry-month means t {tq:.2f} | quarter clusters t {t2:.2f} ({g2}) | losses<-0.5: {(r<-0.5).sum()} full losses {(r<=-0.99).sum()}")
show("all", a); show("2019-22", [z for z in a if z["e"].year < 2023]); show("2023-26", [z for z in a if z["e"].year >= 2023])
