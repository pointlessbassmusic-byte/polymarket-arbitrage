# SDT-025 first look, and 6c / 10c gaps on more matches (development data, no verdict)

2026-12-22. `python3 harness/salvage_roll.py [since]`. S1 exit, one entry a match, $0.50, prices 30 s or later.

Salvage roll, 22 positions, 5 stops: $0.93 recovered of $2.50 staked. Into an open winner: 2 moves, +0.166 per
$, +$0.07 in all. Into a new 6c+ signal within 15 min: none existed. Control, adding to any open winner: n 6,
-0.199 per $.

| gap | tour, limit | tour, always filled | UTR (exploratory), limit | UTR, always filled |
|---|---|---|---|---|
| 3c | n 15, -0.19 | n 22, -0.03 | n 30, -1.17 | n 36, -5.44 |
| 6c | n 4, +0.29 | n 8, -0.00 | n 13, -0.51 | n 21, +1.89 |
| 10c | n 1 | n 1 | n 6, +0.34 | n 13, -0.07 |

Every positive 6c or 10c cell turns negative without its best trade, and the price 5 min later is below the
price paid in every 6c and 10c cell (-0.2c to -17c). No gap shows an edge.
