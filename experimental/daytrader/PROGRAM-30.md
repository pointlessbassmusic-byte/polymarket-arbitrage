# daytrader program 30: the day's biggest losers on weak-close days (DT-31)

Written 2026-12-22, before this conditional return was computed.

## Why

The surviving rule looks like payment for taking the other side of forced selling on weak days.
Nagel (2012) shows the return to buying individual losers is concentrated in exactly such
stressed periods. Program 9 bought one-day losers every day and found nothing; Program 17 bought
large stocks on their own weak closes and found nothing. Not yet asked: on the days the market
itself closes weak, do that day's worst large stocks rebound more than the index does? If so,
the same signal could be traded in a basket with more return per trade.

## Test (one trial)

Alpaca daily bars 2020-06 to 2026-12-18. Signal day: SPY IBS below 0.30 and no trade open.
Universe that day: the 500 non-ETF stocks with the highest median dollar volume over the prior
60 sessions (point in time, delisted names included where served). Buy at the close the 50 with
the lowest close-to-close return that day, equal weight. Exit all at the first later close where
SPY's IBS is above 0.5, five sessions at most (the confirmed rule's exit). A stock without a
price at exit uses its last price. Cost 10 bp per round trip (20 bp sensitivity).

**Claim DT-31:** out of sample (signal days from 2024-01-02) the basket's mean net return exceeds
SPY's return over the same windows (net of 2 bp) by a margin with t >= 2, with the same sign in
sample (2020-08-03..2023-12-29), a positive net mean in its own right, and a positive excess at
20 bp. Otherwise not supported. Trial count rises by 1 to 1,210.
