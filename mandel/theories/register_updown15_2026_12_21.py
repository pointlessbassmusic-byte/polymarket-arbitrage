"""Pre-register the 15-minute Up/Down direction family before any 2026-06..12 one-minute candle is fetched. The user's
question (2026-12-21): can patterns across the 15-minute crypto markets call the next window right 52% of the time."""
import hashlib
import json
import sys

sys.path.insert(0, "/home/user/polymarket-arbitrage")
from mandel.experiments.run import REGISTRY, save_registry  # noqa: E402
from mandel.ledger import Ledger  # noqa: E402

E = dict(
    slug="updown15-next-window-direction", kind="underlying-strategy",
    claim="Using only information available at a 15-minute window's open, the direction of that window (close above open) on BTC, ETH, SOL, XRP and DOGE can be called correctly at least 52% of the time out of sample, by at least one of six fixed predictors.",
    trial=dict(statistic="out-of-sample accuracy per predictor, computed as the mean over window times of the share of coins called right (so simultaneous coins count once), with a t-test of that mean against 0.50; windows whose close equals the open are dropped",
               null="accuracy <= 0.50",
               procedure=("Coinbase one-minute candles, 2026-06-01..2026-12-20 UTC, windows on the quarter hour; a window's return is its last minute's close over its first minute's open. "
                          "Fit on the first 60% of days, score once on the last 40%; nothing is refit after the hold-out is read. One Holm family of six cells: "
                          "(1) momentum: the sign of the coin's previous window; (2) last three minutes before the open: follow their sign; "
                          "(3) BTC lead: for the four other coins, the sign of BTC's previous window; (4) logistic regression pooled over coins on: the coin's last four window returns, BTC's last window return, "
                          "the cross-coin mean of the last window return, the last three minutes' return, realised volatility over the last four windows (returns scaled by it), and sine and cosine of the UTC hour; "
                          "(5) gradient-boosted trees (scikit-learn HistGradientBoostingClassifier, defaults, max_iter 200) on the same features; "
                          "(6) predictor 4 on only the 20% of hold-out windows where its fitted probability is farthest from 0.5, the cut taken from the fit sample."),
               data="Coinbase Exchange public one-minute candles for BTC-USD, ETH-USD, SOL-USD, XRP-USD, DOGE-USD (local-only bundles)",
               min_n=5000,
               pass_="a cell passes with hold-out accuracy >= 0.52, Holm-adjusted one-sided p < 0.05, and accuracy >= 0.51 in each half of the hold-out by date. The theory is supported if any cell passes. A pass says the underlying is predictable at the open; whether a venue's quote leaves any of it after spread and fee is a separate registered test",
               controls="registered 2026-12-21 before these candles were fetched; the six predictors and their features are fixed here; no threshold, feature or model setting is chosen on the hold-out; the venue's settlement is a 60-second index average, so minute closes are a proxy and that is stated in the result; PS-009 (Kalshi, previous-window continuation 49.6%) is the prior for cell 1"),
    why="the user asked to assume a 52% predictor can be found and to start building; this measures whether one exists at the window open, where the venue's price is near 0.50 and about 2c of cost sets the 52% bar")


def _hash(claim, trial):
    return hashlib.sha256(json.dumps({"claim": claim, "trial": trial}, sort_keys=True).encode()).hexdigest()[:16]


def main():
    reg = json.load(open(REGISTRY))
    assert E["slug"] not in {t["slug"] for t in reg["theories"]}
    tid = f"T-{max(int(t['id'][2:]) for t in reg['theories']) + 1}"
    tr = dict(E["trial"]); tr["pass"] = tr.pop("pass_")
    trial = {k: tr[k] for k in ("statistic", "null", "procedure", "data", "min_n", "pass", "controls")}
    reg["theories"].append({"id": tid, "slug": E["slug"], "kind": E["kind"], "claim": E["claim"], "origin": ["user-2026-12-21-15m-markets"],
                            "trial": trial, "experiments": [], "testable_now": True, "status": "untested", "blocked_on": "", "results": [],
                            "notes": f"pre-registered 2026-12-21: {E['why']}"})
    Ledger().append("theory.preregistered", {"id": tid, "hash": _hash(E["claim"], trial), "known_days": 0, "basis": "updown15-2026-12-21", "family_cells": 6}, actor="mandel")
    save_registry(reg)
    print(tid, E["slug"])


if __name__ == "__main__":
    main()
