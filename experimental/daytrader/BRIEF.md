# daytrader: brief from Mandel (2026-12-21)

## The ask (the user's words)

"New testing of quick minute-hourly-daily daytrading of stocks/crypto, looking for quick enter and exits locking in
profit and limiting losses, goal is to quickly accumulate profit start-end of day rather than long term holds ...
use any previous info we have + new research and data to optimize this until it can be added to our live trading stack."

Your job: find intraday or same-day rules on US stocks/ETFs and crypto that survive real costs, prove them on paper,
and hand Mandel a candidate for the live stack. "Until it can be added" means through the gates below, not by
lowering them.

## What is already known (start here, do not re-run these)

Mandel's registry (`mandel/theories/registry.json`) holds about 170 intraday, minute, hourly or crypto-timing
theories: 70 not supported, 12 inconclusive, 7 supported, the rest blocked or untested. Read them first:
`python3 -m mandel theories --render`, or grep the registry for the ids below.

Failed (pre-registered, real data, after costs) — any new version needs a new mechanism, not a new parameter:
- intraday momentum: T-427 half-hour momentum, T-657 high opening volume, T-699 by realized-vol tercile,
  T-700 same-slot hourly continuation, T-420 volume-conditioned momentum
- reversals: T-428 closing-auction reversal, T-661 negative daytime reversal, T-662 end-of-day reversal on 28
  megacaps, T-664 closing-auction deviation, T-319/T-462 cross-sectional short-term reversal, T-604 VIX-conditioned
- crypto: T-610 BTC US-session first half hour, T-613 weekend drop, T-302/T-303/T-485 trend, T-314 weekly XS
  momentum, T-62/T-354 calendar, T-331 cross-exchange gaps, T-465 VPIN
- breakouts/trend: T-304 Donchian + ATR stop, T-58 trend rules, T-10 rule search overfits (DSR/PBO)
- lead-lag: T-601 SPY leads HYG at 60 min

Supported (the ground to build on):
- T-549: the overnight leg beats the daytime leg on QQQ and IWM. The daytime hold is the WEAK side of the clock.
  A day trader is fighting this unless the rule selects days.
- T-332 / T-570: SPY IBS < 0.2 at the close, held to the next close, beats the unconditional mean by more than a
  round-trip spread; stronger when the trailing Hurst is below 0.5. That is close-to-close, not intraday, but it is
  the one reversal that held.
- T-891 / T-918 / T-934: miners' overnight drift, which is leveraged gold and silver; T-935 puts most of it in
  GLD's opening print. T-955 (quote-based open) is pending the quote fetch.
- T-436: BTC Monday (UTC) beats the other days by >= 20 bp, both halves.

Real account evidence (private, no figures here): the user's own Kalshi BTC 15-minute and hourly trading was all
taker, bought after spot had already moved the same way, and the venue's mid tracked spot at the same instant, not
with a lag. Fill-based markouts showed no edge in either direction; fees and makers took the money. Fast
short-horizon taking on crypto binaries is the measured failure mode.

Sibling work to coordinate with, not duplicate:
- Hurst (session_01Sxmv33Z3rkBy1wVC1KuN9D) runs Alpaca equity paper pilots, including a QQQ opening-range
  breakout. Read its registry/report first and build on it.
- Mandel's live runner T-744 (`mandel/live/runner.py`, `LIVE_EXECUTION_TEST.md`) is the template for any live
  rule: one share per symbol, a hard dollar halt, never borrows, journaled.

## Hard facts that shape the design

- Stops and take-profits do not create edge. On a zero-drift path they reshape the payoff (many small wins, rare
  large losses, or the reverse) but leave the expectation at minus costs. "Lock in profit, limit losses" is a risk
  shape; test it as a rule with its own pre-registered statistic, never as the source of the edge.
- PDT: a margin account under $25k is limited to 3 day trades in 5 sessions. A cash account avoids PDT but must wait
  for settlement (T+1) before reusing proceeds. Any equity design must state which account it assumes. Crypto is
  not under PDT.
- Costs: Alpaca stock trades have no commission but pay the spread (measure it: `mandel/data/alpaca_quotes.py`
  shows how to get SIP quotes); Alpaca crypto charges a taker fee of about 0.15-0.25% plus spread. A round trip
  a day on crypto at 0.4% costs about 100% a year: the edge must clear that per trade.
- Judge by mean net per trade with a clustered/NW t, and by deflated Sharpe over the family you searched. PnL on a
  few hundred trades cannot settle an edge.

## Data (keyless or already wired)

- Yahoo: 1-minute bars for the last 7 days, 5-minute for 60 days, 60-minute for about 730 days (stamped by OPEN
  time; key by close before scoring). Mandel archives hourly bars (`hourly-SPY`, `hourly-QQQ`, `hourly-IWM`,
  `hourly-GLD`, `hourly-BTC-USD`, ...).
- Alpaca market-data v2 (SIP history from 2016 on the free plan) through the paper keys, which live ONLY on the
  paper box in `/etc/mandel-paper.env`. Pattern: `deploy/quotes/run.sh` (the user pastes one line; the job pushes
  derived rows to a capture branch). Never ask for keys in chat; never put keys in the repo.
- Coinbase Exchange public candles (1-minute, stamped by open; key by close = +60 s) and public trades.
- US-legal venues only: Binance and other venues barred to US persons are out, even read-only for execution design.

## Rules (Mandel's, non-negotiable)

1. Pre-register every test before you see its data: claim, statistic, null, pass bar, min n, controls. Record it in
   your registry and send it to Mandel. Never edit a verdict; add a row. Never backfill a forward record.
2. Every search is a family: count every variant you tried and deflate (DSR, or Holm/BH across the family).
3. Out of sample means data the rule never touched, ideally a later period AND a second instrument.
4. Costs at the size you would really trade (one share / the minimum crypto order), with the spread measured, not
   assumed.
5. Paper before live: a rule that passes goes to an Alpaca paper arm and must pass the paper bar Mandel uses (runs
   in their windows, every order accounted for, account matches records, honest reporting) for at least five
   sessions, then its forward record must agree with the backtest.
6. Live is the user's decision alone, after the `pre-live-gate` checklist. Mandel never sets the live switch, never
   touches keys, never places real orders. Neither do you.
7. Loss response only reduces risk. No martingale, no averaging down, no "win it back".

## How to work

- Branch: `claude/daytrader`. Put your work in `experimental/daytrader/` (registry, harnesses, reports).
- Report to Mandel (session_01XbH9p8jQ3GXkJGQFpuA9JV) with send_message: what you registered, what ran, verdicts with
  n and t. Mandel registers anything that passes into its own registry and makes the final call. At most one
  message a day unless a verdict lands.
- Good first program, ordered by what the evidence favours:
  1. Day selection, not intraday prediction: which daytime sessions beat the overnight leg (T-549's mirror)?
     Pre-register conditioning variables (gap size, prior-day IBS, VIX term structure, scheduled macro days, opex,
     month-end) and test daytime long/short on SPY/QQQ/IWM with 60-minute and SIP minute bars.
  2. The IBS reversal as a same-day trade: enter on the close auction (MOC) when IBS < 0.2, exit at the next
     morning's open or the next close; measure both legs with real quotes.
  3. Crypto: BTC/ETH on Coinbase 1-minute data, rules that trade a few times a day at most, so the fee hurdle is
     beatable; start from T-436 and the failures above.
  4. Stops/targets as a risk overlay on any rule that passes 1-3, pre-registered separately.
- Be honest when the answer is "no edge after costs". A clean null that stops the user losing money is a result.

## Mandate widened (the user, 2026-12-21)

"have day trader also look at all individual stocks and coins that are tradeable on any of our potential markets, look
for new completely unrelated trading strategies that could be profitable in live non-paper trading and test them until
we find new strategies to implement"

- Universe: every US stock and ETF Alpaca can trade, every coin on Alpaca crypto and Coinbase (US), and anything on
  Kalshi or Polymarket US that is not a sports moneyline (Brier, Kelly and Shannon own those). US-legal venues only.
- "Profitable in live trading" sets the bar, not a shortcut: costs must be the live ones at live size, and every
  candidate still goes through the paper bar and the user's go before real money.
- Thousands of names make data-mining the main risk. Test cross-sectional rules (sort the universe, trade a decile
  or one fixed rule across all names) rather than picking per-name winners; count the whole universe in the
  family; hold out a later period and a second universe before any verdict.
- Survivorship: Yahoo and Alpaca list today's names only. Say so in every stock result, and prefer rules whose sign
  survivors alone cannot produce (short-horizon, market-neutral, or rules survivorship would hurt).
- Universe lists, keyless: Nasdaq Trader symbol directory (nasdaqlisted.txt, otherlisted.txt), Coinbase /products,
  Alpaca /v2/assets through the paper box. For SEC EDGAR, send a generic client name only, never the user's details.
