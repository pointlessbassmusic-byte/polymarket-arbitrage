"""Pre-register the 15-minute Up/Down direction family before any 2026-06..12 one-minute candle is fetched. The user's
question (2026-12-21): can patterns across the 15-minute crypto markets call the next window right 52% of the time."""
import hashlib
import json
import sys

sys.path.insert(0, "/home/user/polymarket-arbitrage")
from mandel.experiments.run import REGISTRY, save_registry  # noqa: E402
from mandel.ledger import Ledger  # noqa: E402

E = dict(
    slug="updown15-multi-horizon-overlay", kind="underlying-strategy",
    claim="Adding price moves and price levels over the last 24 h, 12 h, 6 h, 3 h, 1 h, 45, 30, 15, 5, 3 and 1 minutes to the ten-window up/down patterns calls the next 15-minute window's direction correctly at least 52% of the time on data never read, by at least one of four fixed predictors.",
    trial=dict(statistic="accuracy per predictor on the unread sample, as the mean over window times of the share of coins called right, with a t-test against 0.50; ties dropped",
               null="accuracy <= 0.50",
               procedure=("Same coins, fit sample (2026-06-01..2026-12-20) and unread scoring sample (2026-01-02..2026-05-31, scored once) as updown15-ten-window-patterns; the two theories are scored in the same run and share ONE Holm family of nine cells. "
                          "Features per coin and window, all from minutes that closed before the window opened: for each horizon H in {1, 3, 5, 15, 30, 45, 60, 180, 360, 720, 1440} minutes the log return over the last H minutes divided by the coin's realised volatility (root mean square of its last 96 window returns); "
                          "for each H >= 15 the position of the latest price inside the range of minute closes over the last H minutes (0 = at the low, 1 = at the high); the same eleven returns for BTC; and the five pattern counts of updown15-ten-window-patterns. "
                          "Cells: (6) logistic regression on these features; (7) gradient-boosted trees (HistGradientBoostingClassifier, defaults, max_iter 200); (8) predictor 7 on the fifth of windows where its fitted probability is farthest from 0.5; (9) predictor 7 on the twentieth of windows farthest from 0.5; both cuts taken from the fit sample. "
                          "Reported, not judged: for every pair of coins the share of windows in which they finish the same way, and whether coin A's last window predicts coin B's next; accuracy of predictor 7 by fitted-confidence decile; the win rate of two-coin and three-coin same-window combinations against the product of the single-coin rates."),
               data="Coinbase Exchange public one-minute candles (local-only bundles)",
               min_n=5000,
               pass_="a cell passes with accuracy >= 0.52 on the unread sample, family Holm-adjusted one-sided p < 0.05 (nine cells), and accuracy >= 0.51 in each half by date. Supported if any of cells 6-9 passes. About the coins, not a venue: the venue's opening ask on the favoured side was measured at 0.509-0.517 (PS-013)",
               controls="registered 2026-12-21 while the 2026-01..05 candles were downloading and before any of them was read; horizons are the user's list, fixed; no feature or setting is tuned on the scoring sample; the scoring sample is earlier than the fit sample (stability, not forward persistence); minute closes stand in for the 60-second settlement average"),
    why="the user asked to overlay moves and levels over eleven horizons on the ten-window patterns, to measure how the coins' windows move together, and to attach confidence to signals")


def _hash(claim, trial):
    return hashlib.sha256(json.dumps({"claim": claim, "trial": trial}, sort_keys=True).encode()).hexdigest()[:16]


def main():
    reg = json.load(open(REGISTRY))
    assert E["slug"] not in {t["slug"] for t in reg["theories"]}
    tid = f"T-{max(int(t['id'][2:]) for t in reg['theories']) + 1}"
    tr = dict(E["trial"]); tr["pass"] = tr.pop("pass_")
    trial = {k: tr[k] for k in ("statistic", "null", "procedure", "data", "min_n", "pass", "controls")}
    reg["theories"].append({"id": tid, "slug": E["slug"], "kind": E["kind"], "claim": E["claim"], "origin": ["user-2026-12-21-15m-markets", "T-964", "T-965"],
                            "trial": trial, "experiments": [], "testable_now": True, "status": "untested", "blocked_on": "", "results": [],
                            "notes": f"pre-registered 2026-12-21: {E['why']}"})
    Ledger().append("theory.preregistered", {"id": tid, "hash": _hash(E["claim"], trial), "known_days": 0, "basis": "updown15-overlay-2026-12-21", "family_cells": 9}, actor="mandel")
    save_registry(reg)
    print(tid, E["slug"])


if __name__ == "__main__":
    main()
