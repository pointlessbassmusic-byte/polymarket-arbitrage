"""Pre-register a forward-only, record-only shadow for a two-session hold on the paper sleeve's own weak-close signals,
the day the daytrader child reported DT-12a (inconclusive by its own registration), before any shadow row exists."""
import hashlib
import json
import sys

sys.path.insert(0, "/home/user/polymarket-arbitrage")
from mandel.experiments.run import REGISTRY, save_registry  # noqa: E402
from mandel.ledger import Ledger  # noqa: E402

E = dict(
    slug="ibs-two-session-shadow", kind="forward", parent="T-559",
    claim="On the sessions where the paper calendar sleeve's 15:45 ET snapshot reads SPYM internal bar strength below 0.2, holding from that session's official close to the official close two sessions later earns more per signal, net of 2 bp, than the sleeve's own one-session hold on the same signals.",
    trial=dict(statistic="per signal day on or after 2026-12-22: SPYM official close to official close two sessions later, minus 2 bp, in bp; the same signals' one-session close-to-close return minus 2 bp; the paired difference. Mean, standard error and t on signal days, overlapping holds flagged",
               null="mean two-session net <= 0, or t < 2.0, or paired difference (two-session minus one-session) <= 0",
               procedure="Signals are the paper journal's close.decision rows whose ibs reason says hold; prices are the journal's print.official closes for SPYM. No order is placed. A signal with a missing official print on either end is excluded and counted, never backfilled from another source. Descriptive count shown every refresh; one formal read at 60 signals.",
               data="paper journal close.decision and print.official rows (paper/journal branch)",
               min_n=60,
               pass_="all three parts of the null rejected at 60 signals. A pass proposes an amendment to the sleeve's exit for the user to accept on paper; it changes nothing by itself and is no live evidence",
               controls="registered 2026-12-21 before any shadow row; forward only, signals before 2026-12-22 never counted; record only; the sleeve's registered rule and read are untouched; the child's backtest (n 657, +19.8 bp, DSR 0.62 at N=56) is the prior, not part of this read; SPYM only, the instrument the sleeve trades"),
    why="daytrader DT-12a: the two-session weak-close hold beat other days (Welch t 2.19) where the one-night version did not, but failed the deflated bar after 56 trials. A forward shadow on unread signals is the only read that can count.")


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
                                             "basis": "ibs-two-session-shadow-2026-12-21",
                                             "decision": "record only: no order, no change to the sleeve"}, actor="mandel")
    save_registry(reg)
    print(tid, E["slug"])


if __name__ == "__main__":
    main()
