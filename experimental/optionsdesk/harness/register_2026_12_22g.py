"""Pre-registration OD-014: does the volatility state at entry change what the SPY put spread earns? Written before any
conditional result was computed. Already known: Guide's unconditional result for this exact spread (weekly entries, +4% of max
loss a trade, t 2.44 with expiry-month clusters, 2019-2026) and its sub-period numbers; nothing split by VIX."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ledger
from register_2026_12_21 import COMMON

R = dict(id="OD-014", title="SPY 5%/10% put spread entered weekly: high-volatility entries against the rest",
  claim="Guide's SPY bull put spread earns more per unit of maximum loss when entered (a) with VIX above its trailing 252-session "
        "median, and (b) with VIX above VIX3M, than when entered otherwise.",
  sample="Mandel's archived SPY chain, 2019-02 to 2026-10; entry on the first snapshot date of each ISO week (Guide's test 6.1 rule); "
         "a stale-flagged date is skipped and the week counted as missing.",
  procedure="Spread exactly as Guide's 6.1: expiry nearest 30 days within 21 to 45; short put at the strike nearest 5% below the "
            "entry-day raw close, long put nearest 10% below; sell at the bid, buy at the ask; hold to expiry; "
            "r = (100 x (credit - owed) - 0.10) / (100 x (strike gap - credit)); no positive credit is skipped and counted. "
            "State: the last VIX and VIX3M closes strictly before the entry date. (a) high = VIX above the median of its previous "
            "252 closes. (b) high = VIX above VIX3M.",
  statistic="mean r of high-state entries, mean r of the rest, their difference; every t uses expiry-month clusters (cluster mean "
            "per state, then mean and standard error across clusters; Welch for the difference)",
  split="fit = entries 2019-2022; hold-out = entries 2023-2026, read once",
  null="hold-out high-state mean r <= 0, or its clustered t < 3.0, or the difference (high minus rest) <= 0 with Welch t < 2.0, or "
       "the fit difference <= 0",
  pass_bar="all parts rejected, per trial; a pass would be a sizing rule for the spread Guide already has on forward record, to be "
           "sent to Guide and Mandel as a peer brief, not a new strategy",
  comparison="the same at mids; number of entries and clusters in each state; credit as a share of the strike gap in each state",
  family="SPY spread conditioning: 2 trials; desk total 34 planned; bar t >= 3.0",
  limits="one underlying, about 400 weekly entries in about 90 expiry months, and state (b) is true in a small minority of weeks: "
         "the test has little power and a failure does not show the state is irrelevant. Same data as Guide's test, so it adds no "
         "independent evidence that the spread works. " + COMMON["limits"])
if __name__ == "__main__":
    print(ledger.append("registration", {**COMMON, **R})["hash"], R["id"])
    print(ledger.append("trial_count", {"planned": 34, "run": 30, "note": "OD-014 registered before its scoring"})["hash"])
