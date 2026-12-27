# Ideas program 7: what analysts knew at the time (started 2026-12-27)

Six programs mostly searched prices. This one adds a new input: analysts' earnings forecasts as they stood each week since October 2017, the Zacks rank of the
same dates, reported earnings against forecasts since 2016, and the earnings calendar since 2020.
Source: DoltHub post-no-preference/earnings, public table export, CC BY-SA 4.0 ("post-no-preference via DoltHub"). 7,150 symbols, about 2,700 of which stopped
reporting before mid-2025 (takeovers and failures are in). The tables stay out of the repository for size; derived results are committed.
It unblocks Mandel's T-338 (drift after earnings) and T-396 (forecast revisions), both blocked for lack of this kind of data.
Rules: program 6's rules (three-part bar: A t >= 2, B and C t >= 1 in the stated direction; part C is the long side alone, net; samples end 2026-11-30; Alpaca data
not committed; paper research only, no orders). BH q 0.10 inside the program and jointly with programs 1-6.
Leak rules: a snapshot is used only from the session AFTER its date; entry is one more session later. A fresh check on other names or dates follows any pass.
