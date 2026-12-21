# SDT-007 Tennis in play: does the price overshoot a Markov fair value? Forward paper record on Polymarket US

Registered 2026-12-21, before the recorder's first tick. Brief item 7, and the user's request of the same day
for a $50 paper book on live markets. Seen beforehand, as shape probes only: a dozen top-of-book quotes and
live score strings while learning the gateway's fields.

## Why this is now possible
The Polymarket US gateway publishes, keyless, each live tennis match's state to the point
(`gameState.score` such as `3-6, 1-1:15-30`, and `tennisState.servingTeamId`) next to its book. That is the
point-level stamped source item 7 lacked. It is forward only: nothing here is backfilled.

## Claim
After the score moves, the US price moves further than a fixed-skill Markov chain says it should, and comes
back. A taker who buys the side the model says is too cheap, after costs, earns a positive markout.

## Data
Every 15 s: all open events in the US tennis series (ITF men, ITF women; ATP, WTA and Challenger when
listed), their game state, and `/bbo` for each live match. UTR matches are recorded but never traded (their
deciding-set format is not confirmed). Table tennis is not touched (brief rule 9).

## Model (fixed here, no fitting after the fact)
`sportsbot/core/markov.py`, best of 3, tiebreak at 6-6 in every set. Serve-point probabilities are
(0.60 + d, 0.60 - d). d is solved once per match, at the anchor: the first tick with the match live, a
two-sided book no wider than 0.03 and a mid in [0.10, 0.90], so that the model equals the mid at that score.
d is then frozen. Fair value f at any later tick is the model at the current score and server.

## Paper rule (taker only; no resting orders, since US has no keyless tape)
- Fee: 0.11 x p x (1-p) per share, the venue's own `feeCoefficient` as read today on every market checked.
  The desk's constant is 0.0695; results are shown at both, decisions use 0.11.
- Enter long at the ask a when f - a - fee(a) >= 0.03; enter short (buy the other side at 1 - bid b) when
  b - f - fee(b) >= 0.03. Only if: at least one game has been completed since the anchor, the mid is in
  [0.08, 0.92], the spread is at most 0.03, and a second read 3 s later still shows that price or better.
- Stake $5 a position (whole shares), one position per match, at most $50 deployed. Re-entry after an exit
  is allowed under the same rule.
- Exit at the touch when the market pays at least the model (long: bid - fee(bid) >= f). Otherwise hold to
  settlement, which costs nothing.

## Statistics
1. Primary (uses every match, not only entries): once per completed game, regress the change in US mid
   over the next 5 minutes on (f - mid). Slope > 0 means the price moves toward the model. Clustered by match.
2. Per entry: CLV = US mid 5 minutes after entry, in the position's terms, minus price paid minus fee;
   and the settled return. Clustered by match.
3. The paper book's dollars, reported to the user. Not evidence: a few dozen bets settle nothing.

## Null
Slope <= 0 and CLV <= 0: the divergence is the market re-rating the players on what it has just seen, which
a fixed-skill chain cannot do.

## Bars
- Candidate (to Mandel): at least 100 entries in at least 40 matches, mean CLV > 0 with t >= 2, settled mean
  > 0, and slope > 0 with t >= 2.
- Kill: mean CLV <= 0 at 100 entries, or slope <= 0 with t <= -2 at 300 game observations.
- Under those counts: INCONCLUSIVE. The record only continues while a process is alive; a chat session
  sleeps, so a hosted recorder is needed to finish it.

## Known weaknesses, stated before the data
The anchor assumes the market was right at first sight. One base serve rate for all players is crude. The
venue's score feed is the one its market makers read, so the model never knows a point before the book.
A 15-second poll with a 3-second recheck is slower than the book.

## Prior
Mine: 0.05.
