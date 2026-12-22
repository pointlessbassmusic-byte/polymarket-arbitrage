"""Pre-registration OD-013: the seller's side on the 30 large liquid names, measured against delta-matched shares so the list's
hindsight bias (these stocks went up) is taken out. Uses data already downloaded for OD-011. ALREADY SEEN and declared: OD-011's
buyer-side put results on these same contracts (0.20-delta puts bought at the ask lost 11% of cost in 2020-23 and 36% in
2024-26; at mids 8% and 31%), so the raw seller result is known to be positive. NOT seen: the return on cash, the
delta-matched benchmark, the excess over it, or anything about the spread."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ledger
from register_2026_12_21 import COMMON
from register_2026_12_22e import R as R12

R = dict(id="OD-013", title="Selling puts on 30 large liquid stocks, in excess of the same stock exposure held in shares",
  claim="On the 30 large names, (a) a cash-secured 0.20-delta put sold at the bid and (b) a 0.20/0.10-delta put spread sold at "
        "quotes each earn more than shares carrying the same delta, per month, after fees.",
  sample="the 30 names and monthly entry dates of OD-011 (data already on disk), 2020-01 to 2026-10",
  procedure="Expiry, strikes, exclusions and formulas exactly as OD-012 (a) and (b). Benchmark for (a): 0.20 x stock return on the "
            "same cash. Benchmark for (b): 0.10 x stock return x S0 / (strike gap - credit), the spread's approximate net delta "
            "in shares on the same capital at risk. Excess = r minus benchmark, per entry.",
  statistic="each month's excess averaged across stocks, then mean and t across months; raw r the same way; worst month; "
            "quote cost printed first",
  split=R12["split"],
  null="hold-out mean excess <= 0, or its month-level t < 3.0, or fit mean excess <= 0",
  pass_bar="all three rejected, per trial",
  comparison="the same at mids; raw return on cash or on maximum loss",
  family="large-name premium selling: 2 trials; desk total 32 planned; bar t >= 3.0 (one-sided p about 0.0013, under 0.05/32)",
  limits="the list was chosen with hindsight; subtracting delta-matched shares removes the first-order effect of the stocks "
         "having risen, not all of it (rising stocks also realise less downside volatility than was priced). A pass here is a "
         "reason to test a list fixed by a rule known at entry, not a strategy. Early assignment ignored; months are the unit. "
         + COMMON["limits"])
if __name__ == "__main__":
    print(ledger.append("registration", {**COMMON, **R})["hash"], R["id"])
    print(ledger.append("trial_count", {"planned": 32, "run": 28, "note": "OD-013 registered before its scoring"})["hash"])
