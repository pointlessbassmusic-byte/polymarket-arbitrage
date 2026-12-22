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
