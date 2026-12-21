"""Pre-register the 15-minute Up/Down direction family before any 2026-06..12 one-minute candle is fetched. The user's
question (2026-12-21): can patterns across the 15-minute crypto markets call the next window right 52% of the time."""
import hashlib
import json
import sys

sys.path.insert(0, "/home/user/polymarket-arbitrage")
from mandel.experiments.run import REGISTRY, save_registry  # noqa: E402
from mandel.ledger import Ledger  # noqa: E402

E = dict(
    slug="updown15-streak-maker-live", kind="execution-test",
    claim="A post-only resting bid at the best bid on the reversal side of a Polymarket US 15-minute crypto Up/Down market, placed at the window's open after three or more same-direction settled windows on that market, earns more than zero per filled contract after fees, judged on real fills at minimum size.",
    trial=dict(statistic="primary: mean markout per filled contract, the venue mid 60 seconds after the fill minus the fill price, in cents, clustered by window close time. Secondary, reported: settlement profit per filled contract, fill share of orders placed, markout at 5 seconds and 5 minutes, and all of these split by streak length 3, 4 and 5+",
               null="mean 60-second markout <= 0",
               procedure=("Stage 1, paper shadow, no money: the same rule logs the order it would have placed, the venue's best bid and ask at that second and each second for five minutes, and whether the public trade tape printed through the bid. At least 300 shadow orders before any live order. "
                          "Stage 2, live, only by the user's own hand: one order per signal, minimum venue size, post-only, cancelled if unfilled two minutes into the window, held to settlement, never more than one open position per market, no adding to losers, no order outside the rule. Streaks are built from the venue's own settled results. "
                          "Read once at 150 live fills."),
               data="Polymarket US order books, authenticated fills and settlements; the paper shadow's log",
               min_n=150,
               pass_="mean 60-second markout > 0 with clustered t >= 2.0 at 150 fills, and settlement profit per fill not below -1c. A pass moves the rule to a larger paper book and a second 150-fill read; it does not by itself size anything up. A fail parks the rule",
               controls="registered 2026-12-21 before any shadow or live order; budget cap 50 US dollars of total realised loss, which halts the test for good; stored quotes bound the result between +2.74c (every bid filled) and -6.27c (bids price traded through) per PS-014, and this test exists to find where real fills fall; markout is the judged statistic because settlement profit on 150 half-dollar binaries cannot separate these cases; taker entry is not tested here (PS-014: -1.08c)"),
    why="the user offered 50 dollars of live money on 2026-12-21 to refine a 15-minute strategy; PS-014 showed the only open version of the streak reversal is a resting order, which stored quotes cannot settle")


def _hash(claim, trial):
    return hashlib.sha256(json.dumps({"claim": claim, "trial": trial}, sort_keys=True).encode()).hexdigest()[:16]


def main():
    reg = json.load(open(REGISTRY))
    assert E["slug"] not in {t["slug"] for t in reg["theories"]}
    tid = f"T-{max(int(t['id'][2:]) for t in reg['theories']) + 1}"
    tr = dict(E["trial"]); tr["pass"] = tr.pop("pass_")
    trial = {k: tr[k] for k in ("statistic", "null", "procedure", "data", "min_n", "pass", "controls")}
    reg["theories"].append({"id": tid, "slug": E["slug"], "kind": E["kind"], "claim": E["claim"], "origin": ["user-2026-12-21-15m-markets", "T-965", "PS-014"],
                            "trial": trial, "experiments": [], "testable_now": True, "status": "untested", "blocked_on": "", "results": [],
                            "notes": f"pre-registered 2026-12-21: {E['why']}"})
    Ledger().append("theory.preregistered", {"id": tid, "hash": _hash(E["claim"], trial), "known_days": 0, "basis": "updown15-streak-maker-2026-12-21", "family_cells": 1}, actor="mandel")
    save_registry(reg)
    print(tid, E["slug"])


if __name__ == "__main__":
    main()
