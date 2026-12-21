"""Pre-register the 15-minute Up/Down direction family before any 2026-06..12 one-minute candle is fetched. The user's
question (2026-12-21): can patterns across the 15-minute crypto markets call the next window right 52% of the time."""
import hashlib
import json
import sys

sys.path.insert(0, "/home/user/polymarket-arbitrage")
from mandel.experiments.run import REGISTRY, save_registry  # noqa: E402
from mandel.ledger import Ledger  # noqa: E402

E = dict(
    slug="tennis-head-to-head-underdog-value", kind="underlying-strategy",
    claim="A tennis underdog priced at 35% or less wins more often than the price implies when the two players' own past meetings are level or favour the underdog, so the head-to-head record carries information the closing price lacks.",
    trial=dict(statistic="per cell: the underdog's win rate minus its mean de-vigged closing probability, with a one-sided t-test on the per-match difference (won minus implied); and the return per unit staked on the underdog at the closing decimal odds",
               null="win rate minus implied probability <= 0",
               procedure=("tennis-data.co.uk ATP and WTA match files, 2010 to 2026, completed matches only. Closing price: Pinnacle (PSW, PSL) when both are present, else Bet365 (B365W, B365L); the two odds are de-vigged by simple normalisation. The underdog is the player with the lower de-vigged probability; matches where it is above 0.35 are out. "
                          "Head-to-head is counted from earlier completed matches in the same files (same tour, back to 2005 so the record has history), strictly before the match date. One Holm family of three cells: "
                          "(1) at least 2 prior meetings and the underdog won at least half of them; "
                          "(2) at least 3 prior meetings and the underdog won more than half; "
                          "(3) at least 2 prior meetings on the same surface and the underdog won at least half of those. "
                          "Reported as controls, not judged: the same price band with no prior meeting, and with the underdog having won under half; each cell split by price band 0.05-0.20 and 0.20-0.35; and the calibration slope of outcome on price with a head-to-head share term added."),
               data="tennis-data.co.uk public yearly match files with bookmaker closing odds (local-only bundle)",
               min_n=300,
               pass_="a cell passes with win rate minus implied >= 0.03, Holm-adjusted one-sided p < 0.05, a positive difference in each half of the sample by date, and a positive return at the closing odds. Supported if any cell passes. A pass is about a sportsbook close; a prediction-market version needs its own forward record",
               controls="registered 2026-12-21 before any file was fetched; rules fixed, nothing fitted; closing prices only, so no stale-print or look-ahead; walkovers and retirements excluded by the Comment field; prior evidence leans against the claim (liquid sports prices are calibrated and longshots lose more, EDGE_VERDICT), which is why the bar is three points"),
    why="the user asked on 2026-12-21 whether a price far from a simple history-based rate, such as a 30% price on a player who is 1-1 against the opponent, is an exploitable risk-reward gap, in tennis or elsewhere")


def _hash(claim, trial):
    return hashlib.sha256(json.dumps({"claim": claim, "trial": trial}, sort_keys=True).encode()).hexdigest()[:16]


def main():
    reg = json.load(open(REGISTRY))
    assert E["slug"] not in {t["slug"] for t in reg["theories"]}
    tid = f"T-{max(int(t['id'][2:]) for t in reg['theories']) + 1}"
    tr = dict(E["trial"]); tr["pass"] = tr.pop("pass_")
    trial = {k: tr[k] for k in ("statistic", "null", "procedure", "data", "min_n", "pass", "controls")}
    reg["theories"].append({"id": tid, "slug": E["slug"], "kind": E["kind"], "claim": E["claim"], "origin": ["user-2026-12-21-risk-reward"],
                            "trial": trial, "experiments": [], "testable_now": True, "status": "untested", "blocked_on": "", "results": [],
                            "notes": f"pre-registered 2026-12-21: {E['why']}"})
    Ledger().append("theory.preregistered", {"id": tid, "hash": _hash(E["claim"], trial), "known_days": 0, "basis": "tennis-h2h-2026-12-21", "family_cells": 3}, actor="mandel")
    save_registry(reg)
    print(tid, E["slug"])


if __name__ == "__main__":
    main()
