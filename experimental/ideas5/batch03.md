# Program 5 batch 3 (registered 2026-12-21, before any fetch): range breakouts, a pure price rule

Why: the user asked for ideas outside the current habits. Programs 1-4 required a reason for a return; this batch tests
the most widely used retail day-trading rule, which has none beyond "a break of the opening range continues".
Registry check (theories/THEORIES.md fetched today): no "opening range" text. T-427, T-657 and T-699 are half-hour
momentum tests (the sign of an early return predicts a late one); 3.2 is a variation of T-699 (large moves instead of
volume terciles) and is marked so. None uses a stop entry at a range level.

Data: 30-minute SIP bars WITH high and low, regular session only, 2016-01-04 to 2026-11-30, for SPY, QQQ, TLT, GLD,
from Alpaca market data (about 40 calls; not committed). Full sessions as in rule 6 (early closes dropped).

Fill rule (rule 10). Stop entry at the range level: when a later bar's high is above the range high, the long is
filled AT the range high (or at that bar's open if it opens above it); mirror for shorts. Exit at 16:00. Cost 3 bp a
round trip (2 bp for the stop fill inside the session, 1 bp at the close). First break only; if one bar breaks both
sides, the day is skipped and counted. No stop-loss (one would need finer bars to order events inside a bar).
Return = direction x (16:00 price / entry - 1), bp. Days with no break earn zero and are not in the sample.

3.1 SPY, range = the 09:30 bar. A: 2021-2026 gross mean > 0, t >= 2. B: 2016-2020, t >= 1.
    C: QQQ 2016-2026 net of 3 bp, t >= 1.
3.2 Large-move days continue into the close (variation of T-699): on days with |prior 16:00 to 15:30| >= 1%,
    sign x (15:30 to 16:00) > 0. A: SPY 2016-2026, t >= 2. B: QQQ, t >= 1. C: SPY net of 3 bp, t >= 1.
3.3 Bonds and gold, range = the 09:30 bar. A: TLT 2021-2026, t >= 2. B: TLT 2016-2020, t >= 1.
    C: GLD 2016-2026 net of 3 bp, t >= 1.
3.4 Failed breaks fade: the first break bar CLOSES back inside the range; enter against the break at that bar's
    close, exit 16:00. A: SPY 2016-2026 gross, t >= 2. B: QQQ, t >= 1. C: SPY net of 3 bp, t >= 1.
3.5 First-hour range (09:30 and 10:00 bars), SPY. A: 2021-2026, t >= 2. B: 2016-2020, t >= 1.
    C: QQQ 2016-2026 net of 3 bp, t >= 1.
Reported: share of days with a break, long and short legs apart, years one by one for 3.1.
Accounting: day trades, no financing, no dividend inside a session; bars adjusted (ratios within a day are unaffected).

## After scoring (2026-12-21)
Fetch note: the pull took 734 calls, not the 40 estimated (pages hold about 190 bars); one rate-limit wait; Mandel was
told while it ran.
All five fail the three-part bar. Two are near misses and both survive BH within program 5.
- 3.1 SPY opening range: +6.06 bp a trade in 2021-2026 (t 2.93), -1.67 bp in 2016-2020 (t -0.74); QQQ net -0.38 bp.
  Positive every year from 2022, negative or flat before. Fails on B and C.
- 3.3 TLT opening range: +5.35 bp in 2021-2026 (t 3.57), +1.35 bp in 2016-2020 (t 0.80, bar 1.0); GLD net of 3 bp
  +1.09 bp (t 1.02). Fails on B by a small margin. Gross over all years: TLT +3.51 bp (t 3.12), GLD +4.09 bp (t 3.82);
  TLT longs and shorts both positive (t 2.4 and 2.1).
- 3.2 Large-move days: nothing in the last half hour (+0.13 bp, t 0.07).
- 3.4 Fading failed breaks: -1.95 bp (t -0.90).
- 3.5 First-hour range: +2.37 bp (t 1.26) and zero in 2016-2020.
Reading: breakouts of the first half hour continue in bonds and gold more reliably than in stocks, but after 3 bp of
cost only about 1 bp a trade is left, and the stop fill is assumed at the range level with no slippage beyond that
3 bp. Not a pass. The one honest next step is a fresh-asset check (batch 4), since TLT and GLD were chosen before
seeing any result but the era split failed.
