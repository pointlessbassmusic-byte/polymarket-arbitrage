# daytrader program 22: sector funds against each other at short horizons (DT-24)

Written 2026-12-22, before any relative sector return was computed.

## Why

Every confirmed or near result here is the same thing: an equity index fund bought after a weak
close. This looks for something that does not depend on market direction: the nine sector SPDRs
ranked against each other, buying recent laggards and shorting recent leaders (reversal), which
is the documented short-horizon pattern for industry portfolios. Shorts are allowed under the
user's "explore outside of current constraints".

## Data

Mandel's daily archive, total-return adjusted, 2001 to 2026-12-14: XLB XLE XLF XLI XLK XLP XLU
XLV XLY. Open-based legs use the adjusted open.

## Candidates (16)

Each day at the close rank the nine by their return over the last F sessions, F = 1 or 5.
- Long-short: buy the bottom two, short the top two, equal weight. Cost 8 bp per rebalance
  (four 4 bp round trips at half weight each side, counted in full; conservative).
- Long-only: buy the bottom two. Cost 4 bp. Scored as the return minus the equal-weight mean of
  all nine over the same window, so market direction is removed from the statistic.
Hold: to the next open, the next close, two closes or five closes. 2 x 2 x 4 = 16. Holds longer
than one day are entered only every H-th day (no overlap).

## Procedure

1. In sample (2001..2017): keep candidates with net mean > 0, NW t >= 3; take the best by t for
   long-short and for long-only (at most two).
2. Out of sample (2018 on): score those once, Holm one-sided 0.05. **Confirmed** if OOS net
   mean > 0 with Holm p < 0.05 and positive at double cost. If nothing passes step 1 the
   out-of-sample data is not read.

Trial count rises by 16 to 1,179.
