# SDT-016 Head-to-head underdog: INCONCLUSIVE on n, pointing the wrong way

Registered 2026-12-21 (`prereg/SDT-016_h2h_underdog.md`), run the same day. Harness: `harness/h2h.py`. The
line came from the user through Mandel.

**All three judged cells are under 100 games, so the verdict is INCONCLUSIVE by rule. What is there points
against the claim:** underdogs that had won at least half of the season's earlier meetings won 22.1% of the
time at a mean price of 25.4%, the same shortfall as every other underdog.

## Population
1,916 NBA and NHL games matched to ESPN (77 unmatched), 2026-03-01 to 2026-12-19, no tape walk short. 655
had an underdog with a taker BUY print at 0.03 to 0.35 in the last ten minutes before the start (the other
1,261 had no side that cheap, or no print). Season history: 1,745 NBA and 1,978 NHL completed regular-season
and play-off games from 2025-10-01.

## Judged cells (class H: 2+ earlier meetings this season, won at least half)

| Group | n | Mean price | Win rate | Return c/share | t | Halves | Verdict |
|---|---|---|---|---|---|---|---|
| NBA | 71 | 0.236 | 0.211 | -2.83 | -0.6 | -2.52 / -6.94 | INCONCLUSIVE (n) |
| NHL | 24 | 0.308 | 0.250 | -6.14 | -0.7 | -3.23 / -14.88 | INCONCLUSIVE (n) |
| Pooled | 95 | 0.254 | 0.221 | -3.67 | -0.9 | -2.67 / -11.27 | INCONCLUSIVE (n) |

## Controls (not judged)

| Class, pooled | n | Mean price | Win rate | Return c/share | t |
|---|---|---|---|---|---|
| L: 2+ meetings, won under half | 130 | 0.208 | 0.154 | -5.69 | -1.8 |
| N: no earlier meeting | 255 | 0.264 | 0.224 | -4.78 | -1.8 |
| One earlier meeting | 175 | 0.229 | 0.234 | +0.04 | 0.0 |
| All underdogs at 0.35 or less | 655 | 0.242 | 0.212 | -3.51 | -2.2 |
| H with a play-off meeting in the history | 17 | 0.270 | 0.176 | -9.94 | -1.1 |

## Reading
- H, L and N all sit 3 to 5 points under their price. The head-to-head record separates nothing: the gap is
  the ordinary underdog shortfall, not a history effect.
- Underdogs at 0.35 or less as a whole lose 3.51c a share after the fee (n 655, t -2.2), of which the fee is
  about 0.9c. That is the usual longshot bias; it says the cheap side is, if anything, dear.
- Reaching 100 class-H games would need only a few more weeks, but the sign and the controls give no reason
  to expect a different answer.
- Tennis, the user's own example, was not tested: no settled tennis prices are held.
