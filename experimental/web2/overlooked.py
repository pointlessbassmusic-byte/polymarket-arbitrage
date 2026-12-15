"""Part 2 tests that need no Kalshi data: FD1, F1, TY1, LR1 (Polymarket and forward parts), EX1.
Pre-registered in experimental/web2/PREREGISTRATION_P2.md @ 88e0eda. Writes experimental/web2/results/P2_*.json once.
"""
import csv, datetime as dt, gzip, json, math, os, re, sys
from collections import defaultdict
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
RES = os.path.join(HERE, "results")
SPORTS = "/home/user/pointlessbassmusic-byte/pointless-repo"
sys.path.insert(0, HERE)
from units import UNIT_CLASS, pool_check   # noqa: E402
from recency import load, overnight, preholiday, month_end, tom   # noqa: E402


def save(name, obj):
    p = os.path.join(RES, name + ".json")
    if os.path.exists(p):
        print("exists, not overwritten:", name); return json.load(open(p))
    obj["scored_at"] = dt.datetime.now(dt.timezone.utc).isoformat()
    obj["preregistration"] = "experimental/web2/PREREGISTRATION_P2.md @ 88e0eda"
    json.dump(obj, open(p, "w"), indent=1)
    return obj


def norm_sf(x):
    return 0.5 * math.erfc(x / math.sqrt(2))


# ---------------- FD1 ----------------
def recorded_p():
    """theory id -> (p, status) from the first recorded p or t in experiments.jsonl (decided theories only)."""
    th = {t["id"]: t["status"] for t in json.load(open(os.path.join(ROOT, "mandel/theories/registry.json")))["theories"]}
    keys = ("p", "p_value", "p_one_sided", "p_two_sided", "t", "nw_t")
    def walk(d):
        if isinstance(d, dict):
            for k, v in d.items():
                if k in keys and isinstance(v, (int, float)) and not isinstance(v, bool):
                    yield k, v
                elif isinstance(v, dict):
                    yield from walk(v)
    got = {}
    for l in open(os.path.join(ROOT, "mandel/state/experiments.jsonl")):
        r = json.loads(l); first = next(walk(r["statistic"]), None)
        if not first:
            continue
        k, v = first; pv = v if k.startswith("p") else 2 * norm_sf(abs(v))
        if 0 <= pv <= 1:
            for tid in r["theory_ids"]:
                if th.get(tid) in ("supported", "not_supported") and tid not in got:
                    got[tid] = (pv, th[tid])
    return got


def bh_cutoff(q=0.10):
    ps = sorted(v[0] for v in recorded_p().values()); n = len(ps)
    ok = [p for i, p in enumerate(ps, 1) if p <= q * i / n]
    return max(ok) if ok else 0.0


def fd1():
    th = {t["id"]: t["status"] for t in json.load(open(os.path.join(ROOT, "mandel/theories/registry.json")))["theories"]}
    keys = ("p", "p_value", "p_one_sided", "p_two_sided", "t", "nw_t")

    def walk(d):
        if isinstance(d, dict):
            for k, v in d.items():
                if k in keys and isinstance(v, (int, float)) and not isinstance(v, bool):
                    yield k, v
                elif isinstance(v, dict):
                    yield from walk(v)
    got = {}
    for l in open(os.path.join(ROOT, "mandel/state/experiments.jsonl")):
        r = json.loads(l)
        first = next(walk(r["statistic"]), None)
        if not first:
            continue
        k, v = first
        p = v if k.startswith("p") else 2 * norm_sf(abs(v))
        if not (0 <= p <= 1):
            continue
        for tid in r["theory_ids"]:
            if th.get(tid) in ("supported", "not_supported") and tid not in got:
                got[tid] = (p, th[tid], k)
    ps = np.array([v[0] for v in got.values()]); st = [v[1] for v in got.values()]
    n = len(ps); pi0 = min(1.0, 2 * float((ps > 0.5).mean()))
    ns = [p for p, s in zip(ps, st) if s == "not_supported"]
    alpha = float(np.mean(np.array(ns) < 0.05)) if ns else 0.05
    dec_all = sum(1 for s in th.values() if s in ("supported", "not_supported"))
    sup_all = sum(1 for s in th.values() if s == "supported")
    exp_false = pi0 * alpha * dec_all
    order = np.argsort(ps); bh_ok = np.zeros(n, bool)
    thr = 0.10 * (np.arange(1, n + 1)) / n
    passed = ps[order] <= thr
    if passed.any():
        kmax = np.max(np.where(passed)[0]); bh_ok[order[: kmax + 1]] = True
    ids = list(got)
    sup_ids = [i for i, s in zip(ids, st) if s == "supported"]
    bh_sup = [i for i, ok, s in zip(ids, bh_ok, st) if ok and s == "supported"]
    return save("P2_FD1", {
        "n_with_p": n, "n_supported_with_p": len(sup_ids), "pi0_storey": pi0, "alpha_realised_on_not_supported": alpha,
        "decided_all": dec_all, "supported_all": sup_all, "expected_false_supports": exp_false,
        "false_discovery_share_estimate": exp_false / sup_all if sup_all else None,
        "bh_q010_supported_survivors": bh_sup, "bh_q010_supported_dropped": sorted(set(sup_ids) - set(bh_sup)),
        "note": "p taken from the first recorded p or t per theory; 145 of 393 decided theories have one, so the sample is selected. A not_supported theory can still have p < 0.05 when its bar needed more (both halves, costs)."})


# ---------------- F1 families ----------------
def series(name, key="close"):
    out = {}
    with gzip.open(os.path.join(ROOT, f"mandel/archive/data/{name}.jsonl.gz"), "rt") as f:
        for l in f:
            v = json.loads(l)["value"]
            if v.get(key) is None:
                continue
            if "day" in v:
                d = dt.date.fromisoformat(v["day"])
            elif "ts_ms" in v:
                d = dt.datetime.fromtimestamp(v["ts_ms"] / 1000, dt.timezone.utc).date()   # bar stamped at its open
            else:
                d = dt.datetime.fromtimestamp(v["t"], dt.timezone.utc).date()
            out[d] = v[key]
    return out


def vrp(iv_name, und, horizon, ann):
    iv = series(iv_name); px = series("daily-history-" + und, "adjclose")
    days = sorted(px)
    r = {days[i]: math.log(px[days[i]] / px[days[i - 1]]) for i in range(1, len(days))}
    out = []; i = 0
    while i < len(days) - horizon:
        d = days[i]
        if d in iv and iv[d]:
            fut = [r[days[j]] for j in range(i + 1, i + 1 + horizon)]
            out.append((d, (iv[d] / 100) ** 2 * 1e4 - ann / horizon * sum(x * x for x in fut) * 1e4))
            i += horizon        # non-overlapping
        else:
            i += 1
    return out


def halves(pairs):
    pairs = [p for p in pairs if p[0] <= dt.date(2026, 9, 30)]
    mid = pairs[0][0] + (pairs[-1][0] - pairs[0][0]) / 2
    a = np.array([x for d, x in pairs if d <= mid]); b = np.array([x for d, x in pairs if d > mid])
    da, db = a.mean() / a.std(ddof=1), b.mean() / b.std(ddof=1)
    return {"mid": str(mid), "n1": len(a), "n2": len(b), "d1": float(da), "d2": float(db), "t1": float(da * math.sqrt(len(a))),
            "t2": float(db * math.sqrt(len(b))), "first": str(pairs[0][0]), "last": str(pairs[-1][0])}


def fam_beta(rows):
    s = np.array([r["d1"] for r in rows]); o = np.array([r["d2"] for r in rows]); n = np.array([r["n2"] for r in rows], float)
    beta = float((n * s * o).sum() / (n * s * s).sum()); se = float(1 / math.sqrt((n * s * s).sum()))
    d2 = float((n * o).sum() / n.sum()); t2 = d2 * math.sqrt(n.sum())
    return {"beta": beta, "se": se, "ci95": [beta - 1.96 * se, beta + 1.96 * se], "k_used": min(1.0, max(0.0, beta)) if se < 0.5 else 0.31,
            "pooled_second_half_d": d2, "pooled_second_half_t": t2, "family_ready": bool(d2 > 0 and t2 >= 2)}


def f1():
    cal = {"overnight QQQ (T-549)": overnight("QQQ"), "overnight IWM (T-549)": overnight("IWM"), "pre-holiday IWM (T-349)": preholiday("IWM"),
           "IEF month end (T-574)": month_end("IEF"), "turn of month SPY (T-59)": tom("SPY")}
    var = {"SPY variance premium (T-48)": vrp("cboe-VIX-history", "SPY", 21, 252), "GLD variance premium (T-50)": vrp("cboe-GVZ-history", "GLD", 21, 252),
           "USO variance premium (T-63)": vrp("cboe-OVX-history", "USO", 21, 252), "TLT variance premium (T-64)": vrp("cboe-VXTLT-history", "TLT", 21, 252),
           "BTC variance premium (T-49)": vrp("deribit-dvol-BTC-history", "BTC-USD", 30, 365)}
    out = {"calendar": {k: halves(v) for k, v in cal.items()}, "variance_premium": {k: halves(v) for k, v in var.items()}}
    for fam in ("calendar", "variance_premium"):
        out[fam + "_family"] = fam_beta(list(out[fam].values()))
    allrules = list(out["calendar"].values()) + list(out["variance_premium"].values())
    hi = [r for r in allrules if r["t1"] >= 3]; lo = [r for r in allrules if r["t1"] < 3]
    out["FD1_check_t3"] = {"first_half_t_ge_3": {"n": len(hi), "second_half_positive": sum(r["d2"] > 0 for r in hi)},
                           "first_half_t_lt_3": {"n": len(lo), "second_half_positive": sum(r["d2"] > 0 for r in lo)}}
    out["old_k"] = 0.31
    return save("P2_F1", out)


# ---------------- TY1 ----------------
def ty1():
    o = json.load(open(os.path.join(ROOT, "mandel/state/tracker/oos_tracking.json")))
    trk = [x for x in o["trackers"] if not x.get("same_series_as") and (x.get("oos_distinct_holds") or 0) > 0 and x.get("is_sd")]
    try:
        pool_check([x["key"] for x in trk], allow={"return", "variance_pnl", "futures_pnl"})
        refused = None
    except ValueError as e:
        refused = str(e)
    ok = [x for x in trk if UNIT_CLASS.get(x["key"]) in ("return", "variance_pnl", "futures_pnl")]
    s = np.array([x["is_mean"] / x["is_sd"] * (x.get("expect") or 1) for x in ok]); oo = np.array([x["oos_mean"] / x["is_sd"] * (x.get("expect") or 1) for x in ok])
    n = np.array([float(x["oos_distinct_holds"]) for x in ok])
    beta = float((n * s * oo).sum() / (n * s * s).sum())
    return save("P2_TY1", {"untyped_pool_refused_with": refused, "typed_n": len(ok), "typed_beta": beta,
                           "matches_correction": abs(beta - json.load(open(os.path.join(ROOT, "experimental/results/E3_correction_2026-12-15.json")))["beta"]) < 1e-9,
                           "old_E3_beta_untyped": json.load(open(os.path.join(ROOT, "experimental/results/E3.json")))["beta"]})


# ---------------- LR1 ----------------
def beta_ppf(q, a, b):
    lo, hi = 0.0, 1.0
    for _ in range(80):     # bisection on the regularised incomplete beta via numeric integration
        m = (lo + hi) / 2
        if beta_cdf(m, a, b) < q:
            lo = m
        else:
            hi = m
    return (lo + hi) / 2


def beta_cdf(x, a, b, steps=4000):
    if x <= 0:
        return 0.0
    xs = np.linspace(0, x, steps + 1)[1:]
    xs0 = np.linspace(0, 1, 20001)[1:-1]
    f = lambda z: z ** (a - 1) * (1 - z) ** (b - 1)
    num = np.trapezoid(f(xs), xs) if hasattr(np, "trapezoid") else np.trapz(f(xs), xs)
    den = np.trapezoid(f(xs0), xs0) if hasattr(np, "trapezoid") else np.trapz(f(xs0), xs0)
    return float(num / den)


def loss_rate(n, losses, mean_cost, r=None):
    q95 = beta_ppf(0.95, losses + 0.5, n - losses + 0.5)
    qstar = 1 - mean_cost
    b = (1 - mean_cost) / mean_cost
    kelly = ((1 - q95) * b - q95) / b
    stake = max(0.0, 0.25 * kelly); stake = min(stake, 0.02)    # one total loss costs at most 2% of the sleeve
    old = None
    if r is not None and len(r) > 1:
        old = float(np.mean(r) / np.std(r, ddof=1))
    return {"n": n, "losses": losses, "mean_cost": mean_cost, "q95": q95, "breakeven_q": qstar,
            "verdict": "PASS" if q95 < qstar else "FAIL", "quarter_kelly_at_q95_capped": stake, "old_score_d": old}


def lr1_partial():
    rows = list(csv.DictReader(open(os.path.join(SPORTS, "docs/CB_STUDY_ROWS_2026-10-12.csv"))))
    g10 = {"fed", "ecb", "boe", "boj", "boc", "rba", "rbnz"}
    ev = defaultdict(list)
    for x in rows:
        if x["fav_price"].strip() and x["bank"] in g10:
            ev[(x["bank"], x["slug"], x["date"])].append(x)
    fires = []
    for k, xs in ev.items():
        hit = [x for x in xs if float(x["fav_price"]) >= 0.90 and float(x["horizon_h"]) <= 168]
        if hit:
            x = max(hit, key=lambda z: float(z["horizon_h"]))
            p = float(x["fav_price"]); c = p + 0.01      # the registry's 1-cent spread
            won = x["fav_won"] == "True"
            fires.append({"event": k, "cost": c, "won": won, "r": (1 / c - 1) if won else -1.0})
    pm = loss_rate(len(fires), sum(not f["won"] for f in fires), float(np.mean([f["cost"] for f in fires])), [f["r"] for f in fires])
    fw_r = [0.05] * 10 + [-1.0, -1.0]
    fwd = loss_rate(12, 2, 0.93, None)
    fwd["old_score_d"] = float(np.mean(fw_r) / np.std(fw_r, ddof=1))
    fwd["note"] = "12 two_venue rows from 6 meetings; mean cost 0.93 is the record's typical entry (0.90-0.94); rows within a meeting are not independent"
    return save("P2_LR1_partial", {"polymarket_g10_backtest": pm, "forward_record": fwd,
                                   "note": "Kalshi N1 fires are scored in P2_kalshi.json once the download finishes."})


# ---------------- EX1 ----------------
def ex1():
    return save("P2_EX1", {"rule": "a maker link is paper-ready only with a measured fill rate and a queue-adjusted markout",
                           "touch_maker_old_reading": "+0.80 to +0.93c per fill (front of queue, Kalshi MLB, 396 games)",
                           "touch_maker_new_reading": "-0.19c [-1.01, +0.04] per fill behind a real queue; 17 fills in 1,634 joins (1.0%)",
                           "polymarket_maker_old": "best-evidenced experiment (Kalshi leads Polymarket, t 5.3)",
                           "polymarket_maker_new": "not ready: 0 fills measured (B-maker-pmus, K-maker-kalshi)",
                           "source": "research_ledger 2026-10-15, 2026-10-19; forward_tests 2026-12-14"})


if __name__ == "__main__":
    os.makedirs(RES, exist_ok=True)
    for f in (fd1, f1, ty1, lr1_partial, ex1):
        r = f()
        print(f.__name__, json.dumps(r)[:900], "\n")
