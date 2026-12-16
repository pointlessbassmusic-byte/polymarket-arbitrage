# Fifty-idea program: summary (closed 2026-12-16)

50 pre-registered tests in 10 batches (plus P6.G5 seeded in, and notes/corrections). Benjamini-Hochberg at q 0.10
across all 50 p-values keeps 11. Program rule: recommend only if a test passes its own bar AND survives BH. After the
checks below, the verdicts for Mandel's intake are:

## Adopt
- 4.1 Quarter-end exception to the bond month-end rule: skip the IEF/bond month-end trade in Mar, Jun, Sep, Dec. Found on
  IEF (3.3, reversed), confirmed out of sample on TLT, AGG, MBB (t -2.29), each fund weaker since 2014 too.

## Forward (paper only; record forward before any money)
- FOMC-day risk-on rotation, one theme across four pairs: EFA-SPY (8.3, t +2.74), SLV-GLD (9.3, t +3.08), SPHB-SPLV
  (10.1, t +2.83), XLK-XLU (10.2, t +3.37). All four hold after removing the pair's beta to SPY, and all are stronger
  since 2016, when SPY's own FOMC-day drift (T-341) faded. None shows on CPI or payroll days (10.3 t +0.11, 10.4
  t +0.44), so it is Fed-specific. The four pairs overlap; treat them as one basket, not four rules.
- 5.4c Dollar weaker into the FOMC statement (t +2.90, 1999-2026). Fresh-data checks were weak: 1994-1998 t -0.56, DBC
  t +0.19. Read with caution; not tradeable via Kalshi's EUR/USD buckets (7.1).
- P6.G5 Book gate on prediction-market fires (survives BH at 50 tests). Its replication on Kalshi CPI/payrolls (2.5)
  did not reach its own bar: wide lost 2/26, narrow 2/84, p 0.24 (wide books still returned -5.6% a dollar vs +0.4%).
- 6.3 KXFED near-certain side with the book gate: 6 fires, 0 losses; too few to tell (Jeffreys bound 0.27 vs 0.075).

## Parked (passed the rule but overruled)
- 4.2, 4.3 Treasury auction cycle: duplicates of two failed registry theories (X-ef7cb82d, X-54b93ca1); faded since 2014.
- 5.1 Momentum after bear markets: mostly the original paper's sample; 1990 on t -1.74.

## Rejected
Everything else (39 tests), including every Kalshi bucket bet in either direction (6.1, 6.2, 7.1, 7.2, 8.1, 8.2, 9.4).

## Lessons
1. Duplicate checks must search theory names and claim text, not data file names (batch 4's auction tests were
   duplicates of failed work).
2. Scorers must use the registered sample and trigger exactly; two corrections were needed (5.4c, 2.5's mid trigger).
3. Kalshi's daily and weekly bucket ladders charge a spread that beats both sides of a directional bet; tests there
   should score against the market price or use the book gate, not buy wide buckets.
4. Inverting a failed bet is only evidence when registered and scored on data it was not found on. Of the strongly
   reversed results, one held out of sample (3.3 -> 4.1); the inverted Kalshi bets (8.1, 8.2) did not.
5. A t-statistic from a sample with no losses is not evidence; use the loss-rate bound.
6. Effects that look strong often split by era: check halves (auction cycle faded, FOMC rotation strengthened).

## All tests
| id | idea | statistic | p | own bar | BH | note |
|---|---|---|---|---|---|---|
| P6.G5 | book-quality gate (P6) | wide lost 10/29, narrow 3/32 | 0.018 | pass | yes | 
| 1.1 | hold vs move buckets (move loses more) | move lost 3/37, hold 2/81 | 0.177 | fail |  | 
| 1.2 | runner-up mid >= 0.05 loses more | strong runner-up lost 4/42, weak 1/76 | 0.053 | fail |  | 
| 1.3 | late momentum: mid change D-72h to D-48h predicts outcome beyond mid48 | slope +0.801, t +1.25, n 67 | 0.107 | fail |  | 
| 1.4 | buy NO on central-bank longshots (mid 0.02-0.15) at D-48h | mean -0.27% per $, t -0.28, 179 buckets, 93 meetings | 0.610 | fail |  | 
| 1.5 | low-volume meetings lose more (volume confirmation) | low volume lost 2/59, high 3/59 | 0.818 | fail |  | 
| 2.1 | our forecast (past win rates by group and price band) blended with the price | Brier blend - price +0.00469, t +1.14, 103 meetings | 0.874 | fail |  | 
| 2.2 | today's 2-year Treasury move predicts tomorrow's move in the Kalshi Fed buckets' | coef -0.016 bp per bp, t -0.44, 82 day pairs | 0.671 | fail |  | 
| 2.3 | soil screen (E1 model) on a rolling origin, three later blocks | gain +0.0329 bits a theory, 5th pct -0.0215, 236 theories | 0.155 | fail |  | 
| 2.4 | maker bid on central-bank favourites (front-of-queue upper bound) | maker +0.27% per $ on 77 fills (t +0.09); taker at the same bar -1.87% | 0.465 | fail |  | 
| 3.1 | W1 (Watson): rule edge as a local level, Kalman-filtered, vs the 0.44 discount | MSE ratio 1.372 (95th pct 2.390); median q 1.00e-08; 39 rules | 0.789 | fail |  | 
| 3.2 | W2 (Watson): Kalman-filtered Kalshi favourite price vs raw mid at D-48h | Brier filtered - raw +0.00037, t +0.05, 73 meetings, q 1.0e-08 | 0.521 | fail |  | superseded
| 3.3 | IEF month end: quarter ends stronger than other month ends | -12.59 bp (97 quarter ends vs 193), t -2.72 | 0.997 | fail |  | 
| 3.4 | TLT on the session before a holiday | -7.82 bp (223 events), t -1.43 | 0.923 | fail |  | 
| 3.5 | GLD on turn-of-month days -4..+3 | -0.11 bp a day, t -0.03 | 0.514 | fail |  | 
| 3.2c | W2 corrected: Kalman-filtered Kalshi favourite price vs raw mid (flat series exc | Brier filtered - raw +0.00037, t +0.05, 73 meetings, q 1.0e-08 | 0.521 | fail |  | 
| 4.1 | Q1 reversed: bond funds' last session weaker at quarter ends (TLT, AGG, MBB) | quarter - other -12.0 bp, t -2.29, 96 quarter / 194 other months | 0.011 | pass | yes | 
| 4.2 | Treasury auction cycle (Lou-Yan-Zhang): post minus pre, 10-year auctions, IEF | post-pre +14.7 bp, t +2.47, 391 auctions (pre -5.0 t -1.25; post +9.7  | 0.007 | pass | yes | 
| 4.3 | Treasury auction cycle (Lou-Yan-Zhang): post minus pre, 30-year auctions, TLT | post-pre +32.0 bp, t +2.22, 263 auctions (pre -26.1 t -2.55; post +5.9 | 0.013 | pass | yes | 
| 4.4 | 10-year bid-to-cover surprise predicts IEF over the next 5 sessions | slope -2.1 bp per sd, t -0.58, n 385 | 0.718 | fail |  | 
| 4.5 | 10-year offering size up vs not: IEF pre-auction concession larger | up - not -2.1 bp, t -0.26, 172 up / 218 not | 0.399 | fail |  | 
| 4.2-note | correction: 4.2 and 4.3 duplicate failed registry theories X-ef7cb82d and X-54b9 | see batch04.md correction |  | fail |  | 
| 5.1 | momentum returns lower after a negative 24-month market (Daniel-Moskowitz) | bear - other -1.50% a month, t -2.77, 191 bear / 985 other; 1990 on -1 | 0.003 | pass | yes | 
| 5.2 | month-end FX hedge rebalancing: US over foreign stocks -> dollar weaker at month | slope -0.45 bp of USD per 1% outperformance, t -0.19, 300 months | 0.577 | fail |  | 
| 5.3 | more long Treasury issuance -> stronger IEF month-end last session | slope +5.1 bp per +100% issuance, t +0.62, 261 months | 0.268 | fail |  | 
| 5.4 | dollar weakens in the 24 h before the FOMC statement (noon to noon) | FOMC - other +6.9 bp, t +2.52, 263 meetings | 0.006 | pass |  | superseded
| 5.5 | TLT weaker the session before CPI | pre-CPI - other -2.3 bp, t -0.45, 305 releases | 0.327 | fail |  | 
| 5.4c | correction of 5.4: the scorer used meetings from 1994; the registered sample is  | FOMC - other +8.9 bp, t +2.90, 223 meetings (1999-2026, as registered) | 0.002 | pass | yes | 
| 6.1 | X1: S&P daily buckets, VIX1D lognormal vs Kalshi mid 2 h before close | Brier model - market +0.0060, t +0.45, 119 buckets / 40 days | 0.675 | fail |  | 
| 6.2 | X3: buy NO on S&P tail buckets (+-3) at 11 am ET | return -13.86% per $, t -1.74, 28 buys / 24 days, losses 5 | 0.959 | fail |  | 
| 6.3 | X5 (variation of failed T-378): KXFED near-certain side 48 h before, book gate | return +7.08% per $, t +2.59, 6 fires / 6 meetings, losses 0 | 0.005 | pass | yes | 
| 6.4 | TLT variance premium: VXTLT^2 above next-21-session realised variance | mean +28.4 vol pts^2, t +1.74, 224 months, share positive 0.73 | 0.041 | fail |  | 
| 6.5 | real-yield change (DFII10) predicts GLD next month | slope -1.27% per 1 pt, t -0.70, 260 months | 0.243 | fail |  | 
| 6.3-note | 6.3 has 6 fires and no losses; its t comes only from differences in entry price, | see batch06_robustness.json |  | fail |  | 
| 7.1 | X7: pre-FOMC dollar weakness, buy EUR/USD buckets above noon rate on Kalshi | return -48.5% per $, t -1.73, 31 buys / 16 clusters, 3 won | 0.958 | fail |  | 
| 7.2 | X4: month-end Treasury rally, buy KXTNOTEW buckets below yesterday's 10Y | return -50.4% per $, t -1.17, 33 buys / 18 clusters, 2 won | 0.879 | fail |  | 
| 7.3 | bonds rebound on a quarter's first session (TLT, AGG, MBB, IEF) | quarter start - other -0.2 bp, t -0.04, 96 / 194 | 0.514 | fail |  | 
| 7.4 | GLD weaker on a quarter's last session | quarter end - other +15.0 bp, t +0.92, 86 / 174 | 0.820 | fail |  | 
| 7.5 | dollar stronger into quarter end (funding squeeze) | quarter end - other +11.9 bp (USD per unit), t +1.28, 111 / 224 | 0.900 | fail |  | 
| 8.1 | inverse of 7.1 on fresh days: sell off-centre EUR/USD buckets (NO, book gate) | return -2.86% per $, t -0.47, 30 buys / 12 days, 4 losses; Jeffreys up | 0.682 | fail |  | 
| 8.2 | inverse of 7.2 on fresh weeks: sell off-centre 10Y buckets (NO, book gate) | return -5.18% per $, t -0.63, 16 buys / 7 days, 2 losses; Jeffreys upp | 0.737 | fail |  | 
| 8.3 | EFA minus SPY on FOMC decision days (dollar channel) | FOMC - other +11.9 bp, t +2.74, 197 meetings | 0.003 | pass | yes | 
| 8.4 | dollar after the FOMC statement (noon to next noon): reversal | post-FOMC - other -1.7 bp, t -0.30, 223 meetings | 0.383 | fail |  | 
| 8.5 | dollar weaker into CPI and payroll releases (noon to noon) | release - quiet +1.6 bp, t +0.74, 692 releases | 0.229 | fail |  | 
| 9.1 | fresh data for 5.4c: dollar into FOMC, 1994-1998 meetings | FOMC - other -3.3 bp, t -0.56, 40 meetings | 0.713 | fail |  | 
| 9.2 | DBC minus SPY on FOMC days (fresh asset for the dollar thesis) | FOMC - other +2.2 bp, t +0.19, 164 meetings | 0.423 | fail |  | 
| 9.3 | SLV minus GLD on FOMC days (fresh asset for the dollar thesis) | FOMC - other +31.8 bp, t +3.08, 163 meetings | 0.001 | pass | yes | 
| 9.4 | reverse of 6.2 on fresh volatile days: buy S&P tail buckets (book gate) | return -33.9% per $, t -0.88, 29 buys / 21 days, 3 won | 0.810 | fail |  | 
| 9.5 | quarter-end last session weaker in bond-like stocks (VNQ, XLU) | quarter end - other +15.6 bp, t +1.08, 86 / 174 | 0.860 | fail |  | 
| 10.1 | SPHB minus SPLV on FOMC days (fresh risk-on pair) | event - other +35.8 bp, t +2.83, 122 days | 0.002 | pass | yes | 
| 10.2 | XLK minus XLU on FOMC days (fresh risk-on pair) | event - other +31.9 bp, t +3.37, 221 days | 0.000 | pass | yes | 
| 10.3 | SLV minus GLD on CPI and payroll days (announcement premium without the Fed) | event - other +0.6 bp, t +0.11, 496 days | 0.457 | fail |  | 
| 10.4 | SPHB minus SPLV on CPI and payroll days | event - other +3.5 bp, t +0.44, 373 days | 0.329 | fail |  | 
| 2.5 | book gate replicated on Kalshi CPI and payrolls (batch 2, mid trigger as registe | wide lost 2/26, narrow 2/84; mean return wide -5.6%, narrow +0.4% per  | 0.237 | fail |  | 
