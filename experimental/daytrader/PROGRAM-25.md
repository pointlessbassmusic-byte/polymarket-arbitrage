# daytrader program 25: the weak-close rule on coins (DT-27)

Written 2026-12-22, before any coin range position was computed.

## Why

The one rule that works on equity index funds has never been tried on coins. Program 7 tested
cross-sectional winners and losers, Program 19 hourly shocks. Coins have a daily range near 4%,
so a rebound of the same relative size would clear the 50 bp fee where hourly effects did not.

## Data

The hourly Coinbase closes of Program 19 (2019 to 2026-12-20), BTC, ETH, SOL; second universe
LTC, LINK, BCH, DOGE, AVAX, UNI. A "day" runs 00:00 to 00:00 UTC; high and low are the highest
and lowest hourly close in the day including the previous day's last close (hourly highs and
lows were not stored, so ranges are slightly understated). Days with fewer than 20 hours dropped.

## Candidates (4)

Buy at the day's close when range position = (close - low) / (high - low) is below 0.20 or 0.30.
Exit at the next day's close, or at the first later close with range position above 0.5 (five
days at most). One position per coin. Cost 50 bp per round trip (30 bp reported). A day's return
is the mean over the coins entered.

## Procedure

1. In sample (before 2024-01-01): keep candidates with net mean > 0 and NW t >= 2.5; best by t.
2. Out of sample (2024 on): score it once. **Confirmed** if OOS net mean > 0 with t >= 2,
   positive on 2 of 3 coins and on the second universe. Otherwise the out-of-sample data is not
   read.

Trial count rises by 4 to 1,188.
