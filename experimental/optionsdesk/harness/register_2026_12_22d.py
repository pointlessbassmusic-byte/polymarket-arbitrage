"""Pre-registration OD-011 (user question 2026-12-22: far out-of-the-money options on individual stocks). Written before any
monthly single-stock chain was pulled. Already seen: how often the 2025-2026 earnings-date chains list a strike with delta near
0.20, 0.10 and 0.05 (counts of deltas only, no prices or payoffs), and OD-004, OD-005, OD-010 on SPY and bitcoin-linked stocks."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ledger
from register_2026_12_21 import COMMON, REG

R = dict(id="OD-011", title="Buying out-of-the-money options on 30 large stocks (0.20, 0.10, 0.05 delta; calls and puts), about 45 "
                            "days, held to expiry, at the ask",
  claim="Buying a single-stock option with delta about 0.20, 0.10 or 0.05 at its quoted ask and holding to expiry returns more "
        "than its cost on average.",
  sample="the 30 names of OD-002 (" + REG[1]["sample"].split("for ")[1].split(" (list")[0] + "), one entry per stock per month "
         "2020-01 to 2026-10 on the first DoltHub chain date in calendar days 1-5 (the date of the SPY bundle's first snapshot "
         "that month). A stock with no chain that day (for example META before its ticker change) is excluded and counted.",
  procedure="Expiry: the expiration closest to 45 calendar days out (a tie takes the later), no later than 2026-12-18. Contract: "
            "the delta closest to the target; excluded and counted if that delta is outside half to one-and-a-half times the "
            "target. Ask must be positive; a zero bid is allowed. Payoff: intrinsic value at the stock's consolidated raw close on "
            "the expiry date. Entries with a stock split between entry and expiry (raw and split-adjusted closes disagree) are "
            "excluded and counted. r = (100 x (payoff - ask) - 0.05) / (100 x ask). Six trials: calls and puts at 0.20, 0.10, 0.05. "
            "The half-spread as a share of the mid is printed for every trial before any payoff is computed.",
  statistic="each month's r averaged across stocks, then mean and t across months; share of entries finishing in the money; "
            "pooled mean without the best 1% of entries; mean ask in USD",
  split="fit = entries 2020-2023; hold-out = entries 2024-2026, read once",
  null="hold-out mean r <= 0, or month-level t < 2.9, or fit mean r <= 0", pass_bar="all three parts rejected, per trial",
  comparison="the same at the mid; the equal-weight stock return over the same holding periods",
  family="single-stock out-of-the-money: 6 trials; desk total 27 planned; bar t >= 2.9 (one-sided p about 0.0019, under 0.05/27)",
  limits="THE LIST IS BIASED UPWARD FOR CALLS: the 30 names were picked in 2026 as today's most liquid large stocks, so the list "
         "already contains the winners of 2020-2026 (NVDA, TSLA, AVGO, META ...). A positive call result here is an upper bound "
         "and cannot be read as an edge; a negative one is informative. The same bias makes puts look worse than on a fair list. "
         "Months, not stock-months, are the independent unit because stocks move together. Hold to expiry only. " + COMMON["limits"])
if __name__ == "__main__":
    print(ledger.append("registration", {**COMMON, **R})["hash"], R["id"])
    print(ledger.append("trial_count", {"planned": 27, "run": 19, "note": "OD-011 registered before its data"})["hash"])
