"""CS-013: all-same frequency of three and four coins against a normal copula built from fit-date pairwise correlations."""
import collections, itertools, json, math, os, sys
import numpy as np
from statistics import NormalDist
sys.path.insert(0, os.path.dirname(__file__))
from fees import pmus_combo_taker
D = os.path.join(os.path.dirname(__file__), "..", "data", "cs002"); C = ["btc", "eth", "sol", "xrp"]
def load(tag):
    w = collections.defaultdict(dict)
    for l in open(os.path.join(D, f"results_{tag}.jsonl")):
        r = json.loads(l); c = r["slug"].split("-")[0]
        if c in C and r["status"] == "MARKET_STATUS_RESOLVED" and r["outcomePrices"]: w[r["start"]][c] = json.loads(r["outcomePrices"])[0] == "1"
    return [(s[:10], [v[c] for c in C]) for s, v in sorted(w.items()) if len(v) == 4]
def params(rows):
    X = np.array([r[1] for r in rows], float); up = X.mean(0); R = np.eye(4)
    for i, j in itertools.combinations(range(4), 2):
        R[i, j] = R[j, i] = math.cos(math.pi * (1 - (X[:, i] == X[:, j]).mean()))
    return up, R
def predict(up, R, idx):
    rng = np.random.default_rng(13); L = np.linalg.cholesky(R[np.ix_(idx, idx)]); z = rng.standard_normal((4_000_000, len(idx))) @ L.T
    th = np.array([NormalDist().inv_cdf(up[i]) for i in idx]); u = z < th
    return u.all(1).mean(), (~u).all(1).mean()
def ct(rows, y, pred):
    n = len(y); m = y.mean() - pred; g = collections.defaultdict(float)
    for (d, _), v in zip(rows, y): g[d] += v - y.mean()
    G = len(g); se = math.sqrt(sum(v * v for v in g.values()) * G / (G - 1)) / n
    return y.mean(), m, m / se
fit, hold = load("fit"), load("holdout"); pf, ph = params(fit), params(hold)
for tag, rows in (("fit", fit), ("holdout", hold)):
    X = np.array([r[1] for r in rows], bool); print(f"## {tag}: {len(rows)} windows with all four coins resolved")
    for idx in [(0, 1, 2, 3)] + list(itertools.combinations(range(4), 3)):
        nm = "+".join(C[i].upper() for i in idx); pu, pd = predict(*pf, list(idx)); S = X[:, idx]
        yu, yd = S.all(1).astype(float), (~S).all(1).astype(float); f, e, t = ct(rows, yu + yd, pu + pd)
        line = f"{nm}: all the same way {f:.4f}, predicted from fit-date pairs {pu+pd:.4f}, excess {e:+.4f} (day-clustered t {t:+.1f}); all Up {yu.mean():.4f} against {pu:.4f}; all Down {yd.mean():.4f} against {pd:.4f}"
        if tag == "holdout":
            qu, qd = predict(*ph, list(idx)); line += f"; predicted from hold-out pairs {qu+qd:.4f}"
        print(line)
        if len(idx) == 4:
            for lab, y, p in (("all Up", yu, pu), ("all Down", yd, pd)):
                for th, reb, nm2 in ((0.11, 1, "app fee"), (0.0695, 1, "API fee"), (0.0695, 0.3, "API fee with rebate")):
                    c = p + reb * pmus_combo_taker(p, th); print(f"   buyer of {lab} at the pairwise price {p:.3f}, {nm2}: return per dollar {100*(y.mean()-c)/c:+.1f}%")
    print()
