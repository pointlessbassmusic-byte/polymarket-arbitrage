# daytrader program 18: the weak-day trade inside the day (DT-20)

Written 2026-12-21, before any of these returns was computed.

## Why

The user asked for strategies at "minute-15 min-hourly-daily-48 hour windows" and to refine the
earlier ones. The weak-close rule is the one confirmed result, but it has only been tested with
daily bars: signal and entry both at the close. Three questions a daily bar cannot answer:
can the signal be read early enough to place the order (a), when during the next day does the
gain arrive (b), and does a weak morning already revert by the same day's close (c)?

## Data

Alpaca SIP 30-minute bars, SPY, QQQ, IWM (and the nine sector SPDRs as a second universe),
2016-01-04 to 2026-12-18, split-adjusted, no dividends added back. Regular session only; days
without all 13 regular bars are dropped. Price at a clock time = the open of the bar starting
then; the close = the close of the 15:30 bar. "Range position so far" at a time = (price - low so
far) / (high so far - low so far) over the regular bars before that time. Cost 2 bp per round
trip (4 bp sectors); sensitivity double. A day's return is the mean over the ETFs entered.
In sample 2016-01-05..2021-12-31, out of sample 2022-01-03 on.

## Claims

- **DT-20a early signal (1 trial)**: buy at 15:30 when range position so far is below 0.30; sell
  at the first later close whose full-day IBS is above 0.5, at most five sessions; one position
  per ETF. **Supported** if OOS net mean > 0 with NW t >= 2, in-sample net mean > 0, positive on
  at least 2 of 3 ETFs, positive on the sectors at 4 bp and positive at double cost. Reported
  beside it: the close-entry rule on the same bars, and the 15:30 to 16:00 move on signal days.
- **DT-20b exit time on day one (6 candidates)**: buy the close of a day with IBS < 0.30, sell
  the next session at 09:30, 10:00, 11:00, 12:00, 14:00 or 16:00. Rank in sample by NW t of the
  net mean; score the top one once out of sample. **Confirmed** on the same bars as (a).
- **DT-20c same-day reversion (6 candidates)**: buy at 10:30, 12:00 or 14:00 when range position
  so far is below 0.20 or 0.30; sell at that day's close. Rank in sample; score the top one out
  of sample only if its in-sample net mean > 0 with t >= 2. **Confirmed** on the same bars as (a).

Holm one-sided 0.05 across the claims scored out of sample. Trial count rises by 13 to 1,132.
The out-of-sample years were already used for close-entry variants (DT-12, DT-17), so (a) and (b)
are refinements of a known result.
