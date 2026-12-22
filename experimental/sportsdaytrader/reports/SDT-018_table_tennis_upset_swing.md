# SDT-018 result: FAIL (the paper profit disappears at prices a taker could get)

Run 2026-12-22, when the 100th underdog bet closed. `python3 harness/verdict_books.py` (headline, written before
the count was reached) and `python3 harness/tt_verdict.py` (integrity screen b, player cap, contrasts and the
fresh-book read, written after the headline had been printed). 157 closed trades in 110 matches, one day.

## Primary: underdog entries at 0.40 or less, return per dollar, clustered by match

| | paper price | first tick 30 s or more later | first order book newer than the signal |
|---|---|---|---|
| all | +0.319, t 3.00 (n 100, 79 matches) | **+0.033, t 0.36** (n 97, 76) | -0.114, t -1.44 (n 74, 56) |
| first half | +0.358, t 2.29 | +0.180, t 1.20 | |
| second half | +0.281, t 1.94 | -0.111, t -1.16 | |
| without flag a | +0.202, t 1.60 | +0.010, t 0.09 | -0.195, t -2.37 |
| without flag a or b | +0.123, t 1.00 | -0.070, t -0.72 | -0.223, t -2.70 |

The verdict reads the middle column. That was fixed in the registry at 08:39 UTC (seq 39), when the venue's
public quotes were found to be cached for up to 30 seconds. The bar was t of 2 or more, positive in both halves
and positive without flagged matches. It misses all three. The three bets that could not be re-priced cannot
change that. The kill bar (mean at or below zero) is not met on this column, though it would be on the last one.

At the paper price the bar would have been met. That is the stale-quote error, not an edge: the paper book
"bought" prices the market had already left.

## Contrasts (re-priced)
- H1, underdog minus favourite side: +0.118, t 1.08. Not shown.
- H2 (head-to-head) and H3 (share of points): cells of 26, 14 and 9 entries, under the 40 minimum. Inconclusive.
  H3 leans the wrong way: underdogs with half the points or more returned -0.39 (n 9).
- H4, lost the previous game minus others: -0.019, t -0.15. Not shown.

## Checks
- Most entries on one player: 5 of 100, inside the 20% cap.
- Flagged matches among those traded: 34 of 110 (28 by a price jump without a score change, 12 because a side
  quoted at 0.90 lost). Flag b depends on the result and removes some underdog wins by construction, so the
  "a or b" rows lean against the strategy.
- `verdict_books.py` applied flag a only; the registered screen has both. The verdict is the same either way.

## Limits
One day, 62 of 100 entries from one league. The fresh-book column starts at 08:39 UTC, so it misses the morning.
Fills are assumed in full; size at the touch was sometimes under one share. A faster private feed was not tested:
this says nothing about someone with quicker quotes than the public ones.

## What follows
No table-tennis money on this rule. The recorder keeps running because SDT-021 to SDT-025 read its ticks.
