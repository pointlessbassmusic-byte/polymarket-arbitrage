"""P6 (PREREGISTRATION_P6.md @ 722f33b). Writes results/P6.json once."""
import datetime as dt, json, math, os, sys
from collections import defaultdict
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from recency import overnight, preholiday, tom, month_end   # noqa: E402
from overlooked import series                                # noqa: E402
import p3                                                     # noqa: E402

SEED = 20261215; rng = np.random.default_rng(SEED)


def tom_net(sym):
    xs = tom(sym); out = []; prev = None
    for d, r in xs:
        out.append((d, r - (2.0 if prev is None or (d - prev).days > 5 else 0.0))); prev = d
    return out


def fisher(a, b, c, d):
    from math import comb
    n1, n2, k = a + b, c + d, a + c
    return sum(comb(n1, x) * comb(n2, k - x) for x in range(a, min(n1, k) + 1)) / comb(n1 + n2, k)


# ---------- G1 risk parity ----------
def g1():
    R = {"overnight QQQ": overnight("QQQ"), "overnight IWM": overnight("IWM"), "pre-holiday IWM": [(d, r - 2) for d, r in preholiday("IWM")],
         "turn of month SPY": tom_net("SPY"), "IEF month end": [(d, r - 2) for d, r in month_end("IEF")]}
    rows = []
    for Y in range(2008, 2026):
        start = dt.date(Y, 1, 1); s3y = dt.date(Y - 3, 1, 1)
        inv = {}
        for k, xs in R.items():
            tr = [r for d, r in xs if s3y <= d < start]
            risk = np.std(tr, ddof=1) * math.sqrt(len(tr) / 3) if len(tr) > 5 else None
            inv[k] = 1 / risk if risk else 0.0
        t = sum(inv.values()); rp = {k: v / t for k, v in inv.items()}
        yr = lambda sh: sum(sh[k] * 100 * sum(r for d, r in R[k] if d.year == Y) / 1e4 for k in R)
        rows.append({"year": Y, "rp": yr(rp), "equal": yr({k: 0.2 for k in R}), "shares": {k: round(v, 3) for k, v in rp.items()}})
    m = lambda k: float(np.mean([r[k] for r in rows])); s = lambda k: m(k) / float(np.std([r[k] for r in rows], ddof=1))
    p5 = json.load(open(os.path.join(HERE, "results", "P5.json")))
    v = "ADOPT" if s("rp") > s("equal") and m("rp") >= 0.8 * m("equal") else "REJECT"
    return {"mean": {"risk_parity": m("rp"), "equal": m("equal"), "v22": p5["mean_dollars_per_100_per_year"]["v22"]},
            "sharpe": {"risk_parity": s("rp"), "equal": s("equal"), "v22": p5["yearly_sharpe"]["v22"]},
            "worst": {"risk_parity": min(r["rp"] for r in rows), "equal": min(r["equal"] for r in rows)}, "verdict": v, "years": rows}


# ---------- G2 change-point stop ----------
def g2():
    diffs = []; det = []
    for f, name, pairs in p3.instances():
        s1, s2, s3 = p3.thirds(pairs); is_ = s1 + s2
        dis, nis = p3.dstat(is_)
        if dis * math.sqrt(nis) < 2:
            continue
        mu, sd = float(np.mean(is_)), float(np.std(is_, ddof=1))
        c = 0.0; stop = None; on = off = 0.0
        for i, x in enumerate(s3):
            z = (x - mu) / sd
            on += x / sd
            if stop is None:
                off += x / sd
                c = min(0.0, c + z + 0.5)
                if c < -5:
                    stop = i
        diffs.append(off - on); det.append({"name": name, "family": f, "n3": len(s3), "stopped_at": stop, "always_on": on, "with_stop": off})
    diffs = np.array(diffs); boots = [diffs[rng.integers(0, len(diffs), len(diffs))].sum() for _ in range(2000)]
    lo = float(np.percentile(boots, 5)); tot = float(diffs.sum())
    return {"n": len(diffs), "sum_difference_sd_units": tot, "p5": lo, "stopped": sum(d["stopped_at"] is not None for d in det),
            "verdict": "ADOPT" if tot > 0 and lo > 0 else ("REJECT" if tot <= 0 else "FORWARD"), "instances": det}


# ---------- G3 cross-sectional VRP ----------
def g3():
    pairs = [("cboe-VIX-history", "SPY"), ("cboe-VXN-history", "QQQ"), ("cboe-RVX-history", "IWM"), ("cboe-GVZ-history", "GLD"),
             ("cboe-OVX-history", "USO"), ("cboe-VXTLT-history", "TLT")]
    daily = {}
    for iv, u in pairs:
        ivs = series(iv); px = series("daily-history-" + u, "adjclose"); days = sorted(px)
        r = {days[i]: math.log(px[days[i]] / px[days[i - 1]]) for i in range(1, len(days))}
        v = {}
        for i in range(len(days) - 21):
            d = days[i]
            if d in ivs and ivs[d]:
                v[d] = (ivs[d] / 100) ** 2 * 1e4 - 12 * sum(r[days[j]] ** 2 for j in range(i + 1, i + 22)) * 1e4
        daily[u] = v
    common = sorted(set.intersection(*[set(v) for v in daily.values()]))
    ent = common[::21]
    hist = defaultdict(list); diff = []
    for d in ent:
        if all(len(hist[u]) >= 12 for u in daily):
            sc = {u: np.mean(hist[u][-12:]) / np.std(hist[u][-12:], ddof=1) for u in daily}
            nx = {u: daily[u][d] / np.std(hist[u][-12:], ddof=1) for u in daily}
            top = sorted(sc, key=lambda u: -sc[u])[:3]
            diff.append(np.mean([nx[u] for u in top]) - np.mean(list(nx.values())))
        for u in daily:
            hist[u].append(daily[u][d])
    diff = np.array(diff); t = float(diff.mean() / (diff.std(ddof=1) / math.sqrt(len(diff))))
    return {"entries": len(diff), "first": str(ent[0]), "mean_top3_minus_all": float(diff.mean()), "t": t,
            "verdict": "ADOPT" if diff.mean() > 0 and t >= 2 else ("FORWARD" if diff.mean() > 0 else "REJECT"),
            "note": "entries overlap in information only through the trailing window; outcomes are non-overlapping 21-session windows"}


# ---------- G4 ETF overnight selection ----------
def g4():
    on = {s: overnight(s) for s in p3.EQ}
    rows = []
    for Y in range(2006, 2026):
        start = dt.date(Y, 1, 1); s5 = dt.date(Y - 5, 1, 1)
        sc = {}
        for s, xs in on.items():
            tr = [r for d, r in xs if s5 <= d < start]
            if len(tr) > 500:
                sc[s] = np.mean(tr) / np.std(tr, ddof=1)
        top = sorted(sc, key=lambda s: -sc[s])[:5]
        nxt = {s: np.mean([r for d, r in on[s] if d.year == Y]) for s in sc}
        rows.append({"year": Y, "top5": float(np.mean([nxt[s] for s in top])), "fixed": float(np.mean([nxt["QQQ"], nxt["IWM"]])),
                     "all": float(np.mean(list(nxt.values()))), "picked": top})
    d1 = np.array([r["top5"] - r["fixed"] for r in rows]); d2 = np.array([r["top5"] - r["all"] for r in rows])
    t = lambda d: float(d.mean() / (d.std(ddof=1) / math.sqrt(len(d))))
    ok = d1.mean() > 0 and d2.mean() > 0 and t(d1) >= 2 and t(d2) >= 2
    return {"mean_bp_per_night": {k: float(np.mean([r[k] for r in rows])) for k in ("top5", "fixed", "all")},
            "t_vs_fixed": t(d1), "t_vs_all": t(d2), "verdict": "ADOPT" if ok else ("FORWARD" if d1.mean() > 0 and d2.mean() > 0 else "REJECT"), "years": rows}


# ---------- G5 / G6 Kalshi ----------
def g56():
    sys.argv = sys.argv[:1] + ["none"]
    import kalshi_cb as K
    from p2_kalshi import bars
    ev = K.events()
    fires = [f for f in K.fires(ev, 0.90, 2.0) if f["group"] == "non-G10"]
    byev = {e["event"]: e for e in ev.values()}
    for f in fires:
        t = int(datetime_ts(f["entry_ts"]))
        b = next((x for x in bars(byev[f["event"]]) if x[0] == t and x[3]["ticker"] == f["ticker"]), None)
        f["bid"] = b[2] if b else None
        f["wide"] = f["bid"] is None or (f["ask"] - f["bid"]) >= 0.05
    a = sum(1 - f["won"] for f in fires if f["wide"]); b_ = sum(f["won"] for f in fires if f["wide"])
    c = sum(1 - f["won"] for f in fires if not f["wide"]); d = sum(f["won"] for f in fires if not f["wide"])
    p = fisher(a, b_, c, d) if (a + b_) and (c + d) else None
    g5 = {"wide": {"n": a + b_, "losses": a}, "narrow": {"n": c + d, "losses": c}, "fisher_p": p,
          "verdict": "PASS" if p is not None and p < 0.05 and a / (a + b_) > c / max(1, c + d) else "FAIL"}
    late = []
    for k, e in ev.items():
        if e["group"] not in ("Fed", "G10 other"):
            continue
        hit = next(((t, a_, b2, m) for t, a_, b2, m in bars(e) if t >= e["D"] - 48 * 3600 and a_ is not None and b2 is not None and (a_ + b2) / 2 >= 0.90), None)
        if hit:
            t, a_, b2, m = hit; cst = a_ + K.fee(a_); won = m["result"] == "yes"
            late.append({"bank": e["bank"], "date": e["date"], "r": (1 / cst - 1) if won else -1.0, "won": int(won)})
    g6 = {"n": len(late), "losses": sum(1 - x["won"] for x in late), "mean_r": float(np.mean([x["r"] for x in late])) if late else None,
          "note": "exploratory and tainted: the idea came from N3; the forward version is the test"}
    return g5, g6


def datetime_ts(s):
    return dt.datetime.fromisoformat(s).timestamp()


if __name__ == "__main__":
    p = os.path.join(HERE, "results", "P6.json")
    if os.path.exists(p):
        print("exists"); raise SystemExit
    out = {"G1": g1(), "G2": g2(), "G3": g3(), "G4": g4()}
    out["G5"], out["G6"] = g56()
    out["scored_at"] = dt.datetime.now(dt.timezone.utc).isoformat(); out["preregistration"] = "experimental/web2/PREREGISTRATION_P6.md @ 722f33b"
    json.dump(out, open(p, "w"), indent=1)
    for k in ("G1", "G2", "G3", "G4", "G5", "G6"):
        print(k, json.dumps({a: b for a, b in out[k].items() if a not in ("years", "instances")})[:600])
