# daytrader forward record 1: the weak-close rule read at 15:30 (FWD-1)

Frozen 2026-12-22, before the first session it covers. Record only: no orders are placed, by
this script or by anything it calls. It reads market data and writes a ledger.

## Rule (frozen; DT-17 exit with the DT-20a entry)

- Symbols: SPY, QQQ, IWM. Sessions from 2026-12-22 on with all 13 regular 30-minute bars
  (half days are skipped for entries and for exits).
- At 15:30 New York time compute range position = (open of the 15:30 bar - low so far) /
  (high so far - low so far) over the bars from 09:30 to 15:00.
- If it is below 0.30 and the symbol has no open trade: enter.
  - **Primary entry**: the open of the 15:30 bar (what DT-20a tested).
  - **Secondary entry**: that session's close (what a closing-auction order would get).
- Exit at the first later session close whose full-day IBS is above 0.5, at most five sessions.
- Cost 2 bp per round trip. Returns are log returns in bp; no dividends are added.

## Reads (fixed now)

- **At 60 closed entries (consistency check):** report mean net, t, hit rate. The backtest mean
  is +16.7 bp with a per-trade standard deviation near 120 bp, so 60 entries cannot confirm
  anything: the standard error is about 15 bp. The check fails only if the mean net is below
  -14 bp (more than two standard errors under the backtest).
- **At 250 closed entries (the test):** supported if mean net > 0 with t >= 2 on the primary
  entry and the secondary entry is also positive. About 140 entries a year are expected, so this
  takes under two years.
- No parameter changes. Any change starts a new record with a new id.

## How it is kept

`python3 -m experimental.daytrader.forward1` rebuilds the whole ledger from Alpaca's stored
30-minute bars for every session since 2026-12-22 and writes `out/forward1.json`. Because the
bars are historical and the rule is frozen in git before the first session, the ledger can be
rebuilt on any later day with the same result; it does not depend on a job running at 15:30.
The ledger holds dates, range positions and returns in bp, not price rows. Mandel's T-963 is a
separate live 15:45 snapshot of the same rule; the two should agree and are compared at reads.

## Amendment 1, 2026-12-22 (before any row exists and before any read; after Mandel's review)

- **Role: descriptive companion.** By Mandel's decision FWD-3 (the 15:50 read) is the primary forward test of the weak-close rule. FWD-1 continues beside it and cannot by itself promote anything.
- **Statistic.** The reads use the backtests' statistic: net returns averaged by entry day, with
  a Newey-West t (5 lags), compared unrounded. The per-trade t first written here overstated
  significance because the three funds often signal on the same day. The read points stay at 60
  and 250 closed trades; the 250 test is mean net > 0 with that t >= 2.
- **Append-only.** The ledger file holds event rows: one appended when an entry is first seen,
  one when its exit is first seen, each stamped with the time it was written. Stored rows are
  never rewritten. Every rebuild recomputes the trades from the bars, appends what is new, and
  reports under `mismatches_vs_bars` any stored row the bars no longer reproduce, leaving the
  stored row as it was. Code: `forward_common.py`.
