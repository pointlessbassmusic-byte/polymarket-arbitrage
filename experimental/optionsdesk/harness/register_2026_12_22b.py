"""Pre-registration OD-009: the earnings iron butterfly held to expiry, the form DoltHub can score. Written before any
expiry payoff was computed. Already seen: OD-002's fit read on the 19 events whose legs had next-day quotes (entry
credits of those 19 and their one-day result), nothing about what any event paid at expiry."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ledger
from register_2026_12_21 import COMMON, REG

R = dict(id="OD-009", title="Iron butterfly opened before earnings and held to expiry, 30 liquid names, at quotes",
  claim="A short iron butterfly opened at the last close before an earnings announcement and held to expiry makes money at the "
        "quoted entry prices after fees.",
  sample=REG[1]["sample"] + " Events whose expiry is after 2026-12-18, or with a stock split between entry and expiry (raw and "
         "split-adjusted closes disagree), are excluded and counted.",
  procedure="Expiry and strikes exactly as OD-002 (earliest expiration at least 2 calendar days after X; body at the call delta "
            "closest to 0.50; wings at the call above with delta closest to 0.20 and the put below with delta closest to -0.20). "
            "Short side: credit = body bids minus wing asks at E. At expiry the position owes |S - K0| capped at each wing's "
            "distance, S = the stock's consolidated raw close on the expiry date (previous session if none). "
            "r = (100 x (credit - owed) - 0.20) / (100 x (wider wing - credit)); credit <= 0 or max loss <= 0 is excluded and "
            "counted. Long side (mirror): debit = body asks minus wing bids, r = (100 x (owed - debit) - 0.20) / (100 x debit). "
            "The fit picks the side with the larger t; the hold-out is read for that one.",
  statistic="mean r; t across entry dates after averaging events that share one; win rate; worst event",
  null="hold-out mean r <= 0, or date-clustered t < 2.75, or the chosen side's fit mean <= 0",
  pass_bar="all three parts of the null rejected",
  comparison="the same at mid entry prices; entry cost as a share of the mid credit; days from entry to expiry",
  family="earnings, hold to expiry: 2 trials (short, long); desk total 15 planned trials; bar t >= 2.75 (one-sided p about 0.003, "
         "under 0.05/15)",
  limits=COMMON["limits"] + "; the position stays open several days to a few weeks after the announcement, so a result mixes the "
         "earnings move with the ordinary option premium over that period and no non-earnings control is in this test; early "
         "assignment of the short American legs is ignored; expiry settlement at the closing price ignores pin and after-hours "
         "exercise risk; two years, 30 large names")

if __name__ == "__main__":
    print(ledger.append("registration", {**COMMON, **R})["hash"], R["id"])
    print(ledger.append("trial_count", {"planned": 15, "run": 11, "note": "OD-009 registered before any expiry payoff"})["hash"])
