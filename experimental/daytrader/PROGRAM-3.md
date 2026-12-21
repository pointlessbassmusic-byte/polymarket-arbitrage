# daytrader program 3: stocks in play, a 5-minute opening-range breakout across the whole US market (runs T-670)

Pre-registered 2026-12-21, before any bar for this test was fetched. This runs **Mandel's T-670 as
registered** (claim, statistic, pass bar unchanged). This file adds only the implementation
details T-670 leaves open, written down now. It is the market-wide version Hurst's `orb-qqq-pilot`
pointed to as the next step ("the relative-volume (stocks in play) version, where the published edge
lives"). Hurst's plain QQQ ORB is the comparison arm and is not re-tested.

Why now: T-670 was blocked on multi-year, market-wide minute bars. Alpaca SIP data (2016 on) is
now readable from this cloud environment through the proxy. The keys are injected by the proxy and
are never read, logged or stored here.

## The rule (T-670, verbatim terms)

Each session from 2020-08-03 to the last complete session (2024-01-02 onward is out of sample):
- Universe filter, from data through the prior close: price (prior close) > $5, 14-session mean
  daily share volume >= 1,000,000, ATR14 > $0.50. Common stocks and ETFs both count (Alpaca trades
  both); leveraged/inverse ETPs are kept, as in T-670's wording.
- Relative volume RV = volume of the 09:30-09:35 bar / the mean of the same bar over the trailing
  14 sessions (needs >= 10 of 14 present). Candidates: RV >= 1.0. Take the up to 20 names with the
  highest RV.
- Direction: the first 5-minute bar's close versus its open. Up = long, down = short, equal = skip.
- Entry: a stop order at the first bar's high (long) or low (short), live from 09:35. It fills at
  the stop plus 1 tick ($0.01) in the trade's direction, or at the 1-minute bar's open if that bar
  gaps through the stop. If it never triggers, there is no trade.
- Stop loss: 10% of ATR14 from the entry fill. It fills at the stop minus 1 tick, or at the bar's
  open if that bar gaps through. A 1-minute bar that touches both entry and stop after entry counts
  as stopped.
- Exit: the official close (Alpaca daily bar close) if not stopped.
- R = (exit - entry) x side / (0.1 x ATR14). Sizing (1% risk, capped at 25% of equity per name, no
  leverage) does not change mean R. It is used only for the daily-return series behind the Sharpe.

## Costs (live, at small size)

On top of the 1-tick slippage at each stop: half the quoted spread at entry and at a stop exit, and
the SEC Section 31 fee on sales (sells and short entries) at the rate in force each date (about
$27.80 per $1M in 2024). The half-spread is **measured**, not assumed. NBBO quotes are fetched for
a seeded random sample of 2,000 trades (seed 20261221) at their entry minute. Each trade is charged
the median half-spread in bp of its price-by-volume bucket (price terciles x ADV terciles, from the
sample). The close exit is a MOC order and pays no half-spread. Shorts need borrow: easy-to-borrow
status is not available historically, so short trades are also reported separately, and a
long-only result is reported.

## Universe and survivorship (stated in every result)

Symbols are today's Nasdaq Trader lists (nasdaqlisted, otherlisted), plus every old symbol in
Alpaca's corporate-actions feed from 2016 on (mergers, name changes, and removals where the feed
has them). This adds back names that were acquired or renamed. It does **not** fully add back
bankruptcies and other delistings. T-670's control applies: "delisted names must be included, else
the verdict is capped at inconclusive". This run includes some of them, so a pass can be recorded
only as **inconclusive (survivorship-capped)**, and the report says how many acquired or renamed
names were added. The rule's mechanism (both sides, held under a day) is one survivorship cannot
produce on its own; that is noted but does not lift the cap.

## Statistic and pass bar (T-670)

Mean net R per trade and the daily Sharpe; excess over a random-direction benchmark (1,000 books
that take the same names and entry times with a coin-flip side, seed 20261221). DSR over 24 cells
as registered: only the one registered rule is run, and the DSR is computed at N = 24. A
cumulative daytrader count is reported too (N = 13 + 24 = 37). PBO by CSCV needs a grid, so it is
reported as not applicable (single rule). Pass: out-of-sample (2024-01 on) mean net R > 0 with
bootstrap p < 0.05 (stationary block bootstrap of daily R, 5-day blocks), excess over random
direction > 0, DSR >= 0.95, min n 2,000 trades. Verdict as T-670, subject to the survivorship cap.

Reported, not trials: 2020-08..2023-12 (in sample) and 2016-2020-07 (before T-670's window; the
paper's sample, so not held out from its authors); long-only and short-only; mean net bp per trade;
cost sensitivity at 2x the measured half-spread; the share of trades stopped, held to close, or
never triggered.

## After

A pass (even a capped one) does not go live. It would go to Mandel, then to an Alpaca paper arm.
That arm needs an equity account above $25k or a cash account (PDT), and real short borrow. The
user decides live after the pre-live gate. A fail retires the published stocks-in-play claim for
this desk.
