"""Register T-1167 and T-1168, two ideas of Mandel's own, before any result."""
import hashlib
import json
from pathlib import Path

from mandel.experiments.run import REGISTRY, save_registry
from mandel.ledger import Ledger

F = "batch52_own_ideas.py"
SHA = hashlib.sha256((Path(__file__).parents[1] / "experiments" / F).read_bytes()).hexdigest()


def row(tid, slug, kind, claim, stat, null, proc, data, n, ok, controls, prior, origin):
    return {"id": tid, "slug": slug, "kind": kind, "claim": claim, "origin": ["own idea 2026-12-29", *origin],
            "trial": {"statistic": stat, "null": null, "procedure": f"mandel/experiments/{F}, sha256 {SHA}. {proc}", "data": data, "min_n": n, "pass": ok, "controls": controls},
            "experiments": [], "testable_now": True, "status": "untested", "blocked_on": "", "results": [], "parent": origin[0], "notes": f"pre-registered 2026-12-29 before any result. Prior {prior}. A pass earns a forward paper record, not money."}


ROWS = [
    row("T-1167", "weekend-bitcoin-move-monday-coin-shares", "underlying-strategy",
        "On the first session after a weekend in which bitcoin moved 2% or more, an equal basket of coin shares (COIN, MARA, RIOT, CLSK, HUT, MSTR) goes on in that direction from the open to the close by more than its 0.2% trading cost, 2022 to 2026.",
        "mean open-to-close return of the basket times the sign of the weekend move, less 0.2%; one count a weekend", "mean at or below zero, or t below 2.24",
        "Weekend: three nights or more without a session. Move: Coinbase BTC-USD from the last 16:00 to 09:29 New York. Entry at the open, exit at the close.",
        "Coinbase one-minute candles, Yahoo daily bars adjusted for splits.", 80, "mean above zero with t at least 2.24 and both halves above zero.",
        "Shares listed today only; a short needs a borrow, not charged. The opposite trade, ordinary nights and the return less SPY are printed and decide nothing.", 0.10, ["T-613", "T-556"]),
    row("T-1168", "single-coin-trust-lags-its-coin", "underlying-strategy",
        "When a Grayscale single-coin trust quoted over the counter has fallen 10% or more behind its coin against the average of the past 126 sessions, buying it at the next open and holding 20 sessions beats the coin by more than a 2% trading cost.",
        "mean of the trust's return less the coin's return less 2%, clustered by month", "mean at or below zero, or t below 2.24",
        "14 trusts, one position a trust at a time, median dollar volume of 20 sessions at least 25,000; days stop when a trust became an exchange-traded fund (dates of four from memory: GBTC, ETHE, GSOL, GLNK).",
        "Yahoo daily bars of the trusts, Coinbase daily candles of the coins.", 40, "mean and median above zero, t at least 2.24, both halves above zero, and above zero without the best trust; at least 20 months.",
        "Closed trusts are missing. The coin is a benchmark: a trade without a coin short carries the coin's risk, and the trust alone is printed. Closing prints in thin books can bounce, hence the entry at the next open and the 2% cost. The conversion to a fund, which closed the gaps, happens once.", 0.20, ["T-1077", "T-1136"]),
]

if __name__ == "__main__":
    raw = json.loads(REGISTRY.read_text())
    assert not {t["id"] for t in raw["theories"]} & {t["id"] for t in ROWS}, "already registered"
    raw["theories"].extend(ROWS)
    save_registry(raw)
    L = Ledger()
    for T in ROWS:
        print(T["id"], L.append("theory.registered", {"theory": T["id"], "claim": T["claim"], "procedure": T["trial"]["procedure"], "pass": T["trial"]["pass"]}, actor="mandel").seq)
