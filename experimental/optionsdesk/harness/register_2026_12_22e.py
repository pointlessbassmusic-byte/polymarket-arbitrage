"""Pre-registration OD-012 (user request 2026-12-22: any stocks, not only the 30 largest; keep testing toward something
tradable). Written before the symbol list or any of its option rows was pulled. Already seen: OD-011 on 30 names chosen with
hindsight (calls positive below the bar, puts negative for buyers)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ledger
from register_2026_12_21 import COMMON

R = dict(id="OD-012", title="A hindsight-free stock sample: sell a cash-secured put, sell a put spread, buy a call (0.20 delta, about "
                            "45 days, held to expiry, at quotes)",
  claim="On a random sample of the stocks that had listed options in January 2020, (a) selling a 0.20-delta put for the bid and "
        "holding the cash earns more than the same stock exposure held in shares; (b) selling a 0.20/0.10-delta put spread makes "
        "money on its maximum loss; (c) buying a 0.20-delta call at the ask returns more than its cost.",
  sample="Universe: every act_symbol with a DoltHub chain on the SPY bundle's first snapshot date of January 2020, minus the SPDR "
         "funds (SPY DIA MDY KRE XBI XHB XOP XRT and symbols starting XL). The 60 symbols with the smallest "
         "sha256(symbol + 'optionsdesk-2026-12-22') are the sample; nothing about them is looked at first. One entry per stock "
         "per month 2020-01 to 2026-10 on the SPY bundle's first snapshot date of the month. A stock that later has no chain, "
         "or no closing price at expiry (delisted, acquired), drops out from then on and is counted.",
  procedure="Expiry: the expiration closest to 45 calendar days out (a tie takes the later), no later than 2026-12-18. Strikes: "
            "delta closest to the target, excluded and counted if outside half to one-and-a-half times the target. Entries with a "
            "split between entry and expiry are excluded and counted. S = consolidated raw close on the expiry date. "
            "(a) sell the -0.20-delta put at its bid (bid must be positive): r = (100 x (bid - max(K - S, 0)) - 0.05) / (100 x "
            "(K - bid)). Benchmark on the same entry: 0.20 x (S / S0 - 1) x S0 / (K - bid), the same cash holding 0.20 delta of "
            "shares. (b) sell the -0.20-delta put at its bid, buy the -0.10-delta put (lower strike) at its ask: credit must be "
            "positive; r = (100 x (credit - owed) - 0.10) / (100 x (strike gap - credit)). (c) buy the 0.20-delta call at its ask: "
            "r = (100 x (payoff - ask) - 0.05) / (100 x ask). The half-spread share is printed before any payoff.",
  statistic="each month's r averaged across stocks, then mean and t across months; for (a) also the monthly mean of r minus its "
            "benchmark and its t; worst month; share of entries that lose",
  split="fit = entries 2020-2023; hold-out = entries 2024-2026, read once",
  null="hold-out mean r <= 0, or month-level t < 2.95, or fit mean r <= 0; for (a) also: hold-out mean of r minus benchmark <= 0 "
       "or its t < 2.0",
  pass_bar="every part rejected, per trial",
  comparison="the same at mids; equal-weight stock return over the same periods",
  family="hindsight-free sample: 3 trials; desk total 30 planned; bar t >= 2.95 (one-sided p about 0.0016, under 0.05/30)",
  limits="a stock that is delisted before expiry has no closing price and is dropped: acquisitions (good for a put seller) and "
         "bankruptcies (very bad for one) both vanish, so (a) and (b) may be flattered; the count is reported. Early assignment "
         "ignored. 60 stocks; months are the unit. Small stocks have wide closing quotes and a one-lot fill at the quote is "
         "assumed. " + COMMON["limits"])
if __name__ == "__main__":
    print(ledger.append("registration", {**COMMON, **R})["hash"], R["id"])
    print(ledger.append("trial_count", {"planned": 30, "run": 25, "note": "OD-012 registered before its symbol list or data"})["hash"])
