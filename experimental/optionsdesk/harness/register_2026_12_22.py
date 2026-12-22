"""Registration of what the forward quote capture (harness/capture.py) will be used to test, written before its first
row. One test capture was made after the close on 2026-12-21 to check the code; it sits in data/capture_test/ and is
never scored."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ledger

BASE = dict(
    data="Alpaca indicative option snapshots captured at 12:30 and 15:30 New York time on session days by harness/capture.py; "
         "SPY daily bar so far from the same capture",
    scoring="buy at the captured ask, sell at the captured bid, USD 0.05 per contract per side; mids as a comparison only",
    status_rule="rows captured from a research session are EXPLORATORY: they are shown with counts and never give a verdict. "
                "A verdict is read only on rows captured by a hosted box, forward from the day hosting starts",
    missing="a day with a missing capture or a leg without a two-sided quote at entry or exit is excluded and counted",
    limits="indicative feed (15-minute delayed, not the consolidated quote); one contract assumed fillable; forward only")
REG = [
 dict(id="OD-006", title="Weak-close rebound in SPY options at 15:30, forward capture (OD-001's question)",
      claim="On days when SPY's internal bar strength at 15:30 is below 0.2, OD-001's structures A (0.50-delta-nearest call) and B "
            "(short put nearest 2% below the last trade, long put nearest 4% below), in the earliest expiry at least 7 days out, "
            "opened at the 15:30 capture and closed at the next session's 15:30 capture, make money at quotes and beat other days.",
      note="the capture has no deltas, so strikes are set by distance: A = strike nearest the last trade; B as stated",
      statistic="mean P&L per contract or spread on signal days, its t; Welch t against other days; SPY shares over the same "
                "interval minus 2 bp as the comparison Mandel asked for",
      null="signal-day mean <= 0, or t < 2.5, or Welch t < 2.0", min_n="60 signal days of hosted rows; one read"),
 dict(id="OD-007", title="Short-dated SPY: sell the next-session at-the-money straddle at 15:30, close at the next 12:30",
      claim="A straddle at the strike nearest the last trade, in the first expiry after today, sold at the 15:30 bids and bought "
            "back at the next session's 12:30 asks, has positive mean P&L (unhedged; Mandel's T-216 at quotes).",
      statistic="mean P&L per straddle in USD and as a share of the credit; t", null="mean <= 0 or t < 2.5",
      min_n="120 sessions of hosted rows; one read"),
 dict(id="OD-008", title="USO put spread quote cost (T-568's structure), midday against late day",
      claim="Measurement, no pass or fail: for T-568's rule (expiry 30-45 days out, short put at the highest listed strike at or "
            "below 95% of the last trade, long put one T-568 width lower), the bid-side credit as a share of the mid credit, at "
            "12:30 and at 15:30.",
      statistic="median and mean share per slot; share of captures with a non-positive bid-side credit",
      null="none (measurement)", min_n="reported from 20 captures per slot onward, exploratory rows allowed because it is a "
      "measurement of the feed, labelled as such"),
]
if __name__ == "__main__":
    for r in REG:
        print(ledger.append("registration", {**BASE, **r, "family": "forward capture: 2 tests and 1 measurement; desk total 13 "
              "planned trials, bar t >= 2.5 kept only because each is read once on forward rows"})["hash"], r["id"])
    print(ledger.append("trial_count", {"planned": 13, "run": 11, "note": "OD-006 and OD-007 registered before any capture row"})["hash"])
