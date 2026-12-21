"""Pre-register the 15-minute Up/Down direction family before any 2026-06..12 one-minute candle is fetched. The user's
question (2026-12-21): can patterns across the 15-minute crypto markets call the next window right 52% of the time."""
import hashlib
import json
import sys

sys.path.insert(0, "/home/user/polymarket-arbitrage")
from mandel.experiments.run import REGISTRY, save_registry  # noqa: E402
from mandel.ledger import Ledger  # noqa: E402

E = dict(
    slug="updown15-ten-window-patterns", kind="underlying-strategy",
    claim="The up/down results of the last ten 15-minute windows, for the coin itself and for the other coins, call the next window's direction correctly at least 52% of the time on data never read, by at least one of five fixed predictors.",
    trial=dict(statistic="accuracy per predictor on the unread sample, computed as the mean over window times of the share of coins called right, with a t-test against 0.50; windows whose close equals the open are dropped",
               null="accuracy <= 0.50",
               procedure=("Coinbase one-minute candles for BTC, ETH, SOL, XRP and DOGE. Fit on 2026-06-01..2026-12-20 (all of T-964's sample, already read). Score once on 2026-01-01..2026-05-31, which is fetched after this registration and has never been read. One Holm family of five cells: "
                          "(1) logistic regression on pattern counts: ups in the coin's last 10 windows, the signed length of its current streak (capped at 10), ups across the five coins in the last window, ups across the five coins over the last 10 windows, ups in BTC's last 10; "
                          "(2) gradient-boosted trees (HistGradientBoostingClassifier, defaults, max_iter 200) on the raw signs: the coin's last 10, BTC's last 10, and the five-coin up count for each of the last 10 windows; "
                          "(3) fixed rule: when the coin's last three or more windows moved the same way, call the opposite; "
                          "(4) fixed rule: when all five coins moved the same way in the last window, call the opposite for each; "
                          "(5) predictor 2 on the 20% of windows where its fitted probability is farthest from 0.5, the cut taken from the fit sample."),
               data="Coinbase Exchange public one-minute candles (local-only bundles)",
               min_n=5000,
               pass_="a cell passes with accuracy >= 0.52 on the unread sample, Holm-adjusted one-sided p < 0.05, and accuracy >= 0.51 in each half of it by date. Supported if any cell passes. A pass is about the coins, not a venue: Polymarket US's opening ask on the reversal side has been measured at 0.509-0.517 (PS-013), so a taker there needs more than the 52% registered here",
               controls="registered 2026-12-21 before the 2026-01..05 candles were fetched; the fit sample is the one T-964 already read, so nothing is tuned on the scoring sample; features and model settings fixed here; the scoring sample is EARLIER than the fit sample, which tests whether a pattern is stable, not whether it persists forward; minute closes stand in for the 60-second settlement average"),
    why="the user asked whether the last ten results per market and across similar markets form patterns that predict from the start; T-964 used four lags and found 51.2-51.8%")


def _hash(claim, trial):
    return hashlib.sha256(json.dumps({"claim": claim, "trial": trial}, sort_keys=True).encode()).hexdigest()[:16]


def main():
    reg = json.load(open(REGISTRY))
    assert E["slug"] not in {t["slug"] for t in reg["theories"]}
    tid = f"T-{max(int(t['id'][2:]) for t in reg['theories']) + 1}"
    tr = dict(E["trial"]); tr["pass"] = tr.pop("pass_")
    trial = {k: tr[k] for k in ("statistic", "null", "procedure", "data", "min_n", "pass", "controls")}
    reg["theories"].append({"id": tid, "slug": E["slug"], "kind": E["kind"], "claim": E["claim"], "origin": ["user-2026-12-21-15m-markets", "T-964"],
                            "trial": trial, "experiments": [], "testable_now": True, "status": "untested", "blocked_on": "", "results": [],
                            "notes": f"pre-registered 2026-12-21: {E['why']}"})
    Ledger().append("theory.preregistered", {"id": tid, "hash": _hash(E["claim"], trial), "known_days": 0, "basis": "updown15-patterns-2026-12-21", "family_cells": 5}, actor="mandel")
    save_registry(reg)
    print(tid, E["slug"])


if __name__ == "__main__":
    main()
