"""Register T-1042 (the user asked on 2026-12-24 whether the 15-minute rules carry to Polymarket's 5-minute crypto markets).
Run once, before any 5-minute window is scored: python3 mandel/theories/register_updown5_2026_12_25.py"""
import json
from pathlib import Path

from mandel.ledger import Ledger

P = Path(__file__).with_name("registry.json")
T = {
    "id": "T-1042", "slug": "updown5-streak-reversal", "kind": "underlying-strategy",
    "claim": "After three or more 5-minute windows of a coin that settled the same way, the next 5-minute window settles the other way at least 52% of the time, scored on a one-minute average at each boundary as the venue does.",
    "origin": ["user request 2026-12-24: can the 15-minute rules run on Polymarket's 5-minute crypto markets", "T-965", "T-967",
               "https://gateway.polymarket.us/v1/events (btc-updown-5m settles on the mean of 60 BRTI prices before each boundary, a tie settles Up)"],
    "trial": {
        "statistic": "mean over window times of the share of streak coins that reversed; t against 0.50 with day-clustered errors",
        "null": "reversal share <= 0.50",
        "procedure": "Coinbase one-minute candles, BTC, ETH, SOL, XRP and DOGE, windows from 2026-01-01 to 2026-12-20. Boundary value = (open + high + low + close) / 4 of the minute that ends at the boundary, T-983's stand-in for the 60-second mean. End >= start is Up. A missing boundary minute leaves its windows unscored and breaks the streak. One cell, read once.",
        "data": "Coinbase one-minute candles already stored (local only). The same minutes were read for 15-minute windows in T-964 to T-966, never for 5-minute windows.",
        "min_n": 20000,
        "pass": "reversal share >= 52% with t >= 3, and >= 51% in each half (January to May, June to December)",
        "controls": "Reported, not judged: 15-minute windows from the same data and scoring, streaks of 3, 4 and 5 or more, each coin, streaks of 1 or 2, minute closes in place of averages. Overlap of the averaging minute alone leans a random walk about 1.1 points (true mean) to 1.8 points (stand-in) towards continuation at 5 minutes, so this scoring is hard on the claim. A pass is about direction only; the venue's price and fills are a separate test."},
    "experiments": [], "testable_now": True, "status": "untested", "blocked_on": "", "results": [], "parent": "T-965",
    "notes": "pre-registered 2026-12-25 before any 5-minute window was scored",
}
if __name__ == "__main__":
    raw = json.loads(P.read_text())
    rows = raw if isinstance(raw, list) else raw["theories"]
    assert not any(t["id"] == T["id"] for t in rows), "already registered"
    rows.append(T)
    P.write_text(json.dumps(raw, indent=1, ensure_ascii=False) + "\n")
    print(Ledger().append("theory.registered", {"theory": T["id"], "claim": T["claim"], "procedure": T["trial"]["procedure"],
                                                "pass": T["trial"]["pass"]}, actor="mandel").seq)
