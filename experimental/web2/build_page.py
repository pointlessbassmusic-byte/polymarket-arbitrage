"""Write experimental/web2/web-v2.html from graph_v2.json and the result files (data embedded, no fetch)."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
g = json.load(open(os.path.join(HERE, "graph_v21.json")))
res = {}
for f in ("N1_N3.json", "N1_N3_fed_g10.json", "R1.json", "P2_compare.json", "P2_kalshi.json"):
    p = os.path.join(HERE, "results", f)
    if os.path.exists(p):
        res[f[:-5]] = json.load(open(p))
e3c = json.load(open(os.path.join(HERE, "..", "results", "E3_correction_2026-12-15.json")))
keep = ["w_v21", "ready_v21", "why_not_v21", "k_used", "id", "from", "to", "target", "d_is", "n_is", "d_fw", "n_fw", "w", "w_amended", "paper_ready", "paper_ready_amended",
        "registered", "f_rec", "f_rep", "deep_reference", "depth_gated", "note", "soil", "family", "t_fw", "approx"]
data = {"links": [{k: l.get(k) for k in keep} for l in g["links"]], "old": g["old_web"], "summary": g["summary"], "res": res, "e3c": e3c, "items": g["items"], "cmp": res.get("P2_compare")}
tpl = open(os.path.join(HERE, "page_template.html")).read()
n = res.get("N1_N3") or res.get("N1_N3_fed_g10")
kal = ("Kalshi's central-bank history, tested today: " + n["N1_verdict"] + " for Fed and G10 at 0.90.") if n else "Tests of that rule on Kalshi's central-bank history are still downloading."
ready = [l for l in g["links"] if l["ready_v21"]]
old_ready = sum(1 for l in g["links"] if l["paper_ready_amended"])
cmp = res.get("P2_compare") or {}
dd = cmp.get("discount", {})
lead = (f"Version 2.1 keeps {len(ready)} paper-ready links (v2 had {old_ready}), all ETF and index rules. "
        f"Measuring decay by family instead of with one flat discount halves the error on held-out history "
        f"({dd.get('weighted_mse_old_k031', 0)*1000:.2f} to {dd.get('weighted_mse_new_family', 0)*1000:.2f}). "
        "Scoring short-volatility rules by their loss rate would have flagged the central-bank backtest as unproven before its forward losses. "
        "No prediction-market link is ready. " + kal)
tpl = tpl.replace("LEAD;", json.dumps(lead) + ";")
open(os.path.join(HERE, "web-v2.html"), "w").write(tpl.replace("/*DATA*/null", json.dumps(data)))
print("written", len(tpl))
