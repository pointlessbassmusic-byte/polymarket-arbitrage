# daytrader program 19: hourly shocks in coins (DT-21)

Written 2026-12-21, before any hourly coin candle was fetched.

## Why

The user asked for strategies at hourly windows, in crypto as well as stocks. Program 7 found
nothing in one-day winners and losers. Coins trade around the clock with forced liquidations, so
the largest single-hour moves are the most likely place for a move big enough to clear the fee:
either a rebound after a liquidation-driven drop, or continuation after an upward break.

## Data

Coinbase Exchange hourly candles (public, US venue), 2019-01-01 to 2026-12-20. Main coins BTC,
ETH, SOL; second universe LTC, LINK, BCH, DOGE, AVAX, UNI. Survivorship: all are listed today.
Hours with no candle are skipped; a trade whose exit hour is missing uses the next candle.

## Candidates (16)

Hourly log return r at the close of an hour; sigma = standard deviation of the previous 720 hourly
returns. Down shock: r <= -k sigma; up shock: r >= +k sigma; k = 3 or 5. Buy at that hour's close,
sell h hours later, h = 1, 4, 12 or 24. Long only (spot, cash account). One position per coin:
signals during an open trade are skipped. 2 directions x 2 k x 4 holds = 16.
Cost **50 bp per round trip** (taker both sides at Alpaca's 25 bp; entering right after a shock
cannot count on a resting order). A day's return is the mean over trades entered that UTC day.

## Procedure

1. In sample (entries before 2024-01-01): keep candidates with net mean > 0, NW t >= 3 and at
   least 100 entry days; take the best by t for each direction (at most two).
2. Out of sample (2024-01-01 on): score those once, Holm one-sided 0.05. **Confirmed** if OOS net
   mean > 0 with Holm p < 0.05, positive on at least 2 of 3 main coins, and positive on the
   second universe. If nothing passes step 1 the out-of-sample data is not read.

Trial count rises by 16 to 1,148.
