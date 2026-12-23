# SDT-017 result: FAIL (kill bar met, mean five-minute CLV <= 0 at 100 entries); no contrast found

Run 2026-12-23 at 08:01 UTC with `python3 harness/micro_verdict.py`. The script was written after the 100th entry but
committed before it was first run; none of these statistics had been computed for this book. First 100 entries, 67
matches, 2026-12-22 04:30 to 2026-12-23 07:55 UTC. Fills are re-priced at the first two-sided tick 30 s or more after
the signal (seq 39). Fee 0.11 decides (seq 49).

| per dollar staked, re-priced, clustered by match | n | fee 0.11 | t | fee 0.0695 | t |
|---|---|---|---|---|---|
| **CLV: US mid 5 min after entry, less price and fee** | 99 | **-0.043** | **-1.28** | -0.023 | -0.68 |
| settled return, held to the end | 81 | +0.168 | +1.23 | +0.191 | +1.36 |

| contrast in CLV (fee 0.11) | difference | t | Holm p | cells, entries |
|---|---|---|---|---|
| H1 underdog (35c or less) against the rest | -0.055 | -0.82 | 1.00 | 38 / 61 |
| H2 behind in the set against level or ahead | +0.084 | +1.40 | 0.41 | 63 / 36 |
| H3 first set against second | -0.013 | -0.15 | 1.00 | 69 / 25 |
| H4 lost the last two games against not | +0.001 | +0.02 | 1.00 | 43 / 56 |

## Reading
- The rule fails for the same reason as SDT-007, whose signals it shares: the price does not come back by more than cost.
  The two verdicts are not independent evidence.
- Underdogs did no better than other entries, by point estimate worse. Being behind is the best cell and is still
  consistent with chance. Several cells miss the 40-entry floor, so those contrasts could not have counted anyway.
- Held to the end the entries are again positive and again not significant (t 1.23). 19 entries had not settled or
  had no result when this was run. SDT-026 (tennis, held read) and SDT-027 already test holding on current prices.

## What follows
The $10 book gets no further reading. No live money on this rule or on an underdog version of it.
