# daytrader program 12: time-of-day windows on index ETFs, extended hours included (DT-14)

Written 2026-12-21, before any window return was computed. Part of the open exploration the user
asked for ("ignore current rules and explore outside of current constraints"): this lifts the
regular-hours-only rule and allows shorts.

## Idea

Stock returns are known to accrue unevenly through the 24 hours. Programs 2 and 6 found the gain
is overnight and the last half hour is flat, but only tested fixed points (close, 09:31, 15:30).
This scans every window between 17 clock points, including the pre-market and post-market
sessions that a retail account can trade with limit orders.

## Data and prices

Alpaca SIP 30-minute bars with extended hours, SPY, QQQ and IWM, 2016-01-04 to 2026-12-18
(downloaded for program 6; only regular-session bars were read there). Points (New York time):
04:00, 06:00, 08:00, 09:00, 09:30, 10:00, 10:30, 11:00, 12:00, 13:00, 14:00, 15:00, 15:30, 16:00,
17:00, 18:00, 20:00. Price at a point = the open of the bar starting then; if no bar starts then,
the last trade before it. 16:00 = the close of the 15:30 bar; 20:00 = the day's last trade.
Days with fewer than 13 regular bars are dropped. Dividends are not added back, which works
against long windows that cross the night.

## Candidates

Enter at point i, exit at a later point up to the same point of the next session (a 24-hour
hold): 17 x 17 = 289 windows, long or short: **578 candidates** (cumulative count 1,048).
Daily return = mean over the three ETFs of the window's log return.
Cost: **1 bp per regular-hours endpoint (09:30 to 16:00), 3 bp per extended-hours endpoint**
(an assumption for the wider pre- and post-market spread; to be measured from quotes if anything
is confirmed). Sensitivity: double.

## Procedure

1. In sample (2016-01-05..2021-12-31): keep candidates with net mean > 0 and NW t >= 3. Many
   windows overlap, so pick greedily by t, skipping any window that shares more than half its
   clock span with one already picked; keep up to five.
2. Out of sample (2022-01-03..2026-12-18): score only those, Holm one-sided 0.05.
   **Confirmed** if OOS net mean > 0 with Holm p < 0.05, positive on at least 2 of 3 ETFs, and
   positive at double cost.
Known going in: the close-to-09:31 window is positive since 2018 (DT-4, Mandel's T-920). A
confirmed window that is just that night is a restatement, not a new rule; the report says which.
