# daytrader forward record 3: the weak-close rule read at 15:50 (FWD-3)

Frozen 2026-12-22, before the first session it covers. Record only; no orders.

Same as FWD-1 in every respect except the clock: SPY, QQQ, IWM; sessions from 2026-12-22 with
all 39 regular 10-minute bars; at 15:50 New York time, range position = (open of the 15:50 bar -
low so far) / (high so far - low so far); below 0.30 with no open trade: enter. Primary entry the
open of the 15:50 bar (DT-32), secondary entry that session's close. Exit at the first later
close with full-day IBS above 0.5, five sessions at most. 2 bp. Reads as FWD-1: a consistency
check at 60 closed entries (fails only below -14 bp mean net) and the test at 250 (mean net > 0,
t >= 2 on the primary entry, secondary positive). This is the version recommended for a paper
arm; FWD-1 (15:30) continues unchanged beside it.

`python3 -m experimental.daytrader.forward3` rebuilds `out/forward3.json` from stored bars.

## Amendment 1, 2026-12-22 (before any row exists and before any read; after Mandel's review)

- **Role: primary.** By Mandel's decision this ledger is the primary forward test of the weak-close rule, because the 15:50 read is the version a paper arm would trade. FWD-1 and FWD-4 are descriptive companions.
- **Statistic.** The reads use the backtests' statistic: net returns averaged by entry day, with
  a Newey-West t (5 lags), compared unrounded. The per-trade t first written here overstated
  significance because the three funds often signal on the same day. The read points stay at 60
  and 250 closed trades; the 250 test is mean net > 0 with that t >= 2.
- **Append-only.** The ledger file holds event rows: one appended when an entry is first seen,
  one when its exit is first seen, each stamped with the time it was written. Stored rows are
  never rewritten. Every rebuild recomputes the trades from the bars, appends what is new, and
  reports under `mismatches_vs_bars` any stored row the bars no longer reproduce, leaving the
  stored row as it was. Code: `forward_common.py`.
