"""Were the fractional tennis payouts of the SDT-030 arm 1 month final? Re-reads each one's market state, then re-scores with the
unfinished ones left out.   HIST=hist2 python3 void_check.py"""
import json
import os
import time

from common import DATA, US_GATEWAY, session
from rest_score import line, orders, rows

D = DATA / os.environ.get("HIST", "hist2")

if __name__ == "__main__":
    p = D / "payout_state.json"
    S = json.loads(p.read_text()) if p.exists() else {}
    M = list(rows("tennis"))
    for m in M:
        if m["long"] not in (0.0, 0.5, 1.0) and m["slug"] not in S:
            time.sleep(0.35)
            r = session().get(f"{US_GATEWAY}/v1/markets/{m['slug']}/bbo", timeout=20)
            r.raise_for_status()
            d = r.json().get("marketData") or {}
            S[m["slug"]] = [d.get("state"), (d.get("settlementPx") or {}).get("value")]
            p.write_text(json.dumps(S))
    final = lambda s: S[s][0] == "MARKET_STATE_EXPIRED" and S[s][1] is not None
    print("fractional, not one half:", len(S), "final", sum(map(final, S)), "never made final", sum(not final(s) for s in S))
    line("tennis as scored, voids counted", [(o["t"], o["v"] - o["px"]) for o in orders(M)])
    K = [m | ({"long": float(S[m["slug"]][1])} if m["slug"] in S else {}) for m in M if m["slug"] not in S or final(m["slug"])]
    for k in (0, 120):
        O = list(orders(K, k))
        line(f"tennis final payouts only, withdrawn T-{k // 60} min", [(o["t"], o["v"] - o["px"]) for o in O])
        line("   orders the price fell to", [(o["t"], o["v"] - o["px"]) for o in O if o["hit"]])
