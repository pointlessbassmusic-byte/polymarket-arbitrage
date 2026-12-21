# daytrader program 20: fading or following the opening gap on index ETFs (DT-22)

Written 2026-12-21, before any gap-conditioned return was computed.

## Why

The user asked for minute-to-hourly strategies. Program 12 scanned fixed clock windows without
conditions and found nothing; Program 18 showed weakness inside a day tends to continue. The
opening gap is the one large, known-in-advance intraday event not yet conditioned on: a large gap
either fades (overreaction overnight) or extends (news still being absorbed).

## Data

The 30-minute bars of Programs 6/12/18: SPY, QQQ, IWM, with the nine sector SPDRs as a second
universe, 2016-01-04 to 2026-12-18, regular session. Gap = ln(09:30 open / previous close).
sigma = standard deviation of the previous 60 gaps.

## Candidates (12)

Gap <= -k sigma: buy at 09:30 (fade). Gap >= +k sigma: sell short at 09:30 (fade). k = 1 or 2.
Exit at 10:00, 12:00 or 16:00 the same day. 2 x 2 x 3 = 12. A negative result for a fade
candidate with t <= -3 is reported as a follow-the-gap lead, not scored. Cost 2 bp per round trip
(4 bp sectors); the 09:30 print is the opening auction, obtainable with an on-open order.
A day's return is the mean over the ETFs that signal.

## Procedure

1. In sample (2016..2021): keep candidates with net mean > 0, NW t >= 3, at least 100 days; take
   the best by t for each side (at most two).
2. Out of sample (2022 on): score those once, Holm one-sided 0.05. **Confirmed** if OOS net
   mean > 0 with Holm p < 0.05, positive on 2 of 3 ETFs, positive on sectors at 4 bp and at
   double cost. If nothing passes step 1 the out-of-sample data is not read.

Trial count rises by 12 to 1,160.
