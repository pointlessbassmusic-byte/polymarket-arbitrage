"""Pre-register the 15-minute Up/Down direction family before any 2026-06..12 one-minute candle is fetched. The user's
question (2026-12-21): can patterns across the 15-minute crypto markets call the next window right 52% of the time."""
import hashlib
import json
import sys

sys.path.insert(0, "/home/user/polymarket-arbitrage")
from mandel.experiments.run import REGISTRY, save_registry  # noqa: E402
from mandel.ledger import Ledger  # noqa: E402

E = dict(
    slug="updown15-within-window-comebacks", kind="underlying-strategy",
    claim="Inside a 15-minute window, the side that is trailing with a fair chance of 35% or less comes back to win more often than its fair chance says, in states that can be named in advance, so switching to the trailing side there beats holding.",
    trial=dict(statistic="per cell: mean of (trailing side won minus its fair chance) on the scoring sample, averaged within each window time first, with a one-sided t-test against zero",
               null="mean (won minus fair chance) <= 0",
               procedure=("Coinbase one-minute candles for BTC, ETH, SOL, XRP and DOGE. Fit sample 2026-01-03..2026-06-30, scoring sample 2026-07-01..2026-12-20, scored once; the within-window minute paths of neither have been read. "
                          "Checkpoints at 3, 5, 8, 10 and 12 minutes elapsed. At a checkpoint, d is the log move since the window's open, sigma the coin's per-minute volatility (root mean square of its last 96 quarter-hour returns before the window, divided by root 15), and z = d / (sigma * sqrt(minutes left)). "
                          "Fair chance of finishing up = logistic(a_m * z), with one a_m per checkpoint fitted on the fit sample; so the baseline is calibrated to the distance from the open and the time left and nothing else. A state is kept when the trailing side's fair chance is between 0.05 and 0.35. "
                          "One Holm family of three cells: "
                          "(1) divergence: at least three of the other four coins are, at the same checkpoint, on the trailing side's direction since their own opens; "
                          "(2) streak: the coin's previous three or more windows all finished in the leading side's direction, so the trailing side is the reversal; "
                          "(3) fitted: a logistic regression on the fit sample of the trailing side winning on its fair log-odds, the divergence count, the streak flag, the last minute's move toward the trailing side in sigmas, the price's position in its 6-hour range oriented to the trailing side, and minutes elapsed; the cell is the fifth of states with the largest fitted chance minus fair chance, the cut taken from the fit sample. "
                          "Reported, not judged: calibration of the baseline by fair-chance band; how often a side at 35% or less at one checkpoint stands at 80% or more at a later one, and how often it then wins; and the value per contract of three policies against holding the leading side to the end, all at fair prices with no spread or fee: flip at every such state, flip only in cell 1, flip only in cell 3."),
               data="Coinbase Exchange public one-minute candles (local-only bundles)",
               min_n=3000,
               pass_="a cell passes with mean (won minus fair chance) >= 0.03, Holm-adjusted one-sided p < 0.05, and a positive mean in each half of the scoring sample by date. Supported if any cell passes. A pass is about the coins at fair prices; the venue test is win rate against the trailing side's ask plus fee, which belongs to the prediction specialist's fair-value recorder",
               controls="registered 2026-12-21 before any within-window path was computed; checkpoints, features and bands fixed here; the baseline already contains distance and time, so a cell measures only what the named state adds; by construction a side at 35% wins about 35% of the time, so large swings are expected and are not by themselves evidence of anything; minute closes stand in for the 60-second settlement average"),
    why="the user observed that a 15-minute market often moves from under 35% to over 80% within minutes and asked whether shifting the bet in that window beats holding and losing")


def _hash(claim, trial):
    return hashlib.sha256(json.dumps({"claim": claim, "trial": trial}, sort_keys=True).encode()).hexdigest()[:16]


def main():
    reg = json.load(open(REGISTRY))
    assert E["slug"] not in {t["slug"] for t in reg["theories"]}
    tid = f"T-{max(int(t['id'][2:]) for t in reg['theories']) + 1}"
    tr = dict(E["trial"]); tr["pass"] = tr.pop("pass_")
    trial = {k: tr[k] for k in ("statistic", "null", "procedure", "data", "min_n", "pass", "controls")}
    reg["theories"].append({"id": tid, "slug": E["slug"], "kind": E["kind"], "claim": E["claim"], "origin": ["user-2026-12-21-15m-markets", "T-965", "T-966"],
                            "trial": trial, "experiments": [], "testable_now": True, "status": "untested", "blocked_on": "", "results": [],
                            "notes": f"pre-registered 2026-12-21: {E['why']}"})
    Ledger().append("theory.preregistered", {"id": tid, "hash": _hash(E["claim"], trial), "known_days": 0, "basis": "updown15-comebacks-2026-12-21", "family_cells": 3}, actor="mandel")
    save_registry(reg)
    print(tid, E["slug"])


if __name__ == "__main__":
    main()
