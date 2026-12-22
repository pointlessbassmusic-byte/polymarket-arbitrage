# SDT-022 Tennis in play: does a different exit fix "quick profits, held losers"?

Registered 2026-12-22, before any alternative exit has been computed. User request: fix the exit rule.

## What I had seen
24 closed trades of the $50 book (14 up, 10 down), the three large losses of this morning, and that the
paper profit vanishes at prices 30 s later. The stops below were suggested by those losses, so the recorded
matches are a development look, not evidence.

## Entries (same for every exit)
SDT-017 as amended, replayed on the SDT-007 recorder's ticks, all matches. Fill at the first two-sided tick
30 s or more after the signal (public quotes are cached for 30 s): "limit" fills only if that price is no
worse than the signal price; "market" always fills. $0.50 stakes, fee 0.11 x p x (1 - p), 120 s cooldown.

## Exits (each also ends at settlement; all fill at the first two-sided tick 30 s or more after the trigger)
- E0 current: sell when the market pays the model.
- E1 half stop: E0, or the sell price falls to half the price paid or less.
- E2 ten-cent stop: E0, or the sell price falls 10c or more below the price paid.
- E3 blind-model stop: E0, or the model stands 15c or more above the sell price (the market knows something
  the score does not show).
- E4 time limit: E0, or 30 minutes.
- E5 no early profit: hold to settlement.

## Reading
A fair price cannot be beaten by an exit: a stop limits the size of a loss but pays the spread and fee once
more, so it should lower risk, not raise the mean. An exit is adopted for the paper variant if it cuts the
largest loss or the worst drawdown by a quarter or more without lowering the mean return per dollar by more
than 2c. "Fixed" in the sense of profitable is a separate claim: mean > 0 with t >= 2 on 100 entries in 40
matches recorded after this file, one-sided Holm over the 6 exits. Otherwise INCONCLUSIVE.

## Prior
That some exit lowers risk as defined: 0.6. That any exit is profitable: 0.04.
