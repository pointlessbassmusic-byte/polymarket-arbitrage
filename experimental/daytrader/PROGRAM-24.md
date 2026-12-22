# daytrader program 24: last half hour in stocks with leveraged single-stock funds (DT-26)

Written 2026-12-22, before any intraday bar of these stocks was fetched.

## Why

Leveraged and inverse funds must trade in the direction of the day's move near the close to
reset their leverage. Program 6 found no last-half-hour momentum on SPY, QQQ and IWM, where that
demand is small against volume. Since 2023 single-stock leveraged funds have grown large against
the volume of a few stocks, so the same mechanism may show there. Mandel's T-658 asks this with
fund-asset data it does not have; this is the price-only, tradeable version. Shorts are allowed
under the user's "explore outside of current constraints".

## Data

Alpaca SIP 30-minute bars, split-adjusted, 2023-01-03 to 2026-12-18, regular sessions with all
13 bars. Main set (largest leveraged funds): TSLA, NVDA, MSTR, COIN, PLTR. Second set: AMD, AAPL,
MSFT, AMZN, META, GOOGL, SMCI. Survivorship: chosen today because their leveraged funds grew;
that is a selection on the mechanism, not on returns, but it is stated.

## Candidates (4)

Move = ln(15:30 price / previous close). If |move| >= X, trade in its direction at 15:30 and
exit at the close. X = 3% or 5%. Either both directions (long after a rise, short after a fall)
or long only. Cost 5 bp per round trip (10 bp sensitivity). A day's return is the mean over the
stocks that signal.

## Procedure

1. In sample (2023..2024): keep candidates with net mean > 0 and NW t >= 2; take the best by t.
2. Out of sample (2025 on): score it once. **Confirmed** if OOS net mean > 0 with t >= 2,
   positive on at least 3 of 5 stocks, positive at 10 bp, and positive on the second set.
   If nothing passes step 1 the out-of-sample data is not read.

Trial count rises by 4 to 1,184.
