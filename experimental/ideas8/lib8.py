"""Program 5 helpers: stats from program 1; record() keeps program 8 BH family and a joint BH with programs 1-7."""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); EXP = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(EXP, "ideas")); sys.path.insert(0, os.path.join(EXP, "web2"))
from lib import p_from_t, cluster_t, ols_slope_t   # noqa: F401
import numpy as np
RES = os.path.join(HERE, "results.json")


def welch(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    se = math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return float(a.mean() - b.mean()), float((a.mean() - b.mean()) / se)


def bh(ps, q=0.10):
    ps = sorted(ps, key=lambda z: z[1]); n = len(ps); k = 0
    for i, (_, p) in enumerate(ps, 1):
        if p <= q * i / n:
            k = i
    return {pid for pid, _ in ps[:k]}, k, n


def record(batch, rows):
    for r in rows:
        assert r.get("p") is None or (r["p"] == r["p"]), r          # finite p
        assert "nan" not in json.dumps(r).lower(), r                # no empty groups
    allr = json.load(open(RES)) if os.path.exists(RES) else {"tests": []}
    have = {t["id"] for t in allr["tests"]}
    for r in rows:
        if r["id"] not in have:
            r["batch"] = batch; r["own_pass"] = bool(r.get("own_pass"))
            allr["tests"].append(r)
    live = lambda ts: [(t["id"], t["p"]) for t in ts if t.get("p") is not None and not t.get("superseded_by")]
    own, k, n = bh(live(allr["tests"]))
    prev = []
    for tag, f in (("P1:", os.path.join(EXP, "ideas", "results.json")), ("P2:", os.path.join(EXP, "ideas2", "results.json")), ("P3:", os.path.join(EXP, "ideas3", "results.json")), ("P4:", os.path.join(EXP, "ideas4", "results.json")), ("P5:", os.path.join(EXP, "ideas5", "results.json")), ("P6:", os.path.join(EXP, "ideas6", "results.json")), ("P7:", os.path.join(EXP, "ideas7", "results.json"))):
        prev += [(tag + i, p) for i, p in live(json.load(open(f))["tests"])]
    joint, kj, nj = bh(live(allr["tests"]) + prev)
    for t in allr["tests"]:
        t["bh_survives"] = t["id"] in own; t["bh_joint_survives"] = t["id"] in joint
        t["recommend"] = bool(t.get("own_pass") and t["bh_survives"])
    allr.update({"n_tests": n, "bh_cutoff_rank": k, "joint_n": nj, "joint_cutoff_rank": kj})
    json.dump(allr, open(RES, "w"), indent=1)
    return allr
