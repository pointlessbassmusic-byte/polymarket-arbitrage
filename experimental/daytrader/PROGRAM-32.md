# daytrader program 32: the mirror of the weak-close rule, shorting strong closes (DT-33)

Written 2026-12-22, before any strong-close return was computed.

## Why

The surviving rule is long only and is invested about a third of the time. Its mirror has never
been tested here because the first programs assumed a cash account: after a close near the top
of the day's range, is the next move weak enough to short? If so it would be a second leg that
earns on different days. Shorting index funds is easy to borrow and cheap, and the user has
lifted the long-only constraint for research.

## Test

Mandel's daily archive, total-return adjusted (so the short pays the dividends), SPY, QQQ, IWM.
Short at the close when IBS is above the threshold; cover at the first later close with IBS
below 0.5, five sessions at most; one position per fund. Thresholds 0.80 and 0.90 (2
candidates). Cost 3 bp per round trip (2 bp trading plus borrow), 6 bp sensitivity. A day's
return is the mean over the funds entered.

1. In sample (2001..2017): pass if net mean > 0 with NW t >= 3; take the better by t.
2. Out of sample (2018 on): score it once. **Confirmed** if OOS net mean > 0 with t >= 2,
   positive on 2 of 3 funds, positive at 6 bp and positive on the nine sector SPDRs at 5 bp.
   If neither passes step 1 the out-of-sample data is not read.

Trial count rises by 2 to 1,213.
