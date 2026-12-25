"""Close T-1070 from PS-035 and register T-1071, the one lead in it, on coins that were not in that read. Run once."""
import json
from pathlib import Path

from mandel.ledger import Ledger

P = Path(__file__).with_name("registry.json")
T = {
    "id": "T-1071", "slug": "kalshi-hourly-long-run-reversal-sol-xrp", "kind": "market-structure",
    "claim": "After five or more hours in a row that settled the same way, buying the other side of Kalshi's hourly SOL or XRP price ladder at the ask one minute into the next hour, at the strike nearest the last settlement, earns more than the fee and the spread.",
    "origin": ["T-1070 / PS-035: runs of five or more on BTC and ETH made +6.88c (t 3.5, 551 hours), a reported row and not the judged one"],
    "trial": {
        "statistic": "mean settled result per contract in cents, after Kalshi's taker fee of 7% x p x (1-p) rounded up to the cent on ten contracts, t clustered by UTC day",
        "null": "mean net result <= 0",
        "procedure": "T-1070's steps unchanged (hour values, nearest strike, ask closing the one-minute candle that ends 60 s in, book two-sided and at most 5c wide, held to settlement), with the run length five or more and the coins SOL (KXSOLD) and XRP (KXXRPD). One judged cell, both coins pooled.",
        "data": "Kalshi public historical markets and one-minute candles, 2025-12-01 to 2026-12-20, through the signed read-only reader. If hourly events cover less than this, the first available month is stated before scoring.",
        "min_n": 300,
        "pass": "mean net > 0 with t >= 2.5, both halves of the period positive, and each coin above -1c",
        "controls": "Reported, not judged: runs of three and four; hours in which neither BTC nor ETH had a run of five the same way (the coins move together, so shared hours repeat what PS-035 already showed); results by month, with 2026-10 to 2026-12 apart because PS-035's judged cell was flat to negative in November and December. A pass is a candidate for a paper arm on all four coins, nothing more. Prior 0.12: the lead is the best of three run lengths in a test that failed.",
    },
    "experiments": [], "testable_now": False, "status": "blocked", "blocked_on": "a read-only Kalshi job (prediction desk)", "results": [], "parent": "T-1070",
    "notes": "pre-registered 2026-12-25 after PS-035 was read; no SOL or XRP hourly price has been read for this rule",
}
if __name__ == "__main__":
    raw = json.loads(P.read_text())
    rows = raw if isinstance(raw, list) else raw["theories"]
    assert not any(t["id"] == T["id"] for t in rows), "already registered"
    old = next(t for t in rows if t["id"] == "T-1070")
    assert old["status"] == "blocked"
    old.update(status="not_supported", blocked_on="", results=["PS-035 (origin/kalshi/status 0b7f36f, ps035.json)"])
    rows.append(T)
    P.write_text(json.dumps(raw, indent=1, ensure_ascii=False) + "\n")
    L = Ledger()
    print(L.append("child.report", {"child": "predictionspecialist", "tests": ["PS-035"], "theories": ["T-1070"], "verdict": "not supported", "source": "origin/kalshi/status 0b7f36f ps035.json",
        "judged": {"n": 3010, "days": 378, "mean_c": 1.571, "se_c": 0.942, "t": 1.67, "bar_t": 2.5}, "halves_c": [2.146, 1.228], "btc": {"mean_c": 2.516, "t": 2.38}, "eth": {"mean_c": 0.119, "t": 0.09},
        "controls": {"results_agree_with_value": 1.0, "signal_hours_without_a_usable_book": "693 of 3703 (19%, limit 25%)", "runs_of_one_or_two_c": -1.2},
        "reading": "Nearest miss of the streak family as a taker. Positive in both halves and on both coins, but the error is too wide for the bar. The reversal is real (55.1% wins against a 51.0c mid) and most of the gap goes on the spread and fee.",
        "leads_not_findings": {"run_5_or_more": {"n": 551, "mean_c": 6.884, "t": 3.46}, "resting_bid": "through bound +2.12c (t 1.9), every bid filled +5.10c (t 5.4)", "recent": "2026-11 -1.11c and 2026-12 -0.40c"},
        "action": "no paper arm; T-1071 tests the long runs on SOL and XRP"}, actor="mandel").seq)
    print(L.append("theory.registered", {"theory": T["id"], "claim": T["claim"], "procedure": T["trial"]["procedure"], "pass": T["trial"]["pass"]}, actor="mandel").seq)
