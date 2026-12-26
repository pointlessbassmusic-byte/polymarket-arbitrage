# SDT-034 Table tennis in play: is a longshot's surge overpriced?

Registered 2026-12-26, before any in-play price of a match that started before 2026-10-23 was read. The month 2026-09-23 to
10-22 was used by SDT-031, but only its prices up to the scheduled start and its results; the rows after the start are unread.

## Where it comes from (development, not evidence)
A look at resting profit targets on pre-match underdogs (`harness/explore_target.py`, `explore_target2.py`) on two months already
read. Every target lost to holding, because the price jumps past it. One side result: table-tennis players paid 5c to 20c whose bid
then rose 1.25 to 2 times were worth 5c to 8c less than the new price in both months. Buying the opponent one minute later
(`harness/explore_collapse.py`), net of the fee: +5.0c (n 132, t 1.5), +2.0c (n 200, t 0.7), +5.3c (n 35, t 0.8, 22 to 26 December).
Not there in tennis, and gone at 20c to 30c. About 150 rows were looked at today for this alone, after several hundred before.
It agrees in sign with SDT-028, which lost by betting against collapsed favourites, on one of the same months.

## Claim
After a strong favourite falls behind, the price overreacts and the favourite is worth more than its ask plus the fee.

## Rule (family of 1)
- Longshot: ask of at least 0.05 and under 0.20 at the last row at or before 2 minutes before the scheduled start, spread at most 5c.
- Signal: first later minute row, spread at most 5c, where the longshot's bid (1 minus the opponent's ask) reaches 1.5 times
  that ask, rounded to a cent.
- Buy the opponent at its ask in the next row, no more than 3 minutes later, ask 0.05 to 0.95. Hold to the end. One bet a match.
- Fee 0.0695 p (1-p). Voids at what they paid.

## Arm 1, history (unread rows)
Matches of 2026-09-23 to 10-22. Kill: mean <= 0. Otherwise alive.
Shown, not judged: triggers 1.25 and 2; longshots of 20c to 30c; the same favourites bought at the first price instead.

## Arm 2, only if arm 1 is alive
Matches that start after this registration, from current books with at least 10 shares at the ask, read once at 200 signals.
Pass: mean > 0 with t >= 2, both date halves positive, and arm 1 alive. Kill: mean <= 0. Otherwise INCONCLUSIVE.

## Known weaknesses
Minute history carries no size; best prices are sometimes under one share. About 150 to 200 bets a month at about 40c of noise a bet
gives a standard error near 3c, so arm 1 can kill but cannot prove. Rule 9: a strong favourite that falls behind is also where a
fixed match would show, and that would hurt this bet.

## Prior
0.08.
