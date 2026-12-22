"""Verdict rows for OD-001..OD-005. Numbers are in reports/*.json, written by the analyze scripts."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ledger

V = [
 dict(id="OD-001", verdict="blocked", reason="DoltHub's chain is a thin grid whose strikes and expiries change each day: the contract "
      "opened at one close has a quote at the next close on 11 of 237 fit days (call) and 8 of 237 (put spread). Signal days scorable: 2. "
      "The hold-out was not read. Not evidence for or against the idea.",
      numbers={"fit_days": 237, "signal_days": 29, "scorable_A": 11, "scorable_B": 8, "stock_signal_bp": 4.5, "stock_other_bp": 3.7}),
 dict(id="OD-002", verdict="blocked", reason="same cause: 19 of 118 fit events have all four legs quoted on the exit day. On those 19 "
      "(17 entry dates), not a fair sample: short side -7.1% of max loss at quotes (t -1.55), +16.6% at mids (t 3.33); long side -29.6% "
      "of debit at quotes (t -5.49). Entry alone costs 12% of the mid credit. The hold-out was not read.",
      numbers={"fit_events": 118, "scorable": 19, "short_quote": -0.0711, "short_mid": 0.1659, "long_quote": -0.2959, "entry_cost_share": 0.123}),
 dict(id="OD-003", verdict="blocked", reason="same cause: 1 of 118 fit events scorable. The hold-out was not read.",
      numbers={"fit_events": 118, "scorable": 1}),
 dict(id="OD-004a", verdict="blocked", reason="MSTR chains exist only 2020-01..2021-09: fit n 20, hold-out n 0. Fit, descriptive: 25% "
      "finished in the money, mean +118% of cost (t 1.15), +53% without the best month, median -100%; half-spread 32% of the premium.",
      numbers={"fit_n": 20, "fit_mean_r": 1.1785, "fit_t": 1.15, "share_in_money": 0.25, "half_spread_share": 0.322}),
 dict(id="OD-004b", verdict="blocked", reason="no hold-out. Fit, descriptive: the 6 months entered with bitcoin >= 20% below its 90-day "
      "high all expired worthless; the other 14 averaged +211% (Welch t -2.22, against the claim).",
      numbers={"fit_n_low": 6, "fit_mean_low": -1.0, "fit_n_other": 14, "fit_mean_other": 2.1121, "welch_t": -2.22}),
 dict(id="OD-004c", verdict="not_supported", reason="SPY 0.20-delta calls: hold-out mean +50% of cost, t 0.83 (bar 2.6); +2% without the "
      "best month; 27% finished in the money. Fit mean +2%, t 0.07.",
      numbers={"holdout_n": 33, "holdout_mean_r": 0.5027, "holdout_t": 0.83, "fit_n": 47, "fit_mean_r": 0.0214, "fit_t": 0.07}),
 dict(id="OD-004d", verdict="not_supported", reason="SPY 0.20-delta puts lose: hold-out mean -75% of cost, t -3.71; 9% finished in the "
      "money. Fit mean -23%, t -0.57. This is the buyer's side of the premium the SPY put-spread record sells.",
      numbers={"holdout_n": 33, "holdout_mean_r": -0.748, "holdout_t": -3.71, "fit_n": 47, "fit_mean_r": -0.2256, "fit_t": -0.57}),
 dict(id="OD-005e", verdict="not_supported", reason="DoltHub has MARA from 2024-06 and COIN from 2025-06 only, so the fit period is empty "
      "and the registered bar cannot be met whatever the later entries show. Those 43 entries (27 months), read once: 16% finished in "
      "the money, mean -14% of cost (month-clustered mean -21%, t -0.44), -68% without the best entry, median -100%.",
      numbers={"n": 43, "months": 27, "mean_r": -0.1374, "month_t": -0.44, "share_in_money": 0.163, "mean_without_best": -0.6816}),
 dict(id="OD-005f", verdict="not_supported", reason="13 entries (7 months) with bitcoin >= 20% below its 90-day high: 23% finished in the "
      "money, mean -29% of cost; other months -7%; Welch t across months 0.10. No sign that a bitcoin low improves the odds; tiny sample.",
      numbers={"n_low": 13, "mean_low": -0.2855, "n_other": 30, "mean_other": -0.0733, "welch_t": 0.1}),
]
if __name__ == "__main__":
    for v in V:
        print(ledger.append("verdict", v)["hash"], v["id"], v["verdict"])
    print(ledger.append("note", {"text": "Data finding: DoltHub's end-of-day chain can score hold-to-expiry structures only. Any test "
          "that closes a position before expiry needs quotes for the same contract on two days, which this source rarely has. Free "
          "sources for that: forward capture of Alpaca indicative snapshots, nothing historical."})["hash"])
    print(ledger.append("trial_count", {"planned": 11, "run": 11, "passed": 0, "note": "5 of the 11 were blocked by data after a partial "
          "fit read (OD-001 A/B, OD-002 short/long, OD-003); they still count as trials looked at"})["hash"])
