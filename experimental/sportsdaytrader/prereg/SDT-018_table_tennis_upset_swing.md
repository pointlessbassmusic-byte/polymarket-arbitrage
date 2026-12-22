# SDT-018 Table tennis in play: short swings on the underdog, with head-to-head and in-match tags

Registered 2026-12-22, before the recorder's first tick. User request of the same day: a table-tennis
strategy around upsets, not held for the whole match, entering and exiting as the risk changes, using the
opponents' history and in-match numbers. Paper only; no order route exists in this repo.

## Standing caution (brief rule 9)
The leagues the venue lists (Setka Cup, Czech Liga Pro and similar) are the fast leagues with documented
match-fixing risk. Any edge found here is reported as suspect. A pass in this file is not a candidate for
live money by itself: it would need the same result in a second league and a clean integrity screen (below).

## What I had seen when writing this
Shape probes only: the venue's list of table-tennis series; two live matches with one quote each
(0.56/0.59 and 0.18/0.19); the count of finished matches by games score in three leagues over 24 hours (all
best of five); one finished event's fields. No price history: the venue publishes none without a key.

## Claim
Primary: after the score moves against an underdog, the US price falls further than a fixed-skill point
model says, and comes back within minutes. A taker who buys the underdog (price paid 0.40 or less) when the
model says it is at least 3c too cheap after the fee, and sells within 8 minutes, earns a positive return.
Contrasts, each a guess written before the data:
- H1 underdog entries earn more per dollar than favourite-side entries under the same rule.
- H2 among underdog entries, a live head-to-head (5 or more earlier meetings, underdog won 40% or more)
  earns more than a poor one (5 or more meetings, under 40%).
- H3 among underdog entries, those where the underdog has won half or more of the match's points so far
  earn more than the rest.
- H4 entries on a side that lost the previous game earn more than others.

## Data
Every 15 s: all live events in the venue's table-tennis series, the score to the point, and `/bbo` for the
moneyline. Forward only. Results history for tags: the venue's own finished-event list (players, score,
winner), pulled back 30 days and extended by the recorder; a tag uses only matches finished before the entry.

## Model (fixed here)
Each point is won by the long side with probability p, the same for every point (serve is ignored: it
alternates every two points). Game to 11, win by two; match best of five. p is solved once, at the anchor:
the first tick with the match live, a two-sided book no wider than 0.03 and a mid in [0.10, 0.90], so the
model equals the mid at that score. Fair value f afterwards is the model at the current score.

## Paper rule
- Bank $10, stake $0.50: floor(0.50 / price) whole shares, at least one. Fee 0.11 x p x (1-p) a share.
- Enter long at the ask a when f - a - fee(a) >= 0.03; enter the other side at 1 - bid b when
  b - f - fee(b) >= 0.03. Only if: at least 5 points played since the anchor, mid in [0.08, 0.92], spread
  at most 0.03, score state under 120 s old, and the signal shows on two consecutive ticks at the same
  price or better. One position a match; no re-entry within 60 s of an exit there.
- Exit at the touch, whichever comes first: (a) the market pays at least the model; (b) the model value of
  the position has fallen to half the price paid or less; (c) 8 minutes after entry. If the match ends
  first the position settles.
- Underdog and favourite entries are both booked; the primary test reads the underdog ones.

## Tags fixed at entry (bought side's view)
price paid; underdog (<= 0.40); head-to-head meetings and win share; share of the match's points so far;
games margin; lost the previous game; game number.

## Integrity screen
A match is flagged if (a) the mid moves 0.15 or more between two consecutive ticks with no change in score,
or (b) a side quoted at 0.90 or more at any tick loses. Every result is shown with and without flagged
matches. No player may account for more than 20% of the entries behind a passing result.

## Statistics
Realised return per dollar staked, per entry, clustered by match. Family: primary plus four contrasts = 5
tests, one-sided Holm. Split-half by date must agree in sign.

## Bars
- Primary pass (still suspect, see caution): at least 100 underdog entries in at least 60 matches, mean
  return > 0 with t >= 2, positive in both date halves, and still positive without flagged matches.
- A contrast counts only with at least 40 entries in at least 25 matches in each cell, Holm p < 0.05.
- Kill: mean return <= 0 at 100 underdog entries.
- Under those counts: INCONCLUSIVE.

## Known weaknesses
The anchor assumes the first quote was right. One point rate ignores serve and fatigue. The same players
meet many times a week, so matches are not independent. A 15-second poll in a game that lasts three minutes
is slow, and the venue's score feed is the one its market makers read. The fill test is two ticks, not depth.

## Prior
Primary 0.04; any one contrast 0.03.
