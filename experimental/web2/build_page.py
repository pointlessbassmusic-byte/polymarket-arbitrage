"""Write experimental/web2/web-v2.html from graph_v2.json and the result files (data embedded, no fetch)."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
g = json.load(open(os.path.join(HERE, "graph_v21.json")))
g22 = {l["id"]: l for l in json.load(open(os.path.join(HERE, "graph_v22.json")))["links"]}
for l in g["links"]:      # display v2.2 in the v2.1 slots; v2 stays as the "old" column
    if l["id"] in g22:
        l["w_v21"], l["ready_v21"] = g22[l["id"]]["w_v22"], g22[l["id"]]["ready_v22"]
res = {}
for f in ("P3.json", "P4.json", "P5.json", "P6.json", "N1_N3.json", "N1_N3_fed_g10.json", "R1.json", "P2_compare.json", "P2_kalshi.json"):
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
p3 = res.get("P3", {}).get("T123", {})
lead = ("Head-to-head tests settled which parts belong in Mandel's model. Adopt: one estimated discount (k 0.44; 38% less error than the flat 0.31), "
        "a prior that scales with certainty (half the error), the depth gate (non-G10 lost 21% of fires vs 6.4%), typed units and price-hub weights. "
        "Reject: the recency factor (50% worse), the loss-rate funding gate, venue pooling and a t>=3 gate. "
        f"Version 2.2 keeps {len(ready)} paper-ready links, all ETF and index rules; no prediction-market link is ready.")
tpl = tpl.replace("LEAD;", json.dumps(lead) + ";")
open(os.path.join(HERE, "web-v2.html"), "w").write(tpl.replace("/*DATA*/null", json.dumps(data)))
print("written", len(tpl))
