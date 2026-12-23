"""P7 (PREREGISTRATION_P7.md): between-rule spread as a cap on the prior's strength. Writes results/P7.json once."""
import datetime as dt, json, math, os
import numpy as np
from p3 import instances, thirds, dstat, wmse
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "results", "P7.json")


def fit(R):
    s, o, n, n1 = (np.array([r[k] for r in R], float) for k in ("d1", "d2", "n2", "n1"))
    k = float((n * s * o).sum() / (n * s * s).sum()); se = float(1 / math.sqrt((n * s * s).sum()))
    raw = float((n * ((o - k * s) ** 2 - 1 / n)).sum() / n.sum())
    return k, se, max(0.0, raw), raw


def main():
    assert not os.path.exists(OUT), "scored once"
    R = []
    for f, name, pairs in instances():
        s1, s2, s3 = thirds(pairs); d1, n1 = dstat(s1); d2, n2 = dstat(s2); d, n = dstat(s1 + s2)
        R.append({"name": name, "group": name if f != "calendar" else name.rsplit(" ", 1)[0], "d1": d1, "n1": n1, "d2": d2, "n2": n2, "d": d, "n": n, "s3": s3})
    est = [r for r in R if r["d1"] * math.sqrt(r["n1"]) >= 2]; sel = [r for r in R if r["d"] * math.sqrt(r["n"]) >= 2]
    k, se, tau2, raw = fit(est)
    n0_old = lambda d: max(30.0, 1 / (se * abs(d)) ** 2); n0_new = lambda d: 1 / (tau2 + (se * d) ** 2)
    res = {"k": k, "se": se, "tau": math.sqrt(tau2), "tau2_raw": raw, "n_estimation": len(est), "n_selected": len(sel)}
    print({a: round(b, 6) for a, b in res.items()})
    if tau2 > 0:
        for tag, frac in (("T1", 4), ("T2", 2)):
            X = []
            for r in sel:
                m = max(8, len(r["s3"]) // frac); dfw, _ = dstat(r["s3"][:m]); y, ny = dstat(r["s3"][m:])
                p = {q: (f(r["d"]) * k * r["d"] + m * dfw) / (f(r["d"]) + m) for q, f in (("old", n0_old), ("new", n0_new))}
                X.append({"name": r["name"], "g": r["group"], "d_is": r["d"], "m": m, "d_fw": dfw, "y": y, "w": ny, **p, "min_rule": min(p["old"], dfw) if m >= 30 else p["old"]})
            e = lambda x, q: wmse([z[q] for z in x], [z["y"] for z in x], [z["w"] for z in x])
            gs = sorted({z["g"] for z in X}); rng = np.random.default_rng(20261223)
            gb = [e(x, "new") / e(x, "old") for x in ([z for g in rng.integers(0, len(gs), len(gs)) for z in X if z["g"] == gs[g]] for _ in range(2000))]
            rb = [e(x, "new") / e(x, "old") for x in ([X[i] for i in rng.integers(0, len(X), len(X))] for _ in range(2000))]
            ratio = e(X, "new") / e(X, "old"); p95 = float(np.percentile(gb, 95))
            res[tag] = {"mse_old": e(X, "old"), "mse_new": e(X, "new"), "mse_min_rule": e(X, "min_rule"), "ratio": ratio, "p95_groups": p95, "p95_rules": float(np.percentile(rb, 95)),
                        "groups": len(gs), "by_group": {g: [round(e([z for z in X if z["g"] == g], q), 6) for q in ("old", "new")] + [sum(z["g"] == g for z in X)] for g in gs}}
            if tag == "T1":
                res["verdict"] = "ADOPT" if ratio < 1 and p95 < 1 else "REJECT" if ratio >= 1 else "FORWARD"; res["rows"] = X
        d = 0.1; res["T3"] = {"n0_old": n0_old(d), "n0_new": n0_new(d), "cross_old": n0_old(d) * k, "cross_new": n0_new(d) * k,
                              "edge_after_1000_at_-0.1": {"old": (n0_old(d) * k * d - 100) / (n0_old(d) + 1000), "new": (n0_new(d) * k * d - 100) / (n0_new(d) + 1000)}}
    else:
        res["verdict"] = "FAIL (tau 0)"
    res["scored_at"] = dt.datetime.now(dt.timezone.utc).isoformat(); json.dump(res, open(OUT, "w"), indent=1)
    print(json.dumps({a: b for a, b in res.items() if a != "rows"}, indent=1))


if __name__ == "__main__":
    main()
