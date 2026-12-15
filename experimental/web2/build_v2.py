"""Build web v2 (rules: experimental/web2/PREREGISTRATION.md @ 2dcc4e4, Part 1).

Reads: mandel/state/tracker/oos_tracking.json, mandel/theories/registry.json, mandel/viz/graph.json (read only),
experimental/web2/{pm_links.json, results/R1.json, results/N1_N3.json}. Writes experimental/web2/graph_v2.json.
Mandel's own graph is not touched.
"""
import json, math, os, re
from datetime import date
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
K, N0 = 0.31, 30
SE_BETA = 0.662   # corrected E3 (experimental/results/E3_correction_2026-12-15.json)
NOT_RETURNS = {"T-515", "T-53"}
SHORT = {"T-549/QQQ": "Overnight QQQ (T-549)", "T-549/IWM": "Overnight IWM (T-549)", "T-332": "IBS < 0.2, SPY (T-332)",
         "T-59": "Turn of month, SPY (T-59)", "T-345/entry-close": "SPY vs TLT month end (T-345a)", "T-345/prev-close": "SPY vs TLT month end (T-345b)",
         "T-349": "Pre-holiday IWM (T-349)", "T-574/FRED": "10y Treasury month end (T-574)", "T-574/IEF": "IEF month end (T-574)",
         "T-574/TLT": "TLT month end (T-574)", "T-48": "SPY variance premium (T-48)", "T-50": "GLD variance premium (T-50)",
         "T-63": "USO variance premium (T-63)", "T-64": "TLT variance premium (T-64)", "T-49": "BTC variance premium (T-49)",
         "T-540": "Short SPY variance at VIX^2 (T-540)", "T-534": "VIX futures roll in contango (T-534)", "T-535": "VIX after spikes (T-535)",
         "T-436": "BTC Monday (T-436)", "T-320": "BTC after a bottom-decile day (T-320)", "T-175": "BTC DVOL over realised (T-175)"}   # not tradeable returns (same exclusion as the E3 correction)
TODAY = date(2026, 12, 15)
REP = {"yes": 1.0, "untested": 0.5, "pending N1": 0.5, "failed": 0.25}


def jl(p):
    return json.load(open(os.path.join(ROOT, p)))


def w0(d_is, n_is, d_fw, n_fw):
    n_fw = n_fw or 0
    if d_is is None and not n_fw:
        return 0.0
    if d_is is None:
        return d_fw * n_fw / (n_fw + N0)
    return (N0 * K * d_is + n_fw * (d_fw or 0)) / (N0 + n_fw)


def f_rec_default(last):
    if not last:
        return 0.5
    yrs = (TODAY - date.fromisoformat(last[:10])).days / 365.25
    return 1.0 if yrs <= 3 else 0.5 ** (yrs / 5)


def soil_scores(th):
    """E1's model (same features, same fit), applied to every theory. Triage only."""
    num = lambda t: int(re.sub(r"\D", "", t) or 0)
    dec = sorted([t for t in th if t["status"] in ("supported", "not_supported")], key=lambda t: num(t["id"]))
    train = dec[: int(round(0.6 * len(dec)))]
    toks = lambda t: {x.strip().lower() for x in re.split(r"[,;]", str(t.get("trial", {}).get("data", "") or "")) if x.strip()}
    cnt = {}
    for t in train:
        for x in toks(t):
            cnt[x] = cnt.get(x, 0) + 1
    vocab = sorted(x for x, c in cnt.items() if c >= 5)
    kinds = sorted({t["kind"] for t in train}); prefs = sorted({o.split(":")[0] for t in train for o in t.get("origin", [])})

    def f(t):
        v = [1.0] + [1.0 if t["kind"] == k else 0.0 for k in kinds]
        op = {o.split(":")[0] for o in t.get("origin", [])}
        v += [1.0 if p in op else 0.0 for p in prefs] + [1.0 if t.get(k) else 0.0 for k in ("parent", "web_sweep", "supersedes")]
        try:
            v += [math.log10(max(float(t.get("trial", {}).get("min_n")), 1.0)), 0.0]
        except (TypeError, ValueError):
            v += [0.0, 1.0]
        tk = toks(t)
        return v + [1.0 if x in tk else 0.0 for x in vocab]

    X = np.array([f(t) for t in train]); y = np.array([t["status"] == "supported" for t in train], float)
    w = np.zeros(X.shape[1]); lam = np.eye(len(w)); lam[0, 0] = 0
    for _ in range(100):
        p = 1 / (1 + np.exp(-X @ w)); step = np.linalg.solve(X.T @ (X * (p * (1 - p))[:, None]) + lam, X.T @ (p - y) + lam @ w); w -= step
        if np.abs(step).max() < 1e-9:
            break
    allp = {t["id"]: float(1 / (1 + math.exp(-np.dot(f(t), w)))) for t in th}
    cut = np.percentile(list(allp.values()), [33.3, 66.7])
    return {k: {"p": v, "third": "low" if v < cut[0] else ("mid" if v < cut[1] else "high")} for k, v in allp.items()}


def main():
    th = jl("mandel/theories/registry.json")["theories"]; byid = {t["id"]: t for t in th}
    soil = soil_scores(th)
    oos = jl("mandel/state/tracker/oos_tracking.json")
    r1p = os.path.join(HERE, "results", "R1.json"); r1 = json.load(open(r1p)) if os.path.exists(r1p) else {}
    r1map = {"T-549/QQQ": "T-549 overnight QQQ", "T-549/IWM": "T-549 overnight IWM", "T-349": "T-349 pre-holiday IWM", "T-574/IEF": "T-574 IEF month end"}
    links = []
    trk = [x for x in oos["trackers"] if not x.get("same_series_as") and x.get("is_sd") and x["key"] not in NOT_RETURNS]
    fam = {}
    for x in trk:
        fam.setdefault(x["theory_id"], []).append(x["key"])
    for x in trk:
        e = x.get("expect") or 1
        d_is = x["is_mean"] / x["is_sd"] * e
        n_fw = x.get("oos_distinct_holds") or 0
        d_fw = (x["oos_mean"] / x["is_sd"] * e) if n_fw else None
        rk = r1map.get(x["key"])
        frec = r1[rk]["f_rec"] if rk in r1 else f_rec_default(x.get("is_last"))
        rep = "yes" if len(fam[x["theory_id"]]) > 1 else "untested"
        t = byid.get(x["theory_id"], {})
        links.append({"id": "etf:" + x["key"], "from": SHORT.get(x["key"], x["key"]), "to": "hub:etf", "target": (t.get("claim") or x["rule"])[:160],
                      "family": x.get("family"), "d_is": d_is, "n_is": x["is_n"], "d_fw": d_fw, "n_fw": n_fw,
                      "last_data": x.get("oos_last") or x.get("is_last"), "replication": rep, "deep_reference": None,
                      "registered": "supported (" + x["theory_id"] + ")", "trade_fail": False, "approx": False,
                      "f_rec_source": "R1" if rk in r1 else "default", "f_rec": frec, "theory": x["theory_id"],
                      "soil": soil.get(x["theory_id"]), "source": "oos_tracking.json " + x["key"]})
    pm = json.load(open(os.path.join(HERE, "pm_links.json")))["links"]
    n1p = os.path.join(HERE, "results", "N1_N3.json")
    if not os.path.exists(n1p):
        n1p = os.path.join(HERE, "results", "N1_N3_fed_g10.json")
    n1 = json.load(open(n1p)) if os.path.exists(n1p) else None
    if n1:
        g = n1["N1_Fed_plus_G10"]
        for l in pm:
            if l["id"] == "pm:ois-cb-buckets":
                l["replication"] = "yes" if n1["N1_verdict"] == "PASS" else "failed"
        def add(idn, frm, tgt, s, deep, verdict, note):
            if not s.get("n"):
                return
            sd = s.get("sd_r") or 0
            d = s["mean_r"] / max(sd, 0.295) if s["n"] > 1 else 0.0   # sd floored at the breakeven-loss sd
            pm.append({"id": idn, "from": frm, "to": "hub:pm", "target": tgt, "d_is": d, "n_is": s["n"], "d_fw": None, "n_fw": 0,
                       "last_data": s["last"], "replication": "yes" if verdict == "PASS" else "untested", "deep_reference": deep,
                       "registered": f"{verdict} (N-test, web2 prereg 2dcc4e4)", "trade_fail": verdict != "PASS", "approx": False,
                       "note": note, "source": "experimental/web2/results/N1_N3.json"})
        add("pm:kalshi-cb-g10", "OIS, Kalshi Fed + G10 at 0.90", "Kalshi Fed + G10 buckets >= 0.90", g, True, n1["N1_verdict"],
            f"{g['n']} fires, {g['losses']} losses, mean {g['mean_r']*100:+.2f}% a fire, lower bound {g['lower_95_one_sided']*100:+.2f}%")
        s = n1["N1c_non_G10"]
        add("pm:kalshi-cb-nong10", "Shallow local rate markets", "Kalshi non-G10 buckets >= 0.90", s, False,
            "PASS" if s.get("n") and s["mean_r"] > 0 and s["lower_95_one_sided"] > 0 else "FAIL",
            f"{s.get('n')} fires, {s.get('losses')} losses, mean {s.get('mean_r', 0)*100:+.2f}%")
        s = n1["N2_band_080_090_Fed_plus_G10"]
        add("pm:kalshi-cb-band", "OIS, Kalshi band 0.80-0.90", "Kalshi Fed + G10 buckets 0.80-0.90", s, True, n1["N2_verdict"],
            f"{s.get('n')} fires, {s.get('losses')} losses, mean {s.get('mean_r', 0)*100:+.2f}%")
    for l in pm:
        l.setdefault("f_rec", f_rec_default(l.get("last_data"))); l.setdefault("f_rec_source", "default")
        links.append(l)
    for l in links:
        base = w0(l["d_is"], l["n_is"], l["d_fw"], l["n_fw"])
        frep = REP.get(l["replication"], 0.5)
        w = base * l["f_rec"] * frep
        gated = l.get("deep_reference") is False and w > 0
        if gated:
            w = 0.0
        t_fw = (l["d_fw"] * math.sqrt(l["n_fw"])) if l.get("d_fw") is not None and l["n_fw"] else None
        passed = l["registered"].startswith(("supported", "PASS"))
        ready = w > 0 and passed and not l["trade_fail"] and (t_fw is None or t_fw > -2)
        # Amendment A1 (post hoc, 2026-12-15, needs Mandel's approval): the prior's strength scales with how sure we are of
        # the carry-over, n0 = max(30, 1 / (SE_BETA x |d_is|)^2), so a few forward observations cannot outvote a long history.
        n0a = max(N0, 1 / (SE_BETA * abs(l["d_is"])) ** 2) if l["d_is"] else N0
        nf = l["n_fw"] or 0
        if l["d_is"] is None:
            ba = base
        else:
            ba = (n0a * K * l["d_is"] + nf * (l["d_fw"] or 0)) / (n0a + nf)
        wa = 0.0 if (l.get("deep_reference") is False and ba > 0) else ba * l["f_rec"] * frep
        ready_a = wa > 0 and passed and not l["trade_fail"] and (t_fw is None or t_fw > -2)
        l.update({"n0_amended": n0a, "w_amended": wa, "paper_ready_amended": ready_a})
        l.update({"w0": base, "f_rep": frep, "w": w, "depth_gated": gated, "t_fw": t_fw, "paper_ready": ready,
                  "measured": l["d_is"] is not None or bool(l["n_fw"])})
    old = jl("mandel/viz/graph.json")
    talk = sum(1 for e in old["edges"] if e["type"] in ("provenance", "cooccur", "skeptical", "supports", "tension", "flow"))
    out = {"as_of": str(TODAY), "rules": "experimental/web2/PREREGISTRATION.md @ 2dcc4e4", "k": K, "n0": N0,
           "hubs": [{"id": "hub:pm", "label": "Prediction-market price"}, {"id": "hub:etf", "label": "ETF / index price"}],
           "links": sorted(links, key=lambda l: -l["w"]),
           "old_web": {"nodes": len(old["nodes"]), "edges": len(old["edges"]), "talk_edges_weight_zero_in_v2": talk,
                       "evidence_edges": sum(1 for e in old["edges"] if e["type"] == "evidence")},
           "summary": {"links": len(links), "paper_ready": sum(l["paper_ready"] for l in links),
                       "positive_weight": sum(l["w"] > 0 for l in links), "depth_gated": sum(l["depth_gated"] for l in links),
                       "paper_ready_amended": sum(l["paper_ready_amended"] for l in links)}}
    json.dump(out, open(os.path.join(HERE, "graph_v2.json"), "w"), indent=1)
    print(json.dumps(out["summary"]))
    for l in out["links"]:
        print(f"{l['w']:+.4f} {'READY' if l['paper_ready'] else '     '} A1 {l['w_amended']:+.4f} {'R' if l['paper_ready_amended'] else ' '} {l['id'][:30]:30} w0 {l['w0']:+.3f} rec {l['f_rec']:.2f} rep {l['f_rep']} {l['registered'][:40]}")


if __name__ == "__main__":
    main()
