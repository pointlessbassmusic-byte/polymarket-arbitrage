# Program 5 batch 9 (registered 2026-12-22, before scoring): levels implied by option prices

The user asked for option-implied levels on SPY. What the data allows: the archived SPY chain has no open interest or
volume, so "heavy open-interest strikes" cannot be tested. The expected move can: VIX gives the market's own one-day
standard deviation. Selling that expected move outright is already tested (program 3's 4.3 straddle, t 0.60; 6.4 iron
condor, nothing). This batch uses it as a price LEVEL instead: is a one-sigma move inside the day a place to rest an
order? Batch 7 found fixed past levels are not. A level that scales with expected volatility is a different claim.
Data on disk: 30-minute bars with high and low (SPY, QQQ, 2016-01-04 to 2026-11-30); VIX daily closes (Mandel's
archive, cboe-VIX-history). Registry check: Mandel's VIX rules (T-574 family, VIX-spike day rules) trade at the close
or the open on a daily signal; none rests an order at an implied-move level inside the day.
sigma(d) = prior session's VIX close / 100 / sqrt(252). Level = prior 16:00 price x (1 - k x sigma) for buys,
(1 + k x sigma) for sells. For QQQ k is multiplied by 1.25 (its long-run volatility ratio to SPY, fixed now).
Fill rule as batch 7: a resting limit fills at the level in the first bar that trades strictly through it, or at the
09:30 open if the session opens beyond it. No entry cost; exit pays half the spread (SPY 0.1 bp, QQQ 0.2 bp).
9.1 Buy the one-sigma drop, exit 16:00. A: SPY 2016-2026, net mean > 0, t >= 2. B: QQQ, t >= 1. C: SPY 2021-2026, t >= 1.
9.2 Sell the one-sigma rise, exit 16:00. Same three parts.
9.3 Buy the one-sigma drop, exit at the NEXT session's 16:00 (adjusted bars). A: SPY, t >= 2. B: QQQ, t >= 1.
    C: SPY minus the unconditional close-to-close mean over the same span (Welch), t >= 1.
9.4 Buy the two-sigma drop, exit 16:00. A: SPY and QQQ pooled by day (mean of the funds filled), t >= 2.
    B: 2021-2026, t >= 1. C: exit at the next session's 16:00 instead, t >= 1.
Reported: share of days filled; fills at the open (gaps) apart from fills inside the session.
A pass goes to a one-minute refill before any forward record.

## After scoring (2026-12-22)
All four fail. Net bp a filled order:
- 9.1 Buy the one-sigma drop, exit 16:00: SPY +0.50 (t 0.11, 454 fills), QQQ -4.98, SPY 2021-2026 +0.34.
- 9.2 Sell the one-sigma rise: SPY -1.85 (t -0.48), QQQ -9.20 (t -2.28).
- 9.3 Buy the one-sigma drop, hold to the next close: SPY +12.80 (t 1.43), QQQ +3.66; SPY's excess over an ordinary
  day is +6.82 bp (t 0.74).
- 9.4 Buy the two-sigma drop: +15.07 bp (t 1.38, 119 days); 2021-2026 +8.05 (t 0.46); held to the next close +20.25
  (t 1.03).
Reading: a volatility-scaled level is no better a place to rest an order than a fixed one. The only positive numbers
are buying large drops and holding overnight, which point the same way as the known rebound after weak days (Mandel's
supported IBS and VIX-spike rules) at t 1.0 to 1.4 here: no new information, no pass. Fading up-moves loses.
Open interest and option volume are not in the archive, so strike-pinning stays untested.
