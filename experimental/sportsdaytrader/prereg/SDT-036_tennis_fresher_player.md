# SDT-036 Tennis: a resting buy on the player with the lighter previous match

Registered 2026-12-27, before any tennis singles price of a match that started from 2026-09-23 to 2026-10-22 was read
(matches listed and scores seen; prices not pulled). User direction: keep looking for new strategies.

## Where it comes from (development, 2026-10-23 to 12-21, not evidence)
`harness/explore_tired.py`, 36 rows. Load = games played in the previous match, 8 to 40 hours earlier. Two minutes before the
start the fresher player (4+ games fewer) won 0.6c and 1.9c more than the mid in the two months: not enough for the fee.
A resting buy at the bid 90 minutes before the start, no fee, with `tired_score.py`: fresher +2.7c (n 749, t 1.7), 1c through
+1.2c; tired -2.3c and -7.4c; difference +5.0c (z 2.2). The best of 36 rows is not significant by itself (Holm).

## Claim
Tennis bettors price ranking and form more than yesterday's workload, so the tired player is slightly too dear.

## Rule and data
Polymarket US tennis singles, venue-listed scores, players joined by name. At T-90 minutes, if both players finished a
match 8 to 40 hours before the start and one played 4 or more games fewer (a match tie-break counts half its points), rest a buy
on that player at the bid (0.05 to 0.95, spread at most 5c), good until T-2. Filled when the ask comes down to the price
('touch'). Hold to the end, equal shares, no fee, voids at what the venue paid. Matches that ended under 30 minutes after their
stamped start are left out: the stamp is wrong and the window would hold in-play prices. Scorer `harness/tired_score.py`, frozen
with this document. One judged cell, one read.

## Bars
- Pass: mean of the touch fills > 0 with t >= 2, and the mean of fills 1c through > 0.
- Alive: mean > 0, not a pass, and fresher minus tired z >= 1.645. Then a forward paper book is registered.
- Fail: mean <= 0. Anything else, or under 250 fills: INCONCLUSIVE.
Shown, not judged: the tired control, 1c-through fills, favourite and underdog.

## Known weaknesses
About 380 fills are expected, so one standard error is about 2.4c: a true +2.7c passes only about one time in five.
Minute prices carry no size and no queue, so a touch fill is generous. Start stamps slip in tennis. The first day of the window
has no earlier matches to look back on. A pass here is still paper: it would need the forward book before anything else.

## Prior
0.08.
