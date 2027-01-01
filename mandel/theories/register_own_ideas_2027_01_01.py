"""Register T-1234 and T-1235, two ideas of Mandel's own, before any result."""
import hashlib
import json
from pathlib import Path

from mandel.experiments.run import REGISTRY, save_registry
from mandel.ledger import Ledger

F = "batch63_own_ideas.py"
SHA = hashlib.sha256((Path(__file__).parents[1] / "experiments" / F).read_bytes()).hexdigest()


def row(tid, slug, kind, claim, stat, null, proc, data, n, ok, controls, prior, origin):
    return {"id": tid, "slug": slug, "kind": kind, "claim": claim, "origin": ["own idea 2027-01-01", *origin],
            "trial": {"statistic": stat, "null": null, "procedure": f"mandel/experiments/{F}, sha256 {SHA}. {proc}", "data": data, "min_n": n, "pass": ok, "controls": controls},
            "experiments": [], "testable_now": True, "status": "untested", "blocked_on": "", "results": [], "parent": origin[0], "notes": f"pre-registered 2027-01-01 before any result. Prior {prior}. A pass earns a forward paper record, not money."}



ROWS = [
    row("T-1234", "front-or-strip-commodity-fund-by-three-month-lead", "underlying-strategy",
        "Holding each month whichever of the nearest-contract fund and the twelve-month fund led over the last 63 sessions (USO or USL for oil, UNG or UNL for gas) beats holding half in each, after 0.2% a switch, 2008 to 2026.",
        "mean monthly return of the rule less half in each, averaged over the commodities present, Newey-West 3 months", "mean at or below zero, or t below 2.24",
        "Signal at a month's last close, traded at the next close, held to the same point of the next month.",
        "Yahoo daily closes adjusted for splits.", 150, "mean above zero with t at least 2.24, both halves above zero, and above zero without March to June 2020.",
        "Each commodity alone and the years from 2015 are printed and decide nothing. USL and UNL trade little, so a real cost may be above 0.2%. This chooses between two funds; it does not say either one makes money.", 0.15, ["T-687", "T-688"]),
    row("T-1235", "gas-fund-weekend-gap-goes-on", "underlying-strategy",
        "After a weekend that opens UNG 3% or more away from Friday's close, UNG goes on in the direction of the gap from that day's close over the next three sessions by more than a 0.15% trading cost, 2007 to 2026.",
        "mean signed return from the close of the gap day to the third close, less 0.15%, clustered by month", "mean at or below zero, or t below 2.24",
        "A weekend is three calendar days or more between sessions. One position at a time.",
        "Yahoo daily bars adjusted for splits.", 100, "mean above zero with t at least 2.24 and both halves above zero.",
        "Up and down gaps, winter months, weekday gaps, the same rule on USO and the opposite trade are printed and decide nothing. Shorting UNG may cost a borrow fee that is not charged.", 0.06, ["T-841", "T-687"]),
]

if __name__ == "__main__":
    raw = json.loads(REGISTRY.read_text())
    assert not {t["id"] for t in raw["theories"]} & {t["id"] for t in ROWS}, "already registered"
    raw["theories"].extend(ROWS)
    save_registry(raw)
    L = Ledger()
    for T in ROWS:
        print(T["id"], L.append("theory.registered", {"theory": T["id"], "claim": T["claim"], "procedure": T["trial"]["procedure"], "pass": T["trial"]["pass"]}, actor="mandel").seq)
