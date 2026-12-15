"""Score pre-registered tests E1-E4 (experimental/PREREGISTRATION.md, commit 2008446).

Run from the repo root: python3 experimental/tests/run_all.py [path to pointless-repo]
Writes experimental/results/E1..E4.json. Never overwrites an existing result file.
"""
import csv, gzip, json, math, os, re, sys, datetime as dt
from collections import defaultdict
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "experimental", "results")
SPORTS = sys.argv[1] if len(sys.argv) > 1 else "/home/user/pointlessbassmusic-byte/pointless-repo"
SEED = 20261215


def save(name, obj):
    os.makedirs(OUT, exist_ok=True)
    p = os.path.join(OUT, name + ".json")
    if os.path.exists(p):
        print("exists, not overwritten:", p)
        return
    obj["scored_at"] = dt.datetime.now(dt.timezone.utc).isoformat()
    obj["preregistration"] = "experimental/PREREGISTRATION.md @ 2008446"
    with open(p, "w") as f:
        json.dump(obj, f, indent=1)
    print(name, json.dumps({k: v for k, v in obj.items() if k in ("verdict", "statistic", "ci95", "beta", "b", "t")}))


# ---------------- E1 seed test ----------------
def num(tid):
    return int(re.sub(r"\D", "", tid) or 0)


def e1():
    th = json.load(open(os.path.join(ROOT, "mandel/theories/registry.json")))["theories"]
    dec = [t for t in th if t["status"] in ("supported", "not_supported")]
    dec.sort(key=lambda t: num(t["id"]))
    cut = int(round(0.6 * len(dec)))
    train, test = dec[:cut], dec[cut:]

    def toks(t):
        d = t.get("trial", {}).get("data", "") or ""
        if isinstance(d, list):
            d = ",".join(map(str, d))
        return {x.strip().lower() for x in re.split(r"[,;]", str(d)) if x.strip()}

    cnt = defaultdict(int)
    for t in train:
        for x in toks(t):
            cnt[x] += 1
    data_vocab = sorted(x for x, c in cnt.items() if c >= 5)
    kinds = sorted({t["kind"] for t in train})
    prefs = sorted({o.split(":")[0] for t in train for o in t.get("origin", [])})

    def feats(t):
        v = [1.0 if t["kind"] == k else 0.0 for k in kinds]
        op = {o.split(":")[0] for o in t.get("origin", [])}
        v += [1.0 if p in op else 0.0 for p in prefs]
        v += [1.0 if t.get(k) else 0.0 for k in ("parent", "web_sweep", "supersedes")]
        mn = t.get("trial", {}).get("min_n")
        try:
            v += [math.log10(max(float(mn), 1.0)), 0.0]
        except (TypeError, ValueError):
            v += [0.0, 1.0]
        tk = toks(t)
        v += [1.0 if x in tk else 0.0 for x in data_vocab]
        return v

    X = np.array([[1.0] + feats(t) for t in train]); y = np.array([t["status"] == "supported" for t in train], float)
    Xt = np.array([[1.0] + feats(t) for t in test]); yt = np.array([t["status"] == "supported" for t in test], float)
    w = np.zeros(X.shape[1]); lam = np.eye(X.shape[1]); lam[0, 0] = 0.0
    for _ in range(100):
        p = 1 / (1 + np.exp(-X @ w))
        g = X.T @ (p - y) + lam @ w
        H = X.T @ (X * (p * (1 - p))[:, None]) + lam
        step = np.linalg.solve(H, g); w -= step
        if np.abs(step).max() < 1e-9:
            break
    eps = 1e-12
    pm = np.clip(1 / (1 + np.exp(-Xt @ w)), eps, 1 - eps)
    base = y.mean()
    ll = lambda p, yy: -(yy * np.log2(p) + (1 - yy) * np.log2(1 - p))
    d = ll(np.full_like(yt, base), yt) - ll(pm, yt)
    rng = np.random.default_rng(SEED)
    boots = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(2000)]
    lo, hi = np.percentile(boots, [2.5, 97.5])
    names = ["intercept"] + [f"kind={k}" for k in kinds] + [f"origin={p}" for p in prefs] + \
        ["has_parent", "has_web_sweep", "has_supersedes", "log10_min_n", "min_n_missing"] + [f"data={x}" for x in data_vocab]
    top = sorted(zip(names, w), key=lambda z: -abs(z[1]))[:15]
    # descriptive: test-set support share by predicted third
    order = np.argsort(pm); thirds = np.array_split(order, 3)
    save("E1", {
        "test": "E1 seed test", "n_train": len(train), "n_test": len(test),
        "train_ids": [train[0]["id"], train[-1]["id"]], "test_ids": [test[0]["id"], test[-1]["id"]],
        "train_support_share": base, "test_support_share": yt.mean(),
        "statistic": float(d.mean()), "unit": "bits per theory (baseline log-loss minus model log-loss)",
        "ci95": [float(lo), float(hi)],
        "verdict": "PASS" if d.mean() > 0 and lo > 0 else "FAIL",
        "test_support_share_by_predicted_third": [float(yt[i].mean()) for i in thirds],
        "top_coefficients": [[n, float(c)] for n, c in top],
        "n_features": X.shape[1],
    })


# ---------------- E2 information age ----------------
def e2():
    raw = list(csv.DictReader(open(os.path.join(SPORTS, "docs/CB_STUDY_ROWS_2026-10-12.csv"))))
    # amendment written before the score: rows with no price or no print age are dropped (they carry no residual)
    rows = [x for x in raw if x["fav_price"].strip() and x["print_age_h"].strip()]
    won = lambda x: 1.0 if x["fav_won"] in ("True", "1", "1.0") else 0.0
    r = np.array([won(x) - float(x["fav_price"]) for x in rows])
    z = np.array([math.log1p(float(x["print_age_h"])) for x in rows])
    cl = [(x["bank"], x["slug"], x["date"]) for x in rows]

    def ols(r, z, cl):
        X = np.column_stack([np.ones_like(z), z])
        XtXi = np.linalg.inv(X.T @ X); b = XtXi @ X.T @ r; e = r - X @ b
        S = np.zeros((2, 2)); g = defaultdict(list)
        for i, c in enumerate(cl):
            g[c].append(i)
        for idx in g.values():
            s = X[idx].T @ e[idx]; S += np.outer(s, s)
        G = len(g); n = len(r); k = 2
        V = XtXi @ S @ XtXi * (G / (G - 1)) * ((n - 1) / (n - k))
        return b, np.sqrt(np.diag(V)), G

    b, se, G = ols(r, z, cl)
    sub = np.array([float(x["fav_price"]) >= 0.90 for x in rows])
    bs, ses, Gs = ols(r[sub], z[sub], [c for c, s in zip(cl, sub) if s])
    t = b[1] / se[1]
    save("E2", {
        "test": "E2 information age, central-bank buckets", "n_rows": len(rows), "n_rows_dropped_blank": len(raw) - len(rows), "n_events": G,
        "mean_residual": float(r.mean()), "b": float(b[1]), "se": float(se[1]), "t": float(t),
        "verdict": "PASS" if b[1] < 0 and t <= -2.0 else "FAIL",
        "description_fav_ge_0_90": {"n_rows": int(sub.sum()), "n_events": Gs, "b": float(bs[1]), "t": float(bs[1] / ses[1]),
                                    "losses": int(sum(1 for x in rows if float(x["fav_price"]) >= 0.9 and x["fav_won"] in ("0", "0.0", "False")))},
        "median_print_age_h": float(np.median([float(x["print_age_h"]) for x in rows])),
    })


# ---------------- E3 brain learning rate ----------------
def e3():
    o = json.load(open(os.path.join(ROOT, "mandel/state/tracker/oos_tracking.json")))
    keep = [x for x in o["trackers"] if not x.get("same_series_as") and (x.get("oos_distinct_holds") or 0) > 0
            and x.get("is_sd")]
    s = np.array([x["is_mean"] / x["is_sd"] * (x.get("expect") or 1) for x in keep])
    oo = np.array([x["oos_mean"] / x["is_sd"] * (x.get("expect") or 1) for x in keep])
    n = np.array([float(x["oos_distinct_holds"]) for x in keep])
    beta = float((n * s * oo).sum() / (n * s * s).sum()); se = float(1 / math.sqrt((n * s * s).sum()))
    # power: chance of beta - 1.645 SE > 0 if true beta were 1
    from math import erf
    power = 0.5 * (1 + erf((1 / se - 1.645) / math.sqrt(2)))
    save("E3", {
        "test": "E3 brain learning rate (out-of-sample share of in-sample edge)", "n_trackers": len(keep),
        "beta": beta, "se": se, "ci90_one_sided_lower": beta - 1.645 * se, "ci95": [beta - 1.96 * se, beta + 1.96 * se],
        "verdict": "CARRIES" if beta - 1.645 * se > 0 else "NO WEIGHT YET",
        "power_if_true_beta_1": power,
        "sign_agreement": int(((s > 0) == (oo > 0)).sum()),
        "trackers": [{"key": x["key"], "family": x.get("family"), "is_sharpe_per_obs": float(a), "oos_sharpe_per_obs_on_is_sd": float(b), "oos_n": int(c)}
                     for x, a, b, c in zip(keep, s, oo, n)],
        "note": "expect sign applied so a positive value always means the rule's registered direction",
    })


# ---------------- E4 torus coupling ----------------
def load_daily(sym):
    rows = []
    with gzip.open(os.path.join(ROOT, f"mandel/archive/data/daily-history-{sym}.jsonl.gz"), "rt") as f:
        for l in f:
            v = json.loads(l)["value"]
            if None in (v.get("open"), v.get("close"), v.get("adjclose")):
                continue
            d = dt.datetime.fromtimestamp(v["t"], dt.timezone.utc).date()
            rows.append((d, v["open"], v["close"], v["adjclose"]))
    rows.sort()
    out = {}
    for d, o, c, a in rows:
        out[d] = (o, c, a)
    return sorted((d,) + out[d] for d in out)


def e4_one(sym):
    rows = load_daily(sym)
    dates = [r[0] for r in rows]
    # trading-day position relative to month boundary
    pos = {}
    month_idx = defaultdict(list)
    for i, d in enumerate(dates):
        month_idx[(d.year, d.month)].append(i)
    for (y, m), idx in month_idx.items():
        for k, i in enumerate(idx):
            if k < 3:
                pos[i] = k + 1          # +1, +2, +3
            if k >= len(idx) - 4:
                pos[i] = -(len(idx) - k)  # -4..-1
    on = []
    for i in range(1, len(rows)):
        d, o, c, a = rows[i]; _, o0, c0, a0 = rows[i - 1]
        if c0 <= 0 or c <= 0:
            continue
        f = (a / c) / (a0 / c0)
        on.append((d, (o / c0 * f - 1) * 1e4, i in pos))
    res = {}
    rng = np.random.default_rng(SEED)
    for name, lo, hi in (("in_sample", dt.date(1999, 3, 11), dt.date(2012, 12, 31)), ("out_of_sample", dt.date(2013, 1, 1), dt.date(2026, 9, 30))):
        seg = [x for x in on if lo <= x[0] <= hi]
        by_m = defaultdict(list)
        for x in seg:
            by_m[(x[0].year, x[0].month)].append(x)
        months = list(by_m)
        def diff(xs):
            a = [v for _, v, w in xs if w]; b = [v for _, v, w in xs if not w]
            return float(np.mean(a) - np.mean(b)), float(np.mean(a)), float(np.mean(b)), len(a), len(b)
        dlt, mi, mo, na, nb = diff(seg)
        boots = []
        for _ in range(5000):
            pick = rng.integers(0, len(months), len(months))
            xs = [x for j in pick for x in by_m[months[j]]]
            boots.append(diff(xs)[0])
        boots = np.array(boots)
        p_one = float((boots <= 0).mean())
        res[name] = {"diff_bp": dlt, "mean_in_window_bp": mi, "mean_outside_bp": mo, "n_window": na, "n_outside": nb,
                     "boot_ci95": [float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))], "p_one_sided": p_one,
                     "first": str(seg[0][0]), "last": str(seg[-1][0])}
    return res


def e4():
    q = e4_one("QQQ"); s = e4_one("SPY")
    ok = q["out_of_sample"]["diff_bp"] > 0 and q["out_of_sample"]["p_one_sided"] < 0.05 and q["in_sample"]["diff_bp"] > 0
    save("E4", {"test": "E4 torus coupling: overnight drift inside vs outside turn-of-month window",
                "statistic": q["out_of_sample"]["diff_bp"], "unit": "bp per night, window minus outside",
                "verdict": "PASS" if ok else "FAIL", "QQQ_primary": q, "SPY_description": s})


if __name__ == "__main__":
    for f in (e1, e2, e3, e4):
        f()
