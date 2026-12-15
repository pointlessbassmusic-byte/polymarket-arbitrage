"""P4 (PREREGISTRATION_P4.md): family discount against one global discount. Writes results/P4.json once."""
import json, math, os, sys, datetime as dt
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import p3   # noqa: E402

rng = np.random.default_rng(p3.SEED)
rows = []
for f, name, pairs in p3.instances():
    s1, s2, s3 = p3.thirds(pairs)
    d1, n1 = p3.dstat(s1); d2, n2 = p3.dstat(s2); dis, nis = p3.dstat(s1 + s2); d3, n3 = p3.dstat(s3)
    rows.append(dict(family=f, d1=d1, n1=n1, d2=d2, n2=n2, d_is=dis, n_is=nis, d3=d3, w=n3, t1=d1 * math.sqrt(n1), t_is=dis * math.sqrt(nis)))
est = [r for r in rows if r["t1"] >= 2]
s = np.array([r["d1"] for r in est]); o = np.array([r["d2"] for r in est]); n = np.array([r["n2"] for r in est], float)
kg = min(1.0, max(0.0, float((n * s * o).sum() / (n * s * s).sum())))
P3 = json.load(open(os.path.join(HERE, "results", "P3.json")))["T123"]["families"]
sel = [r for r in rows if r["t_is"] >= 2]
for r in sel:
    r["p_fam"] = P3[r["family"]]["k"] * r["d_is"]; r["p_glob"] = kg * r["d_is"]
a = p3.wmse([r["p_fam"] for r in sel], [r["d3"] for r in sel], [r["w"] for r in sel])
b = p3.wmse([r["p_glob"] for r in sel], [r["d3"] for r in sel], [r["w"] for r in sel])
p95 = p3.boot_ratio(sel, "p_fam", "p_glob", rng)
out = {"k_global": kg, "k_family": {k: v["k"] for k, v in P3.items()}, "mse_family": a, "mse_single": b, "ratio": a / b, "ratio_p95": p95,
       "verdict": p3.verdict(a / b, p95), "n_selected": len(sel), "scored_at": dt.datetime.now(dt.timezone.utc).isoformat(),
       "preregistration": "experimental/web2/PREREGISTRATION_P4.md"}
p = os.path.join(HERE, "results", "P4.json")
if not os.path.exists(p):
    json.dump(out, open(p, "w"), indent=1)
print(out)
