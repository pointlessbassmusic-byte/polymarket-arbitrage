# SDT-013 Intermission drift: FAIL

Registered 2026-12-21 (`prereg/SDT-013_intermission_drift.md`), run the same day. Harness:
`harness/break_drift.py`.

**No cell passes, and the trade is rare.** Fading a price move made during halftime or an intermission loses
1.33c a share at 5 minutes in the one cell with enough trades; the other seven cells are under the minimum n.

## Population
3,294 moneylines in 1,946 games matched to ESPN break stamps (233 markets dropped: 227 no ESPN match, 6 no
break stamps). Only 1,044 breaks had two prints at each edge and a starting price between 0.10 and 0.90:
books are quiet in the break. A drift of 1c or more with a taker BUY print in the first minute after the
restart happened 248 times, about one game in eight.

## Judged cells (buy the side that fell; markout at +5 min net of the entry fee, no exit cost)

| Group | Drift | n | Games | Markout c/share | t | Gross | Halves | Hold to end | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| All | 1c+ | 248 | 238 | -1.33 | -2.2 | -0.49 | -0.91 / -1.77 | +1.71 (t 0.6) | FAIL |
| All | 2c+ | 56 | 54 | -1.47 | -1.0 | -0.58 | -2.12 / -0.76 | -8.11 | INCONCLUSIVE (n) |
| NBA | 1c+ | 107 | 107 | -1.72 | -1.9 | -0.95 | +0.61 / -3.12 | -1.75 | INCONCLUSIVE (n) |
| NBA | 2c+ | 31 | 31 | -3.08 | -2.0 | -2.28 | -1.17 / -4.86 | -4.92 | INCONCLUSIVE (n) |
| NHL | 1c+ | 14 | 14 | -3.23 | -1.0 | -2.19 | -6.45 / -0.01 | -6.01 | INCONCLUSIVE (n) |
| NHL | 2c+ | 7 | 7 | -6.03 | -1.0 | -4.94 | -9.15 / -1.87 | -33.95 | INCONCLUSIVE (n) |
| Soccer | 1c+ | 103 | 93 | -0.33 | -0.4 | +0.65 | -1.12 / +0.86 | +3.95 | INCONCLUSIVE (n) |
| Soccer | 2c+ | 15 | 13 | +3.81 | 1.5 | +4.90 | -1.10 / +9.43 | -3.92 | INCONCLUSIVE (n) |

Holm-adjusted p is 0.56 for soccer 2c+ (15 trades) and 1.0 elsewhere.

## Not judged
- Momentum twin (buy the side that rose): -0.79c pooled at 1c+ (n 233, t -1.3), +0.13c NBA, -1.94c soccer.
  Neither direction pays; the fee and the spread take both.
- Before the fee the pooled fade is -0.49c: the break move does not revert even gross.

## Reading
A move during the break is not noise that comes back. With about 1,000 measurable breaks in 3.5 months and a
fee near 1.2c at even money, there is no minutes-scale trade here, and a longer sample would not change the
pooled sign.
