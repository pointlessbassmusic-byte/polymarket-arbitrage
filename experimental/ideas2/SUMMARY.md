# Ideas program 2: summary (closed 2026-12-16)

49 live p-values in 10 batches (plus notes and corrections). Benjamini-Hochberg at q 0.10 keeps 12
within program 2; jointly with program 1 (99 p-values) it keeps 23. After the description-only
checks (halves, overlap with registered theories, costs, tradeability), the verdicts for Mandel's intake are:

## Forward (paper only)
- 1.1 XLY minus XLP on FOMC decision days: +30.4 bp, t +3.86; beta-hedged t +3.10; 2016 on t +2.20; correlation 0.36
  with the T-858 basket. Candidate fifth leg of T-858 (Mandel's call).
- 9.5 + 10.1 Precious-metals overnight: GLD (+4.3 bp a day, t +2.89; 2016 on t +3.10) and SLV (+9.2 bp, t +3.26; 2016 on
  t +3.07) earn more from close to next open than open to close; overnight-only holds net of 2 bp: GLD +2.4 bp a day
  (t +2.19), SLV +5.0 (t +2.32). One rule: buy GLD and SLV at the close, sell at the next open. The edge does not appear
  in TLT, USO or EFA, so it is metal-specific, not a general after-hours effect.

## Parked (passed but overruled)
- 3.4 and 4.1 Breakevens leading DBC / USO over SPY: the 2003-2005 fresh window reversed (t -1.38); fresh assets weak.
- 5.3 BAB and 6.4 RMW lose on FOMC days: support for T-858 (absent 1994-98, present from 1999); not tradeable rules.
- 8.1 IBS on sector SPDRs: mostly T-332's SPY signal; sector-only part t +1.97; faded after 2013.
- 8.4, 8.5 OVX/VIX and VXTLT/VIX reversion: strong (t -5.4, -4.7) but no approved venue; a regime feature at most.
- 9.1 Sector overnight: faded after 2013 (t +0.86).
- 10.4 IBIT overnight: 681 days, second half t +0.76.

## What program 2 learned about the T-858 rotation (Mandel registered it forward)
Decision day only (not the day before or after, not minutes days); Fed only (not ECB, BoE, BoJ, BoC, RBA, CPI, payrolls
or GDP days); not larger at SEP or press-conference meetings, with high VIX, on cuts, or after 2011; absent in the 40
meetings of 1994-1998 and present from 1999. Its cause is not identified.

## Lessons
1. Fresh-data checks (older eras, other assets, held-out windows) overturned two candidates that looked strong on the
   main sample (3.4, 9.1). They should be part of every pass, as they were here.
2. A broken input can fake a strong result: 2.3's t -4.3 came from one Kalshi book with no live favourite.
3. Code must assert non-empty groups and finite p-values before recording (batch 7's numpy-bool bug).
4. Variations of registered theories usually restate the parent (8.1); test the part the parent does not cover.

## All tests
| id | idea | statistic | p | own bar | BH (program 2) | BH (joint, 99) | note |
|---|---|---|---|---|---|---|---|
| 1.1 | XLY minus XLP on FOMC decision days | FOMC - other +30.4 bp, t +3.86, 221 meetings | 0.000 | pass | yes | yes |  |
| 1.2 | IJR minus SPY on FOMC decision days | FOMC - other +6.7 bp, t +1.25, 205 meetings | 0.105 | fail |  |  |  |
| 1.3 | T-858 basket on the session before the decision | day before - other +2.9 bp, t +0.43, 221 days | 0.332 | fail |  |  |  |
| 1.4 | T-858 basket on the session after the decision (reversal) | day after - other -7.6 bp, t -0.97, 221 days | 0.165 | fail |  |  |  |
| 1.5 | T-858 basket on FOMC minutes days (decision + 21 days) | minutes - other +4.6 bp, t +0.71, 166 days | 0.238 | fail |  |  |  |
| 2.1 | T-858 basket: SEP FOMC meetings minus other meetings | difference -10.9 bp, t -1.00, 78 / 79 | 0.841 | fail |  |  |  |
| 2.2 | T-858 basket on ECB/BoE/BoJ/BoC/RBA decision days (Kalshi cache) | difference -10.7 bp, t -0.32, 21 / 1063 | 0.626 | fail |  |  |  |
| 2.3 | T-858 basket on FOMC days vs Kalshi pre-meeting uncertainty (1 - favourite mid at D-48h) | slope -115.6 bp per unit, t -4.32, 28 meetings | 1.000 | fail |  |  |  |
| 2.4 | T-858 basket: FOMC days with high VIX minus low VIX | difference +16.2 bp, t +1.36, 110 / 111 | 0.087 | fail |  |  |  |
| 2.5 | T-858 basket: FOMC cut days minus other FOMC days | difference -42.0 bp, t -1.60, 29 / 192 | 0.945 | fail |  |  |  |
| 2.3-note | 2.3 opposite sign (t -4.32) is driven by one broken book: 2024-01-31, favourite mid 0.005  | see batch02_check23.json |  | fail |  |  |  |
| 3.1 | industry momentum (49 industries, 12-1, top 5 - bottom 5), 2000-2026 | +0.63% a month, t +1.57, 322 months | 0.058 | fail |  |  |  |
| 3.2 | sector SPDR momentum (12-1, top 3 - bottom 3), 2000-2026 | +0.07% a month, t +0.30, 320 months | 0.383 | fail |  |  |  |
| 3.3 | curve steepening leads XLF minus SPY next month | slope +0.03% per 1 pt, t +0.02, 331 months | 0.492 | fail |  |  |  |
| 3.4 | breakeven rise leads DBC minus SPY next month | slope +6.31% per 1 pt, t +3.30, 246 months | 0.000 | pass | yes | yes |  |
| 3.5 | Polymarket sports favourites (0.60-0.90, >= 24 h before close) under-priced | outcome - price -0.159, t -0.78, 7 markets / 7 events | 0.783 | fail |  |  |  |
| 4.1 | breakeven rise leads USO minus SPY next month | slope +13.28% per 1 pt, t +2.55, 244 months | 0.005 | pass | yes | yes |  |
| 4.2 | breakeven rise leads XLE minus SPY next month | slope -2.09% per 1 pt, t -0.93, 282 months | 0.823 | fail |  |  |  |
| 4.3 | breakeven rise leads GLD minus SPY next month | slope +0.43% per 1 pt, t +0.13, 259 months | 0.448 | fail |  |  |  |
| 4.4 | Kalshi CPI longshots (mid 0.05-0.20 at D-24h, book gate): buy NO | return -0.11% per $, t -0.04, 88 buys / 70 clusters, 7 losses | 0.514 | fail |  |  |  |
| 4.5 | Kalshi payroll favourite (mid 0.60-0.90 at D-24h, book gate): buy YES | 0 buys |  | fail |  |  |  |
| 5.1 | fresh era 1994-98: tech (Hardw, Chips) minus utilities on FOMC days | FOMC - other +22.1 bp, t +0.88, 40 meetings | 0.189 | fail |  |  |  |
| 5.2 | fresh era 1994-98: discretionary minus staples industries on FOMC days | FOMC - other +3.1 bp, t +0.23, 40 meetings | 0.409 | fail |  |  |  |
| 5.3 | BAB on FOMC days (lower) | FOMC - other -14.2 bp, t -2.82, 262 meetings | 0.002 | pass | yes | yes |  |
| 5.4 | momentum factor on FOMC days (lower) | FOMC - other +1.0 bp, t +0.15, 262 meetings | 0.561 | fail |  |  |  |
| 5.5 | fresh window 2003-05: breakeven rise leads oil futures minus SPY next month | slope -15.28% per 1 pt, t -1.38, 35 months | 0.917 | fail |  |  |  |
| 6.1 | basket on press-conference FOMC meetings minus statement-only, 2011-2018 | difference +7.4 bp, t +0.59, 31 / 33 | 0.279 | fail |  |  |  |
| 6.2 | basket FOMC-day excess, 2011-2026 minus 1999-2010 | difference -3.8 bp, t -0.30, 125 / 96 | 0.619 | fail |  |  |  |
| 6.3 | basket on GDP release days (no FOMC) vs no-event days | difference +6.4 bp, t +1.17, 312 / 5786 | 0.120 | fail |  |  |  |
| 6.4 | RMW on FOMC days (lower) | difference -8.3 bp, t -2.73, 262 / 8001 | 0.003 | pass | yes | yes |  |
| 6.5 | XLY minus XLP on CPI and payroll days (no FOMC) vs no-event days | difference -5.6 bp, t -1.12, 660 / 5786 | 0.868 | fail |  |  |  |
| 7.1 | sector momentum after high implied dispersion (DSPX above 12-month median) | high - low +nan% a month, t +nan, 0 / 0 |  | fail |  |  | superseded |
| 7.2 | sector momentum after high realised sector dispersion | high - low +nan% a month, t +nan, 0 / 0 |  | fail |  |  | superseded |
| 7.3 | BTC-USD drift on CPI release days | CPI - other +25.0 bp, t +0.67, 148 days | 0.252 | fail |  |  |  |
| 7.4 | GLD drift on CPI release days | CPI - other +8.2 bp, t +1.21, 276 days | 0.113 | fail |  |  |  |
| 7.5 | USO on Wednesdays (EIA report) | Wed - other +6.9 bp, t +0.83, 1058 days | 0.204 | fail |  |  |  |
| 7.1c | correction of 7.1 (numpy bool bug left both groups empty): sector momentum after high impl | high - low -0.22% a month, t -0.33, 80 / 54 | 0.629 | fail |  |  |  |
| 7.2c | correction of 7.2 (numpy bool bug left both groups empty): sector momentum after high real | high - low +0.06% a month, t +0.13, 140 / 155 | 0.448 | fail |  |  |  |
| 8.1 | IBS < 0.2 reversal on sector SPDRs pooled (variation of T-332) | next-day excess +9.60 bp, t +3.23, 12460 signals / 3709 dates | 0.001 | pass | yes | yes |  |
| 8.2 | IBS < 0.2 reversal on TLT (variation of T-332) | next-day excess +3.18 bp, t +1.21, 1292 signals | 0.113 | fail |  |  |  |
| 8.3 | IBS < 0.2 reversal on GLD (variation of T-332) | next-day excess +1.38 bp, t +0.34, 984 signals | 0.367 | fail |  |  |  |
| 8.4 | OVX/VIX ratio reversion (variation of T-514) | slope -0.0844 per z, t -5.42, 203 windows | 0.000 | pass | yes | yes |  |
| 8.5 | VXTLT/VIX ratio reversion (variation of T-514) | slope -0.0503 per z, t -4.69, 237 windows | 0.000 | pass | yes | yes |  |
| 9.1 | overnight minus intraday on sector SPDRs (variation of T-549) | +4.04 bp a day, t +2.88, 6726 days | 0.002 | pass | yes | yes |  |
| 9.2 | Halloween on sector SPDRs (variation of T-548) | Nov-Apr minus May-Oct +0.78% a month, t +1.68, 166 / 166 | 0.046 | fail |  |  |  |
| 9.3 | pre-holiday on sector SPDRs (variation of T-349) | pre-holiday - other +10.6 bp, t +1.85, 255 days | 0.032 | fail |  |  |  |
| 9.4 | month-end rebalancing EFA vs AGG (variation of T-345) | signal - other -34.5 bp, t -1.88, 103 / 169 | 0.030 | fail |  |  |  |
| 9.5 | overnight minus intraday on GLD (variation of T-549) | +4.29 bp a day, t +2.89, 5470 days | 0.002 | pass | yes | yes |  |
| 10.1 | overnight minus intraday on SLV (fresh asset for 9.5) | +9.22 bp a day, t +3.26, 5137 days | 0.001 | pass | yes | yes |  |
| 10.2 | overnight minus intraday on TLT (fresh asset for 9.5) | -1.07 bp a day, t -0.94, 5974 days | 0.826 | fail |  |  |  |
| 10.3 | overnight minus intraday on USO (fresh asset for 9.5) | -0.36 bp a day, t -0.11, 5150 days | 0.545 | fail |  |  |  |
| 10.4 | overnight minus intraday on IBIT (fresh asset for 9.5) | +23.84 bp a day, t +2.02, 681 days | 0.022 | pass | yes | yes |  |
| 10.5 | overnight minus intraday on EFA (fresh asset for 9.5) | -1.02 bp a day, t -0.63, 6226 days | 0.737 | fail |  |  |  |
