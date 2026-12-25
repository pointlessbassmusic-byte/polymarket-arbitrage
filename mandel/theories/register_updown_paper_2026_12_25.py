"""Register T-1068 and T-1069: the paper arms the user asked for on 2026-12-24 ("build out a polymarket 5 and 15 minute
strategy so we can layer that on top of the kalshi 15 min"). Run once, before any paper order exists."""
import hashlib
import json
from pathlib import Path

from mandel.ledger import Ledger

P = Path(__file__).with_name("registry.json")
CORE = Path(__file__).parents[1] / "live" / "updown_core.py"
SHA = hashlib.sha256(CORE.read_bytes()).hexdigest()


def theory(tid, m, cancel, cap, fills, parent, extra):
    return {
        "id": tid, "slug": f"pmus-updown{m}-streak-bid-paper", "kind": "market-structure",
        "claim": f"On Polymarket US {m}-minute BTC, ETH and SOL Up/Down markets, one contract resting at the best bid against a run of three or more same-way windows, placed on the live book at the open and cancelled after {cancel} s, gains on the live mid over the 60 seconds after it fills and at settlement.",
        "origin": ["user request 2026-12-24", "T-965", "T-967", "T-1042", "PS-014", "PS-016", "PS-033"],
        "trial": {
            "statistic": "mean 60-second mark per filled contract in cents (live mid less price paid, own side), t clustered by quarter hour. Beside it: settled result per fill, fill share, queue ahead, run length, coin, and orders over the price cap",
            "null": "mean mark <= 0 or t < 2.5",
            "procedure": f"mandel/live/updown_core.py, sha256 {SHA}, run on paper by a host with the live stream. Entry, cap (bid at or under {cap}), spread, quote age, queue and fill rules are in that file and are not restated differently anywhere. Paper only: no order is sent. {extra}",
            "data": "Polymarket US authenticated markets stream (books and trades) on the host; settlement values from the venue's own events. The keyless book is a copy up to 30 s old and is not used.",
            "min_n": fills,
            "pass": f"first {fills} filled orders at or under the cap: mean mark > 0 with t >= 2.5, positive in both halves, and mean settled result > 0. Read once; counts only before that",
            "controls": "Two arms, so t 2.5 and not 2.0. Void if over 5% of fills have no live quote 60 s later, or if the trade record misses the rest period of over 10% of orders. Orders over the cap are recorded and judge nothing. Filled orders are the ones the market chose to give us, so the mark is judged and not the win share. A pass is a candidate for a minimum-size live test that only the user can start; it sizes nothing. A fail parks the arm.",
        },
        "experiments": [], "testable_now": False, "status": "blocked", "blocked_on": "a host with the live Polymarket US stream (sportsbot, Kelly)",
        "results": [], "parent": parent, "notes": "pre-registered 2026-12-25 before any paper order",
    }


ROWS = [
    theory("T-1068", 5, 40, "0.50", 600, "T-1042", "Expected before any fee or fill effect: the measured lean is 1.5 points (T-1042), so the arm starts with a low prior (0.12)."),
    theory("T-1069", 15, 120, "0.52", 300, "T-967", "The market is the same contract as Kalshi's 15-minute one (PS-006), so this arm never adds to a Kalshi bet: `route` names the one venue the order would go to, and the paired difference between venues on shared windows is reported. Prior 0.15: PS-014 put the bid between -6.3c and +2.7c depending on which orders fill."),
]
if __name__ == "__main__":
    raw = json.loads(P.read_text())
    rows = raw if isinstance(raw, list) else raw["theories"]
    assert not {t["id"] for t in rows} & {t["id"] for t in ROWS}, "already registered"
    rows.extend(ROWS)
    P.write_text(json.dumps(raw, indent=1, ensure_ascii=False) + "\n")
    for T in ROWS:
        print(T["id"], Ledger().append("theory.registered", {"theory": T["id"], "claim": T["claim"], "procedure": T["trial"]["procedure"], "pass": T["trial"]["pass"]}, actor="mandel").seq)
