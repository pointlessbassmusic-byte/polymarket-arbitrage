# SDT-015 Pre-game drift: FAIL

Registered 2026-12-21 (`prereg/SDT-015_pregame_drift.md`), run the same day. Harness:
`harness/pregame_drift.py`.

**Neither direction pays.** A move made between a day out and six hours out says nothing about where the
price goes next: the slope of the later move on the earlier one is 0.011 (t 0.2, n 896). Both the momentum
and the fade trade lose about the fee and half the spread.

## Population
1,319 NBA, NFL and NHL moneylines, 2026-09-01 to 2026-12-19; no tape walk short. 907 had at least 3 prints
in both measuring windows. A drift of 2c or more occurred in 310 (34%), 4c or more in 110 (12%).

## Judged cells (entry five hours before the start; closing-line value net of the entry fee)

| Direction | Drift | n | Value c/share | t | Gross | Halves | Hold to end | Verdict |
|---|---|---|---|---|---|---|---|---|
| Momentum | 2c+ | 291 | -1.60 | -7.2 | -0.66 | -1.76 / -1.46 | -1.71 (t -0.6) | FAIL |
| Momentum | 4c+ | 102 | -1.67 | -3.5 | -0.78 | -1.98 / -1.29 | -4.19 | INCONCLUSIVE (n) |
| Fade | 2c+ | 294 | -1.17 | -5.2 | -0.23 | -0.58 / -1.69 | -0.73 (t -0.3) | FAIL |
| Fade | 4c+ | 102 | -0.93 | -1.9 | -0.03 | -0.22 / -1.84 | +4.10 | INCONCLUSIVE (n) |

Holm-adjusted p is 1.0 in all four. One game is one trade, so n equals games.

## Not judged
- By sport the picture is the same: NBA momentum -1.72c (n 208), NHL momentum -1.34c (n 73), NBA fade
  -0.88c, NHL fade -1.87c.
- Before the fee the trades are -0.66c (momentum) and -0.23c (fade): what is left is the half spread paid
  at entry.
- Two games had a close-window median more than 15c from the six-hour price (possible wrong start time);
  they are in the sample.
- Entry prints: median $10.

## Reading
Six hours before the start the main-CLOB price already contains whatever the previous day's move knew.
There is no daily-window drift to follow or fade in NBA, NFL or NHL moneylines.
