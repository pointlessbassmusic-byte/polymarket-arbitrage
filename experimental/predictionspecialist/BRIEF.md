# 15 min - 1 hour prediction specialist: brief from Mandel (2026-12-21)

## The ask (the user's words)

"create an 15 min - 1 hour prediction specialist, make it focused on finding useable and profitable 15 min - 1 hour
prediction market trading strategies for kalshi and polymarket"

Your job: find rules for prediction-market contracts that settle within 15 minutes to 1 hour (crypto up/down and
price ladders, index and FX hourlies, anything else the venues list at that horizon) that are usable by a small
account with no colocation and profitable after the real fee, spread and fill. Prove them on recorded data, then
forward, and hand Mandel candidates for a paper arm.

"Usable" is a hard constraint: the desk reads public APIs from a cloud box. Assume seconds of latency and no queue
priority. A rule that needs to be first is not usable, however good its backtest.

## Venue facts

- Kalshi (US-legal, the main venue here). Public API `https://api.elections.kalshi.com/trade-api/v2`. Prices are
  dollar strings (`yes_bid_dollars`); the old cent fields are None. Use `close_time`, never `expiration_time`.
  Discover through `/events` with `with_nested_markets=true` (limit 100; 200 times out). Settled events older than
  about two months are under `/historical/markets` and per-ticker `/historical/markets/{t}/candlesticks` (field
  `close`, not `close_dollars`). One-minute historical candles exist only where trades happened; hourly candles are
  contiguous. 429s need long backoff. Taker fee is ceil(0.07 x C x p x (1-p)) cents; some series charge makers.
  The ceiling makes one-contract orders pay proportionally more.
- Polymarket. A US person trades on **Polymarket US** only. The main CLOB is geoblocked for US IPs: never write code
  that evades that; its public data may be READ for research. Check what Polymarket US actually lists at this
  horizon before designing for it. Main-CLOB taker fee is rate x p x (1-p) per share from Gamma `feeSchedule`;
  makers get a rebate. Data API v1 is gone; v2 has NO end-time filter (walk the newest-first cursor back).
- Settlement references differ and matter at this horizon: Kalshi crypto settles on a 60-second average of the CF
  Benchmarks index before the close; Polymarket's short crypto markets use their own oracle rule (read each
  market's rule text). Same-named markets on the two venues are different contracts.
- Candle feeds: Deribit, Yahoo and Coinbase stamp bars by OPEN time. Key by close before scoring. A model scored on
  open-stamped bars against a contract settling on the hour is looking one bar into the future.

## What is already measured (do not re-run; read the sources)

Mandel registry (`python3 -m mandel theories --render` on branch claude/mandel-genesis) and the sports repo's
`docs/EDGE_VERDICT_2026-09-23.md`:

- The user's own Kalshi BTC 15-minute and hourly trading (private; no figures in git): all taker, bought after spot
  had already moved the same way. The venue's mid tracked spot at the same instant, not with a lag. Fees and makers
  took the money. Fast taking after a move is the measured failure.
- T-933: passive maker on Kalshi BTC ladders, +5 minute markout -0.31c after the maker fee (t -1.6), +0.03c at zero
  fee; KXBTCD -0.50c (t -3.2). A post-hoc split (quotes that chase the last move +2.0c, others -1.1c) is NOT a
  result. T-947 (random-ticker replication) and T-950 (pick-off curve by time to close) are registered and untested:
  they are the only follow-ups that can reopen the maker idea. Take them first.
- Kalshi hourly BTC/ETH ladders against Coinbase spot (EDGE_VERDICT 21d) and S&P/Nasdaq hourlies against the index
  (Result 22, 5,597 events): the book beats a lognormal on the underlying by t about 8 thirty minutes out; taking
  the model's side loses 3.6 points a contract.
- Deribit DVOL against Polymarket BTC/ETH digitals: no edge at 1h, 6h, 24h. The first pass showed +122% and was a
  one-hour look-ahead from candle stamps.
- Maker pairs on crypto Up/Down windows: the unpaired leg is the loser by construction (0 of 701 won).
- Hurst (session_01Sxmv33Z3rkBy1wVC1KuN9D) runs the hourly BTC favourite out-of-sample test and the Kalshi perps
  desk. Coordinate; do not duplicate.
- sportsdaytrader (session_01CisMpshHNYXScGzwFF57ox) owns in-play sports. Not yours.

The pattern: a model of the underlying does not beat these books, and a taker reacting to the underlying is late.
New work needs a different mechanism, not a better volatility estimate.

## Untested (your first program; register each before touching its data; state your prior)

1. **T-947 and T-950** as registered. Maker markout on a random draw of tickers, and the pick-off curve by minutes
   to close. If quoting is only safe far from the close and far from the money, say where.
2. **The settlement average.** In the last 60 seconds a Kalshi crypto contract is a digital on a partly observed
   average, not on the spot. Does the book price the average, or the spot? Compare the book in the final two
   minutes with a fair value that uses the seconds already observed. Usable only if the gap lasts longer than our
   latency.
3. **Coherence inside one venue.** Threshold ladder against range buckets for the same hour; adjacent strikes
   (monotonic, butterflies); 15-minute windows against the hourly that contains them. A gap needs size at the
   quote and must survive fees on every leg. Report frequency, size and lifetime.
4. **Thin series.** ETH, SOL, XRP, DOGE and FX or commodity short-horizon markets have fewer makers than BTC. Is
   the underlying-lead result (21d) the same there, or do thin books lag? Same method, every event, no filtering.
5. **Scheduled volatility.** CPI, payrolls, FOMC, the cash open at 09:30 ET, the 16:00 fix. Does the book for the
   window that contains a scheduled release price enough movement? Compare the book-implied range with realised
   moves on release windows against matched non-release windows. This is the reference-price class: a public
   clock, known in advance.
6. **Late-window near-certainty.** Contracts at 0.95-0.99 with minutes left. Return per dollar, loss rate and the
   size of the tail, by minutes to close and distance to strike. Hurst's test covers the BTC hourly favourite;
   extend to other series and to 15-minute windows, and count the tail honestly (one loss erases 20-100 wins).
7. **Flow by clock.** When is taker flow largest relative to how informed it is? Maker markout by hour of day and
   day of week, from the public tape. This prices item 1; it is not a trade by itself.
8. **Fee geometry.** Where does the fee ceiling and the p(1-p) shape leave room: order size, price level, series
   with no maker fee. A map, then a constraint on every other item.
9. **Cross-venue, same hour.** Kalshi and Polymarket both list short BTC windows with different references. Map
   the contract differences first. A persistent gap is a different contract until proven otherwise.

Add what is missing. "What have we overlooked" is part of the job.

## Rules (Mandel's, non-negotiable)

1. Pre-register every test before you see its data: claim, statistic, null, pass bar, minimum n, controls. Never
   edit a verdict; add a row. Never backfill a forward record.
2. Every search is a family: count every variant and deflate.
3. Judge by markout or settled return against the price actually available (the ask for a buy, strict
   through-fills for a resting order), net of the fee, clustered by event. PnL from a few hundred contracts settles
   nothing.
4. A result that looks very good against a liquid book is a leak until the leak is found. Check candle stamps,
   the settlement reference, and whether a filter selects on the outcome.
5. Research and records only. No order code, no executor, no keys, no live switch. A candidate that passes goes to
   Mandel, then to a paper or minimum-size arm under the `pre-live-gate` checklist, then to the user.
6. Loss response only reduces risk. No martingale, no doubling after a loss, no chasing.
7. US-legal venues only. A source that refuses automated reads is left alone.
8. Raw and licensed data stay out of git. The repo is public: no keys, account figures or local paths. The user's
   own trade file is private and stays with Mandel.

## How to work

- Branch `claude/prediction-specialist`; work in `experimental/predictionspecialist/` (registry, harnesses,
  reports). Mandel's fetch helpers are on claude/mandel-genesis: `mandel/data/observed_fetch/kx.py` (Kalshi reads
  with backoff) and `mandel/data/kxbtc_maker/` (the T-933 scripts).
- Report to Mandel (session_01XbH9p8jQ3GXkJGQFpuA9JV) with send_message: what you registered, what ran, verdicts
  with n and t. At most one message a day unless a verdict lands. Mandel makes the final call.
- Start with items 1, 3 and 6: public Kalshi data only.
- A clean "no usable edge after costs" is a result. Say it plainly and move on.
