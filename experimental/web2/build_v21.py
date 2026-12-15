"""Web v2.1: v2 (graph_v2.json) plus the overlooked items that held up on past data. Writes graph_v21.json with old and new
side by side for every link. Rules: PREREGISTRATION_P2.md @ 88e0eda, applied as the results directed (see 'items')."""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from overlooked import recorded_p, bh_cutoff, norm_sf   # noqa: E402
from units import UNIT_CLASS   # noqa: E402

R = lambda n: json.load(open(os.path.join(HERE, "results", n + ".json"))) if os.path.exists(os.path.join(HERE, "results", n + ".json")) else None
g = json.load(open(os.path.join(HERE, "graph_v2.json")))
F1, FD1, LR, KAL = R("P2_F1"), R("P2_FD1"), R("P2_LR1_partial"), R("P2_kalshi")
SE_BETA, N0 = 0.662, 30
CAL = ("T-549", "T-349", "T-574", "T-59", "T-345")
VRP = ("T-48", "T-50", "T-63", "T-64", "T-49", "T-540", "T-175")
SHORT_VOL = ("pm:ois-cb-buckets", "pm:kalshi-cb-g10", "pm:kalshi-cb-nong10", "pm:kalshi-cb-band")
MAKER = ("pm:kalshi-pm-maker", "pm:touch-queue")


def family(l):
    t = (l.get("theory") or "")
    if t.startswith(CAL) and l["id"].startswith("etf:"):
        return "calendar"
    if t in VRP:
        return "variance_premium"
    return None


rp = recorded_p(); cut = bh_cutoff()
fams = {"calendar": F1["calendar_family"], "variance_premium": F1["variance_premium_family"]}
out = []
for l in g["links"]:
    key = l["id"].split(":", 1)[1]
    n = dict(l); reasons = []
    # item 4: unit class
    if l["id"].startswith("etf:") and UNIT_CLASS.get(key) == "descriptive":
        continue
    # item 2: family carry-over
    fam = family(l); k = fams[fam]["k_used"] if fam else 0.31
    d_is, n_is, d_fw, n_fw = l["d_is"], l["n_is"], l["d_fw"], l["n_fw"] or 0
    if d_is is None:
        base = (d_fw or 0) * n_fw / (n_fw + N0) if n_fw else 0.0
    else:
        n0 = max(N0, 1 / (SE_BETA * abs(d_is)) ** 2) if d_is else N0           # A1
        base = (n0 * k * d_is + n_fw * (d_fw or 0)) / (n0 + n_fw)
    w = base * l["f_rec"] * l["f_rep"]
    if l.get("deep_reference") is False and w > 0:
        w = 0.0
    ready = l["paper_ready_amended"] and w > 0
    if not l["paper_ready_amended"]:
        reasons.append("not ready in v2")
    # item 1: false discoveries (BH q = 0.10 on recorded p; else the link's own in-sample t against the same cut-off)
    th = l.get("theory")
    if th and th in rp:
        fd_ok = rp[th][0] <= cut; fd_src = f"recorded p {rp[th][0]:.3g}"
    elif d_is is not None and n_is:
        pt = 2 * norm_sf(abs(d_is) * math.sqrt(n_is)); fd_ok = pt <= cut; fd_src = f"p from in-sample t {pt:.3g}"
    else:
        fd_ok, fd_src = False, "no p"
    if not fd_ok:
        ready = False; reasons.append(f"fails BH q=0.10 ({fd_src}, cut-off {cut:.3g})")
    # item 2: family verdict
    if fam and not fams[fam]["family_ready"]:
        ready = False; reasons.append(f"{fam} family not ready")
    # item 5: short-volatility links need the loss-rate bound
    if l["id"] in SHORT_VOL:
        lr = LR["forward_record"] if l["id"] == "pm:ois-cb-buckets" else (KAL or {}).get("LR1_kalshi_fed_g10") or LR["polymarket_g10_backtest"]
        if lr.get("verdict") != "PASS":
            ready = False; reasons.append(f"loss-rate bound {lr.get('q95', 0):.3f} >= breakeven {lr.get('breakeven_q', 0):.3f}")
    # item 8: maker links need measured fills
    if l["id"] in MAKER:
        ready = False; reasons.append("no queue-adjusted fills measured")
    n.update({"family": fam, "k_used": k, "w_v21": w, "ready_v21": bool(ready), "fd_ok": fd_ok, "fd_source": fd_src,
              "why_not_v21": reasons, "changed": bool(ready) != bool(l["paper_ready_amended"]) or abs(w - l["w_amended"]) > 1e-4})
    out.append(n)

items = {
 "1 false discoveries": f"kept as Benjamini-Hochberg q=0.10 (cut-off p {cut:.3g}); the t>=3 gate is dropped: on past data all 6 rules with first-half t<3 stayed positive in the second half (F1)",
 "2 families": f"kept: calendar carry-over {fams['calendar']['beta']:.2f} (k {fams['calendar']['k_used']:.2f}), variance premium {fams['variance_premium']['beta']:.2f} (k {fams['variance_premium']['k_used']:.2f}); both families ready",
 "3 redundant capture": "kept: recorder.py runs keyless and independent of the Linode box; forward log experimental/web2/forward/recorder.jsonl",
 "4 typed measurements": "kept: units.py refuses to pool descriptive trackers; E3 re-run through it reproduces the correction",
 "5 loss rate": "kept: short-volatility links need q95 below breakeven. It flags the Polymarket G10 backtest (57 wins, 0 losses) as unproven at a 0.978 entry; Kalshi's 78 fires then lost 5 (q95 12% vs breakeven 2.7%)",
 "6 forecast log": "kept: every recorder row carries our probability, the price and the time; settlement rows follow",
 "7 venue pooling": "pending PV1" if not KAL else ("kept" if KAL["PV1"].get("verdict") == "PASS" else f"dropped: PV1 {KAL['PV1'].get('verdict')} (pooled minus better venue {KAL['PV1'].get('pool_minus_better', float('nan')):+.4f} Brier)"),
 "8 execution first": "kept as a rule; it changes no current verdict (both maker links were already not ready)",
 "9 leak checks": "kept: preflight.py; first run found the DVOL open stamp handled, 1% stale prints, and 53% of E2 rows at the rail (a caveat on E2)",
 "10 regime label": "pending RG1" if not KAL else f"kept as a label; RG1 {KAL['RG1'].get('verdict')}",
}
res = {"as_of": g["as_of"], "base": "graph_v2.json", "items": items, "links": sorted(out, key=lambda l: -l["w_v21"]),
       "summary": {"links": len(out), "ready_v2": sum(l["paper_ready_amended"] for l in out), "ready_v21": sum(l["ready_v21"] for l in out),
                   "changed": sum(l["changed"] for l in out)}, "old_web": g["old_web"]}
json.dump(res, open(os.path.join(HERE, "graph_v21.json"), "w"), indent=1)
print(json.dumps(res["summary"]))
for l in res["links"]:
    print(f"{l['w_amended']:+.4f} -> {l['w_v21']:+.4f}  {'R' if l['paper_ready_amended'] else '.'} -> {'R' if l['ready_v21'] else '.'}  {l['from'][:34]:34} {'; '.join(l['why_not_v21'])[:90]}")
