# Fifty-idea program (started 2026-12-15, the user's request: 50 ideas, 5 an hour for 10 hours)

Rules fixed before the first idea is scored:
1. Each batch of 5 is written to `batchNN.md` and committed before its scorer runs. Ideas are checked against
   the registry for duplicates and against the measured non-members first.
2. Each test states its statistic, its own bar and a one-sided p-value.
3. Program-level control: an idea is recommended for adoption only if it passes its own bar AND survives
   Benjamini-Hochberg at q = 0.10 across every p-value in the program so far (P6's book gate included). The
   table in `results.json` is recomputed after every batch; an earlier "survives" can turn into "does not
   survive" as more tests are added.
4. Data: on disk (mandel/archive/data, the Kalshi central-bank cache, CB_STUDY_ROWS) or keyless public reads.
   Research and paper only.
5. A result is never edited. A correction is a new row naming the old one.
