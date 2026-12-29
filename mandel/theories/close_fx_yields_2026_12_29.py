"""Record the one registered read of T-1163, T-1164 and T-1041's first stage (origin/kalshi/status e2ccc8d), and register T-1170, the later months. Run once."""
import json
import subprocess

from mandel.experiments.run import REGISTRY, save_registry
from mandel.ledger import Ledger

SRC = "origin/kalshi/status e2ccc8d, t1163.json"
T = {
    "id": "T-1170", "slug": "yen-15m-run-reversal-at-the-ask-forward", "kind": "market-structure",
    "claim": "On Kalshi's 15-minute dollar-yen market from 2026-12-29 to 2027-03-31, after three or more windows in a row went one way, buying the reversal side at the ask one minute into the next window makes money after the taker fee.",
    "origin": ["T-1163"],
    "trial": {
        "statistic": "mean of 100 x (won) less the ask less the taker fee, cents a contract; t the smaller of window and day clustering", "null": "mean at or below zero, or t below 2.0",
        "procedure": "T-1163's rule, prices and scoring unchanged (mandel/live/kalshi_jobs/t1163_fx_yields.py) for KXUSDJPY15M on the new dates, read once after 2027-03-31.",
        "data": "Kalshi listings, results and one-minute candles through the server's read-only reader.", "min_n": 900,
        "pass": "mean above zero with t at least 2.0 and both halves above zero. The other three currencies are printed and decide nothing. A pass earns a small live test only on the user's word.",
        "controls": "Yen was picked after the read as the best of four series (+2.57c at the ask, t 1.7), so the old months prove nothing and only the new ones count. No early look.",
    },
    "experiments": [], "testable_now": False, "status": "blocked", "blocked_on": "forward days to 2027-03-31", "results": [], "parent": "T-1163", "notes": "pre-registered 2026-12-29. Prior 0.15: the best of four usually falls back, and with an error near 1.5c only an edge of 3c is found reliably.",
}

if __name__ == "__main__":
    j = json.loads(subprocess.run(["git", "show", "e2ccc8d:t1163.json"], capture_output=True, check=True).stdout)
    a, b, c = j["t1163_currencies"], j["t1164_yields"], j["t1041_ties"]
    assert (a["VERDICT"], b["VERDICT"], c["VERDICT"][:4]) == ("PASS", "INCONCLUSIVE", "FAIL")
    raw = json.loads(REGISTRY.read_text())
    R = {t["id"]: t for t in raw["theories"]}
    assert "T-1170" not in R
    for i, s in (("T-1163", "supported"), ("T-1164", "inconclusive"), ("T-1041", "not_supported")):
        R[i].update(status=s, blocked_on="", results=[SRC])
    raw["theories"].append(T)
    save_registry(raw)
    L = Ledger()
    add = lambda t, v, stat, text: print(t, L.append("child.report", {"child": "server job", "tests": [t], "theories": [t], "verdict": v, "source": SRC, "judged": stat, "text": text}, actor="mandel").seq)
    add("T-1163", "supported", {k: a[k] for k in ("judged", "first_half", "second_half", "by_series")},
        "Reversal after three or more: +2.56c against the mid (t 2.85, n 3,413), halves +1.9c and +3.2c, three of four series above zero (yen +5.4c, Australian dollar +2.9c, peso +0.1c, Canadian dollar -0.4c). It does not pay a buyer: -0.31c after the ask and the fee (t -0.4); a resting bid makes +0.16c on touch and -0.67c on strict fills. The lift is mostly the yen. No money follows; the paper bot already trades these series.")
    add("T-1164", "inconclusive", {k: b[k] for k in ("judged", "first_half", "second_half", "by_series")}, "+3.0c against the mid (t 1.6, n 1,365), halves -0.2c and +6.2c; -0.5c for a buyer after the fee.")
    add("T-1041", "not_supported", c, "Stage 1 fails as fixed in advance: the yields carry five decimals and only 2.0 percent of 9,460 windows tie, so there is no tie to harvest.")
    print(L.append("theory.registered", {"theory": T["id"], "claim": T["claim"], "procedure": T["trial"]["procedure"], "pass": T["trial"]["pass"]}, actor="mandel").seq)
