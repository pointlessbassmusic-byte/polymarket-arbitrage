"""Register T-1163 and T-1164 (does Kalshi price a run's reversal right in its 15-minute currency and Treasury markets?) before any price is read."""
import hashlib
import json
from pathlib import Path

from mandel.experiments.run import REGISTRY, save_registry
from mandel.ledger import Ledger

F = "t1163_fx_yields.py"
SHA = hashlib.sha256((Path(__file__).parents[1] / "live" / "kalshi_jobs" / F).read_bytes()).hexdigest()


def theory(tid, slug, what, names, prior, note):
    return {
        "id": tid, "slug": slug, "kind": "market-structure",
        "claim": f"On Kalshi's 15-minute {what} markets, after three or more windows in a row went one way, the reversal side wins at least 1.5 points more often than its mid price one minute into the next window.",
        "origin": ["user question 2026-12-28", "PS-027", "PS-029", "T-965", "paper sleeve other15"],
        "trial": {
            "statistic": "mean of 100 x (won or not) less the reversal side's mid in cents, all four series pooled; t is the smaller of window and day clustering. Beside it: the return after paying the ask and the taker fee, a resting bid under three fill rules, each series, run length, and runs of one or two",
            "null": "mean below 1.5c, or t below 2.24",
            "procedure": f"mandel/live/kalshi_jobs/{F}, sha256 {SHA}, on the server's read-only reader. Windows from 2026-01-01 or the first listed day to 2026-12-21; a window that is not listed ends a run; price is the candle that ends 60 s in, two-sided and 5c wide or less. Read once, when the status is complete.",
            "data": f"Kalshi listings, results and one-minute candles of {names}. No past price of these series has been read in this project.",
            "min_n": 1000,
            "pass": "mean at least 1.5c with t at least 2.24 (two tests of this family, 5% together), both halves above zero, at least three of the four series above zero. Refuted when mean + 1.96 SE is below 1.5c; else inconclusive. It pays a buyer only if the return after the ask and the fee is above zero with t at least 2.24. A pass earns a forward paper test, not money.",
            "controls": "The paper bot has traded these series since about 2026-12-23: 2,912 paper fills were seen in total and by market before this was written, currencies ahead (+12.87) and yields behind (-8.36), so those weeks are left out. The same rule failed on 16 other series (PS-004, PS-005, PS-023, PS-027, PS-029). Filled-on-touch rows assume the front of the queue.",
        },
        "experiments": [], "testable_now": False, "status": "blocked", "blocked_on": "the server round deploy/round_2026_12_28b.sh",
        "results": [], "parent": "T-965", "notes": f"pre-registered 2026-12-28 before any price was read. Prior {prior}. {note}",
    }


ROWS = [
    theory("T-1163", "kalshi-15m-fx-run-reversal", "currency", "KXAUDUSD15M, KXUSDCAD15M, KXUSDJPY15M and KXUSDMXN15M", 0.12,
           "Euro and pound were read in PS-027 (-1.0c for a buyer on the euro) and are not pooled in."),
    theory("T-1164", "kalshi-15m-yield-run-reversal", "Treasury yield", "KX2YRRATE15M, KX5YRRATE15M, KX10YRRATE15M and KX30YRRATE15M", 0.06,
           "The same read counts exact ties for the first stage of T-1041."),
]

if __name__ == "__main__":
    raw = json.loads(REGISTRY.read_text())
    have = {t["id"]: t for t in raw["theories"]}
    assert not set(have) & {t["id"] for t in ROWS}, "already registered"
    raw["theories"].extend(ROWS)
    have["T-1041"]["blocked_on"] = "Stage 1 is in mandel/live/kalshi_jobs/t1163_fx_yields.py and awaits the server round deploy/round_2026_12_28b.sh."
    save_registry(raw)
    L = Ledger()
    for T in ROWS:
        print(T["id"], L.append("theory.registered", {"theory": T["id"], "claim": T["claim"], "procedure": T["trial"]["procedure"], "pass": T["trial"]["pass"]}, actor="mandel").seq)
    print("job", L.append("note.recorded", {"topic": "job approved for the read-only Kalshi reader", "theories": ["T-1163", "T-1164", "T-1041"], "files": {F: SHA},
          "text": "GET only, at most 9,500 calls a run and 45,000 in all; counts only until every price is read. Needs ps035_job, ps039_job and t1139_gap_rule beside it. T-1041 stage 1: at least 2,000 settled windows, FAIL if most values carry three or more decimals, or if the tie share is under 5% or its day-clustered lower bound is 4% or less."}, actor="mandel").seq)
