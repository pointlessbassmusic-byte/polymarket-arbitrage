# SDT-022 first look (development data, no verdict)

2026-12-22 08:59 UTC, 32 matches recorded before registration, prices 30 s or more after each signal, $0.50
stakes. `python3 harness/exit_rules.py [since_unix_time]`. Unsettled matches are valued at the last sell price;
a first run that dropped them (12 of 32, among them this morning's losers) showed every rule in profit, which
was a selection error.

| exit | limit fills: n, total, per $ | market fills: n, total, per $ | worst loss | drawdown (limit / market) |
|---|---|---|---|---|
| E0 current | 16, -0.64, -0.110 | 30, -0.28, -0.063 | -0.55 | 1.41 / 2.20 |
| E1 half stop | 19, -0.95, -0.131 | 34, -0.89, -0.091 | -0.43 | 1.60 / 2.95 |
| E2 10c stop | 22, -1.53, -0.176 | 46, -1.90, -0.103 | -0.55 | 1.91 / 3.11 |
| E3 blind-model stop | 28, -2.14, -0.165 | 43, -2.12, -0.123 | -0.55 | 2.14 / 3.10 |
| E4 30 min | 23, -1.10, -0.108 | 40, -1.52, -0.095 | -0.53 | 1.64 / 2.75 |
| E5 hold to end | 13, +0.46, +0.026 | 21, -0.42, -0.133 | -0.55 | 1.44 / 2.03 |

No exit meets the registered adoption bar (largest loss or drawdown down by a quarter, mean not more than 2c
worse). Stops shrink some losses but free the book to re-enter the same losing match, and pay spread and fee
again. No mean is distinguishable from zero on the upside. Exits do not repair entries that have no edge at
obtainable prices. The verdict is for matches recorded after registration.
