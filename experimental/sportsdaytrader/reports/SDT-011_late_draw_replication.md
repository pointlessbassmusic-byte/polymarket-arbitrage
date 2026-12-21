# SDT-011 Late draw when level, replication: FAIL

Registered 2026-12-21 (`prereg/SDT-011_late_draw_replication.md`), run the same day with
`SS_WINDOW=2025-08-01,2026-03-01 SS_OUT=soccer_state_011 python3 harness/soccer_state.py`.

**The SDT-010 lead did not replicate; the sign reversed.** On 583 matches that SDT-010 never read, the draw
bought late in a level match loses.

## Population
Gamma lists three-book soccer moneylines for these six competitions only from 2025-12-04, so the window
holds 645 matches (2025-12-04 to 2026-02-28), 583 scored: 61 had no single ESPN match and 1 failed the
final-score check. No tape walk was short. The first data pull crashed on a cache-file race before any tape
was fetched; cache writes were made atomic and the pull restarted. No result was seen before the rerun.

## Judged cells (draw Yes when level; first print in the 3 minutes after the checkpoint, held)

| Minute | Style | n | Mean price | Win rate | Mean c/share | t | Halves | Verdict |
|---|---|---|---|---|---|---|---|---|
| 70 | taker | 165 | 0.528 | 0.509 | -1.85 | -0.5 | +1.45 / -4.96 | FAIL |
| 70 | maker (touch) | 93 | 0.501 | 0.484 | -1.75 | -0.3 | +4.86 / -6.73 | INCONCLUSIVE (n) |
| 80 | taker | 152 | 0.638 | 0.599 | -3.93 | -1.0 | -0.74 / -7.12 | FAIL |
| 80 | maker (touch) | 116 | 0.626 | 0.638 | +1.15 | +0.3 | +5.47 / -3.32 | INCONCLUSIVE (n) |
| 85 | taker | 151 | 0.720 | 0.656 | -6.45 | -1.7 | +2.77 / -15.07 | FAIL |
| 85 | maker (touch) | 130 | 0.692 | 0.638 | -5.31 | -1.3 | +3.34 / -13.69 | INCONCLUSIVE (n) |

Holm-adjusted p is 1.0 in all six. The three taker cells met the minimum n and fail; the three maker cells
are under 150 matches and are inconclusive by rule, with nothing positive in them worth a longer sample.

## Not judged
- Home Yes when level (SDT-010's control, which lost about 5c there): -0.57c, +0.29c, +4.67c at 70, 80, 85.
  It did not repeat either.
- 60-minute checkpoint: -0.21c (n 160).
- Pooled with SDT-010 (labelled pooled, not a verdict): taker +0.90c, +0.02c, +0.23c at 70, 80, 85
  (n 447 to 507, t under 0.5); maker +3.84c, +2.99c, +2.09c (t 0.9 to 1.4).
- Entry prints: median $8 to $12.

## Reading
Across 1,856 matches in two samples, the draw in a level match is priced about right from 60 minutes on.
SDT-010's positive draw cells and negative home-win control were sampling noise of the size the standard
errors said they could be (2.5c to 4c a cell).
