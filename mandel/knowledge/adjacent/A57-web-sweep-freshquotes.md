# Freshness of quotes: how much apparent edge on US prediction venues is an old copy of the book (web sweep, freshquotes lane)

- **Authors / kind:** survey of venue documents, live response headers and microstructure papers. Lead papers: Hoffmann, Rosenbaum and Yoshida (lead-lag from non-synchronous data); Huth and Abergel (lead-lag in practice); Budish, Cramton and Shim; Aquilina, Budish and O'Neill; DeLise; Lalor and Swishchuk. Venue sources: Kalshi and Polymarket US API documents.
- **Links:** https://docs.kalshi.com/changelog/index.md · https://docs.polymarket.us/api-reference/rate-limits.md · https://arxiv.org/pdf/1303.4871 · https://arxiv.org/pdf/1111.7103 · https://arxiv.org/pdf/2407.16527
- **Coverage confidence:** 0.86 (32 of 37 cited sources opened in full; 3 at abstract level, 1 from a search result, 1 not opened). Twenty-four of the 32 are live API answers or web pages and eight are papers, so the count flatters the reading.
- **Date researched:** 2026-12-23. **How much was read:** document pages were read through a page-reading tool that quotes them. Papers were downloaded as full text, but only the abstract and the sections used here were read, not cover to cover. The Kalshi change log was read to character 200,000 of 209,658. About 45 keyless requests were sent to venues. No return, slope or lag was computed on any venue data, so nothing here spends a future test.
- **Selected because:** in two days several leads died when price and state were both made current. T-980 found the keyless Polymarket US book is a shared copy. SDT-018 and SDT-026, PS-006 and PS-007 fell or were voided for the same reason. T-947 is still an upper bound.

## What it says

- **Polymarket US: the book and bbo routes are cached copies, the market route is not.** Read at 03:29Z, /book carried cache-control max-age=30 and one unchanged transactTime while its Age went 2, 6, 11. /bbo had the same header. /v1/market/slug answered cf-cache-status DYNAMIC on three reads. It shows best quotes only, no size and no usable quote time. T-975's stamp check had already found that 303 of 319 cached copies agreed with that uncached quote before and after. The book's document page does not mention caching.
- **The user's own live client reads the cached route.** In pointless-repo, `sportsbot/exchanges/polymarket_us.py` get_quote reads /book and get_bbo reads /bbo. Neither checks Age or transactTime. So the paper and live touch-maker on that venue can place at a price up to 30 seconds old. The queue study's US side uses the same two calls. So did the 2026-10-14 Kalshi against Polymarket US recording (scripts/twovenue_sample.py): its in-play slope of +0.925 at 20 s is what a cached copy up to 30 s old would also produce, while its pre-game slope was only +0.016 at 180 s, so any cache effect before a game was small. Nobody checked in October whether the route was cached then. This was read in the code, not observed in a running process.
- **Kalshi: the orderbook is uncached, the market rows are not.** The orderbook, trades and candlesticks routes sent no cache-control header today. /markets/{ticker} sent max-age=5 and the /markets list sent max-age=15. The change log dates the 5 second header to 2026-11-12. arb-scanner reads bid and ask from nested rows of the /events list (feeds.py `markets()`), which also answered max-age=15 (verifier, 03:36Z); its /markets reader serves only curated series such as the Fed ones. The REST orderbook has no time field at all, so a reader must store its own clock.
- **Kalshi's keyed stream is the honest source.** It carries seq, an exchange clock, ts_ms and sending_ts_ms. Polymarket US's keyed stream carries transactTime. Its page documents no sequence number, so a missed message cannot be proven.
- **Kalshi perps have a keyless tape.** /margin/trades has microsecond stamps and the taker side. US500 prints were there 58 days back and absent 90 days back. BTC prints were there at 90. The US500 tape is thin overnight: 59 to 98 prints an hour in three hours sampled on 2026-12-15, with median gaps of 9 to 77 seconds on each side and a tenth of gaps above about 3 minutes. (Verifier: US500 prints were still there at 62 days.) One-minute bid and ask candles answered 55 days back. The event side is shrinking: the look-back for settled markets goes from 60 to 35 days (change log, 2026-12-17).
- **A reference can be stale too.** At 03:28Z the US500 perp's reference_price was stamped 21:20Z, six hours old, at 12.9097 against a 12.8693 bid. That gap is probably the evening's move and not a discount.
- **Order delays.** The international Polymarket book, a read-only reference, holds marketable orders on some live sports markets; 66 of its 100 top sports markets listed 1 second and 27 listed 0. Polymarket US documents a 5 second stopgap on inbound orders in periods of raised latency, after which late orders are rejected. I found no page showing a sports order delay there. Kalshi amended Rule 13.1 in November 2025. A search result shows the text allowing order delays in live events with public notice. I found no page showing one active. The filing itself refused the download.
- **Asynchronous data makes false leaders.** Huth and Abergel simulate two series with no lead at all. The usual previous-tick correlation makes the more active one look like the leader, and the error grows with the gap in activity. The Hayashi-Yoshida estimator does not. Lo and MacKinlay (abstract) model how infrequent trading alone creates autocorrelation and cross-autocorrelation.
- **The shifted version estimates the lag.** Hoffmann, Rosenbaum and Yoshida move one series by a trial lag, sum the products of all overlapping increments, and take the lag with the largest sum. They prove it finds the true lag as sampling gets finer. It needs no prior alignment.
- **A real lead need not pay.** Huth and Abergel reach about 60% accuracy on the next move and no profit from market orders after the spread.
- **Short intervals hide links.** Budish, Cramton and Shim find ES and SPY correlation of 0.0923 at 10 ms and 0.0073 at 1 ms in 2011. They also note that consolidated equity stamps run tens to hundreds of milliseconds late. An honest answer states its interval.
- **Stale quotes are paid for by makers.** Aquilina, Budish and O'Neill put 22% of FTSE 100 volume in latency arbitrage races. The average race is worth a little over half a tick. Sniping is small per event and constant.
- **The fill rule decides a maker backtest.** DeLise filled the same futures orders three ways against a queue simulator: assuming every order fills gave an 85% fill rate, adding adverse fills with a random rate gave 65%, and the simulator gave 60%. Only the second kept a similar profit path. Lalor and Swishchuk count 767 of 941 ES fills as adverse, and 199 of 224 in the 10-year note. Both benchmarks are simulators, not real fills.
- **The headline t of 5.3 is out of date.** EDGE_VERDICT's own later notes cut the pool to +0.0105 per 90 s (t 3.06) after 27 sessions, with +0.0090 (t 2.55) in the reverse direction. One session held about 68% of the weight. Two pairs drove it, one of them a Polymarket book frozen at 0.515 while Kalshi traded the match in play. That database was then lost. Near equal slopes both ways are also what shared bounce would produce.
- **The same lesson from a vendor.** One audit reports that all 12 of its largest Kalshi against Polymarket gaps failed a one-day freshness check, and a median fresh gap of 0.78c.

## Evidence quality

**Rating: mixed.** The cache facts are primary and were reproduced today, but from one location and few reads. The estimator papers are rigorous. The fill papers use simulators as truth and one day or one contract at a time. The two vendor pages are not reviewed and sell related services. I found no published work on quote age for Kalshi or Polymarket US.

## What Mandel adopts

Verifier's changes, 2026-12-23: three of the eleven candidates were dropped and are listed under the next heading; the rest were rewritten where noted in the verify file.

- **twobook-follow-skip-step-no-frozen-books:** re-read the cross-venue following with a skipped step and without frozen books, before any more maker work is built on it.
- **pmus-follow-slope-cached-vs-live-route:** measure in play, where the October recording showed following, how much of it the cache makes up; T-914 moves to the uncached route either way.
- **pmus-uncached-slug-quote-is-current:** prove the keyless near-live quote. Every Polymarket US test below depends on it.
- **quote-age-from-next-print-estimator:** the general quote age tool, calibrated on known shifts first.
- **live-maker-fills-sit-near-strict-through-bound:** compare the two paper fill rules with real orders. Needs the user's read key.
- **kalshi-btc-perp-lag-coinbase-hy-tape:** measures the lag behind T-875 on prints. T-875 itself allows books only, so this does not decide it.
- **kxbtc-maker-markout-tape-mark-shift:** settle whether the candle clock matters to T-947.
- **inplay-edge-survives-order-delay-stack:** measure how much a zero-delay paper entry overstates racket rules against an entry 7 seconds later, on current quotes.

## What Mandel holds loosely or rejects

- Dropped, age-break-even-reread-of-stored-verdicts: it is the unfinished second half of T-980. Do it there, with the list in this file.
- Dropped, btc-leads-us500-perp-shifted-hy-tape: the same idea was killed on hourly data, the US500 tape is too thin overnight to enter at the first print, and ES is not in the test. T-873 is the right question.
- Dropped, kalshi-list-endpoint-cached-gaps-vanish: the scanner crawls the whole /events feed page by page, so crawl time and not the 15 second cache may explain a vanished gap. Re-read the orderbook on every flag as an engineering rule.

- BTC leading the US500 perp. The hourly read failed, ES is the common cause, and the literature expects no profit after the spread.
- H-book-imbalance is not reopened. It was read on 48 days: net -17.8 bp as a taker and -3.8 bp as a maker. Its gross is 0.1 to 0.3 bp a trade, so no clock repair can close the gap to cost.
- The idea that fresher quotes will rescue a failed taker rule. Old quotes mostly flatter such rules.
- T-947 as an edge. A clean clock would not supply the missing queue position.
- Cache-busting parameters or changed headers. The venue chose the cache. Use the uncached route it already serves, or the keyed stream.
- Any claim about a live order delay on Kalshi or Polymarket US sports until a venue page shows one.

## Design implications

**1. The quote age test, for any recorder.** Store send time, receive time, Date, Age and the venue's book time. If the book time was stored, use it. If not, fit the shift at which recorded bids match sell-taker prints and recorded asks match buy-taker prints. With no tape, match the quote to a public clock: the one-second index for crypto, the score feed for matches. Fit only on moments when the price moved. For a 30 second cache fit the refresh phase, because the age is a sawtooth and not a constant. Then re-date, drop repeated copies, and rerun.

**2. Verdicts that could move under a 15 to 30 second shift.**

| Row | Recorded status | Direction of risk | How to re-read |
|---|---|---|---|
| T-914, T-792, T-798 (Polymarket US follows Kalshi) | untested or blocked | false pass: the cache creates following | read the uncached route before the first run |
| Result 10 (international book follows Kalshi) | near miss; t 5.3 early, t 3.06 at 27 sessions | either way: bounce inflates it, frozen books shrink it | skipped step, frozen books out |
| T-947 and T-949 to T-954 (maker marks at candle closes) | inconclusive or untested | little at +5 minutes, more at +1 | tape-built marks |
| T-933 (maker markout +1 min, t -3.5) | not supported | the +1 minute row could move either way | same |
| SDT-007, SDT-017 (tennis paper books) | unconfirmed after re-pricing | already fell | current quotes only |
| SDT-018, SDT-026 (table tennis) | failed | already flipped down | none, closed |
| PS-007, PS-011 | void | false pass | new registration |
| PS-006, T-978 (same contract, two venues) | not supported, blocked | false gaps | one read right after a book refresh |
| PS-016, PS-017 | recoverable | either way | re-date to the 30 second grid |
| Result 15 addendum 3, US queue study | near zero or negative | fills mis-timed by up to 30 s; the counter total is safe | re-date to the refresh; fills near start dropped |
| Result 26 forward record (book lines at T-15) | running | small: prices move slowly before a game | store Age; repeat with the next refresh |
| T-971, T-975 (stored minute history) | inconclusive | stamp known only to a 5 to 7 second bracket | report both ends |
| arb-scanner cross-venue gaps | detect only | false gaps from list rows | orderbook read on every flag |

Rows that should not move: T-992, T-996, T-997 and T-998 act one stored minute after the signal. T-990 trades at the next minute's close. PS-023 reads minute-1 candles, so it waits on T-981. The Fed bucket rule and all daily tests work on days. If a failure turns into a pass after a shift, look for a bug first.

**3. The lead-lag estimator.** Use the shifted Hayashi-Yoshida sum on raw prints. Show the previous-tick version beside it as the biased one. First recover a known shift of 10 seconds, and zero from two independent series with the same trade rates. Use a day-block bootstrap. Never use the frozen reference_price outside cash hours.

**4. The fill rule for each kind of paper test.**

| Test | Rule |
|---|---|
| Taker on a slow signal (hours) | ask at the first quote whose book time is after the signal, full fee |
| Taker on a fast signal, cached source | ask at the first quote at least 30 s after the signal |
| Taker on a fast signal, uncached source | ask at 2, 7 and 15 s after the signal; 7 s decides |
| Taker across two venues | both books read within 2 s, both current, worse of two consecutive reads |
| Maker with a public tape | trade-through only decides; front-of-queue is printed as the upper bound |
| Maker with a book record | volume queued ahead must print first, cancels ahead do not count |
| Maker with minute quotes only | filled only when the ask comes down through the bid; all-filled shown as the upper bound |
| Any exit | same rule as the entry, never the mid |

**5. Keyless or keyed.** Keyless: Kalshi orderbook, trades and candles, the perps tape and candles, the uncached Polymarket US quote, its one-second index, Coinbase trades. Kalshi from a cloud address has met 429 answers at slow rates, so its pulls belong on the box reader. The user's key is needed for both venues' order book streams, the Polymarket US trade tape and the account's own fills.

## Sources used

- [full] https://gateway.polymarket.us/v1/markets/cpc-btc-updown-15m-2026-12-23-0315z/book : live answer and headers, 2026-12-23 03:26Z to 03:29Z: cache-control public max-age=30, cf-cache-status HIT, Age 24, then 2, 6, 11 on one unchanged transactTime
- [full] https://gateway.polymarket.us/v1/markets/cpc-btc-updown-15m-2026-12-23-0315z/bbo : live answer and headers: the same 30 second shared copy as the book, Age 14
- [full] https://gateway.polymarket.us/v1/market/slug/cpc-btc-updown-15m-2026-12-23-0315z : live answer and headers, three reads: cf-cache-status DYNAMIC, no Age header; carries bestAskQuote; no quote time that tracks the book
- [full] https://docs.polymarket.us/api-reference/rate-limits.md : 25 requests a second, shared by source IP; 5 second stopgap on inbound orders in periods of raised latency; advice to use the WebSocket
- [full] https://docs.polymarket.us/api-reference/websocket/markets.md : markets WebSocket: API key needed in the handshake; transactTime and tradeTime; optional debouncing; no sequence number documented
- [full] https://docs.polymarket.us/api-reference/markets/get-market-book.md : book schema with transactTime; the page says nothing about caching
- [full] https://docs.polymarket.us/api-reference/price-history/get-price-history.md : stored minute quotes, best ask and one minus best bid; responses cacheable for 30 seconds
- [full] https://api.elections.kalshi.com/trade-api/v2/markets/KXBTC15M-26DEC222230-30/orderbook : live headers 2026-12-23 03:26Z: orderbook, trades and candlesticks carry no cache-control; /markets/{ticker} max-age=5; /markets list max-age=15
- [full] https://docs.kalshi.com/api-reference/market/get-market-orderbook.md : REST orderbook schema: no clock and no time field
- [full] https://docs.kalshi.com/websockets/orderbook-updates : WebSocket deltas with seq, exchange clock, ts_ms and sending_ts_ms
- [full] https://docs.kalshi.com/changelog/index.md : 2026-11-12 cache header entry; 2026-10-29 clock entry; 2026-12-17 look-back shortening from 60 to 35 days; no order delay entry found in the first 200,000 of 209,658 characters
- [full] https://docs.kalshi.com/api-reference/market/get-market-candlesticks.md : end_period_ts is the inclusive end; newest candles can be a few seconds behind trades and quotes
- [full] https://docs.kalshi.com/api-reference/market/get-trades.md : public trades with taker_book_side and created_time; no security scheme declared
- [full] https://docs.kalshi.com/margin-rest/market/get-trades.md : perps public trades with created_time, min_ts and max_ts; no security scheme declared
- [full] https://external-api.kalshi.com/trade-api/v2/margin/trades?ticker=KXUS500PERP&limit=1000 : live counts only, no returns computed: 123 US500 prints in one hour 1 day back, 784 at 30 days, 86 at 58 days, none at 90; BTC perp more than 1,000 an hour at 1, 30, 58 and 90 days; microsecond stamps
- [full] https://docs.kalshi.com/margin-rest/market/get-market-candlesticks.md : perps one-minute bid and ask candles, inclusive end stamp
- [full] https://external-api.kalshi.com/trade-api/v2/margin/markets : live answer: list cached max-age=15; US500 perp reference_price stamped 21:20Z while read at 03:28Z
- [full] https://api.exchange.coinbase.com/products/BTC-USD/trades?limit=2 : live answer: public BTC-USD trades with microsecond time
- [full] https://arxiv.org/pdf/1303.4871 : Hoffmann, Rosenbaum, Yoshida (Bernoulli 2013): shifted Hayashi-Yoshida contrast, a consistent lead-lag estimate from non-synchronous data (abstract, introduction and sections 3 opened)
- [full] https://arxiv.org/pdf/1111.7103 : Huth and Abergel (2012): previous-tick correlation makes the more active series look like the leader; Hayashi-Yoshida does not; 60% accuracy but no profit after the spread
- [abstract] https://www.ism.ac.jp/editsec/aism/pdf/060_2_0367.pdf : Hayashi and Yoshida (AISM 2008), sequel to the 2005 paper: asymptotic normality of the estimator
- [not opened] https://projecteuclid.org/euclid.bj/1116340299 : Hayashi and Yoshida (Bernoulli 2005), the original estimator; the download returned a block page
- [abstract] https://web.mit.edu/Alo/www/Papers/lo-mackinlay-90a.html : Lo and MacKinlay (1990): effects of infrequent trading on variances, autocorrelations and cross-autocorrelations
- [full] https://conference.nber.org/conf_papers/f69665.pdf : Budish, Cramton, Shim (2013 working paper): ES and SPY correlation 0.0923 at 10 ms and 0.0073 at 1 ms; TAQ stamps tens to hundreds of ms late
- [full] https://www.fca.org.uk/publication/occasional-papers/occasional-paper-50.pdf : Aquilina, Budish, O'Neill (FCA Occasional Paper 50): 22% of FTSE 100 volume in races, average race a bit more than half a tick
- [full] https://arxiv.org/pdf/2407.16527 : DeLise (2024): three fill rules against a queue-aware simulator on 10-year Treasury futures; fill rates 85%, 30%, 65% against 60%
- [full] https://arxiv.org/pdf/2409.12721 : Lalor and Swishchuk (2026 version): 767 of 941 ES, 1,269 of 1,929 NQ, 518 of 625 CL and 199 of 224 ZN simulated maker fills were adverse
- [full] https://arxiv.org/pdf/2604.24366 : Dubach (2026): Polymarket feed archive delay median 41.5 ms, p99 6,108 ms; trade direction from the book feed right about 59% of the time
- [full] https://predictmarketcap.com/analysis/prediction-market-arbitrage-study : vendor audit: all 12 of its largest Kalshi against Polymarket gaps failed a one-day freshness check; median fresh gap 0.78c
- [full] https://cryptostruct.com/guides/prediction-market-bot-latency : vendor latency guide: Kalshi feed median 9.4 ms, Polymarket long tail
- [full] https://arxiv.org/pdf/2605.00864 : Cheng, Yang, Zou (2026): Polymarket NBA arbitrage, median episode 3.6 s on a 3.6 to 5.5 s polling cycle
- [full] https://docs.polymarket.com/concepts/order-lifecycle : international Polymarket, reference only: live sports markets can hold a marketable order for a set number of seconds
- [full] https://gamma-api.polymarket.com/markets?closed=false&limit=100&order=volume24hr&ascending=false&tag_id=1 : international Polymarket, reference only: of 100 top sports markets 66 show secondsDelay 1, 27 show 0, 7 show none
- [full] https://clob.polymarket.com/book : international Polymarket, reference only: two live reads, cf-cache-status DYNAMIC, millisecond timestamp within a second of receipt
- [full] https://gambling911.com/prediction-markets/kalshi-delay-implementation-on-order-executions-120925 : news report, December 2025: Kalshi filed a rule that would allow order delays
- [snippet] https://www.cftc.gov/filings/orgrules/rules11262533628.pdf : KalshiEX filing on Rule 13.1, market delays and suspensions with public notice; the site refused the download, read only in a search result
- [abstract] https://arxiv.org/pdf/2612.12087 : Cheung et al. (December 2026): fill time and toxicity modelled together
