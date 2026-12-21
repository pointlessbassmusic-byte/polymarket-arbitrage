# daytrader program 7: one-day winners and losers across coins (DT-9)

Pre-registered 2026-12-21, before any coin's daily candles were fetched for this purpose (only
BTC and ETH were read before, for the Monday test DT-3a).

## Idea and mechanism

Crypto studies report both short-horizon momentum in large coins (slow diffusion of attention)
and one-day reversal in small coins (liquidity overshoot). Either would be a one-day,
flat-to-flat trade across the coins a US account can hold. The two claims below are opposite
sorts on the same signal and both are counted as trials. This is unrelated to the equity tests.

## Data

- Coinbase Exchange daily candles (00:00 UTC boundary), public, 2020-07-01 to the last complete
  day. Coinbase is a US venue and the deepest USD book for these coins.
- Universe: the 20 coins listed on both Alpaca crypto and Coinbase with a USD pair:
  AAVE AVAX BAT BCH BTC CRV DOGE DOT ETH GRT LINK LTC MKR SHIB SOL SUSHI UNI XRP XTZ YFI.
  A coin is in the universe on day d when it has candles on each of the 30 days before d.
  Days with fewer than 10 coins are dropped.
- **Survivorship:** this is today's listed set. Coins delisted from either venue are missing. The
  rule is long-only and holds for one day, so the bias is small but present; results are labelled.

## Rules

At 00:00 UTC of day d, rank the universe by the previous day's return close_{d-1}/close_{d-2} - 1.
**DT-9a (momentum):** hold the top 3, equal weight, until 00:00 UTC of d+1.
**DT-9b (reversal):** hold the bottom 3, equal weight, until 00:00 UTC of d+1.
Daily gross return = mean of close_d/close_{d-1} - 1 over the three coins.

## Costs and account

Alpaca crypto fees: 15 bp maker / 25 bp taker per side. A coin that stays in the set is not
traded. Cost on day d = 30 bp x (fraction of the three names that are new that day), i.e. a
maker round trip per replaced name; sensitivity 50 bp (taker). No leverage, no shorting.

## Claims (2 trials, Holm one-sided 0.05; cumulative daytrader N = 44)

Periods: in sample 2020-08-01..2023-12-31; **out of sample 2024-01-01..latest**.
Statistic for each: OOS daily mean net return, NW t with 5 lags.
Pass (all), for each claim separately:
1. OOS net mean > 0 and Holm-adjusted p < 0.05;
2. in-sample net mean > 0;
3. OOS excess over the equal-weight universe (held without trading) > 0 with t >= 2;
4. OOS net mean > 0 separately in the larger half and the smaller half of the universe by
   trailing-30-day dollar volume (top 2 of each half; the second universe);
5. DSR at N = 44 >= 0.95 on the OOS daily net series.
Supported if all hold; not supported if the OOS net mean <= 0 or t < 1; else inconclusive.

Reported, not trials: gross means, the 50 bp case, turnover, by-year means, the equal-weight
universe's own return, hit rate and worst day.
