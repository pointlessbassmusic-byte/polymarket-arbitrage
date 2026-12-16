"""Program 2 helpers: reuse program 1's stats; record() keeps program 2's own BH family and a joint BH with program 1."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); P1 = os.path.join(os.path.dirname(HERE), "ideas")
sys.path.insert(0, P1)
from lib import fisher_greater, p_from_t, cluster_t, ols_slope_t, WEB2   # noqa: F401
sys.path.insert(0, WEB2)
RES = os.path.join(HERE, "results.json")


def bh(ps, q=0.10):
    ps = sorted(ps, key=lambda z: z[1]); n = len(ps); k = 0
    for i, (_, p) in enumerate(ps, 1):
        if p <= q * i / n:
            k = i
    return {pid for pid, _ in ps[:k]}, k, n


def record(batch, rows):
    allr = json.load(open(RES)) if os.path.exists(RES) else {"tests": []}
    have = {t["id"] for t in allr["tests"]}
    for r in rows:
        if r["id"] not in have:
            r["batch"] = batch; r["own_pass"] = bool(r.get("own_pass"))
            if r.get("p") is not None:
                r["p"] = float(r["p"])
            allr["tests"].append(r)
    live = lambda ts: [(t["id"], t["p"]) for t in ts if t.get("p") is not None and not t.get("superseded_by")]
    own, k, n = bh(live(allr["tests"]))
    p1 = json.load(open(os.path.join(P1, "results.json")))["tests"]
    joint, kj, nj = bh(live(allr["tests"]) + [("P1:" + i, p) for i, p in live(p1)])
    for t in allr["tests"]:
        t["bh_survives"] = t["id"] in own; t["bh_joint_survives"] = t["id"] in joint
        t["recommend"] = bool(t.get("own_pass") and t["bh_survives"])
    allr.update({"n_tests": n, "bh_cutoff_rank": k, "joint_n": nj, "joint_cutoff_rank": kj})
    json.dump(allr, open(RES, "w"), indent=1)
    return allr
