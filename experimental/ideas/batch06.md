# Batch 6 (written before any price is fetched or scored, 2026-12-15 16:55 UTC)

Registry check (harness names and claim text): no theory uses KXINX or KXFED. T-378 (b6c_pmcal_near_certain_carry,
not_supported) bought near-certain sides across all prediction markets; 6.3 is a differentiated variation of that
failed model (one Fed ladder, 48 h before, with the book gate P6.G5) and is labelled so. No theory on the TLT
variance premium (VXTLT) or on real-yield changes leading gold.

Kalshi data: keyless, /historical/markets and hourly candlesticks, the shared rate budget (5.2 s a candle call),
cache in the scratchpad. Market price = the hourly candle's yes bid/ask; mid = (bid + ask) / 2; a buy pays the ask
plus the taker fee ceil(0.07 p (1 - p) x 100) / 100. Candle stamps are bar ends.

6.1 (X1) S&P daily buckets against an options-implied model. KXINX daily 4 pm events, 40 trading days drawn at random
    (seed 20261215) from 2023-05-01 to 2026-09-30 (VIX1D and hourly SPY on disk). Level L = the SPY hourly close at
    the bar ending 2 pm ET times (previous ^GSPC close / previous SPY close). sd = VIX1D (previous close) / 100 /
    sqrt(252) x sqrt(2 / 6.5). Buckets: the one holding L and its two neighbours. Model probability = lognormal mass
    of the bucket. Market = mid at the bar ending 2 pm ET. Score Brier(model) - Brier(market) per bucket, t clustered
    by day. Own bar t <= -2 (model better). A pass against a liquid book is treated as a leak until one is ruled out.
6.2 (X3) Variance premium in S&P tail buckets. The same 40 days; the buckets 3 places above and 3 below the bucket
    holding L measured at the bar ending 11 am ET (L from the SPY bar ending 11 am). Buy NO at the NO ask
    (1 - yes bid) plus taker fee when the NO ask is <= 0.97. Return per dollar, t clustered by day. Own bar t >= 2.
6.3 (X5, variation of failed T-378) Fed ladder near-certain side with the book gate. KXFED, every settled meeting.
    Strikes U - 0.50, U - 0.25 and U, where U = the previous meeting's settled upper bound (known before). At the bar
    48 h before close: buy the side (YES or NO) whose ask is 0.80 to 0.97 if the yes book is two-sided and under 5
    cents wide. Return per dollar net of the taker fee, t clustered by meeting. Own bar t >= 2.
6.4 TLT variance premium (VXTLT, new). Month-end samples 2008-2026 (non-overlapping): VXTLT^2 minus realised TLT
    variance over the next 21 sessions (annualised, close to close). Mean and t. Own bar t >= 2.
6.5 Real yields lead gold (new). Monthly: change in DFII10 over the month against GLD's return over the next month,
    2005-2026. HC1 slope t. Own bar t <= -2 (higher real yields, weaker gold next month).

All p-values join the program's BH table (q 0.10). Passes get a description-only check before any intake verdict.

Amendment before any fetch or score (17:00 UTC): hourly SPY on disk starts 2023-11-15, so the 6.1/6.2 draw is from
2023-11-15 to 2026-09-30. Yahoo hourly bars end at :30, so L uses the SPY bar ending 1:30 pm ET (6.1) and 10:30 am ET
(6.2), half an hour before the Kalshi bar; this handicaps the model, not the market. The Kalshi bars are those ending
2 h and 5 h before each event's close (4 pm ET).

## After scoring (added 17:40 UTC; the registration above is unchanged)
Scores: 6.1 t +0.45 fail (the VIX1D model does not beat the Kalshi S&P book); 6.2 -13.9% per $, t -1.74 fail (S&P tail
buckets lost 5 of 28 NO buys: tails were if anything cheap, not rich); 6.3 +7.1% per $, t +2.59 PASS; 6.4 t +1.74 fail
(TLT implied variance above realised in 73% of months, but not by the bar); 6.5 t -0.70 fail. 30 p-values; BH keeps 7.
6.3 check (batch06_robustness.json, description only): of 69 Fed markets only 19 had a two-sided book 48 h before, and
the rule fired 6 times with no losses. With no losses the t is built only from differences in entry price, so it is
degenerate. Jeffreys 95% upper loss rate 0.27 against a breakeven of 0.075 (mean price 0.925): not established. It is a
variation of the failed T-378. Verdict for intake: FORWARD (add KXFED to the daily recorder's book-gated fires), not ADOPT.
