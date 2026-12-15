"""P3 head-to-head tests (experimental/web2/PREREGISTRATION_P3.md @ 67ba211). Writes results/P3.json once."""
import csv, datetime as dt, json, math, os, sys
from collections import defaultdict
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from recency import overnight, tom, preholiday, month_end   # noqa: E402
from overlooked import vrp, beta_ppf                        # noqa: E402

END = dt.date(2026, 9, 30); SEED = 20261215
SPORTS = "/home/user/pointlessbassmusic-byte/pointless-repo"
EQ = "SPY QQQ IWM IJR IVV IWD IWF EFA VNQ XLB XLE XLF XLI XLK XLP XLU XLV XLY".split()


def instances():
    out = []
    for s in EQ:
        for name, fn in (("overnight", overnight), ("turn of month", tom), ("pre-holiday", preholiday)):
            try:
                out.append(("calendar", f"{name} {s}", fn(s)))
            except FileNotFoundError:
                pass
    for s in "IEF TLT AGG MBB".split():
        out.append(("calendar", f"month end {s}", month_end(s)))
    for iv, u, h, a in (("cboe-VIX-history", "SPY", 21, 252), ("cboe-VXN-history", "QQQ", 21, 252), ("cboe-RVX-history", "IWM", 21, 252),
                        ("cboe-GVZ-history", "GLD", 21, 252), ("cboe-OVX-history", "USO", 21, 252), ("cboe-VXTLT-history", "TLT", 21, 252),
                        ("deribit-dvol-BTC-history", "BTC-USD", 30, 365), ("deribit-dvol-ETH-history", "ETH-USD", 30, 365)):
        out.append(("variance_premium", f"{iv.split('-')[1]}/{u}", vrp(iv, u, h, a)))
    return out


def dstat(x):
    x = np.asarray(x, float)
    return (float(x.mean() / x.std(ddof=1)), len(x)) if len(x) > 2 and x.std(ddof=1) > 0 else (0.0, len(x))


def thirds(pairs):
    pairs = [p for p in pairs if p[0] <= END]
    a, b = pairs[0][0], pairs[-1][0]; c1 = a + (b - a) / 3; c2 = a + 2 * (b - a) / 3
    return ([v for d, v in pairs if d <= c1], [v for d, v in pairs if c1 < d <= c2], [v for d, v in pairs if d > c2])


def wmse(pred, act, w):
    pred, act, w = map(lambda z: np.asarray(z, float), (pred, act, w))
    return float((w * (pred - act) ** 2).sum() / w.sum())


def boot_ratio(rows, new, old, rng, n=2000):
    rows = list(rows); r = []
    for _ in range(n):
        pick = [rows[i] for i in rng.integers(0, len(rows), len(rows))]
        a = wmse([x[new] for x in pick], [x["d3"] for x in pick], [x["w"] for x in pick])
        b = wmse([x[old] for x in pick], [x["d3"] for x in pick], [x["w"] for x in pick])
        r.append(a / b if b > 0 else 1.0)
    return float(np.percentile(r, 95))


def verdict(ratio, p95):
    return "ADOPT" if ratio < 1 and p95 < 1 else ("REJECT" if ratio >= 1 else "FORWARD")


def t123():
    rng = np.random.default_rng(SEED)
    inst = instances(); fam = {}
    rows = []
    for f, name, pairs in inst:
        s1, s2, s3 = thirds(pairs)
        d1, n1 = dstat(s1); d2, n2 = dstat(s2); dis, nis = dstat(s1 + s2)
        rows.append({"family": f, "name": name, "d1": d1, "n1": n1, "d2": d2, "n2": n2, "d_is": dis, "n_is": nis, "s3": s3,
                     "s_is": s1 + s2, "t1": d1 * math.sqrt(n1), "t_is": dis * math.sqrt(nis)})
    for f in ("calendar", "variance_premium"):
        est = [r for r in rows if r["family"] == f and r["t1"] >= 2]
        s = np.array([r["d1"] for r in est]); o = np.array([r["d2"] for r in est]); n = np.array([r["n2"] for r in est], float)
        beta = float((n * s * o).sum() / (n * s * s).sum()) if len(est) else 0.31
        fam[f] = {"n_estimation": len(est), "beta": beta, "k": min(1.0, max(0.0, beta)), "se": float(1 / math.sqrt((n * s * s).sum())) if len(est) else 1.0}
    sel = [r for r in rows if r["t_is"] >= 2]
    for r in sel:
        k = fam[r["family"]]["k"]; se = fam[r["family"]]["se"]
        d3, n3 = dstat(r["s3"]); r["d3"], r["w"] = d3, n3
        r["p_orig"] = 0.31 * r["d_is"]; r["p_fam"] = k * r["d_is"]; r["p_none"] = r["d_is"]
        # T2
        m = max(8, n3 // 4); fw, rest = r["s3"][:m], r["s3"][m:]
        dfw, _ = dstat(fw); drest, nrest = dstat(rest)
        n0a = max(30.0, 1 / (se * abs(r["d_is"])) ** 2) if r["d_is"] else 30.0
        r["t2_target"], r["t2_w"] = drest, nrest
        r["p_reg"] = (30 * k * r["d_is"] + m * dfw) / (30 + m); r["p_a1"] = (n0a * k * r["d_is"] + m * dfw) / (n0a + m)
        # T3
        tail = r["s_is"][int(len(r["s_is"]) * 0.6):]; dt_, _ = dstat(tail)
        f_ = min(1.0, max(0.0, dt_ / r["d_is"])) if r["d_is"] > 0 else 0.0
        r["p_rec"] = k * r["d_is"] * f_; r["f_rec"] = f_
    def contest(new, old, target="d3", w="w"):
        rr = [dict(x, d3=x[target], w=x[w]) for x in sel]
        a = wmse([x[new] for x in rr], [x["d3"] for x in rr], [x["w"] for x in rr]); b = wmse([x[old] for x in rr], [x["d3"] for x in rr], [x["w"] for x in rr])
        p95 = boot_ratio(rr, new, old, rng); ratio = a / b
        byf = {}
        for f in ("calendar", "variance_premium"):
            q = [x for x in rr if x["family"] == f]
            if q:
                byf[f] = {"n": len(q), "mse_new": wmse([x[new] for x in q], [x["d3"] for x in q], [x["w"] for x in q]),
                          "mse_old": wmse([x[old] for x in q], [x["d3"] for x in q], [x["w"] for x in q])}
        return {"mse_new": a, "mse_old": b, "ratio": ratio, "ratio_p95": p95, "verdict": verdict(ratio, p95), "by_family": byf}
    out = {"families": fam, "n_instances": len(rows), "n_selected": len(sel),
           "T1_discount": contest("p_fam", "p_orig"), "T1_reference_no_discount_vs_orig": contest("p_none", "p_orig"),
           "T2_prior_strength": contest("p_a1", "p_reg", "t2_target", "t2_w"),
           "T3_recency": contest("p_rec", "p_fam"),
           "instances": [{k: (round(v, 4) if isinstance(v, float) else v) for k, v in r.items() if k not in ("s3", "s_is")} for r in sel]}
    return out


def t4():
    fires = []
    for r in csv.DictReader(open(os.path.join(HERE, "results", "fires.csv"))):
        if r["rule"] == "N1":
            fires.append({"key": ("kalshi", r["bank"]), "date": r["date"], "r": float(r["r"]), "won": int(r["won"]), "cost": float(r["cost"])})
    ev = defaultdict(list)
    for x in csv.DictReader(open(os.path.join(SPORTS, "docs/CB_STUDY_ROWS_2026-10-12.csv"))):
        if x["fav_price"].strip():
            ev[(x["bank"], x["slug"], x["date"])].append(x)
    for (bank, slug, date), xs in ev.items():
        hit = [x for x in xs if float(x["fav_price"]) >= 0.90 and float(x["horizon_h"]) <= 168]
        if hit:
            x = max(hit, key=lambda z: float(z["horizon_h"])); c = float(x["fav_price"]) + 0.01; won = x["fav_won"] == "True"
            fires.append({"key": ("polymarket", bank), "date": date[:10], "r": (1 / c - 1) if won else -1.0, "won": int(won), "cost": c})
    by = defaultdict(list)
    for f in fires:
        by[f["key"]].append(f)
    res = {"orig": {"funded": [], "dollars": 0.0, "fires": 0}, "v21": {"funded": [], "dollars": 0.0, "fires": 0}}
    detail = []
    for key, fs in sorted(by.items()):
        tr = [f for f in fs if f["date"] < "2026-01-01"]; te = [f for f in fs if f["date"] >= "2026-01-01"]
        if len(tr) < 5:
            continue
        mean = float(np.mean([f["r"] for f in tr])); L = sum(1 - f["won"] for f in tr); mc = float(np.mean([f["cost"] for f in tr]))
        q95 = beta_ppf(0.95, L + 0.5, len(tr) - L + 0.5)
        fund_o = mean > 0; fund_n = q95 < 1 - mc
        test_dollars = 100 * sum(f["r"] for f in te)
        detail.append({"venue_bank": list(key), "train_n": len(tr), "train_losses": L, "train_mean_r": mean, "q95": q95, "breakeven": 1 - mc,
                       "orig_funds": fund_o, "v21_funds": fund_n, "test_n": len(te), "test_losses": sum(1 - f["won"] for f in te),
                       "test_dollars_per_100_each": test_dollars})
        for lab, fund in (("orig", fund_o), ("v21", fund_n)):
            if fund:
                res[lab]["funded"].append("/".join(key)); res[lab]["dollars"] += test_dollars; res[lab]["fires"] += len(te)
    res["verdict"] = "ADOPT" if res["v21"]["dollars"] >= res["orig"]["dollars"] else "REJECT"
    res["detail"] = detail
    return res


if __name__ == "__main__":
    p = os.path.join(HERE, "results", "P3.json")
    if os.path.exists(p):
        print("exists"); raise SystemExit
    out = {"T123": t123(), "T4": t4(), "scored_at": dt.datetime.now(dt.timezone.utc).isoformat(),
           "preregistration": "experimental/web2/PREREGISTRATION_P3.md @ 67ba211"}
    json.dump(out, open(p, "w"), indent=1)
    o = out["T123"]
    print("families", o["families"], "instances", o["n_instances"], "selected", o["n_selected"])
    for k in ("T1_discount", "T1_reference_no_discount_vs_orig", "T2_prior_strength", "T3_recency"):
        print(k, {a: (round(b, 6) if isinstance(b, float) else b) for a, b in o[k].items() if a != "by_family"}, o[k]["by_family"])
    t = out["T4"]
    print("T4", t["verdict"], {k: t[k] for k in ("orig", "v21")})
    for d in t["detail"]:
        print("  ", d["venue_bank"], "train", d["train_n"], d["train_losses"], round(d["train_mean_r"], 4), "q95", round(d["q95"], 3), "be", round(d["breakeven"], 3),
              "orig", d["orig_funds"], "v21", d["v21_funds"], "test", d["test_n"], d["test_losses"], round(d["test_dollars_per_100_each"], 1))
