# daytrader program 34: does volume on the weak day matter? (DT-35)

Written 2026-12-22, before this was computed.

## Why

If the weak-close rebound is payment for absorbing forced selling, it should be larger when the
weak day's volume is unusually high. If so, a volume condition would raise the return per trade
(at the cost of fewer trades); if not, the liquidity story has less support and the rule should
be left alone. Volume has not been used in any test of this rule.

## Test (one trial)

Alpaca daily bars with volume, SPY, QQQ, IWM, 2016-01-04 to 2026-12-18 (Programs 21 and 3).
Trades of the confirmed rule (close with IBS below 0.30; exit at the first close with IBS above
0.5, five sessions at most; 2 bp). Relative volume = the entry day's volume / mean volume of the
previous 20 sessions. Split entries at relative volume 1.25.

**Claim DT-35:** entries with relative volume at or above 1.25 earn more per trade than the
rest, with a Welch t >= 2 on the difference over 2016-2026 and the same sign in 2016-2020 and in
2021-2026. Reported: both means per period, counts, and the slope of trade return on relative
volume. A pass would make a volume condition a candidate for its own forward record; it does not
change FWD-1 to FWD-4. Trial count rises by 1 to 1,215.
