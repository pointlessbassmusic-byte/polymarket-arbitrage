# daytrader program 15: refining the ETF weak-close trade (DT-17)

Written 2026-12-21, before any variant was computed.

## Why

The user asked to "refine/optimize previous ones". The weak-close trade on SPY, QQQ and IWM is
the only price rule here with a positive record (DT-4a one night, DT-12a two sessions). This
program searches its obvious knobs on the early data only and then scores the chosen variants
once on the later data.

## Variants (60)

Data: Mandel's daily archive, 2001-04-09 to 2026-12-14, total-return adjusted. Entry is always at
the close of a day whose IBS = (close - low) / (high - low) is below the threshold.
- Threshold: 0.10, 0.15, 0.20, 0.25, 0.30.
- Exit: (1) next open; (2) next close; (3) close two sessions later; (4) close three sessions
  later; (5) the first close above the previous day's high, at most five sessions; (6) the first
  close with IBS above 0.5, at most five sessions.
- Trend filter: none, or only when the close is above its 200-day average.
One position per ETF at a time: signals that arrive while a trade is open are skipped (this is
stricter than DT-12's overlapping cohorts, so numbers will differ a little). Cost 2 bp per trade.
A day's return is the mean over the ETFs entered that day.

## Procedure

1. In sample (entries 2001-04-09..2017-12-29): rank the 60 by the NW t of the per-entry-day net
   return, requiring net mean > 0 and at least 300 entry days. Keep the top three with three
   different exits.
2. Out of sample (entries 2018-01-02 on): score those three once, Holm one-sided 0.05.
   **Confirmed** if OOS net mean > 0 with Holm p < 0.05, positive on at least 2 of 3 ETFs,
   positive on the nine sector SPDRs with the same rule at 4 bp, and positive at 4 bp.
The out-of-sample period has already been seen for threshold 0.20 with exits 1, 2, 3 and 4
(DT-4, DT-12); a variant close to those is a refinement of a known result, and the report says so.
Trial count rises by 60 to 1,112. Reported for each kept variant: mean per trade, per day held,
average hold, trades per year, worst trade, and the return per year of capital in the trade.
