# daytrader program 1: day selection for the daytime leg, and the crypto Monday hurdle

Pre-registered 2026-12-21, before any data for these tests was fetched or read by this session.
The registry rows are in `registry.json` (ids DT-1a..DT-1f, DT-3a). The commit that adds this file
comes before the commit that adds any harness output. Verdicts are added as new rows in
`results.jsonl`; this file and the registered claims are not edited after data is read.

## Why this program

The brief's evidence says intraday prediction (momentum, reversal, breakout, lead-lag, crypto
session timing) has failed about 70 times in Mandel's registry, and the daytime hold on QQQ/IWM is
the weak side of the clock (T-549). A same-day trader can still win if it picks *which* sessions to
hold, from information known before the open. So the first question is day selection, not
minute-level prediction. Stops and targets are left out on purpose: they shape the payoff, not its
mean (program 4 adds them only to a rule that passes here).

Not repeated here: the QQQ opening-range breakout (Hurst's `orb-qqq-pilot`, alive on paper; its
forward record will be read, not re-tested); EMA crosses on 15/30-minute ETF bars (Hurst's
`daytrade-stocks`, inconclusive, gross edge -4 to +8 bp); the gap fade (T-333, not supported);
FOMC/CPI/NFP close-to-close (T-215, T-341, T-343, not supported); every rule listed as failed in
BRIEF.md.

## Account and costs assumed

- Equity: a **cash account** (no PDT limit). Buy at the open, sell at the close of the same session;
  the sale settles T+1, so the next session's buy uses settled funds (no good-faith violation).
  One share per symbol, as in T-744.
- Cost model for the backtest: **2 bp per round trip** per ETF (SPY/QQQ/IWM quoted spreads at the
  open and close are about 0.2-0.5 bp; the rest covers opening-print versus market-on-open fill
  slippage). Sensitivity at **4 bp**, reported, not a trial. Before any paper arm, the open and close
  spreads and the fill-versus-print gap are measured from SIP quotes (`mandel/data/alpaca_quotes.py`
  pattern, run on the paper box); the verdict is re-scored at the measured cost.
- Crypto: Alpaca crypto fees at the lowest tier are 15 bp maker / 25 bp taker per side.
  Primary cost **30 bp round trip** (limit orders filled as maker), sensitivity **50 bp** (taker).

## DT-1: which daytime sessions to hold (SPY, QQQ, IWM)

Data: Yahoo daily bars from Mandel's archive (`daily-history-{SPY,QQQ,IWM}`), official open and
close, unadjusted (open-to-close needs no dividend adjustment: ex-dates fall in the overnight leg).
Window: 2001-04-09 (full decimalisation) to the last archived session. VIX/VIX3M closes from
`cboe-VIX-history` and `cboe-VIX3M-history` (VIX3M from 2009-09, so DT-1b starts there). FOMC
decision days from `fomc-meetings` (scheduled only). CPI release days from `macro-release-cpi`;
Employment Situation days from the `realtime_start` dates of `alfred-UNRATE`.

Return on day d for an ETF: r = close_d / open_d - 1. Basket return on d: the mean of the ETFs
with a bar that day (one number per date, so no cross-ETF clustering in the t).

Each condition uses only information known before the open of day d. The rule is always **long
from the open to the close on signal days, flat otherwise** (no shorts: cash account).

| id | signal on day d | prior / mechanism |
|----|-----------------|-------------------|
| DT-1a | IBS of the same ETF on d-1 < 0.2 (IBS = (C-L)/(H-L)) | T-332's reversal; asks how much of it is in the next day's daytime leg |
| DT-1b | VIX close / VIX3M close on d-1 >= 1.0 (backwardation) | stress days: fear premium unwinds during the session |
| DT-1c | scheduled FOMC decision day | statement at 14:00 ET falls inside the session; close-to-close failed (T-215) but the daytime leg was never isolated |
| DT-1d | CPI or Employment Situation release day (08:30 ET, before the open) | the news is in the opening print; uncertainty resolved before entry |
| DT-1e | monthly options-expiration week (Mon-Fri of the week holding the third Friday) | opex-week effect (Stivers and Sun) |
| DT-1f | turn of month: trading days -1 to +3 around month end | T-345 sleeve's turn-of-month; asks whether it accrues in the daytime |

Disclosed contamination: T-332's notes already report SPY's next-open-to-close after IBS < 0.2 as
+7.5 bp (2000-2026), and T-570 used QQQ/IWM IBS close-to-close. DT-1a is therefore not a clean
discovery; it can pass only through the same bars as the others, and it is read as a decomposition
of a known effect.

**Statistic (each of DT-1a..f):** the mean basket return on signal days, net of 2 bp, with a
Newey-West t (5 lags) over the signal-date series.

**Pass bar (all must hold):**
1. Net mean > 0 and its one-sided p survives Holm at family alpha 0.05 over the 7 program trials
   (DT-1a..f and DT-3a).
2. Net mean > 0 in both halves of the window (split at the median signal date).
3. Net mean > 0 on at least 2 of the 3 ETFs individually.
4. Gross signal-day mean exceeds the gross non-signal-day mean of the same basket (Welch t > 0).
5. At least 150 signal dates.

Verdict: **supported** if all five hold; **not supported** if the net mean <= 0 or its t < 1;
**inconclusive** otherwise. Reported but not trials: per-ETF numbers, the 4 bp sensitivity, the
same days' overnight leg, the complement's daytime mean, the post-2017 sub-period, hit rate,
worst day, and DSR at N = 7.

Harness check (not a trial): a placebo signal of 20% of dates drawn with seed 20261221 must come out
not supported; if it passes, the harness is wrong and no verdict is issued.

## DT-3a: ETH Monday as a same-day crypto trade

T-436 found BTC's Monday (UTC) beats the other days by >= 20 bp over 2014-2026. That window is
spent, so the new test is the second instrument, ETH, and the question a day trader needs answered:
does the Monday hold clear the fee?

Data: Coinbase Exchange public daily candles (granularity 86400, UTC days), ETH-USD from its
Coinbase listing (2016-05) to the last complete day. Rule: buy at Monday 00:00 UTC, sell at
Tuesday 00:00 UTC (day return = close / open - 1 of the Monday candle).

**Statistic:** mean Monday return net of 30 bp, with a plain t (Monday returns are a week apart).
**Pass bar (all):** Holm as in DT-1; net mean > 0 in both halves; Monday gross mean exceeds the
other six days' gross mean (Welch t > 0); n >= 300 Mondays. Verdicts as in DT-1.
Reported, not trials: BTC's Monday net of 30 bp and 50 bp (the known in-sample effect, as a cost
check), ETH at 50 bp, and both halves.

## What happens after

- Anything supported goes to Mandel as a candidate, then to a measured-cost re-score, then to an
  Alpaca paper arm (at least five sessions under Mandel's paper bar) before any live discussion.
  Live is the user's decision alone, after the pre-live-gate checklist.
- Program 2 (IBS at MOC to the next open vs next close with real quotes) and program 4 (stop and
  target overlays) are registered separately, later, and only on top of a passing rule.
- A null here is a result: it says the user's day-trading time is better spent elsewhere.

## Addendum 2026-12-21 (after program 1 ran): DT-2

Program 1's verdicts are in `results.jsonl` (none supported). A diagnostic of DT-1a, looked at
after the run and not pre-registered, split the IBS signal by how many of SPY/QQQ/IWM closed weak:
when all three had IBS < 0.2 the next daytime basket return was +21.5 bp gross (715 days, t 4.24);
with one or two it was about zero. This is a post-hoc finding. Its 3 cells raise the family to
N = 10.

DT-2 (registry row) tests it on instruments program 1 never used, the nine original sector SPDRs,
at a 4 bp round trip and a stricter bar (NW t >= 2.5, DSR at N = 10 >= 0.95, both halves and
post-2017 positive, >= 6 of 9 sectors positive, n >= 300). Even a pass is a weak replication,
because sectors move with the index. Only a forward paper record can settle it.
