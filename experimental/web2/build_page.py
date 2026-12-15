"""Write experimental/web2/web-v2.html from graph_v2.json and the result files (data embedded, no fetch)."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
g = json.load(open(os.path.join(HERE, "graph_v2.json")))
res = {}
for f in ("N1_N3.json", "R1.json"):
    p = os.path.join(HERE, "results", f)
    if os.path.exists(p):
        res[f[:-5]] = json.load(open(p))
e3c = json.load(open(os.path.join(HERE, "..", "results", "E3_correction_2026-12-15.json")))
keep = ["id", "from", "to", "target", "d_is", "n_is", "d_fw", "n_fw", "w", "w_amended", "paper_ready", "paper_ready_amended",
        "registered", "f_rec", "f_rep", "deep_reference", "depth_gated", "note", "soil", "family", "t_fw", "approx"]
data = {"links": [{k: l.get(k) for k in keep} for l in g["links"]], "old": g["old_web"], "summary": g["summary"], "res": res, "e3c": e3c}
tpl = open(os.path.join(HERE, "page_template.html")).read()
n = res.get("N1_N3")
kal = ("Kalshi's central-bank history, tested today: " + n["N1_verdict"] + " for Fed and G10 at 0.90.") if n else "Tests of that rule on Kalshi's central-bank history are still downloading."
ready = [l for l in g["links"] if l["paper_ready_amended"]]
lead = (f"{len(g['links'])} measured links. {len(ready)} ETF and index links pass, led by Treasury month end and variance premiums. "
        "No prediction-market link is ready. The central-bank rule is the only one above zero, barely (+0.007 under A1, below zero under the registered rule), because two forward losses nearly cancel its backtest. " + kal)
tpl = tpl.replace("LEAD;", json.dumps(lead) + ";")
open(os.path.join(HERE, "web-v2.html"), "w").write(tpl.replace("/*DATA*/null", json.dumps(data)))
print("written", len(tpl))
