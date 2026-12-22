# daytrader program 31: reading the weak-close signal at 15:50 (DT-32)

Written 2026-12-22, before any 10-minute bar was fetched.

## Why

Building the simulated paper books showed that deciding at 15:30 and filling at the close is a
weaker trade than buying at 15:30 (2022 on: +12.9 bp against +16.7 bp; 2026 alone -1.6 against
+7.9). The close-signal version is the strongest but cannot be traded exactly, since the signal
is only known at the close. The practical question for a paper arm: how late can the signal be
read and still be filled, and does a 15:50 read with an immediate order keep the effect?

## Test

Alpaca SIP 10-minute bars, SPY, QQQ, IWM, 2016-01-04 to 2026-12-18, split-adjusted, regular
sessions with all 39 bars. At 15:50: range position = (open of the 15:50 bar - low so far) /
(high so far - low so far). Buy at the open of the 15:50 bar when it is below 0.30 and no trade
is open; sell at the first later close with full-day IBS above 0.5, five sessions at most. 2 bp.
In sample to 2021, out of sample 2022 on.

**Claim DT-32 (one trial):** OOS net mean > 0 with NW t >= 2, in-sample net mean > 0, positive on
2 of 3 ETFs and at 4 bp. Reported beside it on the same bars: buy at 15:30, buy the close on the
15:50 signal, and buy the close on the close signal, with the share of 15:50 signals still below
0.30 at the close. Trial count rises by 1 to 1,211. Refinement on years already used.
