# daytrader program 39: Bitcoin momentum traded through a spot fund (DT-39)

Written 2026-12-22, before any of these returns was computed.

## Why

Programs 7, 19, 25 and 28 failed mostly on the 50 bp round trip on coins. Since January 2024 the
same exposure trades as a US-listed fund (IBIT) for a few bp, in a stock account, at the closing
auction. Program 28's best breakout made about 139 bp before costs. Mandel tested IBIT's
unconditional night (T-761, not supported); a momentum condition has not been tested.

## Data

Coinbase hourly BTC and ETH closes on disk (each candle is stamped by its start, so its close is
the price one hour later). IBIT and ETHA official daily bars from Alpaca (listed 2024-01-11 and
2024-07-23). Sessions are SPY's trading days.

## Candidates (12)

Signal read at 15:00 New York time on a session day, from BTC:
(a) price above the highest hourly close of the previous 168 hours; (b) trailing 168-hour return
> 0; (c) trailing 24-hour return > 0; (d) position in the previous 168 hours' range above 0.8.
Hold from that session's 16:00: to the next session's open; to the next session's close; to the
close two sessions later (non-overlapping). 4 x 3 = 12.

1. **In sample, BTC, sessions 2019-02..2023-12** (IBIT did not exist): prices at 16:00 and, for
   the open, 10:00 New York time as the nearest hourly mark after 09:30. Cost 6 bp, the assumed fund
   cost. Pass: net mean > 0 with NW t >= 2.5, and signal trades beat the same hold without the
   signal with Welch t >= 2. Take the best by the Welch t.
2. **Out of sample, IBIT, 2024-01-12 on**: official close and open prices, 6 bp. Scored once.
   **Supported** if net mean > 0 with NW t >= 2 (unrounded), mean above the no-signal holds,
   positive at 12 bp, and positive for ETHA on ETH's own signal. If nothing passes step 1, the
   fund data is not read.

Trial count rises by 12 to 1,235. BTC and ETH were chosen as the coins with US spot funds.
