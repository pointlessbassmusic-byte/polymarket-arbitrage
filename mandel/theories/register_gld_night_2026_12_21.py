"""Pre-register a paper arm for the gold overnight hold (GLD, close to next open) the day T-955 passed at quotes, before
any paper order for it exists. Execution first, return later: 120 nights cannot settle a 5 bp mean."""
import hashlib
import json
import sys

sys.path.insert(0, "/home/user/polymarket-arbitrage")
from mandel.experiments.run import REGISTRY, save_registry  # noqa: E402
from mandel.ledger import Ledger  # noqa: E402

E = dict(
    slug="gld-overnight-paper-arm", kind="forward", parent="T-955",
    claim="Holding one share of GLD from the closing auction to the next opening auction on Alpaca paper fills within 1.5 bp per side of the official auction prints, and over 500 nights the mean night return at the fills is above zero and above GLD's own open-to-close return on the same sessions.",
    trial=dict(statistic="(a) at 60 nights with a fill: mean |fill - official auction print| in bp per side with its 95% upper bound, and the share of orders filled; (b) at 500 nights: mean close-to-open return at the fills in bp with a Newey-West t (5 lags), and the paired mean of night minus the same session's official open-to-close return",
               null="(a) mean gap > 1.5 bp, upper bound > 2.5 bp or fill share < 95%; (b) mean night <= 0, or NW t < 1.65, or night minus day <= 0",
               procedure="Every session: buy 1 GLD market-on-close, sell it market-on-open the next session, same order path and journal as the paper calendar sleeve. No signal, no skip rule, no stop. Early-close days use the early close. A missed or failed phase is journalled and the night is excluded, never backfilled. Read (a) once at 60 nights and (b) once at 500; interim t_fw goes to the link weights only.",
               data="the paper journal and print.official rows (paper/journal branch); GLD daily prints for the day leg",
               min_n=500,
               pass_="(a) and (b) both pass. (a) alone says the auctions deliver the quoted result at one share; it says nothing about return. A pass on (b) is a long-gold-at-night result in a period when gold rose, so it supports a paper sleeve, not a live one, until the night-minus-day gap holds forward",
               controls="registered 2026-12-21, the day T-955 passed, before any paper order for GLD nights exists; one share fixed; never borrows; loss response only reduces; T-935 found the gain is not in the fund's NAV night, so the forward day leg is the control that separates a night effect from holding gold; SLV is left out because its quoted spread is several times GLD's"),
    blocked="GLD nights added to the paper runner on the box (a code change and a new pin the user installs)",
    why="T-955 passed at quotes (+5.4 bp a night for GLD, NW t 3.3, about 1 bp of quoted spread a round trip). The backlog rule is that a supported result gets a forward arm; this fixes its reads first.")


def _hash(claim, trial):
    return hashlib.sha256(json.dumps({"claim": claim, "trial": trial}, sort_keys=True).encode()).hexdigest()[:16]


def main():
    reg = json.load(open(REGISTRY))
    assert E["slug"] not in {t["slug"] for t in reg["theories"]}, E["slug"]
    tid = f"T-{max(int(t['id'][2:]) for t in reg['theories']) + 1}"
    tr = dict(E["trial"]); tr["pass"] = tr.pop("pass_")
    trial = {k: tr[k] for k in ("statistic", "null", "procedure", "data", "min_n", "pass", "controls")}
    reg["theories"].append({"id": tid, "slug": E["slug"], "kind": E["kind"], "claim": E["claim"],
                            "origin": [E["parent"], "T-934", "T-935"],
                            "trial": trial, "experiments": [], "testable_now": False, "status": "blocked",
                            "blocked_on": E["blocked"], "results": [],
                            "notes": f"pre-registered 2026-12-21 before any GLD night order exists: {E['why']}"})
    Ledger().append("theory.preregistered", {"id": tid, "from": E["parent"], "hash": _hash(E["claim"], trial), "known_days": 0,
                                             "basis": "gld-overnight-paper-2026-12-21",
                                             "decision": "paper only: one share, no key, no live switch"},
                    actor="mandel")
    save_registry(reg)
    print(tid, E["slug"])


if __name__ == "__main__":
    main()
