"""Shared helpers for the fifty-idea program."""
import json, math, os, sys
from math import comb
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); WEB2 = os.path.join(os.path.dirname(HERE), "web2")
sys.path.insert(0, WEB2)
RES = os.path.join(HERE, "results.json")


def fisher_greater(a, b, c, d):
    """P(X >= a) for [[a, b], [c, d]]: group 1 has a events of a + b."""
    n1, n2, k = a + b, c + d, a + c
    if not n1 or not n2:
        return None
    return sum(comb(n1, x) * comb(n2, k - x) for x in range(a, min(n1, k) + 1)) / comb(n1 + n2, k)


def p_from_t(t):
    return 0.5 * math.erfc(t / math.sqrt(2))


def cluster_t(values, clusters):
    """mean and t with cluster-robust se (clusters summed)."""
    v = np.asarray(values, float); m = v.mean(); g = {}
    for x, c in zip(v, clusters):
        g[c] = g.get(c, 0.0) + (x - m)
    G = len(g); n = len(v)
    se = math.sqrt(sum(s * s for s in g.values()) * G / (G - 1)) / n if G > 1 else float("nan")
    return float(m), float(m / se) if se and se == se else float("nan"), G


def ols_slope_t(y, x):
    x = np.asarray(x, float); y = np.asarray(y, float); X = np.column_stack([np.ones_like(x), x])
    b = np.linalg.lstsq(X, y, rcond=None)[0]; e = y - X @ b
    XtXi = np.linalg.inv(X.T @ X); V = XtXi @ (X.T * (e ** 2)) @ X @ XtXi * len(y) / (len(y) - 2)   # HC1
    return float(b[1]), float(b[1] / math.sqrt(V[1, 1]))


def record(batch, rows):
    """Append this batch's rows (id, idea, stat, p, own_pass) and recompute BH across the program."""
    allr = json.load(open(RES)) if os.path.exists(RES) else {"tests": []}
    have = {t["id"] for t in allr["tests"]}
    for r in rows:
        if r["id"] not in have:
            r["batch"] = batch; r["own_pass"] = bool(r.get("own_pass"))
            if r.get("p") is not None:
                r["p"] = float(r["p"])
            allr["tests"].append(r)
    ps = [(t["id"], t["p"]) for t in allr["tests"] if t.get("p") is not None and not t.get("superseded_by")]
    ps.sort(key=lambda z: z[1]); n = len(ps); kmax = 0
    for i, (_, p) in enumerate(ps, 1):
        if p <= 0.10 * i / n:
            kmax = i
    surv = {pid for pid, _ in ps[:kmax]}
    for t in allr["tests"]:
        t["bh_survives"] = t["id"] in surv
        t["recommend"] = bool(t.get("own_pass") and t["bh_survives"])
    allr["n_tests"] = n; allr["bh_cutoff_rank"] = kmax
    json.dump(allr, open(RES, "w"), indent=1)
    return allr
