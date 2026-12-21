# SDT-012 Sportsbook close against the pre-game price: INCONCLUSIVE by rule, and the trade barely exists

Registered 2026-12-21 (`prereg/SDT-012_sportsbook_close_vs_pregame.md`), run the same day. Harness:
`harness/book_line.py`.

**Every judged cell is under the minimum n, because the gap the rule needs almost never opens.** In the last
ten minutes before the start, Polymarket's price sits within 1c of the de-vigged DraftKings close on average.
A gap of 2c or more after the fee appeared 17 times in 4,239 priced outcomes.

## Population
1,890 games with a closing moneyline for every outcome (2026-09-01 to 2026-12-19); dropped: 58 two-way games
with no close line, 47 with no ESPN match, 60 soccer matches with no ESPN match. No tape walk was short.
4,239 outcomes had a taker BUY print in the last 10 minutes (median 41 s before the start).

## Calibration on those 4,239 outcomes

| Price | Brier | Log loss |
|---|---|---|
| Polymarket last pre-game BUY print | 0.2055 | 0.5972 |
| DraftKings close, de-vigged | 0.2056 | 0.5977 |

Mean absolute gap between the two: 0.96c.

## Judged cells (buy when book probability - price - fee >= threshold; hold)

| Group | Threshold | n | Return c/share | Verdict |
|---|---|---|---|---|
| All | 2c | 17 | -4.06 (se 10.2) | INCONCLUSIVE (n) |
| All | 4c | 2 | +5.18 | INCONCLUSIVE (n) |
| NBA | 2c | 6 | +2.79 | INCONCLUSIVE (n) |
| NBA | 4c | 0 | | INCONCLUSIVE (n) |
| NHL | 2c | 0 | | INCONCLUSIVE (n) |
| NHL | 4c | 0 | | INCONCLUSIVE (n) |
| Soccer | 2c | 2 | -16.06 | INCONCLUSIVE (n) |
| Soccer | 4c | 1 | -25.94 | INCONCLUSIVE (n) |

The minimum was 200 entries in 150 games. At 17 entries in 3.5 months no window of history would reach it.

## Not judged
- Reverse control (outcomes at least 2c dearer than the book after the fee, bought anyway): -1.63c pooled
  (n 1,372, t -1.3), about the fee. As predicted, nothing odd.
- Opening line used the same way (buy what the open says is 2c cheap): -4.53c pooled (n 860, t -3.1). The
  close moved away from the open for a reason, and Polymarket had followed the close.
- Entry prints: median $4 to $20.

## Reading
At the start, the main CLOB and a major sportsbook agree to within a cent and are equally well calibrated.
There is no pre-game gap to trade at the close. What this cannot say is whether Polymarket lags the book by
minutes or hours when the line moves earlier in the day; that needs line and book snapshots recorded
forward (ESPN's scoreboard carries current odds for upcoming games, keyless).
