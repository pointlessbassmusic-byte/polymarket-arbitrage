"""Pre-register a forward-only, record-only shadow for a conditional exit on weak-close entries, the day the daytrader child
reported it (P15), before any shadow row exists."""
import hashlib
import json
import sys

sys.path.insert(0, "/home/user/polymarket-arbitrage")
from mandel.experiments.run import REGISTRY, save_registry  # noqa: E402
from mandel.ledger import Ledger  # noqa: E402

E = dict(
    slug="ibs-conditional-exit-shadow", kind="forward", parent="T-559",
    claim="On sessions where the paper sleeve's 15:45 ET snapshot reads SPYM internal bar strength below 0.30, holding from that session's official close until the first later session whose snapshot reads above 0.5 (at most five sessions) earns a positive mean return per trade net of 2 bp, and more per trade than a one-session hold from the same entries.",
    trial=dict(statistic="per entry on or after 2026-12-22, entries not overlapping an open shadow hold: SPYM official close at entry to the official close of the exit session, minus 2 bp, in bp; the same entries' one-session close-to-close return minus 2 bp; the paired difference; sessions held. Mean, standard error and t over entries",
               null="mean net <= 0, or t < 2.0, or paired difference (conditional exit minus one session) <= 0",
               procedure="IBS is computed from the snapshot high, low and last in the paper journal's close.decision rows; prices are the journal's print.official closes for SPYM. A session with no decision row cannot trigger an exit and counts toward the five. No order is placed. An entry or exit with a missing official print is excluded and counted, never filled in from another source. Descriptive count every refresh; one formal read at 60 entries.",
               data="paper journal close.decision and print.official rows (paper/journal branch)",
               min_n=60,
               pass_="all three parts of the null rejected at 60 entries. A pass proposes an exit amendment for the user to accept on paper; it changes nothing by itself and is no live evidence",
               controls="registered 2026-12-21 before any shadow row; forward only; record only; the sleeve's rule and T-959 are untouched; the daytrader child's backtest (DT-17 family: n 684, +18.3 bp, t 2.79, DSR 0.2-0.3 at N=1,112, picked as the top of 60 variants) is the prior, not part of this read; the threshold 0.30 and the 0.5 exit are the child's confirmed variant and are not tuned here"),
    why="daytrader P15: a conditional exit lifted the weak-close trade to +18.3 bp at 1.8 sessions out of sample, but it was the best of 60 variants after 1,112 trials. Only unread forward signals can count.")


def _hash(claim, trial):
    return hashlib.sha256(json.dumps({"claim": claim, "trial": trial}, sort_keys=True).encode()).hexdigest()[:16]


def main():
    reg = json.load(open(REGISTRY))
    assert E["slug"] not in {t["slug"] for t in reg["theories"]}, E["slug"]
    tid = f"T-{max(int(t['id'][2:]) for t in reg['theories']) + 1}"
    tr = dict(E["trial"]); tr["pass"] = tr.pop("pass_")
    trial = {k: tr[k] for k in ("statistic", "null", "procedure", "data", "min_n", "pass", "controls")}
    reg["theories"].append({"id": tid, "slug": E["slug"], "kind": E["kind"], "claim": E["claim"], "origin": [E["parent"], "T-332"],
                            "trial": trial, "experiments": [], "testable_now": False, "status": "untested",
                            "blocked_on": "", "results": [],
                            "notes": f"pre-registered 2026-12-21 before any shadow row exists: {E['why']}"})
    Ledger().append("theory.preregistered", {"id": tid, "from": E["parent"], "hash": _hash(E["claim"], trial), "known_days": 0,
                                             "basis": "ibs-conditional-exit-shadow-2026-12-21",
                                             "decision": "record only: no order, no change to the sleeve"}, actor="mandel")
    save_registry(reg)
    print(tid, E["slug"])


if __name__ == "__main__":
    main()
