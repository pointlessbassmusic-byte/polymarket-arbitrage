"""Pre-registration OD-005, written after learning (from row counts only) that DoltHub has no MSTR chain after 2021-09 and
does carry MARA and COIN. No MARA or COIN option price had been read."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ledger
from register_2026_12_21 import COMMON
from register_2026_12_21b import R as R4

R = dict(R4, id="OD-005", title="OD-004's MSTR trials repeated on the bitcoin-linked stocks DoltHub still carries: MARA and COIN calls",
  claim="Buying a 0.20-delta call about 45 days from expiry on MARA or COIN at the quoted ask and holding to expiry returns more "
        "than its cost on average, more so when entered while bitcoin is at least 20% below its 90-day high.",
  sample="one entry per stock per month, 2020-01 to 2026-10, wherever DoltHub has a chain for the stock in calendar days 1-5; "
         "MARA and COIN pooled. Entries spanning a stock split are excluded and counted (none is known in the window).",
  procedure=R4["procedure"].split("(b) =")[0].replace("(a) MSTR call with delta closest to 0.20; (c) SPY call, delta closest to "
            "0.20; (d) SPY put, delta closest to -0.20", "(e) the call with delta closest to 0.20, both stocks pooled")
            + "(f) = trial (e) restricted to entries where bitcoin's last daily close before the entry date is at least 20% "
              "below its highest close of the trailing 90 days; compared with the other entries.",
  statistic=R4["statistic"] + "; t across entry months after averaging the two stocks within a month",
  null="hold-out mean r <= 0, or month-clustered t < 2.7, or fit mean r <= 0; for (f) also Welch t against the other months < 2.0",
  family="long out-of-the-money options, 2 more trials (e, f): 11 planned trials on this desk; bar t >= 2.7 (one-sided p about "
         "0.0035, under 0.05/11)",
  limits=R4["limits"].replace("One bitcoin-linked stock.", "Two bitcoin-linked stocks whose returns move together, so months, not "
         "stock-months, are the independent unit.") + " Chosen after MSTR's coverage gap was seen: a substitute, declared as such.")

if __name__ == "__main__":
    print(ledger.append("note", {"id": "OD-004", "text": "DoltHub has MSTR chains for 2020-01..2021-09 only (20 scorable months; "
          "2021-01 query failed). Trials a and b therefore have no hold-out entries. Found from the pull, before any hold-out read."})["hash"])
    print(ledger.append("registration", {**COMMON, **R})["hash"], R["id"])
    print(ledger.append("trial_count", {"planned": 11, "run": 0, "note": "OD-005 added before its data"})["hash"])
