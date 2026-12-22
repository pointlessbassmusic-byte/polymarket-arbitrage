# SDT-023 Tennis in play: leave for good, switch sides, or let winners run

Registered 2026-12-22, before any of these has been computed. User request: other exit structures that limit
losses, move to the profitable side, or leave the trade altogether.

## What I had seen
SDT-022's first look on the same 32 matches: stops made results worse, partly by re-entering the same match.
These structures answer that, so the recorded matches are again a development look (now 12 exits tried on
them), not evidence.

## Entries
SDT-022's, but only the first filled entry of each match: one entry a match, no re-entry. Every structure
therefore exits exactly the same positions. Fill models "limit" and "market", $0.50, fee 0.11 x p x (1 - p),
every fill at the first two-sided tick 30 s or more after its trigger.

## Structures
- S0 current exit (market pays the model), once a match.
- S1 out for good: S0, or sell when the price falls to half the price paid.
- S2 out for good, tight: S0, or sell when the price falls 10c below the price paid.
- S3 switch: S2, and on the 10c stop also buy the other player for $0.50 at that ask, held to the end.
- S4 trailing stop: no model exit; sell when the price is 10c below its best since entry.
- S5 bank half: sell half when the price is 10c or more above the price paid, hold the rest to the end; two
  $0.25 halves, treated as divisible.
- S6 hold to the end.
The switch leg of S3 is also shown alone: it is the pure test of "the market is right and we are wrong".

## Reading
Same adoption bar as SDT-022 against S0. Profitable means mean > 0, t >= 2 on 100 entries in matches recorded
after this file, one-sided Holm over 7. Otherwise INCONCLUSIVE.

## Prior
Some structure lowers risk: 0.7. Any is profitable: 0.04. In a binary market, switching equals selling and
then placing a new bet at a fair price: it cannot recover the first loss, only add a second bet.
