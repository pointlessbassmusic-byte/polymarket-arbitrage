"""POST HOC sensitivity to N1 (not a verdict, written after N1 was scored): fire on mid = (bid + ask) / 2 >= 0.90 instead of
the ask alone, because the registered ask-only rule fired on empty books (ask 0.97-0.99, no bid). Buy at the ask, as registered.
Writes results/N1_sensitivity_mid.json."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.argv = sys.argv[:1] + ["none"]
import kalshi_cb as K   # noqa: E402
from p2_kalshi import bars   # noqa: E402

ev = {k: e for k, e in K.events().items() if e["group"] in ("Fed", "G10 other")}
fires = []; rng = np.random.default_rng(K.SEED)
for k, e in sorted(ev.items()):
    hit = next(((t, a, b, m) for t, a, b, m in bars(e) if a is not None and b is not None and (a + b) / 2 >= 0.90), None)
    if not hit:
        continue
    t, a, b, m = hit; c = a + K.fee(a); won = m["result"] == "yes"
    fires.append({"bank": e["bank"], "date": e["date"], "ticker": m["ticker"], "ask": a, "bid": b, "hours_before": round((e["D"] - t) / 3600, 1),
                  "won": int(won), "r": (1 / c - 1) if won else -1.0, "cost": c})
out = {"note": "POST HOC sensitivity, not a verdict; a confirmatory version needs its own pre-registration and forward data",
       "fed": K.summ([f for f in fires if f["bank"] == "Fed"], rng), "g10_other": K.summ([f for f in fires if f["bank"] != "Fed"], rng),
       "pooled": K.summ(fires, rng), "losses": [f for f in fires if not f["won"]]}
json.dump(out, open(os.path.join(HERE, "results", "N1_sensitivity_mid.json"), "w"), indent=1)
print(json.dumps({k: v for k, v in out.items()}, indent=1)[:2500])
