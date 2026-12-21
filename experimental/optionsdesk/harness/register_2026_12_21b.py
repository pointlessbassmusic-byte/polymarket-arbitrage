"""Pre-registration OD-004 (the user's request of 2026-12-21: are cheap out-of-the-money options worth the risk of expiring
worthless, in particular calls on a bitcoin-linked stock when bitcoin is at a local low). Written before any MSTR option
row was pulled and before the SPY archive bundle was read for prices."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ledger
from register_2026_12_21 import COMMON

R = dict(id="OD-004", title="Buying out-of-the-money options and holding to expiry: MSTR calls (all months, and months when "
                            "bitcoin is at a local low), SPY calls, SPY puts, at the quoted ask",
  claim="Buying a 0.20-delta option about 45 days from expiry at its quoted ask and holding it to expiry returns more than "
        "its cost on average; for MSTR calls, more so in months entered while bitcoin is at least 20% below its 90-day high.",
  sample="one entry per month, 2020-01 to 2026-10: the first DoltHub chain date in calendar days 1-5 of the month. MSTR from "
         "DoltHub; SPY from Mandel's archived DoltHub bundle to 2026-10 (rows flagged stale are skipped).",
  procedure="Expiry: the expiration in that day's chain closest to 45 calendar days out (a tie takes the later), no later than "
            "2026-12-18. Contract: (a) MSTR call with delta closest to 0.20; (c) SPY call, delta closest to 0.20; (d) SPY put, "
            "delta closest to -0.20. Buy at the ask, hold to expiry, receive intrinsic value at the underlying's consolidated "
            "close on the expiry date (previous session if that date has no session). r = (100 x (payoff - ask) - 0.05) / "
            "(100 x ask). (b) = trial (a) restricted to entries where bitcoin's last daily close before the entry date is at "
            "least 20% below its highest close of the trailing 90 days; compared with the other entries. MSTR entries whose "
            "holding period contains its 10-for-1 split (2024-08-08) are excluded and counted.",
  statistic="mean r and its t; share expiring in the money; median r; mean r without the single best month",
  split="fit = entries 2020-2023; hold-out = entries 2024-2026, read once",
  null="hold-out mean r <= 0, or t < 2.6, or fit mean r <= 0; for (b) also Welch t against the other months < 2.0",
  pass_bar="every part of the null rejected, per trial",
  comparison="the same bought at the mid; half-spread as a share of the premium",
  family="long out-of-the-money options: 4 trials (a, b, c, d); with the first program's 5 that is 9 planned trials on this "
         "desk; bar t >= 2.6 (one-sided p about 0.005, under 0.05/9)",
  limits="about 80 monthly entries per trial and a payoff that is zero most months and large in a few: a t-test has little "
         "power here, so 'not supported' means no evidence at this sample, and a positive mean carried by one month is "
         "flagged. One bitcoin-linked stock. Hold-to-expiry only: selling early into a spike is not tested. VIX options are "
         "in neither free source and are not tested.")

if __name__ == "__main__":
    body = {**COMMON, **R}
    print(ledger.append("registration", body)["hash"], R["id"])
    print(ledger.append("parked", {"idea": "long VIX calls or puts", "reason": "no VIX option quotes in DoltHub or Alpaca (index "
          "options are not carried); Mandel's T-541 is parked for the same reason. Reopens if a quoted source appears."})["hash"])
    print(ledger.append("trial_count", {"planned": 9, "run": 0, "note": "OD-004 added at the user's request, before its data"})["hash"])
