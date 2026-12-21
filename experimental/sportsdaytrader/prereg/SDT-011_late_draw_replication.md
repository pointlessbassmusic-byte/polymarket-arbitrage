# SDT-011 Late draw when level: replication of the SDT-010 lead on matches it did not read

Registered 2026-12-21, before any listing, tape or clock of the test population was read. SDT-010 found, in
matches from 2026-03-01 on, that the draw bought late in a level match was positive at every checkpoint
(+3.64c at 85 minutes, t 1.5) and that the home win was overpriced (-5.16c, t -2.6). Neither was a pass. This
test asks whether it repeats.

## Claim
In a level match at 70, 80 or 85 minutes, the draw is underpriced: bought and held to resolution it earns
more than the price paid (plus the fee for a taker).

## Venue and data
Same sources, matching and drop rules as SDT-010 (`harness/soccer_state.py`). Population: the same six
competitions, `gameStartTime` in [2025-08-01, 2026-03-01). None of these matches has been read by any test.
If fewer than 300 matches can be scored (listing, three books, tape and ESPN clock all present), the verdict
is BLOCKED and the test becomes a forward record from 2026-12-20, registered as a new row.

## Definitions
Exactly SDT-010's: checkpoint from the second-half start stamp; level at the checkpoint; entry is the first
print of the draw book's Yes token in [T, T + 180 s) at 0.05 to 0.97 with no goal stamped in
[T - 120 s, print time]; hold to resolution.
- Taker: first taker BUY print, return payout - q - fee.
- Maker (touch): first taker SELL print, long at that price, return payout - q, no fee. This assumes the
  maker owned the bid that was hit.

## Family and statistic
3 checkpoints (70, 80, 85) x 2 styles = 6 cells. Mean return in cents per share, standard error clustered
by match, one-sided Holm over the 6.

## Null
Mean return <= 0.

## Pass bar (per cell)
n >= 150 matches, mean > 0, Holm-adjusted p < 0.05, same sign in both date halves. Under the minimum n:
INCONCLUSIVE. A maker cell that passes while its taker twin is negative is reported as a queue-position
artefact, not a pass. A pass is a candidate for a forward paper record on Polymarket US draw books.

## Also reported, not judged
- The home team's Yes token under the same taker rule (SDT-010's control); the claim predicts it loses.
- Pooled with SDT-010's sample, labelled as pooled and not used for the verdict.
- The 60-minute checkpoint; entry print sizes; the return at the Polymarket US fee coefficients.

## Controls and leak checks
As SDT-010: payout from the resolution only, final-score check on the rebuilt goals, five losses
spot-checked against the score.

## Prior
Mine: 0.10 that any cell passes. SDT-010's draw cells were all positive but none beyond t 1.5, the first date
half was near zero, and the SDT-008 mirror hint died on replication in SDT-009. The standard error at n 300
is about 2.6c, so only an edge near 6c or more can clear the bar here.
