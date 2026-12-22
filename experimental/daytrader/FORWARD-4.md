# daytrader forward record 4: the fully executable rule, entry and exit at 15:50 (FWD-4)

Frozen 2026-12-22, before the first session it covers. Record only; no orders.

SPY, QQQ, IWM; sessions from 2026-12-22 with all 39 regular 10-minute bars. At 15:50 New York
time, range position = (open of the 15:50 bar - low so far) / (high so far - low so far).
Enter at the open of the 15:50 bar when it is below 0.30 and no trade is open. Exit at the open
of the 15:50 bar of the first later session whose range position is above 0.5, or of the fifth
session. 2 bp per round trip. This is DT-34, the version a paper arm can execute exactly.

Reads as FWD-1: a consistency check at 60 closed entries (fails only if mean net is below
-14 bp) and the test at 250 (mean net > 0 with t >= 2). No parameter changes.

`python3 -m experimental.daytrader.forward4` rebuilds `out/forward4.json` from stored bars.

## Amendment 1, 2026-12-22 (before any row exists and before any read; after Mandel's review)

- **Role: descriptive companion** unless Mandel rules otherwise. FWD-3 is the primary forward test; this ledger records the fully executable variant (DT-34) beside it and cannot by itself promote anything.
- **Statistic.** The reads use the backtests' statistic: net returns averaged by entry day, with
  a Newey-West t (5 lags), compared unrounded. The per-trade t first written here overstated
  significance because the three funds often signal on the same day. The read points stay at 60
  and 250 closed trades; the 250 test is mean net > 0 with that t >= 2.
- **Append-only.** The ledger file holds event rows: one appended when an entry is first seen,
  one when its exit is first seen, each stamped with the time it was written. Stored rows are
  never rewritten. Every rebuild recomputes the trades from the bars, appends what is new, and
  reports under `mismatches_vs_bars` any stored row the bars no longer reproduce, leaving the
  stored row as it was. Code: `forward_common.py`.
