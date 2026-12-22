# daytrader forward record 2: simulated paper accounts for the surviving rule (FWD-2)

Frozen 2026-12-22, before the first session it covers. Simulated: no orders are sent anywhere.
Real Alpaca paper orders can only be placed from the trading server, which Mandel runs (its
paper sleeve T-559 and shadow T-963 cover this rule); this session cannot reach the paper
trading endpoint. FWD-2 is the account-level companion to FWD-1's per-trade ledger.

## Books (both start with $10,000 on 2026-12-22)

- **Book A, 1x:** SPY, QQQ, IWM.
- **Book B, 2x:** SSO, QLD, UWM, entered and exited on the SPY, QQQ, IWM signals.

## Rule (same as FWD-1, with the entry a closing-auction order could get)

- Signal at 15:30 New York time: range position of SPY / QQQ / IWM below 0.30 (FWD-1's
  definition, from 30-minute bars; sessions with all 13 regular bars only).
- Entry: at that session's official close, one third of current equity per signal, if that slot
  is empty. Exit: at the first later official close where the index fund's full-day IBS (from its
  daily bar) is above 0.5, five sessions at most.
- Cost: 1 bp of traded value per side on Book A, 2 bp per side on Book B. Cash earns nothing.
  Fractional shares. Split-adjusted closes; dividends are not credited.

## What is reported

Equity, return since start, worst drawdown, number of trades and time invested for each book,
beside SPY bought and held from the same day. There is no separate pass bar: the test of the
rule is FWD-1's, at 60 and 250 closed entries. Book B exists because the 2016-2026 account
simulation showed the 2x version as the only one ahead of holding SPY; that simulation was
in-window, and this book is how it gets checked on new data. No parameter changes; a change
starts a new record.

`python3 -m experimental.daytrader.forward2` rebuilds `out/forward2.json` from stored bars.

## Amendment 1, 2026-12-22

FWD-2 is **descriptive only** and is labelled so in every report. It is rebuilt whole from stored
bars (an account curve, not a test) and promotes nothing.
