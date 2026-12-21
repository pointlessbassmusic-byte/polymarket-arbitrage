"""Pre-register the FOMC pairs paper arm (Guide's T-858 basket plus XLY-XLP) before any order for it exists and five
weeks before the first meeting it can trade (2027-01-27). Paper only; the pair definitions are Guide's, as tested."""
import hashlib
import json
import sys

sys.path.insert(0, "/home/user/polymarket-arbitrage")
from mandel.experiments.run import REGISTRY, save_registry  # noqa: E402
from mandel.ledger import Ledger  # noqa: E402

E = dict(
    slug="fomc-pairs-paper-arm", kind="forward", parent="T-858",
    claim="On scheduled FOMC decision days, four equal-dollar long-short ETF pairs (EFA-SPY, SLV-GLD, SPHB-SPLV, XLK-XLU; long the first, short the second) held from the prior session's closing auction to the decision day's closing auction earn a positive mean pair return at the paper fills, and the ten auction orders fill within 1.5 bp per side of the official closing prints. XLY-XLP is traded and reported the same way as a separate column.",
    trial=dict(statistic="(a) execution, at 8 decision days: mean |fill - official closing print| in bp per leg-side with its 95% upper bound, and the share of auction orders filled, pooled over all legs; (b) return, basket: the per-meeting mean over the four pairs of (long leg return - short leg return) at the fills, in bp, one-sample t over meetings; (c) return, XLY-XLP: the same for the one pair",
               null="(a) mean gap > 1.5 bp, upper bound > 2.5 bp or fill share < 95%; (b) mean <= 0 or t < 2 at 24 decision days; (c) mean <= 0 or t < 2 at 16 decision days",
               procedure="Events: scheduled FOMC decision days only, from the Federal Reserve's published calendar, starting with 2027-01-27; unscheduled meetings excluded. On the session before the decision day, in the closing auction: buy the long leg and sell short the short leg of each pair, equal dollars per leg (300 dollars, whole shares, rounded down, at least one share). On the decision day, in the closing auction: close every leg. No beta hedge, no stop, no skip rule. A leg that cannot be borrowed or does not fill voids that pair for that meeting (the other leg is closed at the next auction and the meeting is reported as incomplete for that pair, never backfilled). Read (a) once at 8 decision days, (b) once at 24, (c) once at 16; interim t_fw goes to link weights only.",
               data="the paper journal and print.official rows; dividend-adjusted closes for a check of the fills against the backtest definition",
               min_n=24,
               pass_="(a), (b) and (c) are read apart. (a) says the auctions deliver the close at this size; it says nothing about return. (b) or (c) passing supports a paper sleeve; live needs the pre-live-gate checklist and the user",
               controls="registered 2026-12-21 before any order exists and before the first tradeable meeting; pair list, direction, legs, event set and return definition are Guide's as tested (programs 1 and 2), not re-chosen here; the backtest charged no cost, so ten legs at two auctions is the cost this arm measures; shorts need a margin paper account and a locate, checked per leg per meeting; XLY-XLP kept out of the basket statistic as in Guide's forward record; eight meetings a year, so (b) reads in about three years: this is a slow test and is reported as one"),
    blocked="the pairs order path in the paper runner (auction shorts and the per-meeting schedule), then a new pin on the paper box",
    why="Guide proposed it on 2026-12-21 so that real auction fills exist long before the 16- and 24-meeting reads; Mandel accepted in principle the same day (ledger decision row).")


def _hash(claim, trial):
    return hashlib.sha256(json.dumps({"claim": claim, "trial": trial}, sort_keys=True).encode()).hexdigest()[:16]


def main():
    reg = json.load(open(REGISTRY))
    assert E["slug"] not in {t["slug"] for t in reg["theories"]}, E["slug"]
    tid = f"T-{max(int(t['id'][2:]) for t in reg['theories']) + 1}"
    tr = dict(E["trial"]); tr["pass"] = tr.pop("pass_")
    trial = {k: tr[k] for k in ("statistic", "null", "procedure", "data", "min_n", "pass", "controls")}
    reg["theories"].append({"id": tid, "slug": E["slug"], "kind": E["kind"], "claim": E["claim"],
                            "origin": [E["parent"], "Guide programs 1 and 2"],
                            "trial": trial, "experiments": [], "testable_now": False, "status": "blocked",
                            "blocked_on": E["blocked"], "results": [],
                            "notes": f"pre-registered 2026-12-21 before any pairs order exists: {E['why']}"})
    Ledger().append("theory.preregistered", {"id": tid, "from": E["parent"], "hash": _hash(E["claim"], trial), "known_days": 0,
                                             "basis": "fomc-pairs-paper-2026-12-21",
                                             "decision": "paper only: no key, no live switch"},
                    actor="mandel")
    save_registry(reg)
    print(tid, E["slug"])


if __name__ == "__main__":
    main()
