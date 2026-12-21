# daytrader program 6: ETF momentum into the last half hour (DT-8)

Pre-registered 2026-12-21, before any 30-minute bar was fetched.

## Idea and mechanism

Gao, Han, Li and Zhou (2018, "Market intraday momentum") report that the first half hour's return
of an index ETF (previous close to 10:00) predicts its last half hour's return (15:30 to the close).
The usual explanations are late-informed traders and end-of-day hedging: option dealers and
leveraged ETFs must trade in the direction of the day's move near the close, which predicts the
effect is strongest after large moves. The trade lasts 30 minutes, uses the most liquid ETFs, and
ends flat every day. It is unrelated to the weak-close, breakout, earnings-gap and day/night-sort
tests already run here. Mandel's registry has no test of it.

## Data

- Alpaca SIP 30-minute bars, 2016-01-04 to 2026-12-18, split-adjusted. Regular-session bars only
  (09:30 to 16:00 New York); sessions without all 13 bars (half days, halts) are dropped.
- Main universe: SPY, QQQ, IWM. Second universe: the nine sector SPDRs (XLB XLE XLF XLI XLK XLP
  XLU XLV XLY).
- Prices: P1000 = close of the 09:30 bar; P1530 = open of the 15:30 bar; close = close of the
  15:30 bar; previous close = close of the previous full session's 15:30 bar. Dividends are not
  added back (affects a signal's size on ex-dates by a few bp; not the trade's return).
- No survivorship issue: all twelve ETFs existed for the whole window.

## Rules

For ETF i on day d: r1 = ln(P1000 / prev close); r7 = ln(P1530 / prev close);
last = ln(close / P1530).
**DT-8a:** every day, at 15:30 take the direction of r1 (long if r1 > 0, short if r1 < 0), exit at
the close. Trade return = sign(r1) x last. Daily return = mean over the three ETFs.
**DT-8b:** only when |r7| >= 1%, at 15:30 take the direction of r7, exit at the close.
Trade return = sign(r7) x last. Daily return = mean over the ETFs that qualify that day.

## Costs and account

Entry is a marketable order at 15:30, exit is market-on-close. Cost **2 bp per round trip** for
SPY/QQQ/IWM (the figure registered in program 1; the measured 09:31 spread was 0.3 to 0.7 bp),
sensitivity 4 bp; **4 bp** for sector SPDRs. Short trades need a margin account or an inverse ETF,
so the long-signal days are reported separately and must pass on their own (check 5).
A day trade in a cash account uses settled cash once a day, which this rule respects.

## Claims (2 trials, Holm one-sided 0.05; cumulative daytrader N = 42)

Periods: in sample 2016-01-05..2021-12-31; **out of sample 2022-01-03..2026-12-18**.
Statistic for each: the OOS daily mean net of cost, NW t with 5 lags.
Pass (all), for each claim separately:
1. OOS net mean > 0 and Holm-adjusted p < 0.05;
2. in-sample net mean > 0;
3. OOS net mean > 0 on at least 2 of the 3 ETFs;
4. OOS net mean > 0 on the sector-SPDR basket at 4 bp (second universe);
5. OOS net mean > 0 on long-signal days alone;
6. OOS days >= 300 for DT-8a, >= 100 for DT-8b;
7. DSR at N = 42 >= 0.95 on the OOS daily net series.
Supported if all hold; not supported if the OOS net mean <= 0 or t < 1; else inconclusive.

Reported, not trials: gross means, the 4 bp case, by-year means, short-signal days, hit rate,
worst day, the regression slope of last on r1 and on r7, and the unconditional last-half-hour
return. Anything seen there is an observation to register separately, not a pass.
