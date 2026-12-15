"""Web v2.2: only the parts that won a pre-registered head-to-head (P3, P4) or are correctness fixes.
- discount k = 0.44, one value estimated on past instances (P3 T1 ADOPT; P4: families not proven, so one k)
- A1 prior strength (P3 T2 ADOPT), se from the pooled estimate
- no recency factor (P3 T3 REJECT)
- depth gate (N1 depth contrast PASS)
- typed units (correctness)
- loss-rate bound reported, not a funding gate (P3 T4 REJECT); BH reported, not a gate (FORWARD)
- maker links need measured fills (policy already in force in sportsbot)
Writes graph_v22.json with v2, v2.1 and v2.2 weights side by side."""
import json, math, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from units import UNIT_CLASS   # noqa: E402

P4 = json.load(open(os.path.join(HERE, "results", "P4.json"))); P3 = json.load(open(os.path.join(HERE, "results", "P3.json")))
K = P4["k_global"]
# pooled se of the carry-over estimate from P3's estimation step (both families together)
fam = P3["T123"]["families"]; SE = 1 / math.sqrt(sum(1 / v["se"] ** 2 for v in fam.values()))
N0 = 30
v21 = {l["id"]: l for l in json.load(open(os.path.join(HERE, "graph_v21.json")))["links"]}
g = json.load(open(os.path.join(HERE, "graph_v2.json")))
MAKER = ("pm:kalshi-pm-maker", "pm:touch-queue")
out = []
for l in g["links"]:
    key = l["id"].split(":", 1)[1]
    if l["id"].startswith("etf:") and UNIT_CLASS.get(key) == "descriptive":
        continue
    d_is, n_fw, d_fw = l["d_is"], l["n_fw"] or 0, l["d_fw"]
    if d_is is None:
        base = (d_fw or 0) * n_fw / (n_fw + N0) if n_fw else 0.0
    else:
        n0 = max(N0, 1 / (SE * abs(d_is)) ** 2) if d_is else N0
        base = (n0 * K * d_is + n_fw * (d_fw or 0)) / (n0 + n_fw)
    w = base * l["f_rep"]                                   # no recency factor
    gated = l.get("deep_reference") is False and w > 0
    if gated:
        w = 0.0
    t_fw = l.get("t_fw")
    passed = l["registered"].startswith(("supported", "PASS"))
    ready = w > 0 and passed and not l["trade_fail"] and (t_fw is None or t_fw > -2) and l["id"] not in MAKER
    o = v21.get(l["id"], {})
    out.append({"id": l["id"], "from": l["from"], "target": l["target"], "registered": l["registered"],
                "w_v2": l["w_amended"], "ready_v2": l["paper_ready_amended"], "w_v21": o.get("w_v21"), "ready_v21": o.get("ready_v21"),
                "w_v22": w, "ready_v22": bool(ready), "depth_gated": gated,
                "diagnostics": {"bh_ok": o.get("fd_ok"), "bh_source": o.get("fd_source"), "family": o.get("family")}})
out.sort(key=lambda x: -x["w_v22"])
res = {"k": K, "se": SE, "links": out, "summary": {"links": len(out), "ready_v2": sum(x["ready_v2"] for x in out),
       "ready_v21": sum(bool(x["ready_v21"]) for x in out), "ready_v22": sum(x["ready_v22"] for x in out)}}
json.dump(res, open(os.path.join(HERE, "graph_v22.json"), "w"), indent=1)
print(res["summary"], "k", round(K, 3), "se", round(SE, 4))
for x in out:
    flip = "" if x["ready_v22"] == x["ready_v2"] else ("  + added" if x["ready_v22"] else "  - removed")
    print(f"{x['w_v2']:+.4f} {x['w_v22']:+.4f} {'R' if x['ready_v22'] else '.'} {x['from'][:40]}{flip}")
