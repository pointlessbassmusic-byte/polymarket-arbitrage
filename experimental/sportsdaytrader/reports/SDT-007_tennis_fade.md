# SDT-007 result: FAIL (kill bar met, mean five-minute CLV <= 0 at 100 entries)

Run 2026-12-23 at 05:53 UTC with `python3 harness/verdict_books.py`, a script committed before the count was reached.
First 100 entries, 64 matches, 2026-12-21 to 2026-12-23 05:40 UTC. Fills are re-priced at the first two-sided tick 30 s
or more after the signal, as registry seq 39 requires. Fee 0.11 decides (seq 48); 0.0695 is shown beside it.

| re-priced, clustered by match | n | fee 0.11 | t | fee 0.0695 | t |
|---|---|---|---|---|---|
| **CLV: US mid 5 min after entry, less price and fee** | 98 | **-1.32c** | **-1.12** | -0.55c | -0.47 |
| settled return a share, held to the end | 93 | +7.52c | +1.91 | +8.29c | +2.10 |

| other registered reads | value | t |
|---|---|---|
| slope of the next 5 min on (model - mid), 1,341 games in 88 matches | +0.157 | +2.57 |
| CLV at the paper price (not used, stale quotes), fee 0.11 | +0.34c | +0.30 |

The candidate bar needed CLV > 0 with t >= 2, settled mean > 0 and slope > 0 with t >= 2. The kill bar was CLV <= 0 at
100 entries. It is met at both fees.

## Reading
- The price does move toward the model: the slope is positive. It moves about 16% of the gap in five minutes. Before
  any fee the entries gained 0.78c (t 0.67), which is less than a taker fee.
- Not shown in advance, exploratory: the second 50 entries did worse than the first (-2.44c against -0.20c at 0.11),
  and entries below 50c did no better than entries above (-1.36c against -1.28c).
- Settled returns point the other way, +7.5c a share. They did not decide the test, and the t is 1.91 at the deciding
  fee. If it is real it belongs to holding to the end, not to this book's early exits. Two registered tests already
  read that on current prices: the SDT-026 tennis arm (held-to-settlement read) and SDT-027. No new test is opened.

## Limits
Two entries have no tick in the five-minute window. The settled read has 93 of 100 entries: the rest were unsettled or
had no usable re-price. It can move when they settle; the verdict cannot. One and a half days of low-tier events.
Re-pricing uses a tick that may itself be up to 30 s old.

## What follows
The recorder keeps running because its ticks feed SDT-017, SDT-021 and SDT-027. The $50 book gets no further reading.
No live money on this rule.
