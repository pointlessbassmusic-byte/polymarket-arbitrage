"""Pre-register the macro-release intraday window family (12 cells, one Holm family) before any minute bar is fetched.
The user asked on 2026-12-21 for frequent-window strategies outside the lanes already searched; the registry holds no
test of intraday trades timed to CPI, payrolls or FOMC releases on the liquid ETFs."""
import hashlib
import json
import sys

sys.path.insert(0, "/home/user/polymarket-arbitrage")
from mandel.experiments.run import REGISTRY, save_registry  # noqa: E402
from mandel.ledger import Ledger  # noqa: E402

COMMON = ("SPY, TLT and GLD one-minute SIP bars on event days 2016-01..2026-11 (CPI and Employment Situation days from the archived release "
          "calendars; scheduled FOMC decision days from fomc-meetings). Prices are the minute bar's open at the stated minute. Cost 2 bp a round "
          "trip. One Holm family of 12 cells (4 rules x 3 funds) across the three theories registered together; a cell passes with mean net > 0, "
          "Holm-adjusted one-sided p < 0.05 on a t-test over events, and a positive mean in both halves of its events by date. Early-close days "
          "and days with a missing bar at either minute are dropped and counted. A day that is both CPI and payrolls is counted once under CPI.")
ROWS = [
    dict(slug="macro-release-open-gap-follow", kind="underlying-strategy",
         claim="On CPI and Employment Situation release days (08:30 ET), the direction of each of SPY, TLT and GLD from the prior 16:00 ET close to 09:35 ET continues from 09:35 to 15:59 ET: following it earns a positive mean return after costs.",
         statistic="per event and fund: sign(P(09:35) / P(prior session 15:59 close) - 1) x (P(15:59) / P(09:35) - 1), minus 2 bp; cells CPI x fund and payrolls x fund (6 cells)",
         null="mean net <= 0", min_n=100),
    dict(slug="fomc-first-half-hour-fade", kind="underlying-strategy",
         claim="On scheduled FOMC decision days, the move of each of SPY, TLT and GLD from 14:00 to 14:30 ET reverses from 14:30 to 15:59 ET: fading it earns a positive mean return after costs.",
         statistic="per event and fund: -sign(P(14:30) / P(14:00) - 1) x (P(15:59) / P(14:30) - 1), minus 2 bp (3 cells)",
         null="mean net <= 0", min_n=70),
    dict(slug="fomc-afternoon-next-day-follow", kind="underlying-strategy",
         claim="After scheduled FOMC decision days, each of SPY, TLT and GLD continues the next session in the direction of its 14:00 to 15:59 ET move on the decision day: following it from that day's 15:59 to the next session's 15:59 earns a positive mean return after costs.",
         statistic="per event and fund: sign(P(15:59) / P(14:00) - 1) x (P(next session 15:59) / P(15:59) - 1), minus 2 bp (3 cells)",
         null="mean net <= 0", min_n=70),
]


def _hash(claim, trial):
    return hashlib.sha256(json.dumps({"claim": claim, "trial": trial}, sort_keys=True).encode()).hexdigest()[:16]


def main():
    reg = json.load(open(REGISTRY))
    have = {t["slug"] for t in reg["theories"]}
    nxt = max(int(t["id"][2:]) for t in reg["theories"]) + 1
    for e in ROWS:
        assert e["slug"] not in have, e["slug"]
        tid = f"T-{nxt}"; nxt += 1
        trial = {"statistic": e["statistic"], "null": e["null"], "procedure": COMMON,
                 "data": "Alpaca market data v2 one-minute bars (SIP), fetched after this registration into a local-only bundle; archived release calendars",
                 "min_n": e["min_n"],
                 "pass": "the theory is supported if at least one of its cells passes the family Holm bar with both halves positive; otherwise not supported. A pass is a backtest: it earns a paper shadow, nothing more",
                 "controls": "registered 2026-12-21 before any minute bar for these days was fetched; direction fixed in advance (follow or fade), no two-sided search; no parameter is tuned; the three theories share one family of 12 cells"}
        reg["theories"].append({"id": tid, "slug": e["slug"], "kind": e["kind"], "claim": e["claim"], "origin": ["user-2026-12-21-frequent-windows"],
                                "trial": trial, "experiments": [], "testable_now": True, "status": "untested", "blocked_on": "", "results": [],
                                "notes": "pre-registered 2026-12-21: macro-release intraday windows, a lane with no earlier test in the registry"})
        Ledger().append("theory.preregistered", {"id": tid, "hash": _hash(e["claim"], trial), "known_days": 0,
                                                 "basis": "macro-release-windows-2026-12-21", "family_cells": 12}, actor="mandel")
        print(tid, e["slug"])
    save_registry(reg)


if __name__ == "__main__":
    main()
