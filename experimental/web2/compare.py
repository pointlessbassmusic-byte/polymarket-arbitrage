"""Old (v2) against new (v2.1) on past data and on the forward log. Writes results/P2_compare.json (overwritten each run:
it is a derived view, not a verdict)."""
import json, os
from datetime import datetime, timezone
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
F = json.load(open(os.path.join(HERE, "results", "P2_F1.json")))
LR = json.load(open(os.path.join(HERE, "results", "P2_LR1_partial.json")))
g1 = json.load(open(os.path.join(HERE, "graph_v21.json")))

# 1. discount: predict each rule's second-half d from its first half, family k from the OTHER rules (leave one out)
rows = []
for fam in ("calendar", "variance_premium"):
    rs = list(F[fam].items())
    for i, (k, r) in enumerate(rs):
        oth = [x for j, (_, x) in enumerate(rs) if j != i]
        s = np.array([x["d1"] for x in oth]); o = np.array([x["d2"] for x in oth]); n = np.array([x["n2"] for x in oth], float)
        b = min(1.0, max(0.0, float((n * s * o).sum() / (n * s * s).sum())))
        rows.append({"family": fam, "rule": k, "d1": r["d1"], "d2": r["d2"], "old_pred": 0.31 * r["d1"], "new_pred": b * r["d1"], "k_loo": b, "n2": r["n2"]})
wm = lambda key: sum(x["n2"] * (x[key] - x["d2"]) ** 2 for x in rows) / sum(x["n2"] for x in rows)
disc = {"rules": rows, "weighted_mse_old_k031": wm("old_pred"), "weighted_mse_new_family": wm("new_pred"),
        "weighted_mse_no_discount": sum(x["n2"] * (x["d1"] - x["d2"]) ** 2 for x in rows) / sum(x["n2"] for x in rows)}

# 2. ready sets on the trackers' out-of-sample sessions
o = json.load(open(os.path.join(ROOT, "mandel/state/tracker/oos_tracking.json"))); T = {x["key"]: x for x in o["trackers"]}
def oos(sel):
    xs = [T[l["id"][4:]] for l in g1["links"] if l["id"].startswith("etf:") and sel(l) and l["id"][4:] in T and T[l["id"][4:]].get("oos_mean") is not None]
    n = np.array([x["oos_distinct_holds"] for x in xs], float); d = np.array([x["oos_mean"] / x["is_sd"] * (x.get("expect") or 1) for x in xs])
    return {"links": len(xs), "obs": int(n.sum()), "oos_d": float((n * d).sum() / n.sum()) if n.sum() else None, "keys": [x["key"] for x in xs]}
ready = {"v2": oos(lambda l: l["paper_ready_amended"]), "v21": oos(lambda l: l["ready_v21"]),
         "dropped": oos(lambda l: l["paper_ready_amended"] and not l["ready_v21"])}

# 3. the short-volatility member, old score against new score, then what the forward record did
cb = {"old_score_backtest_d": LR["polymarket_g10_backtest"]["old_score_d"], "new_verdict_backtest": LR["polymarket_g10_backtest"]["verdict"],
      "new_q95": LR["polymarket_g10_backtest"]["q95"], "breakeven": LR["polymarket_g10_backtest"]["breakeven_q"],
      "forward_after": "12 rows, 2 lost, -12.5% a row (both RBNZ, October)"}

# 4. forward log: latest recorder run
fw = []
p = os.path.join(HERE, "forward", "recorder.jsonl")
if os.path.exists(p):
    rr = [json.loads(l) for l in open(p)]
    last = max((r["ts"] for r in rr if r["kind"] == "forecast"), default=None)
    fw = [r for r in rr if r["kind"] == "forecast" and r["ts"] == last]
out = {"made_at": datetime.now(timezone.utc).isoformat(), "discount": disc, "ready_oos": ready, "short_vol_member": cb,
       "forward_latest": [{k: r.get(k) for k in ("bank", "bucket", "decision", "kalshi_ask", "poly_ask", "regime", "our_p", "old_rule_fire", "new_rule_fire")} for r in fw]}
json.dump(out, open(os.path.join(HERE, "results", "P2_compare.json"), "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "discount"}, indent=1)[:1500])
print("mse old/new/none", disc["weighted_mse_old_k031"], disc["weighted_mse_new_family"], disc["weighted_mse_no_discount"])
