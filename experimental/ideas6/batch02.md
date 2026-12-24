# Batch 2: twin share classes (registered 2026-12-24, before any price is fetched and before batch 1 is scored)

Why. Two classes of one company have the same business behind them and differ only in votes, liquidity or listing. The gap between them
moves on order flow and should close. A small account needs no short sale: it can own whichever class is cheap. Registry check: no
theory on twin classes (T-322 and T-323 are statistical pairs).
Data. Alpaca daily bars, adjustment=all, 2016-01 to 2026-11-30, for the 41 pairs in pairs.py. A pair is used while both have bars and each
has a 60-session median daily dollar volume >= $1,000,000. Bars after a gap of more than 15 sessions are dropped. A holding period
in which either class moves more than 40% against the other in a day is dropped and counted.
x = ln(adjusted close of class 1 / class 2). z = (x - mean of the prior W sessions) / their standard deviation.
Costs. Each class's own median quoted spread at 15:50, as in batch 1. Holding the pair long-short pays both spreads a round trip.
The long-only switch compares owning the cheap class with owning half of each; entering and leaving it is charged half of both
spreads a round trip (half the holding is switched).
Statistic. Each period: average over the active pairs of the signed gap return (cheap minus dear), in bp; t over periods. Periods do not
overlap: the calendar is cut in blocks of the holding length.

2.1 Five sessions: |z| >= 1, W = 60. Signal at the close of t, enter the close of t+1, exit the close of t+6.
2.2 Ten sessions: |z| >= 2, W = 60. Enter t+1, exit t+11.
2.3 Twenty sessions: |z| >= 1, W = 252. Enter t+1, exit t+21.
    For each: A 2021-2026 gross, B 2016-2020 gross, C the long-only switch, all years, net.
2.4 One-day gaps: the classes' returns on day t differ by >= 1%. Buy the laggard and sell the leader at the open of t+1, exit at that close.
    A 2021-2026 gross; B 2016-2020 gross; C long-only switch net, all years. t over days.
Reported: the number of active pairs, results without the largest pair contribution, and cost share. No short borrow cost is modelled in A or B.

## WITHDRAWN (2026-12-24, before any price was fetched)
The registry check above was wrong. Mandel's T-470 (dual-class-share-spread, not_supported) tested nearly this rule: ten pairs, 640
trades, 60-session z, 2014-2026, net losses in most pairs at 5 bp a leg. More pairs and other windows would be a second try at a failed
idea. No test of this batch is scored or counted. The check had searched the wrong words; later checks search for the asset itself
and its synonyms.
