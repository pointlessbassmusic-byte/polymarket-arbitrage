"""Register T-1191 and T-1192, two ideas of Mandel's own, before any result."""
import hashlib
import json
from pathlib import Path

from mandel.experiments.run import REGISTRY, save_registry
from mandel.ledger import Ledger

F = "batch55_own_ideas.py"
SHA = hashlib.sha256((Path(__file__).parents[1] / "experiments" / F).read_bytes()).hexdigest()


def row(tid, slug, kind, claim, stat, null, proc, data, n, ok, controls, prior, origin):
    return {"id": tid, "slug": slug, "kind": kind, "claim": claim, "origin": ["own idea 2026-12-30", *origin],
            "trial": {"statistic": stat, "null": null, "procedure": f"mandel/experiments/{F}, sha256 {SHA}. {proc}", "data": data, "min_n": n, "pass": ok, "controls": controls},
            "experiments": [], "testable_now": True, "status": "untested", "blocked_on": "", "results": [], "parent": origin[0], "notes": f"pre-registered 2026-12-30 before any result. Prior {prior}. A pass earns a forward paper record, not money."}



ROWS = [
    row("T-1191", "large-bond-day-then-rate-sensitive-shares", "underlying-strategy",
        "After a day on which TLT moves 1.5 standard deviations or more, an equal basket of property, utility and homebuilder funds (VNQ, XLU, ITB), less its SPY beta, goes on in the direction of the bond move over the next three sessions by more than a 0.1% trading cost, 2007 to 2026.",
        "mean signed return of the basket less beta times SPY from the next open to the third close, less 0.1%, clustered by month", "mean at or below zero, or t below 2.24",
        "Standard deviation of the 60 sessions before; beta of the 250 sessions up to the signal; one position at a time.",
        "Yahoo daily bars adjusted for splits and dividends.", 150, "mean above zero with t at least 2.24 and both halves above zero.",
        "The opposite trade, up and down days apart and the years from 2015 are printed and decide nothing. The basket was chosen for its link to long rates, not for its past returns.", 0.07, ["T-602", "T-596"]),
    row("T-1192", "after-forward-split-twenty-sessions", "underlying-strategy",
        "S&P 500 members that split 3-for-2 or more beat the average member by more than a 0.2% trading cost over the 20 sessions from the open after the first day at the new price, 2005 to 2026.",
        "mean return less the average member's less 0.2%, clustered by month", "mean at or below zero, or t below 2.24",
        "Entry at the open one session after the split date, exit 20 closes on. Members as of the split date.",
        "Yahoo daily bars and split events; membership lists on disk.", 150, "mean and median above zero, t at least 2.24, both halves above zero and above zero from 2015.",
        "Members that Yahoo no longer serves are missing. Companies split after a run-up, so momentum may explain a pass; the 20 sessions up to the split are printed.", 0.08, ["T-309", "T-691"]),
]

if __name__ == "__main__":
    raw = json.loads(REGISTRY.read_text())
    assert not {t["id"] for t in raw["theories"]} & {t["id"] for t in ROWS}, "already registered"
    raw["theories"].extend(ROWS)
    save_registry(raw)
    L = Ledger()
    for T in ROWS:
        print(T["id"], L.append("theory.registered", {"theory": T["id"], "claim": T["claim"], "procedure": T["trial"]["procedure"], "pass": T["trial"]["pass"]}, actor="mandel").seq)
