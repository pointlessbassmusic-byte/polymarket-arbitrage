# daytrader program 38: short-volatility funds by session leg (DT-38)

Written 2026-12-22, before any leg return of these funds was computed. (Program number 37 was
used for a descriptive account view.)

## Why

Short-volatility funds earn the volatility risk premium. If that premium accrues overnight, or
after a weak stock close when fear is high, a one-night or one-day hold could collect it. Mandel
tested SVXY held on term-structure signals (T-379, T-435), not by session leg. These funds move
with the stock market, so a raw gain is mostly market exposure: the test is what is left after
hedging that out.

## Data

Alpaca SIP daily bars, dividend- and split-adjusted, 2018-03-01 (when SVXY became a -0.5x fund)
to 2026-12-18. SVXY and SPY; second instrument: VXX held short. Funds that exist today.

## Candidates (6)

Legs: night (close to next open), day (open to close), 24 hours (close to next close).
Conditions: every session, or only after a session where SPY's IBS is below 0.30.
Hedged return = SVXY leg minus beta x SPY same leg, beta by OLS on the previous 60 same-leg
returns. Cost 12 bp per round trip (10 on SVXY, 2 on SPY); 20 bp sensitivity.

## Procedure

1. In sample (2018-06..2022-06): keep candidates with hedged net mean > 0 and NW t >= 2.5
   (5 lags, unrounded); take the best by t.
2. Out of sample (2022-07 on): score it once. **Supported** if hedged net mean > 0 with t >= 2,
   positive at 20 bp, and positive for VXX held short under the same rule (12 bp). If nothing
   passes step 1 the out-of-sample data is not read.

Trial count rises by 6 to 1,223.
