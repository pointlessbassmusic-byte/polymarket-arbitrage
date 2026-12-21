# daytrader program 9: one-day losers held for 24 hours (DT-11)

Pre-registered 2026-12-21, before the one-day sort was computed.

## Scope change (the user, 2026-12-21)

"Assume same day means 24 hours (can go into next day)." From here a rule is in scope if every
position is closed within 24 hours of entry, overnight included. The overnight result DT-4a is
therefore inside the mandate, and new rules may hold across the night.

## Idea and mechanism

Short-term reversal (Lehmann 1990; Jegadeesh 1990; Nagel 2012): stocks that fell hardest
yesterday bounce, as pay to whoever absorbs the selling. It is strongest at one day and when
volatility is high. Entering at the next open and leaving at the following open is a 24-hour hold
with both fills in the opening auction, and the signal is known hours before entry. This is a
different sort from DT-7 (20-day day-leg and night-leg sums) and from the gap rules in DT-6.

## Data

Alpaca SIP daily bars, split-adjusted, 2020-06-01 to 2026-12-18 (program 3's download). Universe
on day d as in program 5: non-ETF, previous close > $5, 20-session mean dollar volume >= $20M,
20 complete prior sessions. A stock-day with a day or night leg above 50% in absolute value is
dropped. **Survivorship:** current symbols plus 6,052 recovered old symbols; other delistings are
missing. A loser that is then delisted is the case most likely to be missing, which flatters a
buy-the-losers rule; results are labelled and the claim must beat a large margin (check 3).

## Rule

Signal on day d: R = ln(close_{d-1} / close_{d-2}).
**DT-11a:** at the open of d buy, equal weight, the bottom decile by R; sell at the open of d+1.
Daily return = mean of ln(open_{d+1} / open_d) over the decile.

## Costs and account

Market-on-open in and out, cash account, long only. Cost **10 bp per round trip**, sensitivity
**20 bp**. Holding every day needs two rotating halves of settled cash.

## Claim DT-11a (one trial; cumulative daytrader N = 46)

Periods: in sample 2020-08-03..2023-12-29; **out of sample 2024-01-02..2026-12-17**.
Statistic: OOS daily mean net of 10 bp, NW t with 5 lags.
Pass (all):
1. OOS net mean > 0 with t >= 2.0;
2. in-sample net mean > 0;
3. OOS excess over the universe's equal-weight open-to-open return > 0 with t >= 2;
4. OOS net mean > 0 separately on Nasdaq-listed and other-listed stocks;
5. OOS net mean > 0 at 20 bp (a margin for the survivorship caveat);
6. DSR at N = 46 >= 0.95 on the OOS daily net series.
Supported if all hold; not supported if the OOS net mean <= 0 or t < 1; else inconclusive.

Reported, not trials: all ten deciles, the day part and night part of the hold separately,
by-year means, hit rate, worst day, names per day.
