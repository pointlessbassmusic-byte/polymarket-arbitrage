# SDT-020 Table tennis: does money moving against the favourite before the start know something?

Registered 2026-12-22, before any pre-match price is recorded for it. The user's idea, via Mandel: with
match-fixing risk in mind, "maybe the inverse of logical trades may fit for some matches". Paper and records
only. Nothing here goes live.

## What I had seen
Shape probes only. Main Polymarket site, Setka Cup Ukraine men, one day: 249 moneylines, 75 with any volume,
29 with $100 or more, so its trade history cannot carry a pre-match drift study. Polymarket US: of 40
upcoming matches sampled, 38 had a book 5c wide or tighter, listed 10 to 16 hours ahead; I counted books,
I did not keep or tabulate their prices. The US venue publishes no price history without a key, so this is
a forward record.

## Claim (primary)
A fixed or informed match does not show as "the model is wrong"; it shows as money moving the price against
form. If the market under-reacts to that money, then when the pre-match price moves sharply against the
opening favourite, the side the money moved toward wins more often than its last pre-start price implies.

## Data (forward only, Polymarket US, all listed table-tennis series)
For every upcoming match: best bid and ask of the moneyline, polled every 30 min when the start is over 3 h
away, every 10 min from 3 h to 1 h, every 3 min inside the last hour, every minute inside the last 15 min
(where the touch size is read too), until the venue marks it live. Result from the venue's finished event.

## Definitions
- A usable quote: two-sided, 5c wide or tighter.
- Opening price O: mid of the first usable quote, taken at least 3 h before the scheduled start.
- Last pre-start quote L: the last usable quote taken while the match was not live and no more than 10 min
  before the first observation of it live. Scheduled start is not used as the anchor (matches slip).
- Opening favourite: the side with O above 0.52. Matches with O in [0.48, 0.52] are left out.
- Drift D: the favourite's mid at L minus its mid at O.

## Cells
- Against the favourite: D <= -0.08, <= -0.12 (primary), <= -0.20. Trade: buy the opening underdog at its
  ask in L, hold to settlement.
- Control, toward the favourite: D >= +0.08, >= +0.12, >= +0.20. Trade: buy the favourite at its ask in L.
- No drift (|D| < 0.03): calibration only, buy neither.
Return per share = result - ask - fee, fee 0.11 x p x (1 - p) as read on this venue (also shown at 0.05).
Also reported: result minus the mid-implied probability, and the share of entries where the touch held at
least 10 shares.

## Plain inverse, in play (the number the user asked to see)
For every entry the SDT-018 book makes, a shadow trade on the other side: buy the opposite side at its ask
on the entry tick, sell at its bid on the tick the SDT-018 position closes (or settle with it). Return per
dollar, clustered by match. No new rule is fitted; this is the mirror of a registered rule.

## Statistics
One observation per match. Mean return and t per cell, by league and by date half. Family: three drift
thresholds plus the plain inverse = 4 tests, one-sided Holm.

## Bars
- Pass (reported as an integrity warning first, an edge second): the primary cell has at least 100 matches,
  mean return > 0 with t >= 2 and Holm p < 0.05, positive in both date halves, positive in at least two
  leagues with 30 or more matches each, and the control cell does not show the same return.
- Plain inverse pass: at least 100 shadow trades in 60 matches, mean return > 0 with t >= 2 after Holm.
- Kill: mean return <= 0 at 100 matches (primary) or 100 shadow trades (inverse).
- Under those counts: INCONCLUSIVE.

## Known weaknesses
"Opening" is the first quote this recorder sees, not the venue's first listing. A pre-match move can be a
late withdrawal, an injury or a lineup correction rather than a fix. The same players recur daily, so
matches are not independent. Asks are for a few shares; the touch-size column says how few. Rule 9: any
pass here is suspect, and a second league is required.

## Prior
Primary 0.05. Plain inverse 0.02 (it pays the spread twice against a model with no visible bias, SDT-019).
