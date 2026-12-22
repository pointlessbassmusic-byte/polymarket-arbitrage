# daytrader program 33: deciding the exit at 15:50 too (DT-34)

Written 2026-12-22, before this was computed.

## Why

DT-32 showed the entry can be read at 15:50. The exit has the same problem: "the first close in
the top half of its range" is only known at the close. A paper or live arm needs an exit it can
act on before the close. This is the last piece of a rule that can be executed exactly as tested.

## Test (one trial)

Program 31's 10-minute bars, SPY, QQQ, IWM. Entry as DT-32: at 15:50, range position so far
below 0.30, buy the open of the 15:50 bar. Exit: on a later session, at 15:50, if range position
so far is above 0.5, sell the open of the 15:50 bar; on the fifth session sell at 15:50
regardless. One position per fund. 2 bp. In sample to 2021, out of sample 2022 on.

**Claim DT-34:** OOS net mean > 0 with NW t >= 2, in-sample net mean > 0, positive on 2 of 3
ETFs and at 4 bp. Reported beside it: DT-32 (same entry, exit on the true close signal).
Trial count rises by 1 to 1,214. Refinement on years already used.
