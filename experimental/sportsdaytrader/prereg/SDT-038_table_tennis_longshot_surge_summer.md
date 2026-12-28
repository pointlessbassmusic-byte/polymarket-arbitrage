# SDT-038 Table tennis in play: the SDT-034 rule on twelve unread weeks

Registered 2026-12-28, before any price of these matches was pulled, apart from 718 same-day rematches read for SDT-037, which are left out.

## Why
SDT-034 (buy the strong favourite a minute after a longshot surges) is the only rule still ahead: 11 of 11 forward bets won by 28 December, about
+30c a share, seen before this was written. Its first arm on one unread month made +0.14c (n 120, t 0.03); the three months it was found on made
+5.0c, +2.0c and +5.3c. At about four bets a day its forward read at 200 is weeks away. The matches of 2026-07-01 to 09-22 are listed (27,518 table
tennis, results known to the file, prices unread), so the same rule can be read once on more bets than all earlier months gave.

## Rule (family of 1, unchanged from SDT-034)
Longshot ask 0.05 to under 0.20 at the last row 2 minutes before the scheduled start, spread at most 5c. Signal: first later row where the longshot's bid
reaches 1.5 times that ask. Buy the opponent at its ask in the next row, at most 3 minutes later, ask 0.05 to 0.95; hold to the end. Fee
0.0695 p (1-p). Voids at what they paid. One bet a match. Code: `surge_score.bets`, as used for SDT-034 arm 1.

## Statistic and bars, read once when the pull is complete
Mean profit a share after the fee; t over matches; halves split at the median start time.
- PASS: mean > 0 with t >= 2, both halves positive, n >= 200.
- FAIL: mean <= 0.
- Otherwise INCONCLUSIVE.
A pass is evidence for the forward test, not a reason for real money: the minute history has no sizes, and SDT-034 arm 2 keeps its own bars.
Neither result changes SDT-034's rule, count or bars.

## Control and rows shown, not judged
Control: the same favourites bought at the first price (is it the surge, or cheap favourites?). Triggers 1.25 and 2; longshots of 20c to 30c; each month.

## Known weaknesses
No sizes; a minute row can hide a price nobody could trade. A strong favourite that falls behind is where a fixed match would show. If more than 5% of
the matches cannot be read, that share is reported with the verdict. A 429 stops the pull; it resumes later at the same pace or slower.

## Prior
0.10.
