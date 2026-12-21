# SDT-010 Soccer between goals: FAIL

Registered 2026-12-21 (`prereg/SDT-010_soccer_state_holder.md`), run the same day. Harness:
`harness/soccer_state.py`.

**No cell passes.** Buying the outcome that wins if the score stays as it is (the one-goal leader, or the
draw when level) at 60, 70, 80 or 85 minutes and holding is not distinguishable from fair after the fee.
The draw cells are all positive and the opposite-side control is negative late on, which is a lead, not a
result.

## Population
1,484 matches with all three books, 2026-03-01 to 2026-12-19; 1,273 scored. Dropped: 207 with no single
ESPN match, 3 with no second-half stamp, 1 where the rebuilt goals did not equal the final score. No tape
walk was short.

## Judged cells (first taker BUY print in the 3 minutes after the checkpoint, held, net of own fee)

| State | Minute | n | Mean price | Win rate | Net c/share | t | Halves | Verdict |
|---|---|---|---|---|---|---|---|---|
| Leader by one | 60 | 462 | 0.699 | 0.701 | -0.46 | -0.2 | -2.27 / +1.18 | FAIL |
| Leader by one | 70 | 467 | 0.733 | 0.719 | -2.07 | -1.0 | -2.45 / -1.69 | FAIL |
| Leader by one | 80 | 468 | 0.789 | 0.795 | -0.03 | -0.0 | +0.61 / -0.73 | FAIL |
| Leader by one | 85 | 478 | 0.836 | 0.849 | +0.83 | +0.5 | +0.60 / +1.08 | FAIL |
| Level (draw) | 60 | 374 | 0.422 | 0.441 | +1.09 | +0.4 | -4.01 / +7.07 | FAIL |
| Level (draw) | 70 | 342 | 0.498 | 0.529 | +2.23 | +0.8 | -1.69 / +6.69 | FAIL |
| Level (draw) | 80 | 304 | 0.616 | 0.645 | +1.99 | +0.7 | -0.24 / +4.51 | FAIL |
| Level (draw) | 85 | 296 | 0.696 | 0.740 | +3.64 | +1.5 | +0.14 / +7.58 | FAIL |

Holm-adjusted p is 0.57 for the draw at 85 minutes and 1.0 elsewhere. Every cell met the minimum n.

## Controls and unjudged figures

| Cell | Opposite side (taker) | t | Maker version of the holder | t | US fee 0.0695 / 0.11 |
|---|---|---|---|---|---|
| lead1 60 | +1.33c (n 293) | +0.7 | +0.44c (n 357) | +0.2 | -1.05 / -1.82 |
| lead1 70 | -0.54c (n 238) | -0.3 | -1.74c (n 391) | -0.8 | -2.65 / -3.38 |
| lead1 80 | +1.07c (n 109) | +0.4 | +0.06c (n 423) | +0.0 | -0.55 / -1.18 |
| lead1 85 | +2.92c (n 47) | +0.6 | +2.87c (n 450) | +1.8 | +0.40 / -0.14 |
| tied 60 | -2.77c (n 374) | -1.2 | +2.04c (n 186) | +0.6 | +0.30 / -0.67 |
| tied 70 | -2.57c (n 342) | -1.1 | +6.33c (n 209) | +1.9 | +1.43 / +0.44 |
| tied 80 | -4.66c (n 296) | -2.1 | +3.98c (n 217) | +1.3 | +1.24 / +0.30 |
| tied 85 | -5.16c (n 291) | -2.6 | +6.14c (n 238) | +2.2 | +2.95 / +2.12 |

- Opposite side: the trailing team's Yes (leader cells) and the home team's Yes (level cells). It does not
  pay, so the method is not leaking. When level, the home side loses 4.7c at 80 minutes (t -2.1) and 5.2c at
  85 (t -2.6).
- Leading by two or more: -2.79c, +1.01c, -1.97c, +0.85c at the four checkpoints (n 199 to 33), all noise.
- Entry prints are small: median $9 to $20.
- One spot-checked loss shows a home side priced at 0.21 while 2-1 up at 60 minutes, which points to a
  wrong ESPN wallclock or a stale print in a thin book. Such rows add noise; they were not removed.

## The lead
Late in a level match the draw wins a little more often than its price (74.0% against 69.6% at 85 minutes)
and the home win is overpriced. Draw cells are positive at all four checkpoints and the first date half is
near zero, so this rests mostly on September to December. It was found here; it counts as nothing until it
is registered and run on matches this test did not read.
