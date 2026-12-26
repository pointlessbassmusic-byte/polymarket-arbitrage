# SDT-029 Are favourites underpriced in small tennis and table-tennis events?

Registered 2026-12-26, before any price of a match that started before 2026-12-22 was read. User direction: find new
strategies to paper trade; an earlier one: shift to favourites, judged only at real prices.

## Where it comes from (development, not evidence)
This session's own current books, 22 to 26 December. Tennis, favourite at the first book, ask 0.50 to 0.90, held:
+3.1c a share, t 1.0, n 196, positive before and after 25 December; underdogs at 0.10 to 0.50 lost 3c to 12c.
Table tennis: favourites about -1c to -3c, underdogs worse. Same search of about 60 variants as SDT-028.

## Claim
Bettors in small events overpay for underdogs, so the favourite held to the end returns more than its ask plus the fee.

## Rule and data
Polymarket US minute history, every match that started from 2026-11-22 to 2026-12-21 with a 0 or 1 settlement: tennis
(all listed tours, singles and doubles) and table tennis. Buy the side whose ask is higher when that ask is 0.50 to
0.90 and the spread is at most 5c. One bet a match, equal shares, held. Fee 0.0695 p (1-p).
Family of 4, one-sided Holm: tennis and table tennis, each at the last row at or before the scheduled start, and at the
first row 15 minutes or more after it. Primary: tennis, at the start.
Shown, not judged: the same for the underdog; by price band; by tour.

## Bars (per cell)
- Pass: n >= 300, mean > 0, Holm p < 0.05, positive in both date halves.
- Kill: mean <= 0 at n >= 300. Under 300: INCONCLUSIVE.
A cell that passes gets a forward paper arm in `harness/new_paper.py`, registered by an amendment before it starts.

## Known weaknesses
Walkovers and retirements settle by house rules. A match that starts early is already in play at its scheduled time.
Matches of one event day share conditions; clustering is by match only.

## Prior
0.07.
