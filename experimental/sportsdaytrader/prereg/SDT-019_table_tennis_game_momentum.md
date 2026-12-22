# SDT-019 Table tennis: does the winner of one game win the next more often than chance?

Registered 2026-12-22, before the results file is read for this purpose. User request of the same day to
build out table tennis alongside the SDT-018 forward record. This test needs no prices, so it can be run
now on the 30-day results history (12,608 finished matches, seven leagues, pulled for SDT-018's tags).

## What I had seen
The count of matches by final games score in three leagues over 24 hours; one finished event's fields; the
per-league row counts of the pull. No game-by-game sequence has been tabulated.

## Why it matters
SDT-018 buys a player after the score moves against them, on a model in which every point has the same win
chance. If games carry momentum (the last game's winner is likelier to win the next than constant skill
allows), that model overvalues the player who just lost a game and the fade is pointed the wrong way. If
games reverse, the fade is pointed the right way. Either answer changes how SDT-018's result should be read.

## Statistic (needs no skill estimate)
Under constant skill and independent games, the games of a match are exchangeable. So:
- T1: among matches at one game all after two games, the game-3 winner is the game-2 winner with
  probability exactly 0.5.
- T2: among matches at two games all after four games, the game-5 winner is the game-4 winner with
  probability exactly 0.5.
Report the share and a two-sided binomial test for each, pooled and by league. Each match is one observation.

## Null
Both shares equal 0.5.

## Bars
- Momentum: a pooled share above 0.5 with two-sided Holm p < 0.05 (family of 2) and the same sign in at
  least 3 of the 4 largest leagues.
- Reversal: the same below 0.5.
- Neither: FAIL (no departure found). Report the 95% interval so the size ruled out is clear.
- Minimum n: 1,000 matches in each test, else INCONCLUSIVE.

## Limits
A departure is about game results, not prices: it says which way the model errs, not that the market makes
the same error. Fixed matches, if any, are in the sample and could produce either pattern (rule 9). The
same players appear many times; the binomial error is therefore somewhat too small.

## Prior
Momentum 0.25; reversal 0.10; neither 0.65.
