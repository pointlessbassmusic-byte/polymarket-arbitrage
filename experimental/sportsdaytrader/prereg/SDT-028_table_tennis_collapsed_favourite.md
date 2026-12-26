# SDT-028 Table tennis in play: does a strong favourite that collapses keep losing?

Registered 2026-12-26, before any price of a match that started before 2026-12-22 was read. User direction the same
day: the current rules do not work, find and paper trade new ones. It is also close to the user's contrarian idea.

## Where it comes from (development, not evidence)
A search on this session's own current books, 22 to 26 December, about 2,300 table-tennis matches with a result.
Roughly 60 variants of six families were looked at: price bands held to the end, following and fading moves, resting
bids, score states, player ratings, early quotes. All were flat or negative after costs except this one. Favourite at 70c or
more at the first book, later under 45c, bet against it: +6.8c a share, t 1.7, n 129; same sign before and after
25 December. Filled one book later: +4.9c, t 1.2. At 60c or more there is nothing (-1.1c). Best of about 60, so by
itself it means little.

## Claim
When a strong pre-match favourite is priced under 45c in play, the price still leans on its reputation, and the other
side wins more often than its ask plus the fee implies.

## Rule
- Favourite: normalised mid of at least 0.70 at the last minute row at or before the scheduled start (forward: the
  first current book of the match, when at most 6 points have been played).
- Signal: the first later book where the favourite's ask is under 0.45, spread at most 5c (forward 3c).
- Buy the other side at its ask, 0.04 to 0.96. Hold to settlement. One bet a match, equal shares.
- Fee 0.0695 p (1-p).

## Arm 1, history (unread)
Every table-tennis match on Polymarket US that started from 2026-11-22 to 2026-12-21 and has minute prices
(`/v1/price-history`, asks of both sides) and a 0 or 1 settlement. The history row carries no size. Fill at the ask of
the row AFTER the signal row, one minute later. Same-row fill shown, not judged.
Family of 4, one-sided Holm: (favourite, trigger) = (0.70, 0.45) primary, (0.65, 0.45), (0.75, 0.45), (0.70, 0.35).
Controls: backing the collapsed favourite; the same bet when the favourite was only 0.55 to 0.65.
- Pass: primary n >= 300, mean > 0, Holm p < 0.05, positive in both date halves.
- Kill: primary mean <= 0 at n >= 300. Under 300: INCONCLUSIVE.

## Arm 2, forward paper book
`harness/new_paper.py`, $1 a bet, on current books, matches that start after the push of this document. Read once at
150 settled bets: pass mean > 0 with t >= 2 and both halves positive; kill mean <= 0. It runs whatever arm 1 says until
arm 1 is read; if arm 1 is a kill the forward book stops opening bets.
A pass needs both arms.

## Known weaknesses
Rule 9 of the brief: a favourite that collapses is what a fixed match looks like, so a pass is an integrity warning as
well as an edge, and no money follows from it alone. The scheduled start is not the real start. The same players recur.
Minute rows hide size.

## Prior
0.10.
