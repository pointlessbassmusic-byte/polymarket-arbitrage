# daytrader program 5: persistence of each stock's day leg and night leg (DT-7)

Pre-registered 2026-12-21, before the all-stock daily bars were read for this purpose. (They were
read before for program 3's eligibility list and program 4's gaps; no day-leg or night-leg sort
has been computed.)

## Idea and mechanism

Lou, Polk and Skouras (2019, "A tug of war") report that a stock's return splits into a night leg
(close to open) and a day leg (open to close) that are each persistent: stocks that did well in
the day session over the past month keep doing well in the day session, and likewise overnight,
because different investor groups trade at the two times. If it holds after cost, the day-leg
version is a same-day trade across the whole stock universe with both fills in the auctions.
This is unrelated to the index-ETF weak-close rules (DT-1, DT-2, DT-4), to breakouts (DT-5) and to
earnings gaps (DT-6). Mandel's registry has no test of it.

## Data

- Alpaca SIP daily bars, split-adjusted, 2020-06-01 to 2026-12-18, from program 3's download.
  Dividends are not added back, so the night leg is understated on ex-dates (works against DT-7b).
- Universe on day d: non-ETF symbols with previous close > $5 (raw) and 20-session mean dollar
  volume >= $20 million, and 20 complete prior sessions.
- A stock-day with |day leg| or |night leg| above 50% is dropped as a data error.
- **Survivorship:** 12,901 current symbols plus 6,052 old symbols recovered from corporate actions;
  other delistings are missing. Holds are a few hours and long-only, so a delisting bias is small
  but not zero. Results are labelled as such.

## Signals and rules

For stock i and day d, with o, c the open and close:
day leg D_t = ln(c_t / o_t); night leg N_t = ln(o_t / c_{t-1}).
- ID20 = sum of D_t over the 20 sessions ending d-1.
- ON20 = sum of N_t over the 20 sessions ending d-1.

**DT-7a (same-day):** at the open of d buy, equal weight, the top decile of the universe by ID20;
sell at the close of d. Daily return = mean of D_d over the decile.
**DT-7b (overnight):** at the close of d-1 buy, equal weight, the top decile by ON20 (known at the
open of d-1); sell at the open of d. Daily return = mean of N_d over the decile.

## Costs and account

Market-on-open and market-on-close orders, cash account, long only, no shorting. Cost **10 bp per
round trip** (the figure registered for stocks in program 4), sensitivity **20 bp**. If a rule
passes, auction fill quality is measured before any paper arm.

## Claims (2 trials, Holm one-sided 0.05; cumulative daytrader N = 40)

Periods: in sample 2020-08-03..2023-12-29; **out of sample 2024-01-02..2026-12-18**.
Statistic for each: the OOS daily mean net of 10 bp, NW t with 5 lags.
Pass (all), for each claim separately:
1. OOS net mean > 0 and Holm-adjusted p < 0.05;
2. in-sample net mean > 0;
3. OOS excess over the whole universe's equal-weight same leg > 0 with t >= 2 (is it the sort, or
   just the leg?);
4. OOS net mean > 0 separately on Nasdaq-listed and on other-listed stocks (second universe);
5. DSR at N = 40 >= 0.95 on the OOS daily net series.
Supported if all hold; not supported if the OOS net mean <= 0 or t < 1; else inconclusive.

Reported, not trials: all ten deciles of each sort for both legs (the 2x2 of the paper), the
bottom deciles, the 20 bp case, by-year means, hit rate, worst day, mean names per day and
decile turnover. Anything seen there is an observation to register separately, not a pass.
