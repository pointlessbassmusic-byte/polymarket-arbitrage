# daytrader program 28: hourly breakouts in coins (DT-30)

Written 2026-12-22, before any breakout return was computed.

## Why

Programs 19 and 25 tested rebounds in coins and found them smaller than the fee. The opposite
family, following a breakout to a new high, is the best-documented pattern in crypto and its
trades last one to three days, long enough for a 50 bp fee to matter less. Long only, spot.

## Data

Program 19's hourly Coinbase closes, 2019 to 2026-12-20: BTC, ETH, SOL; second universe LTC,
LINK, BCH, DOGE, AVAX, UNI.

## Candidates (9)

Enter at an hourly close that is above the highest close of the previous N hours, N = 24, 72 or
168. Exit: after 24 hours; after 48 hours; or at the first hourly close below the lowest close
of the previous N/2 hours, 72 hours at most. One position per coin. Cost 50 bp per round trip.
A day's return is the mean over trades entered that UTC day.

## Procedure

1. In sample (before 2024-01-01): a candidate passes if its net mean > 0 with NW t >= 3 **and**
   its mean exceeds the mean return of holding the same coin for the same number of hours from
   every hour of the sample (drift), by a margin with t >= 2. These were rising years, so beating
   zero is not enough. Take the best by the excess t.
2. Out of sample (2024 on): score it once. **Confirmed** if OOS net mean > 0 with t >= 2, excess
   over drift > 0, positive on 2 of 3 coins and on the second universe. Otherwise the
   out-of-sample data is not read.

Trial count rises by 9 to 1,209.
