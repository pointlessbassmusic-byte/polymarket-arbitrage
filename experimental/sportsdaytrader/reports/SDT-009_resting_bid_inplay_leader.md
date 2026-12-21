# SDT-009 Resting bid on the in-play leader: FAIL

Registered 2026-12-21 (`prereg/SDT-009_resting_bid_inplay_leader.md`), run the same day. Harness:
`harness/resting_bid.py`.

**No cell passes, and the SDT-008 hint did not replicate.** On 1,651 games that SDT-008 never read, a bid
that is hit at 0.90 or more earns nothing if every touch is a fill, and loses 2c to 3c a share under the
honest fill rule (the price has to trade through the bid).

## Population
3,087 moneylines in 1,651 games, start dates 2026-03-01 to 2026-08-31 (NBA 429 markets, NHL 455, NFL 49,
soccer 2,154). 110 markets dropped before the tape was read (101 no final stamp, 9 short game). Every tape
walk reached the start time.

## Judged cells (all sports pooled; long at the bid, held to resolution, no fee)

| Band | Fill rule | n | Games | Mean c/share | t | Loss rate | Implied | Halves | Verdict |
|---|---|---|---|---|---|---|---|---|---|
| 0.90-0.95 | touch | 2,535 | 1,493 | +0.64 | 1.1 | 8.0% | 8.7% | +1.49 / +0.02 | FAIL |
| 0.90-0.95 | through | 903 | 704 | -2.13 | -2.0 | 10.7% | 8.7% | -0.28 / -3.60 | FAIL |
| 0.95-0.97 | touch | 1,990 | 1,367 | +0.03 | 0.1 | 4.6% | 4.6% | +0.78 / -0.55 | FAIL |
| 0.95-0.97 | through | 664 | 565 | -2.35 | -2.3 | 6.9% | 4.6% | -1.70 / -2.90 | FAIL |
| 0.97-0.99 | touch | 2,072 | 1,391 | +0.23 | 0.6 | 2.4% | 2.6% | +1.00 / -0.37 | FAIL |
| 0.97-0.99 | through | 647 | 560 | -2.69 | -2.9 | 5.4% | 2.7% | -0.61 / -4.49 | FAIL |
| 0.99-0.995 | touch | 2,034 | 1,401 | +0.11 | 0.5 | 0.8% | 0.9% | +0.08 / +0.12 | FAIL |
| 0.99-0.995 | through | 665 | 591 | -0.42 | -0.9 | 1.4% | 0.9% | -0.33 / -0.49 | FAIL |

Holm-adjusted p is 1.0 in every cell. All cells met the minimum n.

## What it says
- SDT-008's mirror (the seller gives up about 2c) was +2.06c for the bidder in that sample and is +0.64c
  here, t 1.1. It was one number in a large table and it shrank on fresh games.
- A bid that the price trades through is the fill a real maker gets most often, and it loses at every band:
  the hit is information, not noise.
- Taker twin on this population (SDT-008's rule): +0.14c, -0.95c, -0.66c, -0.53c by band. SDT-008's small
  positive sign for buyers did not replicate either; the band is fair to slightly rich.
- Fill prints are small: median $5 to $15.

## Not judged
By sport, NHL is positive under the touch rule in all four bands (+2.96c t 2.6, +1.78c, +1.38c t 2.2, +0.40c)
and at 0.90-0.95 under the through rule (+3.67c, n 141, t 2.0). Soccer is negative under the through rule
(-3.6c to -4.4c, t -2.4 to -3.1). These are 32 unjudged sub-cells; SDT-008's NHL buy cells were flat to
negative, so the NHL sign is not consistent across the two samples.

## For the desk
Near-certainty in play is priced about right on the main CLOB from both sides. Neither paying the ask nor
resting a bid at 0.90+ is a strategy. Holding a late leader is still better than selling it at the bid only
in the sense that it avoids the spread.
