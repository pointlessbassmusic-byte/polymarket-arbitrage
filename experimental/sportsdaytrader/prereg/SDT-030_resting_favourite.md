# SDT-030 Before the match: a resting buy order on the favourite, held to the end

Registered 2026-12-26, before any price of a match that started before 2026-11-22 was read and before the forward
recorder ran. User direction: find and paper trade new strategies.

## Where it comes from (development, not evidence)
Minute history of 9,414 tennis and 12,040 table-tennis matches, 2026-11-22 to 12-21 (the SDT-028/029 pull), about 230
variants looked at. Paying the ask, everything loses: favourites -0.8c (tennis) and -1.6c (table tennis), underdogs
-3.3c. A buy order at the favourite's bid 90 minutes before the start pays neither spread nor fee:
- if every order filled: tennis +1.3c and +2.0c in the two halves (n 3,665 and 3,025), table tennis +2.3c and +1.8c;
- if only orders the price fell to are filled: tennis -0.2c and +3.2c (n 876, 918), table tennis -0.5c and -2.1c.
The truth lies between the two and depends on who trades against the order. That is what this test measures.

## Claim
A resting order at the favourite's bid, placed 90 minutes before the scheduled start and withdrawn at the start, earns
more than zero per share on the orders that fill.

## Order
At the first book 80 to 90 minutes before the scheduled start: favourite = side with the higher ask, spread at most 5c,
bid 0.50 to 0.95. Price = its bid. 10 shares. Never repriced. Withdrawn at the scheduled start. No fee, no rebate counted.

## Arm 1, history (unread)
Matches that started 2026-10-23 to 2026-11-21. Per sport: (a) every order filled, (b) only orders where the
favourite's ask falls to the order price before the start. Also B = result minus last pre-start mid, favourites, all.
- A sport stays alive if (a) has n >= 1,000, mean > 0 and t >= 2 (one-sided Holm over the two sports).
- Kill for a sport: (a) mean <= 0. Otherwise INCONCLUSIVE. (b) is reported as the worst case.

## Arm 2, forward paper book (`harness/rest_paper.py`)
Current books every minute with traded shares and dollars. Queue model: shares ahead = size shown at our price when
the order is placed; it falls when the size shown there falls below it. Between two books, shares sold into the bid =
traded shares x (ask - average trade price) / (ask - bid) of the earlier book, held between 0 and all. The order
fills, in part if need be, by what exceeds the shares ahead, or in full when the other side's price crosses it.
Statistic: per filled order, C = last pre-start mid minus order price, and the settled return. Results of single
matches are too noisy (43c each), so the edge is judged as mean C + B, B from arm 1.
- Pass per sport: 200 filled orders, mean C + B > 0 with t >= 2 (errors of both combined), both date halves positive,
  and mean settled return > 0. Kill: mean C + B <= 0 at 200. Read once.
A pass needs both arms. Equal shares, one order a match; no order is ever sent anywhere.

## Known weaknesses
The queue model guesses which side traded; a real order adds size and may be seen. Orders ahead of us that were hidden
in the 30 s cache are missed. The favourite bias is small and may be a feature of one season. Table tennis: rule 9.

## Prior
0.12.
