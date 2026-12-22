# The identical 15-minute crypto contract on Kalshi and Polymarket US: settlement mechanics and what a simultaneous read would show (web sweep 9, lane samepayoff)

- **Authors / kind:** venue documentation and live public reads (Kalshi, Polymarket US), the CME CF Real Time Indices methodology, two 2026 working papers (Dai, Jia and Yu on settlement manipulation; Young on the OpenMarket data set), one 2026 journal article (Joshi and Zhou), one vendor study.
- **Links:** https://docs.cfbenchmarks.com/CME%20CF%20Real%20Time%20Indices%20Methodology.pdf · https://docs.kalshi.com/websockets/cfbenchmarks-value.md · https://docs.polymarket.us/faqs/crypto-faqs.md · https://docs.polymarket.us/api-reference/asset-prices/overview.md · https://arxiv.org/pdf/2606.31675 · https://arxiv.org/pdf/2607.26245
- **Coverage confidence:** 0.55 (16 of 29 sources opened in full, 11 in part or as abstract, 2 not opened).
- **Date researched:** 2026-12-22. **How much was read:** the methodology rules and parameters, the settlement, rate-limit and index-feed pages of both venues in full, the averaging section of Dai et al., and live keyless reads between 03:26 and 03:47 UTC. CFTC filings refused the request (403) and Kalshi's fifteen-minute help page was rate limited (429). Neither was retried.
- **Selected because:** predictionspecialist's PS-006 showed the two venues list the same contract, and that its cross-venue gaps were a clock error.

## What it says

- **The index.** BRTI is built from the order books of its constituents, not from trades. Books are merged, large levels are capped, crossed levels are removed, and a weighted mid price is taken. Since 18 May 2026 BTC, ETH, SOL and XRP are calculated every 200 ms. A venue whose book is more than 10 s old is dropped, as is one more than 5% from the median (10% for XRP). CF Benchmarks lists seven constituents: Bitstamp, Bullish, Coinbase, Crypto.com, Gemini, Kraken and LMAX Digital. itBit was suspended on 27 July 2026.
- **The settlement average.** Both venues use a simple mean of 60 one-second values, rounded to two decimals for BTC. A tie settles Up. The strike is the same average taken before the open, so each window's strike is the last window's settlement.
- **Which 60 seconds.** Polymarket US documents T-60 up to but not including T. Kalshi's index feed documents a different window: after T-60, up to and including T. The settlements say the first is right for both. In 24 of 24 BTC windows Kalshi's settlement value equals the Polymarket US candle stamped T-1. The candle stamped T matched in 0 of 24, with a mean miss of $0.33. So the quarter-hour running average in Kalshi's feed may be one tick off its own settlement. The same feed's other field, `avg_60s_data`, covers the 60 s before the tick and leaves the tick out, which is the matching window. That needs a key to check. A verifier read 30 windows each of BTC, ETH, SOL and XRP on three dates: the T-1 candle matched Polymarket US settlements in 120 of 120.
- **The public index candle is not a price.** The documentation says the 1S crypto candles are raw one-second values to be averaged. They now carry tickCount 60 and are already a trailing 60-tick average. Averaging them again misses the settlement by $8.01 on average. The documentation's own example no longer works with its own recipe. A test that used these trailing-average candles as spot used a price about 30 s old, and a test that averaged them smoothed twice. Gold candles are still raw.
- **What is known with n ticks left.** The final value is the current trailing average plus n/60 of the gap between spot now and the mean of the n values about to drop out. A constant Coinbase basis cancels. The averaging-tail variance is sigma squared times n(n+1)(2n+1)/6 over 3,600. The remaining sd is 2.95 one-second sds at 45 s, 1.62 at 30 s, 0.59 at 15 s and 0.12 at 5 s. A spot digital would use 6.71, 5.48, 3.87 and 2.24. On the evening read (30.4 dollars sd per minute) that is $11.59, $6.36, $2.30 and $0.49.
- **Strike lag.** At the open, spot differs from the strike by 4.4 one-second sds on a random walk, against 29.3 for the rest of the window. Fair value at the open therefore has an sd of about 6c around 50c.
- **The keyless Polymarket US book is an edge-cached copy.** It is served with max-age 30. In 45 polls at one a second there were 2 distinct snapshots. Median age was 12.9 s and the maximum 29.8 s. A second check on the next window, 45 polls two seconds apart, gave 5 snapshots and a median age of 16.0 s. Errors are cached too: an ETH request made before listing kept returning 404 from cache, one of them 206 s old.
- **Kalshi's keyless budget.** One call can return up to 100 order books. The one read here cost 10 tokens against a limit of 600, with 34 left. Kalshi charges the address first, so the shared cloud address is probably drained by others. The unauthenticated limit itself is not published.
- **Trading hours.** Trading runs to the settlement instant on both venues. No halt before the close is documented. Polymarket US says windows open about 90 s early. The keyless book did not show that: requests before the open returned errors. The BTC book at 2.3 s after one open was 0.45 / 0.49 with 45 and 51 levels, and 1c wide at 31 s.
- **Missing data.** Kalshi's terms resolve affected strikes to No when index data is incomplete. Polymarket US defers settlement. The contract is identical only while the index publishes. That is rare trouble: one incomplete BTC settlement minute since 1 September in about 10,750 windows, and none for ETH since 5 October.
- **Settlement push.** Dai et al. find a last-ten-seconds push in point-settled five-minute Bitcoin contracts. It is largely absent at fifteen minutes, and it faded once Polymarket's international book moved to a 60-second average in August 2026. Wallets that had profited went from $3,168 to $6 per manipulated cycle.
- **Prediction.** OpenMarket finds that 43 features slightly underperform the international 15-minute book out of sample. Quotes answer a large Binance move after a median 347 ms.
- **Vendor table.** In a 6,303-window archive, buying the leader with one minute left returned +0.54c net, t 0.93, on the 2,132 windows that still had a quote. With a whole-cent fee it lost 0.15c. No time of entry was reliably positive.

## Evidence quality

**Rating: mixed.** The settlement mechanics rest on primary documents plus an exact match in 24 windows, one coin, one evening. The cache reading is 45 polls of one market. The papers study the international book, are recent, and are unreplicated. No source tests a final-minute average against a US venue's ask. The formulas are arithmetic for a random walk, not evidence of mispricing.

## What Mandel adopts

- `pmus-index-candle-is-trailing-average`: confirm the reference on 500 windows a coin, then audit every child test that read it. First.
- `pmus-keyless-book-cache-staleness`: re-date the recorders by the Age header and transactTime. First.
- `kalshi-1m-candle-quote-clock-check`: test Kalshi candles against Kalshi's own trades before blaming them. Before the T-947 pull.
- `kxbtc15m-final-minute-print-vs-average-value`: the partial-average fair value against Kalshi's public prints, filled at the next print. Runs on history now.
- `updown15-streak-reversal-on-settlement-average`: T-965 on a 60-second average, over four years of candles.
- `kalshi-pmus-15m-triggered-pair-poll-gap`: a triggered poll of both books, so no Kalshi call is wasted on a stale pair.
- `updown15-late-spot-jump-overshoot-fade`: late jumps count for n/60 only. Does the quote know?
- `updown15-open-strike-lag-fair-value`: strike lag at the open against the first prints, judged by markout.

Dropped in verification:

- `pmus-15m-final-minute-partial-average-ask`: PS-007 is already recording it. Its reference and clock need the two fixes above.
- `pmus-15m-first-seconds-resting-bid`: rests on one doubtful book reading, needs a key, overlaps T-967.
- `kalshi-pmus-incomplete-index-rule-split`: too few incomplete minutes exist to test.
- `pmus-metals-15m-point-settled-push`: its own source finds no reversal at fifteen minutes.

## What Mandel holds loosely or rejects

- Held loosely: that quotes ignore the average. Kalshi publishes the running average to anyone with a key, so professional quotes should hold it. Priors are 0.04 to 0.10 for every trading claim.
- Held loosely: the 33 s candle offset in PS-006. A stale Polymarket US poll alone would push it the other way, so the cause is unknown until a third clock is used.
- Held loosely: the near-empty book at 2.9 s. It may have been a cached earlier state.
- Rejected: any seconds-level result dated by receive time on the keyless book.
- Rejected: dodging the cache with altered requests. Use the websocket with a read key, or accept one snapshot per 30 s.
- Rejected: favourites at 0.95 to 0.99 late in the window (PS-004, PS-005) and any new list of price patterns (PS-012, PS-018).
- Rejected: trading a settlement push. It is manipulation. The metals measurement was dropped too.

## Design implications

- Order: reference check, cache audit, candle clock check, then the Kalshi print test on history. Start the two-venue recorder only after the cache audit.
- Final minute: date quotes by transactTime and the Age header. Use only index and trade data at least 2 s older. An edge that lives only at zero lag is a leak.
- Two-venue poll: wait 31 s after the last Polymarket US request, read its book, and call Kalshi only if transactTime is under 1 s old. Put all five coins in that one call. About 1,000 valid BTC pairs from 150 windows separate 3% from 1% with a design effect near 4. That takes about 36 to 48 hours at one call every two minutes, longer than the 24 hours now allowed.
- Do not request a window's book before it is listed. The error is cached.
- Cluster by close time. The coins share one path.
- Keyless: Kalshi books, trades, one-minute candles and settlements; Polymarket US book (cached), index history and settlements; Coinbase trades. Keys: both websockets, Kalshi's index feed, its index history (entitled accounts), and Polymarket US trades. A read key is the user's decision.

## Cross-links

- PS-003 to PS-007, PS-012 to PS-019 (predictionspecialist), CS-001 (combospecialist).
- Theories: T-203, T-544, T-760, T-764, T-933, T-947 to T-954, T-964 to T-969.
- A52 (resting side), A47 (follow maker).

## Sources used

- CME CF Real Time Indices methodology v17.0 (full): https://docs.cfbenchmarks.com/CME%20CF%20Real%20Time%20Indices%20Methodology.pdf
- CF Benchmarks, Who Signs the Price (part): https://www.cfbenchmarks.com/blog/who-signs-the-price-the-cme-cf-real-time-indices-through-cfb-oracle
- Kalshi index value feed (full): https://docs.kalshi.com/websockets/cfbenchmarks-value.md
- Kalshi 5Hz index feed (full): https://docs.kalshi.com/websockets/cfbenchmarks-value-5hz.md
- Kalshi index REST passthrough (full): https://docs.kalshi.com/cfbenchmarks/rest-passthrough.md
- Kalshi rate limits (full): https://docs.kalshi.com/getting_started/rate_limits.md
- Kalshi multi-market order books (full): https://docs.kalshi.com/api-reference/market/get-multiple-market-orderbooks.md
- Kalshi market lifecycle (full): https://docs.kalshi.com/getting_started/market_lifecycle.md
- Kalshi settled KXBTC15M markets (full): https://api.elections.kalshi.com/trade-api/v2/markets?series_ticker=KXBTC15M&status=settled&limit=24
- Kalshi CRYPTO contract terms (part): https://assets.kalshi.com/contract_terms/CRYPTO.pdf
- Kalshi candlesticks (part): https://docs.kalshi.com/api-reference/market/get-market-candlesticks.md
- Kalshi trades (part): https://docs.kalshi.com/api-reference/market/get-trades.md
- Polymarket US crypto FAQs (full): https://docs.polymarket.us/faqs/crypto-faqs.md
- Polymarket US crypto schema (part): https://docs.polymarket.us/trader-guide/crypto-schema.md
- Polymarket US asset prices (full): https://docs.polymarket.us/api-reference/asset-prices/overview.md
- Polymarket US rate limits (full): https://docs.polymarket.us/api-reference/rate-limits.md
- Polymarket US markets websocket (full): https://docs.polymarket.us/api-reference/websocket/markets.md
- Polymarket US trading hours (full): https://docs.polymarket.us/learn/trading/access-and-limits/trading-hours.md
- Polymarket US fees (part): https://docs.polymarket.us/fees.md
- Polymarket US index history, live reads (full): https://gateway.polymarket.us/v1/asset-prices/history
- Polymarket US book, live reads (full): https://gateway.polymarket.us/v1/markets/cpc-btc-updown-15m-2026-12-22-0330z/book
- Coinbase public trades, one read (full): https://api.exchange.coinbase.com/products/BTC-USD/trades
- Dai, Jia and Yu (part): https://arxiv.org/pdf/2606.31675
- Young, OpenMarket (part): https://arxiv.org/pdf/2607.26245
- Joshi and Zhou (abstract): https://www.mdpi.com/2674-1032/5/3/67
- Mackinga et al. (abstract): https://eprint.iacr.org/2022/445
- Bot for Kalshi vendor study (part): https://www.botforkalshi.com/blog/kalshi-15-minute-bitcoin-markets.md
- Kalshi fifteen-minute help page, not opened (429): https://kalshi.com/pro/help/fifteen-minute-markets
- CFTC filings by both venues, not opened (403): https://www.cftc.gov/filings/orgrules/rules09222628781.pdf
