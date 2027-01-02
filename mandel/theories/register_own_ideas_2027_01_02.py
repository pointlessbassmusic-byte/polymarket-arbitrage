"""Register T-1257 and T-1258, two ideas of Mandel's own, before any result."""
import hashlib
import json
from pathlib import Path

from mandel.experiments.run import REGISTRY, save_registry
from mandel.ledger import Ledger

F = "batch67_own_ideas.py"
SHA = hashlib.sha256((Path(__file__).parents[1] / "experiments" / F).read_bytes()).hexdigest()


def row(tid, slug, kind, claim, stat, null, proc, data, n, ok, controls, prior, origin):
    return {"id": tid, "slug": slug, "kind": kind, "claim": claim, "origin": ["own idea 2027-01-02", *origin],
            "trial": {"statistic": stat, "null": null, "procedure": f"mandel/experiments/{F}, sha256 {SHA}. {proc}", "data": data, "min_n": n, "pass": ok, "controls": controls},
            "experiments": [], "testable_now": True, "status": "untested", "blocked_on": "", "results": [], "parent": origin[0], "notes": f"pre-registered 2027-01-02 before any result. Prior {prior}. A pass earns a forward paper record, not money."}



ROWS = [
    row("T-1257", "sp500-split-twenty-session-drift-vs-momentum-peers", "underlying-strategy",
        "An S&P 500 member bought at the close of the first session after a share split of 3 for 2 or more takes effect beats the ten members with the most similar return over the 126 sessions before, over the next 20 sessions, by more than 0.2%.",
        "mean of the 20-session return less the ten peers' mean less 0.2%, clustered by month", "mean at or below zero, or t below 2.24",
        "Entry at the close of the ex day, known weeks ahead; exit at the twentieth close after it.",
        "Yahoo daily bars and split dates (yahoo-splits-sp500-members); point-in-time membership.", 150, "mean above zero with t at least 2.24 and both halves above zero.",
        "Return over SPY, five and sixty sessions, the twenty sessions before and the years from 2015 are printed and decide nothing. Members Yahoo no longer serves are missing.", 0.12, ["T-661"]),
    row("T-1258", "bond-fund-unexplained-fall-five-session-rebound", "underlying-strategy",
        "When one of eight US funds of slow bonds (HYG, JNK, LQD, VCIT, MUB, BKLN, PFF, EMB) falls two spreads or more beyond what SPY and IEF explain that day, buying it at the next open and holding five sessions, hedged with SPY and IEF, earns more than 0.1%.",
        "mean hedged return a trade less 0.1%, clustered by month", "mean at or below zero, or t below 2.24",
        "Loadings and spread from the 250 sessions before the day. One position a fund at a time.",
        "Yahoo daily bars adjusted for splits and dividends, each fund from its start, loadings need 250 sessions.", 200, "mean above zero with t at least 2.24, both halves above zero, and above zero without September 2008 to March 2009 and February to April 2020.",
        "Each fund, the opposite trade after a like rise, one and ten sessions and the years from 2015 are printed and decide nothing. Hedge legs are charged inside the 0.1%. Opens on wild days can be far from any price one could get.", 0.15, ["T-319", "T-1191"]),
]

if __name__ == "__main__":
    raw = json.loads(REGISTRY.read_text())
    assert not {t["id"] for t in raw["theories"]} & {t["id"] for t in ROWS}, "already registered"
    raw["theories"].extend(ROWS)
    save_registry(raw)
    L = Ledger()
    for T in ROWS:
        print(T["id"], L.append("theory.registered", {"theory": T["id"], "claim": T["claim"], "procedure": T["trial"]["procedure"], "pass": T["trial"]["pass"]}, actor="mandel").seq)
