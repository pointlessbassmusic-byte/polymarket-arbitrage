"""Register T-1165 (which 15-minute runs turn?) before any share is read."""
import hashlib
import json
from pathlib import Path

from mandel.experiments.run import REGISTRY, save_registry
from mandel.ledger import Ledger

F = "batch51_which_streaks_turn.py"
SHA = hashlib.sha256((Path(__file__).parents[1] / "experiments" / F).read_bytes()).hexdigest()
T = {
    "id": "T-1165", "slug": "which-15m-runs-turn", "kind": "pattern",
    "claim": "Among 15-minute windows of five coins in 2026 that open after three or more same-way windows, the third a model fitted on bitcoin in 2022 to 2025 ranks highest turns at least 1 point more often than the third with the largest runs.",
    "origin": ["own idea 2026-12-29", "T-1054", "T-1130"],
    "trial": {
        "statistic": "share of windows that go against the run in the model's top third of each calendar month, less the same share in the top third by size; 2,000 draws of whole days",
        "null": "difference at or below zero",
        "procedure": f"mandel/experiments/{F}, sha256 {SHA}. One logistic fit, fixed ridge, twelve inputs known at the open: size and length of the run, the last window, its last five and last one minute, volume against the day, the 4 hours and the day before the run, the day's volatility against the week's, hour and weekend. No tuning and no second model.",
        "data": "Coinbase one-minute candles, stored: BTC-USD 2022 to 2026, ETH, SOL, XRP and DOGE 2026.",
        "min_n": 20000,
        "pass": "difference at least 1.0 point with the 95% interval above zero, and above zero in both halves of 2026. Refuted when the interval ends below 1.0 point or the difference is not above zero; else inconclusive.",
        "controls": "2026 shares by size, run length and coin were read before (T-1054, T-1130, T-1134), so the size row is not new; the model's ranking of 2026 is. Thirds by cuts frozen on the training years, each coin and the bottom third are printed. Direction only: a pass is followed by one read at Kalshi's stored prices and then by a forward paper row, never by a live change.",
    },
    "experiments": [], "testable_now": True, "status": "untested", "blocked_on": "", "results": [], "parent": "T-1054", "notes": "pre-registered 2026-12-29 before any share was read. Prior 0.25.",
}

if __name__ == "__main__":
    raw = json.loads(REGISTRY.read_text())
    assert T["id"] not in {t["id"] for t in raw["theories"]}, "already registered"
    raw["theories"].append(T)
    save_registry(raw)
    print(Ledger().append("theory.registered", {"theory": T["id"], "claim": T["claim"], "procedure": T["trial"]["procedure"], "pass": T["trial"]["pass"]}, actor="mandel").seq)
