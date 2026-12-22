"""Pre-registration OD-015: does implied volatility relative to recent realised volatility pick which liquid stocks to sell puts
on? Written before any volatility_history row or whole-market put row was pulled. Already seen: OD-012 (random stocks: premium
at mids, lost at the bid) and OD-013 (30 large names: put selling does not beat delta-matched shares)."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ledger
from register_2026_12_21 import COMMON

R = dict(id="OD-015", title="Cash-secured puts on liquid stocks sorted by implied over historical volatility",
  claim="Among stocks whose 0.20-delta put is tightly quoted, selling that put on the third with the highest implied-to-historical "
        "volatility ratio (a) earns more than the same delta held in shares, and (b) earns more than selling it on the third with "
        "the lowest ratio.",
  sample="every DoltHub stock on the SPY bundle's first snapshot date of each month, 2020-01 to 2026-10, minus SPDR funds (SPY DIA "
         "MDY KRE XBI XHB XOP XRT XHE XPH XME XSD XES XAR XTN XSW XNTK and symbols starting XL). Eligible that month: a "
         "volatility_history row with iv_current > 0 and hv_current > 0 on that date; in the expiration closest to 45 calendar days "
         "(a tie takes the later, no later than 2026-12-18) a put with delta between -0.26 and -0.14, the one closest to -0.20; its "
         "bid positive and its half-spread at most 10% of its mid. All of this is known at entry.",
  procedure="Sort the month's eligible stocks by iv_current / hv_current; rich = top third, cheap = bottom third. Sell the put at its "
            "bid, hold the cash, hold to expiry: r = (100 x (bid - max(K - S, 0)) - 0.05) / (100 x (K - bid)), S = consolidated raw "
            "close on the expiry date. Benchmark per entry: 0.20 x stock return x S0 / (K - bid). An entry with no closing price at "
            "entry or within 5 days of expiry (delisted, acquired), or a split in between, is excluded and counted.",
  statistic="(a) each month's mean of r minus benchmark over the rich third, then mean and t across months. (b) each month's mean r "
            "of the rich third minus that of the cheap third, then mean and t across months. Also: raw r by third, worst month, "
            "number of eligible stocks per month, half-spread share (printed before payoffs)",
  split="fit = entries 2020-2023; hold-out = entries 2024-2026, read once",
  null="hold-out mean <= 0, or its month-level t < 3.0, or the fit mean <= 0 (each trial on its own statistic)",
  pass_bar="all three rejected, per trial",
  comparison="the same at mids; the middle third; the equal-weight stock return of each third",
  family="volatility sort: 2 trials; desk total 36 planned; bar t >= 3.0 (one-sided p about 0.0013, under 0.05/36)",
  limits="iv_current and hv_current are DoltHub's own figures (hv is its 30-session close-to-close number; the horizon of iv is its "
         "own). A high ratio often means an earnings date inside the option's life, so the sort partly picks earnings; OD-009 found "
         "those priced about right. Stocks delisted before expiry drop out, which can flatter a put seller. Early assignment "
         "ignored. Months are the unit. " + COMMON["limits"])
if __name__ == "__main__":
    print(ledger.append("registration", {**COMMON, **R})["hash"], R["id"])
    print(ledger.append("trial_count", {"planned": 36, "run": 32, "note": "OD-015 registered before its data"})["hash"])
