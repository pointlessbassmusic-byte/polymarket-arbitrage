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
