"""Pre-register the size ramp for the live calendar sleeve (T-744) before the live switch has ever been armed, so the
steps are fixed before any live fill exists. The ramp never raises size on P&L, and every step up is the user's act."""

import hashlib
import json
import sys

sys.path.insert(0, "/home/user/polymarket-arbitrage")
from mandel.experiments.run import REGISTRY, save_registry  # noqa: E402
from mandel.ledger import Ledger  # noqa: E402

E = dict(
    slug="live-calendar-size-ramp", kind="execution", parent="T-744",
    claim="The live calendar sleeve's auction fill quality does not degrade as size steps from 1 to 3 to 10 shares per symbol: at each step the mean |fill - official auction print| stays <= 1.5 bp per side with a 95% upper bound <= 2.5 bp and at least 95% of auction orders fill, and the mean gap at 10 shares is no more than 0.5 bp above the mean gap at 1 share.",
    trial=dict(statistic="per step: mean |fill - official print| in bp per side with its 95% upper bound, and the share of auction orders filled (tracker.calendar_progress on that step's sessions); across steps: mean gap at 10 shares minus mean gap at 1 share",
               null="any step's mean gap > 1.5 bp, upper bound > 2.5 bp or fill share < 95%; or the 10-share gap exceeds the 1-share gap by more than 0.5 bp",
               procedure="Step 0: MANDEL_LIVE_SHARES=1 until T-744 passes at 60 sessions with a fill. Step 1: 3 shares for the next 40 sessions with a fill. Step 2: 10 shares for the next 60. A step up needs the prior step's pass AND the user editing MANDEL_LIVE_SHARES in /etc/mandel-live.env themselves; Mandel reports the read and never changes the size. A step that fails its bars goes back down one step at once and stays there until re-read over the same count. The realised-loss halt scales with size but tighter than linear: $40 at 1 share, $100 at 3, $250 at 10 (cumulative, HALT file, user-removed). Size never rises because of profit, never after a loss, and never above 10 shares until the paper arm's 250-session return criterion (T-559) has passed.",
               data="the live journal (live/journal branch) and print.official rows, as in T-744",
               min_n=160,
               pass_="all three steps pass their bars and the 10-share minus 1-share gap is <= 0.5 bp. A pass says the auctions absorb this size at the same cost; it is an execution result only and says nothing about return",
               controls="registered 2026-12-21 before the live switch was ever armed (no live fill exists); steps, counts, halts and the step-down rule fixed here; the user's own edit is the only way size changes; never borrows at any step (a buy is skipped and journalled when cash is short); KILL and HALT files work as in T-744; loss response only reduces size"),
    blocked="T-744 passing at 60 sessions with a fill (the user has not armed the live switch yet), then the user's own edit of MANDEL_LIVE_SHARES for each step",
    why="the research-to-live plan committed to fixing the ramp before T-744's 60-session read, so that a good or bad first read cannot shape the next size.")


def _hash(claim, trial):
    return hashlib.sha256(json.dumps({"claim": claim, "trial": trial}, sort_keys=True).encode()).hexdigest()[:16]


def main():
    reg = json.load(open(REGISTRY))
    assert E["slug"] not in {t["slug"] for t in reg["theories"]}, E["slug"]
    tid = f"T-{max(int(t['id'][2:]) for t in reg['theories']) + 1}"
    tr = dict(E["trial"]); tr["pass"] = tr.pop("pass_")
    trial = {k: tr[k] for k in ("statistic", "null", "procedure", "data", "min_n", "pass", "controls")}
    reg["theories"].append({"id": tid, "slug": E["slug"], "kind": E["kind"], "claim": E["claim"],
                            "origin": [E["parent"], "T-559", "research-to-live plan 2026-12-21"],
                            "trial": trial, "experiments": [], "testable_now": False, "status": "blocked",
                            "blocked_on": E["blocked"], "results": [],
                            "notes": f"pre-registered 2026-12-21 before the live switch was armed: {E['why']}"})
    Ledger().append("theory.preregistered", {"id": tid, "from": E["parent"], "hash": _hash(E["claim"], trial), "known_days": 0,
                                             "basis": "size-ramp-2026-12-21",
                                             "decision": "a plan only: no order, no key, no switch; each step up is an edit the user makes"},
                    actor="mandel")
    save_registry(reg)
    print(tid, E["slug"])


if __name__ == "__main__":
    main()
