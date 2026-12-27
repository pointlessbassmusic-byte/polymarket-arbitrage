# SDT-037 Table tennis: the favourite who lost to the same opponent earlier the same day

Registered 2026-12-27, before any price of a table-tennis match that started from 2026-07-01 to 2026-09-22 was read
(matches and results listed, 26,458; 718 are same-day rematches; prices not pulled). User direction: keep looking for new strategies.

## Where it comes from (development, 2026-09-23 to 12-21, not evidence)
`harness/explore_session.py`, 21 rows on a player's day so far, then `harness/explore_rematch.py`, about 20 splits. In a rematch
on the same day, the earlier winner did worse than the price when still the underdog, in both periods (-9.0c and -8.6c).
Turned round, the favourite who lost the earlier meeting made +9.6c against the mid (n 204, t 2.9) and +7.06c at the ask with the
fee (t 2.15), positive in each month. The best of 21 rows is not significant by itself (Holm).

## Claim
Bettors give too much weight to the result they just saw, so the stronger player is too cheap in the rematch.

## Rule and data
Polymarket US table tennis, venue-listed results, players joined by name. A rematch: the same two players had a match that
finished 2 minutes to 10 hours before this start; the latest one counts, voids do not. Two minutes before the start, if the
loser of that meeting is the favourite (mid over 0.50, spread at most 5c), buy at the ask, fee 0.0695 p (1 - p), hold to the
end, equal shares, voids at what the venue paid. Matches that ended under 5 minutes after their stamped start are left out.
Scorer `harness/rematch_score.py`, frozen with this document. One judged cell, one read.

## Bars
- Pass: mean net return > 0 with t >= 2, both halves (by time) positive.
- Alive: mean > 0 with t >= 1, not a pass. A pass or alive leads to a forward paper book, registered separately.
- Fail: mean <= 0. Anything else, or under 150 bets: INCONCLUSIVE.
Shown, not judged: against the mid; the favourite who won; the underdog who lost; price and league splits.

## Known weaknesses
About 260 bets are expected, so one standard error is about 3c: a true +7c passes about two times in three, a true +3c about one
in six. Minute prices carry no size. Fast table-tennis leagues carry match-fixing risk, and a result that looks odd against
an earlier one the same day is what fixing could look like; any edge here is suspect for that reason and is paper only.

## Prior
0.15.
