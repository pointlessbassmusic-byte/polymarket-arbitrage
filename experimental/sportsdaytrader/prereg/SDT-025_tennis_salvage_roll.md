# SDT-025 Tennis in play: does money salvaged at a stop earn more when moved to a strong trade at once?

Registered 2026-12-22, before it has been computed. User's idea: money recovered from a losing position moves
immediately into a high-conviction trade, either one already in profit or a new one.

Standing rule noted: the brief says a loss response only reduces risk (no chasing). So the test moves only the
money actually recovered, never more, and judges the moved money by its own return. Beating zero matters, not
"offsetting" the loss.

## Rule
Positions: SDT-023's single entries with the S1 exit, always-filled model. When the half-price stop sells, the
proceeds are moved at once:
- W (winner): into the open position with the largest gain over the price paid at that moment, bought at its
  ask 30 s or more later, then following that position's own exit. No open winner: no trade.
- N (new): into the next new signal in another match within 15 min whose gap is 6c or more, S1 exit.
- W0 (control): the same purchase made in every open winner at the time of every normal entry elsewhere, to
  show whether adding to winners pays in general.

## Statistics
Return per dollar moved, one observation per stop. Family 2, one-sided Holm. Pass: 100 moves after this file,
mean > 0, t >= 2. Kill: mean <= 0 at 100. Otherwise INCONCLUSIVE. Matches already recorded are a first look.

## Exploratory, stated as such
SDT-024's gaps (3c, 6c, 10c) are also run on the recorded UTR matches, which the strategy does not trade
(deciding-set format unconfirmed), only to get more examples of large gaps.

## Prior
0.04.
