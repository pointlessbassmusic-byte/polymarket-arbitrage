# SDT-024 Tennis in play: does a bigger gap at entry survive obtainable prices?

Registered 2026-12-22, before any gap other than 3c has been computed. Follows SDT-022 and SDT-023, which
showed exits cannot repair the entries.

## Seen before
All results of SDT-022 and SDT-023 at the 3c gap on the 32 recorded matches. Those matches are a development
look here too.

## Claim
A larger gap between model and price at the signal leaves an edge after the price has 30 s to move.

## Rule
SDT-023's entry (one a match) and its S1 exit (sell when the market pays the model, or at half the price
paid; never re-enter), with the entry gap set to 3c (control), 6c and 10c net of fee. Added cell R: 3c at the
signal and still 3c or more at the fill tick, using that tick's own model value, bought at that tick's price
(what a bot reading a fresh book would do). Fill models as before; R is always filled when its test holds.

## Statistics
Closing-line value: mid 5 minutes after the fill, in the position's terms, minus price paid minus fee; and
net return per $0.50 position. One observation a match. Family 3 (6c, 10c, R), one-sided Holm.
Pass: 100 entries in matches recorded after this file, mean return > 0 with t >= 2 and mean CLV > 0.
Kill: mean CLV <= 0 at 100 entries. Otherwise INCONCLUSIVE.

## Prior
0.05. A large gap is as likely to mean the model is missing something (an injury) as a bargain.
