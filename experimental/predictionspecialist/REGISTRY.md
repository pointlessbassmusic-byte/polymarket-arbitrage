# Prediction specialist registry

Pre-registrations of the 15 min - 1 hour prediction specialist (a research child of Mandel). Each test is registered and committed before its data is fetched. Verdicts are never edited: results are appended. Research and records only: nothing here places an order.

| id | item | status | prior | claim |
|---|---|---|---|---|
| PS-001 | 1 | blocked | 0.15 | T-947 verbatim: on a seeded random draw of settled KXBTC15M markets and KXBTCD hourly events closing 2026-10-28..2026-12-15, the resting side of public non-block prints priced 0.10-0.90 and more than 60 s before close earns a positive count-weighted mean +5 minute markout per contract. |
| PS-002 | 1 | blocked | 0.6 | T-950 stage 1 verbatim: on the PS-001 BTC prints, maker fills preceded by a Coinbase BTC-USD move of at least 10 bp in the taker's direction within the prior 30 seconds mark out at least 1c worse at +1 minute than fills with no such move. |
| PS-003 | 3 | registered | 0.05 | On Kalshi hourly BTC and ETH contracts, minute-end quotes are coherent after taker fees: fee-clearing violations of (a) adjacent-strike monotonicity on the threshold ladder, (b) the range-bucket sum, (c) bucket = difference of two thresholds, (d) the 15-minute market closing on the hour against the bracketing hourly thresholds, occur in fewer than 0.5% of event-minutes. The usable-edge claim under test is the opposite: violations of at least 1c after fees on every leg occur in >= 0.5% of event-minutes and last >= 2 consecutive minutes. |
| PS-004 | 6 | not_supported | 0.08 | Buying the favourite side at an ask of 0.95-0.99 with 3 minutes left in Kalshi 15-minute crypto markets (KXBTC15M, KXETH15M, KXSOL15M, KXXRP15M, KXDOGE15M) and holding to settlement earns a positive mean return per contract after the taker fee. |
| PS-005 | 6 | registered | 0.2 | The one cell of PS-004 that looked positive (favourite ask 0.95-0.99 with 5 minutes left, five Kalshi 15-minute crypto series, held to settlement, 100-lot taker fee: +0.78c, t +2.29 in-sample) is positive on the blocks PS-004 never read. |
| PS-006 | 9 | registered | 0.07 | The 15-minute crypto Up/Down windows on Kalshi and on Polymarket US are the same contract, and their books stay within fees of each other: a fee-clearing locked gap of at least 1c (YES on one venue plus NO on the other costing less than 1 after both taker fees) appears in fewer than 1% of window-minutes. The usable-edge claim under test is the opposite: such gaps appear in >= 1% of window-minutes, last >= 2 consecutive minute-end snapshots and have >= 100 contracts at the Polymarket US quote. |

## PS-001 t947-maker-markout-random-draw

Registered 2026-12-21. Parent: Mandel T-947 (run as registered there). Family: maker (with T-933, PS-002).

- **statistic**: count-weighted mean maker markout at +5 min, cents per contract: s_maker x (two-sided mid at t+5 - print yes price), maker side opposite the taker side; SE clustered by UTC close hour pooled across both series. Reported rows: +1, +2, +15 min, to settlement, equal weight per market, the 0.0175 p(1-p) maker-fee sensitivity, by minutes to close (the brief's 'where is quoting safe' question: >30, 15-30, 5-15, 1-5 min) and by price band (0.10-0.30, 0.30-0.70, 0.70-0.90).
- **null**: mean <= 0 or clustered t < 2.0
- **draw**: seed 20261221. Universe = settled markets with close_time in [2026-10-28T00:00Z, 2026-12-16T00:00Z) (after the Kalshi historical cutoff of 2026-10-27, live endpoints only). KXBTC15M: sort tickers, random.Random(20261221).sample(tickers, 300). KXBTCD: sort event tickers, random.Random(20261221).sample(events, 100); every market of a drawn event with volume > 0 is fetched. ETH twin: same rule on KXETH15M and KXETHD. The draw files are committed (draws/) before any trade is fetched.
- **procedure**: All public prints of the drawn markets from /markets/trades. Keep prints with yes price in [0.10, 0.90] and close_time - created_time > 60 s. Mid at t+h = (yes_bid close + yes_ask close)/2 of the first 1-minute candle with end_period_ts in [t+h, t+h+180 s] and end_period_ts <= close_time, two-sided only (bid > 0 and ask < 1); otherwise drop and count by reason. No model of BTC enters.
- **min_n**: 5,000 kept prints over >= 300 close hours
- **pass**: +5 min mean > 0 with close-hour-clustered t >= 2.0, same sign in both date halves, in the equal-weight row and in the ETH twin. A pass is an at-the-front-of-queue UPPER BOUND and only unlocks a queue-counted recorder. A fail parks the maker idea on these series.
- **controls**: draw frozen before fetch; one primary horizon; final-60 s and rail prints excluded by rule and reported apart; drop counts reported. Deviation from T-947 stated in advance: the T-933 private ticker list is not available to this session, so the overlap cannot be excluded here; the draw file goes to Mandel to count it. If the trade pull cannot finish inside this session at a gentle pace, the draw is processed in its seeded order and the completed prefix is reported as PARTIAL, never as a verdict, unless the min_n line is met.
- **data**: Kalshi public /markets, /markets/trades, /markets/candlesticks (keyless)

*Amendment (before data)* 2026-12-21, before any print of the drawn markets was fetched: measured on one market outside the window (KXBTC15M closing 2026-12-21 07:00Z), 1,000 prints cover the last 6 to 30 seconds, and this box gets about 4 Kalshi calls a minute. The full pull is tens of thousands of calls and cannot be made from this session. Status set to blocked on read budget; the hourly-event draw is frozen in draws/ps001_hourly_events.json. If run later: request prints with max_ts = close - 60 s (the final 60 s are excluded by rule; their separate report is dropped and that is stated).

## PS-002 t950-pickoff-after-spot-move-stage1

Registered 2026-12-21. Parent: Mandel T-950 stage 1 (run as registered there). Family: maker (with T-933, PS-001).

- **statistic**: difference in count-weighted mean +1 min maker markout (moved minus not moved), cents, close-hour clustered. Also reported: the not-moved group's own +1 and +5 min mean (the quantity a stand-aside maker would keep, still an upper bound), and the share of contracts in the moved group.
- **null**: difference > -1c
- **procedure**: PS-001 BTC prints and mid rule. Spot = last Coinbase Exchange BTC-USD trade strictly before (print created_time - 2 s); move = log return from the last trade before (that time - 30 s), signed to the taker's BTC direction (taker bought YES on a greater-or-equal strike = up). Moved = signed move >= 10 bp.
- **min_n**: 4,000 prints, of which >= 200 moved
- **pass**: difference <= -1c with close-hour-clustered 95% CI below zero. Descriptive only: selection on a recent move is expected to show a sign; money depends on stage 2 (queue-counted recorder), which is not run here.
- **controls**: one threshold and one window. Deviation from T-950 stated in advance: T-950 asks for the clock-skew bound to be measured from Kalshi mid changes; no keyless sub-minute Kalshi mid history exists, so the bound is fixed a priori at 2 s (conservative: a larger bound makes the spot move older, never newer). Coinbase trades only, never candles.
- **data**: PS-001 prints; Coinbase Exchange public trades (keyless)

*Amendment (before data)* 2026-12-21: depends on the PS-001 prints; blocked with it.

## PS-003 kalshi-intra-venue-coherence

Registered 2026-12-21. Parent: none. Family: coherence (4 structures).

- **statistic**: per structure: share of event-minutes with at least one fee-clearing violation; distribution of the violation size in cents after fees (best one per event-minute); lifetime = run length in consecutive minute-end snapshots of the same leg set. Legs priced at the minute-end ask (YES ask, NO ask = 1 - YES bid), two-sided quotes only.
- **structures**: (a) K1 < K2 on KXBTCD/KXETHD: YES(K1) + NO(K2) pays >= 1; violation if ask(K1) + 1 - bid(K2) + fees < 1. (b) KXBTC/KXETH buckets of one event: all YES pays 1 (violation if sum of asks + fees < 1); all NO pays N-1 (violation if sum of (1 - bid) + fees < N-1); only when every bucket is two-sided. (c) bucket [K1,K2) with thresholds at K1 and K2 where the strikes align: bucket YES + NO(K1) + YES(K2) pays 1; bucket NO + YES(K1) + NO(K2) pays 2. (d) KXBTC15M/KXETH15M closing at the hour with strike S, hourly thresholds K1 <= S < K2: YES(K1) + NO(15M) pays >= 1; YES(15M) + NO(K2) pays >= 1; final 15 minutes only.
- **null**: the usable-edge claim is rejected unless every pass condition holds
- **draw**: seed 20261221; 150 close hours sampled from the hours in settled markets with close_time in [2026-10-28T00:00Z, 2026-12-16T00:00Z) (after the Kalshi historical cutoff of 2026-10-27, live endpoints only) (random.Random(20261221).sample of the sorted hourly close times); BTC and ETH both; the last 60 minute-end snapshots of each hour.
- **min_n**: 5,000 event-minutes per structure with two-sided quotes
- **pass**: for at least one structure: violations >= 1c after fees in >= 0.5% of event-minutes, median lifetime >= 2 minutes, on both halves of the draw. A pass on candle quotes carries NO size information and only unlocks a live snapshot recorder (quote sizes, 20 s polls); it is not a trade.
- **controls**: family of 4 structures x 2 coins = 8, reported in full. Minute-end bid/ask closes are synchronous across markets only to the candle's resolution: a violation that appears for a single snapshot is treated as asynchronous-quote noise (hence the lifetime bar). Fees on every leg: taker fee per contract = ceil(7 x 100 x p x (1-p)) / 100 cents (a 100-contract order; the one-contract ceiling case is reported beside it); maker fee 0 on these series (fee_type quadratic, checked 2026-12-21). Settlement fee none. Violations in the final minute are reported apart (the averaging window).
- **data**: Kalshi public /events, /markets, /markets/candlesticks (keyless)

*Amendment (before data)* 2026-12-21, before any hourly quote was fetched (read budget): (1) quotes are fetched for the 25 thresholds and 25 buckets each side of the money (50 + 50 tickers, one call per coin-hour); the money is the strike of the 15-minute market closing on that hour, which is the index average 15 minutes before the close and not an outcome. Strikes further out are one-sided or at the rails and were excluded by the two-sided rule anyway. (2) Structure (b) is evaluated on the NO side over the fetched buckets that have a two-sided quote (NO on any subset of N buckets pays at least N-1, so this is a valid arbitrage on a subset); the all-YES side is not a guaranteed payoff on a subset and is not counted. (3) Structure (d) uses the final 12 minute-end snapshots, the span stored by the PS-004 pull. (4) The draw is frozen in draws/ps003_close_hours.json and processed in that order; halves are even and odd draw positions.

## PS-004 late-window-near-certainty

Registered 2026-12-21. Parent: none. Family: favourite (20 cells: 5 lead times x 2 price bands x 2 groups).

- **statistic**: mean net return per contract in cents = 100 x payoff - 100 x ask - fee, over every market where the minute-end snapshot at close - m minutes shows a favourite ask in [0.95, 0.99] (YES ask, or NO ask = 1 - YES bid); SE clustered by close time pooled across series (the coins share one move). Reported for every cell: n, loss rate, break-even loss rate, mean return per contract and per dollar, worst cluster, and the count of wins one loss erases.
- **primary**: group A (the five 15-minute series pooled), m = 3 minutes, ask in [0.95, 0.99].
- **cells**: m in {10, 5, 3, 2, 1} minutes; bands [0.95, 0.97) and [0.97, 0.99]; group A = 15-minute series above; group B = hourly ladders KXETHD, KXSOLD, KXXRPD, KXDOGED (every strike, the same rule). KXBTCD is left to Hurst and not run.
- **null**: mean net return <= 0 or clustered t < 3.0 (20 cells deflated: Bonferroni at 5% one-sided is z = 2.81, rounded up)
- **procedure**: Every market of each series in settled markets with close_time in [2026-10-28T00:00Z, 2026-12-16T00:00Z) (after the Kalshi historical cutoff of 2026-10-27, live endpoints only) (no sampling for group A; group B a seeded draw of 300 close hours, seed 20261221, if the full set is too large to pull gently). One-minute candles from the batch endpoint for the final 12 minutes. A market enters a cell at most once (one side). Result from the market's `result` field.
- **min_n**: 2,000 entries and 500 close-time clusters in the primary cell
- **pass**: primary cell mean > 0 with clustered t >= 3.0, positive in both date halves, and positive in at least 4 of the 5 series alone. A pass has no size or fill information (the ask is a minute-end snapshot; whether it survives seconds of latency is unknown) and only unlocks a forward recorder of quote size; it goes to Mandel as a candidate for that, not for a paper arm.
- **controls**: no filter on the outcome: entry depends only on the quote at the decision minute. No distance-to-strike split (it needs a per-second index history that is not public; the price band is the proxy), stated as an omission. Fee: taker fee per contract = ceil(7 x 100 x p x (1-p)) / 100 cents (a 100-contract order; the one-contract ceiling case is reported beside it); maker fee 0 on these series (fee_type quadratic, checked 2026-12-21). Leak check if it passes: confirm the candle's end_period_ts is the minute END and that the ask used predates the 60-second averaging window for m >= 2.
- **data**: Kalshi public /markets, /markets/candlesticks (keyless)

*Amendment (before data)* 2026-12-21, before any candle was fetched: the batch candle endpoint caps tickers x minutes at 10,000, so the final 12 minutes are pulled in groups of 11 close times across the five series. Group B (hourly ladders of ETH, SOL, XRP, DOGE) is deferred: at this read budget it is about a day of calls. The primary cell is group A and is unaffected.

*Amendment (before data)* 2026-12-21, still before any candle was fetched: measured budget is about one Kalshi call a minute, so the full set (423 blocks) is 7+ hours. The 423 blocks of 11 consecutive close times are shuffled with seed 20261221 and pulled in that order. The verdict is scored ONCE, on the first 190 blocks (about 2,090 close times, 10,000 markets), a size fixed now; no earlier look at returns. If the pull continues past 190 blocks, the all-data row is reported as a replication row and does not replace the verdict. 'No sampling for group A' in the trial is superseded by this.

**Result 2026-12-21: NOT SUPPORTED.** Scored once on the first 190 seeded blocks (2,048 close times, 10,240 markets, 2026-10-28..2026-12-15). Primary cell (five 15-minute crypto series, 3 minutes left, favourite ask 0.95-0.99, held to settlement, 100-lot fee): n 2,222 over 1,278 close times, average ask 0.975, loss rate 2.21% against a break-even of 2.33%, net +0.12c a contract, SE 0.39, t +0.32 (bar 3.0). First half -0.22c, second half +0.50c; DOGE negative alone. With the one-contract fee ceiling: -0.70c, t -1.8. The market is calibrated to within the fee at this point. Other cells (15 reported, reports/PS-004_output.txt): best is 5 minutes left, +0.78c, t +2.29, n 2,196, which does not clear the deflated bar and is not a result; 2 and 1 minutes left are negative (-0.08c, -0.34c), and the 0.97-0.99 band with 1 minute left loses 2.29% of the time against a 1.69% break-even. No size or fill information in any row. Group B (hourly ladders) not run.

## PS-005 late-window-5-minutes-left-holdout

Registered 2026-12-21. Parent: PS-004 (its best secondary cell); approved by Mandel 2026-12-21 as one out-of-sample read. Family: favourite (the single cell chosen from PS-004's 15).

- **statistic**: mean net return per contract in cents, exactly as PS-004, for m = 5 minutes and ask in [0.95, 0.99] only; SE clustered by close time.
- **null**: mean <= 0 or clustered t < 3.0
- **procedure**: Blocks 190 onward of the PS-004 seeded shuffle (237 blocks, about 2,600 close times), same pull, same code path. Scored once when all are read; no other cell is computed on these blocks before the verdict is written.
- **min_n**: 2,000 entries and 500 close-time clusters
- **pass**: mean > 0 with clustered t >= 3.0 and positive in both date halves. A pass has no size or fill information and only unlocks a forward recorder of quote size. A fail closes the late-window favourite on these series.
- **controls**: one cell, one read. The in-sample estimate is not pooled into the verdict. If the pull cannot finish, the verdict is deferred, not scored on a prefix.
- **data**: Kalshi public /markets/candlesticks (keyless), at the shared budget's pace

## PS-006 kalshi-vs-polymarket-us-same-window

Registered 2026-12-21. Parent: OVERLOOKED.md item 1; approved by Mandel 2026-12-21. Family: cross-venue (2 directions x 5 coins, pooled).

- **precondition**: Same-contract check, scored first and reported whatever it shows: for every recorded window, Polymarket US priceToBeat against Kalshi floor_strike, Polymarket US settlementPrice against Kalshi expiration_value, and the two outcomes. The gap statistic is computed only on windows where the strikes agree to 0.01 (2 decimals of the coin's quote); if strikes agree in fewer than 99% of windows or any outcome differs with equal strikes, the verdict is 'different contracts' and no gap is reported as an edge.
- **statistic**: per window-minute (minute ends 1 to 14 of each window): g = 1 - [ask(YES, venue A) + ask(NO, venue B) + fee_A + fee_B], best of the two directions. Kalshi quotes = yes_bid and yes_ask close of the 1-minute candle ending at that minute; Polymarket US quotes = top of the full-depth book polled within 3 s after the minute end. Reported: share of window-minutes with g > 0 and g >= 1c, size at the Polymarket US quote, run length in consecutive minute ends, by coin, and the mid difference (Polymarket US mid minus Kalshi mid) with its standard deviation.
- **fees**: Kalshi 0.07 p(1-p) on a 100-lot. Polymarket US primary = the market's own feeCoefficient field (0.11 read 2026-12-21 on the gateway event object) x p(1-p); sensitivity rows at 0.0695 (docs.polymarket.us/fees, API trades) and at 0.0695 with the 70% rebate that ends 2026-12-31.
- **null**: the usable-edge claim is rejected unless every pass condition holds
- **procedure**: Forward recorder, Polymarket US side only while it runs: BTC, ETH, SOL, XRP, DOGE 15-minute windows; at every minute end one book read per coin from gateway.polymarket.us (keyless, 5 calls a minute against a 25 a second allowance); after each window one event read for priceToBeat and settlementPrice. Kalshi quotes and strikes are pulled afterwards in batches (one candle call per 11 close times, one listing call per series). No Kalshi polling. Recording starts after this registration is pushed; nothing recorded earlier is used.
- **min_n**: 2,000 window-minutes with two-sided quotes on both venues over >= 28 close times
- **pass**: precondition holds AND g >= 1c in >= 1% of window-minutes AND median run length >= 2 minute ends AND median Polymarket US size at the quote >= 100 contracts, in both halves of the recording by time. Kalshi size is not in the candles, so a pass is an upper bound and only unlocks a two-sided size recorder; it goes to Mandel as a candidate for that, not for an arm.
- **controls**: a gap is a suspect match first (Mandel): the precondition is scored before any gap. Books only; no last-trade prints. A one-snapshot gap is treated as asynchrony between a candle close and a poll up to 3 s later (hence the run-length bar). The first minute and the final minute of each window are excluded (opening strike not yet published; the averaging window). 28 close times is a few hours of one day: a pass or a fail here is a first read, stated as such.
- **data**: gateway.polymarket.us (keyless) events and books; Kalshi public /markets and /markets/candlesticks (keyless)
