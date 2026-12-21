# Ideas program 3 (forced flows and new data): summary (closed 2026-12-21)

30 tests in 6 batches, each registered in three parts: A the main sample, B a held-out era or placebo, C a
held-out asset or pre-set variant. A test passes only if A meets its bar and B and C point the same way. **None passed.**
BH at q 0.10 keeps 1 p-value within program 3 (5.1's part A, which fails on part B) and
22 of 129 jointly with programs 1 and 2. Nothing is recommended for adoption.

## What went on forward record
- SPY bull put spread at real quotes (experimental/forward/PUTSPREAD.md): program 3's 4.2 earned +3.5% of maximum loss a
  month at archived bid/ask (t +1.92, 92 months; mid-month +3.1%, other strikes +3.8%), the first real-price test of
  Mandel's T-131. Short of the bar, so it is recorded forward: first paper entry January 2027, read at 24 settled months.
  Weekly puts (5.4, +14.8 bp a week, t +1.68) point the same way. The iron condor (6.4) earns nothing: the premium is on
  the put side only.

## What the new data showed
- Treasury FiscalData (bills since 1979, daily cash balance since 2005, withheld taxes): the flows are real (the cash
  balance rises $31bn more on tax days, t 8.3) but prices do not respond the expected way: bill supply, cash-balance
  builds, tax days, net-cash days and bill-auction concessions all fail; several point the other way.
- FINRA short volume (17 ETFs, 2019-2026): no stable signal in either direction (1.3 positive, 2.1 gone on a fresh era).
- Coinbase hourly (BTC, ETH, SOL): no ETF fixing-hour effect, no funding-hour effect, no weekend gap fill. Volume shocks
  continued in six separate parts (t +1.0 to +1.8 each) but never reached the bar: small if real.
- Alpaca daily stock bars (the user's paper market-data keys): S&P additions jump +410 bp on the announcement
  (2021-2026, t 6.5; only +28 bp in 2016-2020), but the tradeable drift after the jump is not significant (+73 bp,
  t 1.12); removed stocks do not rebound; 52-week-high momentum, low volatility and the MAX effect show nothing on the
  389-stock index-change set.
- Treasury slope: it trended in 2002-2026 and 1990-2001 (t +2.5, +2.7) and in the 5y-2y slope and a TLT/IEF steepener,
  but not in the fresh 1977-1989 era (t -0.65): not confirmed.

## Lessons
1. The three-part bar did its job: seven results had |t| >= 2 somewhere (5.1 A, 4.5 A and B, 4.4 B, 6.5, 1.2 B, 5.3 C)
   and none survived all three parts. In programs 1-2 several of these would have gone to a forward record first.
2. Forced flows that plainly happen are mostly priced: knowing the flow is not an edge. The exception is the option
   premium on the put side, which is compensation for risk rather than a flow.
3. An effect can be large and untradeable: the index-addition jump needs foreknowledge.
4. Design flaws surface as "reversals": 6.5 omitted collateral interest. Check the accounting before reading a sign.
5. Licensed data stays out of the public repo; rate limits on the user's own account are waited out, refusals are not
   retried.

## All tests
| id | idea | A / B / C | p (A) | three-part bar | BH (program 3) |
|---|---|---|---|---|---|
| 1.1 | net bill issuance (z) leads SPY next week (negative) | A +0.079 t +0.70 n 1239 | B +0.011 t +0.12 n 469 | C +0.079 t +0.76 n 1239 | 0.759 | fail |  |
| 1.2 | weekly TGA build (z) leads SPY next week (negative) | A +0.147 t +0.81 n 381 | B +0.104 t +2.07 n 429 | C +0.100 t +0.58 n 381 | 0.791 | fail |  |
| 1.4 | BTC 15:00-16:00 ET hour (ETF NAV strike) minus other hours, ETF era | A -2.672 t -1.57 n 994 | B -4.278 t -1.36 n 740 | C +0.457 t +0.18 n 800 | 0.941 | fail |  |
| 1.5 | tax-payment days (15th of Apr/Jun/Sep/Dec and next session): SPY weaker | A +10.960 t +1.50 n 262 | B +30.752 t -8.34 n 128 | C +16.707 t +1.40 n 222 | 0.933 | fail |  |
| 1.3 | ETF short-volume ratio z (not SPY) leads 5-session return (negative) | A +3.718 t +1.48 n 10944 | B -1.100 t -0.32 n 7056 | C +13.984 t +2.15 n 2736 | 0.931 | fail |  |
| 2.1 | reversed 1.3 on a fresh era: ETF short-volume ratio z leads HIGHER 5-session returns (2019-2021 | A -2.246 t -0.57 n 11152 | B -0.701 t -0.15 n 8364 | C -6.397 t -0.92 n 2788 | 0.714 | fail |  |
| 2.2 | perp funding settlement hours (ending 00/08/16 UTC) weaker than other hours | A -0.498 t -0.60 n 1734 | B -0.086 t -0.06 n 1096 | C -1.668 t -1.19 n 1004 | 0.273 | fail |  |
| 2.3 | CME weekend gap fill: Monday reverses the weekend move | A +0.261 t +1.24 n 247 | B -0.040 t -0.33 n 157 | C -0.107 t -0.69 n 143 | 0.893 | fail |  |
| 2.4 | 13-week bill auction concession (top decile) leads weaker SPY over 5 sessions | A -42.705 t -1.63 n 146 | B +25.816 t +1.30 n 136 | C -57.266 t -1.80 n 146 | 0.052 | fail |  |
| 2.5 | withheld-tax growth surprise leads TLT down on payroll day | A +0.139 t +0.13 n 219 | B -0.072 t +1.14 n 228 | C +0.514 t -0.46 n 219 | 0.551 | fail |  |
| 3.1 | quad-witching Monday reverses Friday | A -0.067 t -0.24 n 85 | B -0.397 t -1.77 n 44 | C -0.064 t -0.29 n 85 | 0.405 | fail |  |
| 3.2 | Treasury net cash days (15th, month end) lift IEF | A -0.871 t -0.50 n 570 | B -0.278 t +0.98 n 309 | C -1.983 t -0.52 n 570 | 0.690 | fail |  |
| 3.3 | oil roll window (business days 5-9) weaker for USO | A +1.280 t +0.17 n 1230 | B +17.335 t +1.17 n 300 | C +4.848 t +1.24 n 1240 | 0.567 | fail |  |
| 3.4 | gold festival season (Aug-Nov) stronger for GLD | A +0.052 t +0.08 n 85 | B +1.584 t +1.45 n 16 | C -0.073 t -0.06 n 81 | 0.470 | fail |  |
| 3.5 | crypto hourly volume shocks reverse over the next 24 h | A +12.992 t +1.22 n 1039 | B +24.735 t +1.29 n 661 | C +31.463 t +1.74 n 569 | 0.889 | fail |  |
| 4.1 | reversed 3.5 on fresh data: crypto volume shocks continue over 24 h | A +29.019 t +1.55 n 1034 | B +38.262 t +1.78 n 637 | C +24.155 t +1.04 n 613 | 0.061 | fail |  |
| 4.2 | real-quote SPY bull put spread (5%/10% OTM, ~30 DTE) earns a positive return on max loss | A +0.035 t +1.92 n 92 | B +0.031 t +1.55 n 91 | C +0.038 t +1.38 n 92 | 0.027 | fail |  |
| 4.3 | real-quote SPY short ATM straddle (~30 DTE) earns a positive return on premium | A +0.040 t +0.60 n 92 | B +0.017 t +0.17 n 91 | C -0.030 t -0.39 n 92 | 0.276 | fail |  |
| 4.4 | traded 25-delta skew predicts SPY's next-month return (positive) | A +0.219 t +0.74 n 91 | B +0.504 t +3.93 n 91 | C +0.073 t +0.24 n 92 | 0.229 | fail |  |
| 4.5 | Treasury 10y-2y slope reverts over 20 days | A +1.632 t +2.52 n 311 | B +2.195 t +2.69 n 150 | C -0.092 t -0.27 n 309 | 0.994 | fail |  |
| 5.1 | added stocks run up before the effective date (t-5 to t-1, vs SPY) | A +281.397 t +3.85 n 93 | B -20.378 t -0.49 n 108 | C -158.343 t +2.27 n 178 | 0.000 | fail | yes |
| 5.2 | removed stocks rebound after the effective date (t to t+5, vs SPY) | A -53.984 t -0.89 n 69 | B -37.060 t -0.25 n 67 | C -79.854 t +2.09 n 223 | 0.813 | fail |  |
| 5.3 | Treasury slope momentum (reversed 4.5) on fresh data | A -1.448 t -0.65 n 157 | B +0.858 t +2.48 n 459 | C +2.702 t +3.35 n 131 | 0.741 | fail |  |
| 5.4 | weekly SPY puts (2% OTM, 7-14 DTE) at real bids earn a positive cash-secured return | A +14.789 t +1.68 n 218 | B +25.044 t +1.20 n 140 | C +19.157 t +1.80 n 218 | 0.046 | fail |  |
| 5.5 | deleted stocks beat added stocks over the following year | A -2.098 t -0.00 n 104 | B +240.530 t +0.54 n 108 | C +158.793 t +0.49 n 108 | 0.501 | fail |  |
| 6.1 | 52-week-high momentum on the index-change stock set (long near high, short far) | A +0.598 t +0.66 n 71 | B +0.278 t +0.21 n 48 | C +0.889 t +1.28 n 119 | 0.256 | fail |  |
| 6.2 | low minus high volatility, beta-removed, on the index-change stock set | A -0.019 t -0.02 n 71 | B -0.215 t -0.22 n 48 | C -1.159 t -1.34 n 119 | 0.507 | fail |  |
| 6.3 | MAX (lottery) effect: low minus high prior-month maximum daily return | A -1.197 t -1.15 n 71 | B -0.993 t -0.99 n 48 | C -0.324 t -0.49 n 119 | 0.874 | fail |  |
| 6.4 | SPY iron condor at real quotes (5%/10% wings, ~30 DTE): return on max loss | A -0.003 t -0.12 n 92 | B -0.007 t -0.22 n 91 | C -0.017 t -0.45 n 92 | 0.546 | fail |  |
| 6.5 | put-write minus buy-write at real quotes (SPY, ~30 DTE) | A -8.747 t -3.07 n 92 | B -12.008 t -4.53 n 91 | C -26.656 t -1.54 n 92 | 0.999 | fail |  |
