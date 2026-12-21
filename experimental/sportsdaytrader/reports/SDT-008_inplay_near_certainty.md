# SDT-008 In-play near-certainty: FAIL

Registered 2026-12-21 (`prereg/SDT-008_inplay_near_certainty.md`), run the same day. Harness:
`harness/near_certainty.py`.

**No cell passes.** Buying the side that first trades at 0.90 or more in play and holding to resolution is
close to fair after the fee. The best cell is soccer at 0.90-0.95 (+1.63c a share, t 2.5), which does not
survive the family of 20 (Holm p 0.14).

## Population
3,527 moneylines in 2,055 games (NBA 478 markets, NFL 210, NHL 631, soccer 2,208), start dates 2026-09-01 to
2026-12-19. No market dropped; every tape walk reached the start time. 21,104 first-touch entries (buy and
mirror).

## Judged cells (buy at the first taker BUY print in the band, hold; net of each market's own fee)

| Group | Band | n | Games | Mean price | Net c/share | t | Holm p | Losses | Loss rate | Implied | Halves |
|---|---|---|---|---|---|---|---|---|---|---|---|
| All | 0.90-0.95 | 3,423 | 1,944 | 0.910 | +0.86 | 1.7 | 0.80 | 266 | 7.8% | 9.0% | +1.35 / +0.32 |
| All | 0.95-0.97 | 3,159 | 1,850 | 0.954 | +0.61 | 1.6 | 0.96 | 120 | 3.8% | 4.6% | +1.14 / +0.02 |
| All | 0.97-0.99 | 3,144 | 1,879 | 0.974 | +0.29 | 1.0 | 1.00 | 70 | 2.2% | 2.6% | +0.54 / +0.00 |
| All | 0.99-0.995 | 2,643 | 1,747 | 0.990 | -0.23 | -1.0 | 1.00 | 30 | 1.1% | 1.0% | +0.11 / -0.59 |
| Soccer | 0.90-0.95 | 2,100 | 709 | 0.911 | +1.63 | 2.5 | 0.14 | 145 | 6.9% | 8.9% | +2.32 / +0.71 |
| Soccer | 0.95-0.97 | 2,002 | 720 | 0.954 | +0.70 | 1.4 | 1.00 | 74 | 3.7% | 4.6% | +1.54 / -0.38 |
| NBA | 0.95-0.97 | 476 | 464 | 0.951 | +1.35 | 1.7 | 0.86 | 16 | 3.4% | 4.9% | +0.26 / +1.98 |
| NBA | 0.97-0.99 | 462 | 456 | 0.971 | +0.82 | 1.3 | 1.00 | 9 | 1.9% | 2.9% | +1.03 / +0.69 |
| NFL | 0.90-0.95 | 226 | 204 | 0.908 | -1.21 | -0.7 | 1.00 | 22 | 9.7% | 9.2% | -2.19 / +0.20 |
| NHL | 0.90-0.95 | 588 | 563 | 0.911 | -0.85 | -0.7 | 1.00 | 55 | 9.4% | 8.9% | -0.67 / -1.02 |
| NHL | 0.99-0.995 | 429 | 426 | 0.991 | -0.53 | -0.9 | 1.00 | 6 | 1.4% | 0.9% | -0.54 / -0.52 |

The other nine cells lie between -0.7c and +0.6c with |t| under 1; all 20 are in
`data/near_certainty/summary.json` when the harness is rerun. Every cell met the minimum n, so none is
INCONCLUSIVE. Standard errors are clustered by game.

## What the table says
- Up to 0.99 the pooled loss rate sits a little under the implied rate (7.8% against 9.0%, 3.8% against 4.6%,
  2.2% against 2.6%). The sign is the favourite-longshot one, but each gap is within 1.7 standard errors and
  the second date half is at zero in three of four pooled bands.
- At 0.99 and above the band is slightly rich: 1.1% lost against 1.0% implied, -0.23c a share.
- NFL and NHL show nothing; the positive sign comes from soccer and the NBA.
- At the Polymarket US fee the pooled figures drop to +0.68c / +0.51c / +0.23c / -0.25c (coefficient 0.0695)
  and +0.35c / +0.33c / +0.12c / -0.29c (0.11). These are main-CLOB prints, not US books.
- Entry prints are small: median $17 to $50 a print.

## Controls
- Mirror (first taker SELL print in the band, scored as a short): -2.06c (t -3.9), -1.93c (t -4.8), -0.59c
  and -0.05c pooled. Buy and mirror do not both pay, so the method is not leaking in the obvious way.
- No entry is stamped inside the last 120 s before the final stamp (asserted in the harness).
- Losses spot-checked against scores: the first twelve are real comebacks, several in October pre-season NBA
  games where a side at 0.97 with an hour left went on to lose.

## Not judged
- Split by time to the final stamp (hindsight): pooled 0.90-0.95 entries more than 30 minutes out earn -0.56c,
  those under 10 minutes out +4.64c. A game that ends soon after the leader touches 0.90 is mostly a game the
  leader won, so this split cannot be traded as written.
- The mirror says whoever sells a 0.90-0.97 leader at the bid gives up about 2c a share. That makes a resting
  bid on the in-play leader the natural next question. It was found in this data, so it counts as nothing until
  it is registered and run on games this test did not read.

## For the desk
Holding an in-play leader to the end costs nothing on average below 0.99; selling it at the bid costs about 2c
a share. That supports hold over exit for a winning position (OVERLOOKED item 10) on the main CLOB.
