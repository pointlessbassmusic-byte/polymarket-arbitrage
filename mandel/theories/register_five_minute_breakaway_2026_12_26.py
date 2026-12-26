"""Register T-1072 (the live no-streak rule on data it was not chosen on) and fix T-1058's open choices. Run once,
before any file of the dataset is opened."""
import json
from pathlib import Path

from mandel.ledger import Ledger

P = Path(__file__).with_name("registry.json")
SET = "kachoio/polymarket-5-minute-crypto-up-down-markets, revision 42d917dc8e3205dde8ac909792af0cce2d715c9f (CC0)"
T = {
    "id": "T-1072", "slug": "intl-updown5-breakaway-lean", "kind": "market-structure",
    "claim": "On the international venue's 5-minute coin markets (read-only reference), when a coin's price of Up first stands 20c or more from the average of Bitcoin, Ethereum and Solana, the side it broke away to is priced at least 1c too low.",
    "origin": ["the live Kalshi 'breakaway' arm (pointless-repo docs/COIN_BREAKAWAY_2026-12-23.md): rule, minutes and gap chosen after November and December 2026 had both been seen", "T-1058 (same public dataset)", "user request 2026-12-24: a 5 and 15 minute strategy"],
    "trial": {
        "statistic": "mean of (settled 0 or 1 minus the mid of the breakaway side at the signal), in cents, one row a signal, t clustered by window time",
        "null": "mean <= 0",
        "procedure": "1. The live rule scaled by a third to 5-minute windows: looks at 40, 60 and 80 s (first tick at or after, at most 3 s late). 2. Every book used is two-sided and at most 3c wide. 3. Anchor: mean Up mid of BTC, ETH and SOL, or of the other two for one of those. 4. First look with a gap of 20c or more, and the ask of the breakaway side between 10c and 90c. 5. Coins whose last three windows went the same way are left out, as on the live bot; a missing or null outcome among those three also leaves the window out. 6. One judged cell: seven coins pooled.",
        "data": SET + ": all seven coins, 2026-04-05 to 2026-05-18",
        "min_n": 1500,
        "pass": "mean >= 1c with t >= 2.5 and above zero in both halves by date",
        "controls": "Outcome check first: coin-days whose recorded outcomes agree with Coinbase in under 80% of windows are dropped before a price is read. Reported, not judged: a resting bid at the best bid one second after the look, for 40 s, under the worst case (filled only when the ask comes down to our price) and the best case (every accepted order filled); the same mid statistic on windows with a gap under 10c and the same side price (is it only a favourite effect); gaps of 10-20c; runs of three or more; by coin; by look; null outcomes settled at 50c. What follows: the lean alone is a mechanism, not a trade. A 5-minute paper arm on the US venue is considered only if the worst case is also above zero with t >= 1.65. A mean below zero is reported to the user as evidence against the live arm. Nothing here raises a live size. Prior 0.4: the lean was +2.4c to +3.5c on Kalshi in two seen months; five-minute books and another venue may differ.",
    },
    "experiments": ["b36_breakaway"], "testable_now": True, "status": "untested", "blocked_on": "", "results": [], "parent": "T-1068",
    "notes": "pre-registered 2026-12-26; only the dataset's description and file sizes had been read. No trade on that venue is proposed",
}
if __name__ == "__main__":
    raw = json.loads(P.read_text())
    rows = raw if isinstance(raw, list) else raw["theories"]
    assert not any(t["id"] == T["id"] for t in rows), "already registered"
    next(t for t in rows if t["id"] == "T-1058")["experiments"] = ["b36_open_lean"]
    rows.append(T)
    P.write_text(json.dumps(raw, indent=1, ensure_ascii=False) + "\n")
    L = Ledger()
    print(L.append("theory.registered", {"theory": T["id"], "claim": T["claim"], "procedure": T["trial"]["procedure"], "pass": T["trial"]["pass"]}, actor="mandel").seq)
    print(L.append("forward.amendment", {"theory": "T-1058", "text": "Choices the registration left open, fixed before any file was opened. (a) The first tick from 5 to 15 s after the open that is two-sided and at most 3c wide; none in that span drops the window. (b) The mid is that of the reversal side's own token. (c) All seven coins; the Coinbase check uses closes of the minutes that end at the boundaries for BTC, ETH, SOL, XRP and DOGE, and closes of five-minute candles for HYPE and BNB. (d) Halves split at the middle window time of the judged rows' date range. (e) BTC's earlier days, from 2026-03-24, count.", "data": SET}, actor="mandel").seq)
