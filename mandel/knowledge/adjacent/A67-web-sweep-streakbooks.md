# What the order book knows after a run: one-second books of short crypto up/down markets, and which resting orders fill (web sweep, streakbooks lane)

- **Authors / kind:** survey of microstructure papers, data cards and venue documents. Lead papers: Albers, Cucuringu, Howison and Shestopaloff (maker fills against results after the fill); Gould and Bonart (queue imbalance); Lehalle and Mounjid (imbalance and latency); Young (OpenMarket); Dubach (Polymarket order book).
- **Links:** https://arxiv.org/pdf/2502.18625 · https://arxiv.org/pdf/1512.03492 · https://arxiv.org/pdf/1610.00261 · https://arxiv.org/pdf/2604.24366 · https://huggingface.co/datasets/polydata5/polymarket-updown-5m-ws
- **Coverage confidence:** 0.52 (12 of 23 cited sources opened in full; 10 at abstract level, 1 from a search result). Six of the full ones are papers. The rest are data cards and venue pages, so the count flatters the reading.
- **Date researched:** 2026-12-26. **How much was read:** the six papers were downloaded as full text. The abstract and the sections used here were read, not cover to cover. Web pages were read through a page-reading tool. No data file was downloaded or opened, so no size, depth or late price has been seen and nothing here spends a future test.
- **Selected because:** T-1058 found the reversal side too cheap at the open after a run, while T-967's real fills lost 2.76c in a minute. The recording holds sizes and depth that nobody here has read.

## What it says

- **Size at the best quotes calls the next tick.** Gould and Bonart find a queue imbalance signal in all ten Nasdaq stocks they test. Out-of-sample ROC area is about 0.7 to 0.8 for large-tick stocks and 0.6 to 0.65 for small-tick ones. Bieganowski and Slepaczuk find the same shape in one-second Binance futures books, stronger where the tick is large.
- **It does not follow that a maker can use it.** Albers et al. sent 232,897 minimum-size maker orders in a live week. All the imbalance rules lost after fees. The naive maker lost 0.43 bp a trade, the imbalance maker 0.47 bp, and the version with a cancel rule 0.49 bp.
- **Easy fills are bad fills.** In that study the fill chance is about 30% behind a long own queue and a short other queue. It is over 90% the other way round. Orders with bad results after five seconds almost always filled. DeLise calls this the negative drift of a limit order fill. The same table warns against too much hope: at the back of the queue, where a new order starts, fills lose about as much with a long own queue and a short other one (-0.775 bp) as the other way round (-0.763 bp).
- **The good fill is rare and early.** The best result in their table (-0.06 bp before rebate) is a front place in a long queue against a short one. To get there the order must be posted while the queue is still short, which looks like a bad moment.
- **Speed.** Lehalle and Mounjid show that latency eats the value of watching imbalance. Young finds that quotes on the 15-minute BTC contract answer a large Binance move after a median 347 ms. A two-second cancel is late by that standard.
- **The mid is hard to beat.** Young's 43 features score Brier 0.165 against 0.163 for the mid. Book imbalance and depth were among them.
- **The two tokens share one book.** Dubach says the YES and NO books are structural mirrors. In the venue's own example the NO bid size equals the YES ask size. So Down's bid depth is Up's ask depth, and the missing ask depth can be rebuilt. The recorder's card calls the two books independent, so this must be checked first. That check is the mirror gate. The verifier compared prices only: Up bid plus Down ask is 100c in over 99.99% of two-sided seconds. Sizes are still unread.
- **Trade direction is a trap.** On the public feed it agrees with the chain about 59% of the time (Dubach). Tests here use quotes and sizes only.
- **Top sizes mislead after a shock.** Albers et al. 2021 show that tiny sizes at the top can point the wrong way after a volatility jump. Depth recovers within about 20 best-quote updates in two stock studies.
- **Bettors and runs.** Casino bettors show the gambler's fallacy only after five or more: no significant lean after one to four, and 85% against the run after six or more (Croson and Sundali). T-1058's lean already stands at 1.50c after three. That fits a trader's forecast better than a bettor's habit, but it proves neither.
- **Settlement changed.** The recording used by T-1058 comes from the single-price period. A second public recording starts 2026-08-21 and its card says the market settles on a 60-second average. Polymarket US averages as well. On averages T-1042 found only 51.53% reversals. So the 1.82c may not carry over. The desk's PS-033 on Polymarket US points the other way: ask 53.1c, reversal share 52.5%, +2.99c if every bid filled, which puts the lean near +1.2c about two minutes in (computed by the verifier). A taker lost 1.72c and strict resting fills lost 14.7c.
- **Blank outcomes are the close windows.** T-1058 judged 10,276 of 11,301 rows. This check has been made: with the blanks filled from Coinbase the gain is +1.60c (t 2.5), and with every outcome from Coinbase +1.78c (t 2.8). The null outcomes do not explain the lean.
- **The price does not rise in the first minute.** T-1058 has the reversal mid 1.94c above 50 at the open and 1.44c above at 60 s. If the side is too cheap, the late-window drift must do the work after the first minute.
- **US stream and costs.** Polymarket US sends book levels with quantity, and trades with maker and taker sides, to users with a key. API takers pay 0.0695 x p x (1 - p). Makers pay nothing and get no rebate below $10M a month.

## Evidence quality

**Rating: mixed.** The link from size to the next tick, and the clash between fill chance and result, are solid in stocks and futures. One of them rests on live orders. The step to five-minute binaries is ours: no paper was found on fills in these contracts. T-1058 has t 2.7 on settled results, from one recorder, six weeks and one settlement rule. The three data cards are their makers' own descriptions. One more recording, from January to March 2026, has books only every 10 seconds, too slow for the open. Two sources read at abstract level back the general point only: Linnainmaa (resting orders alone create poor contrarian results) and Qin and Yang (toxic flow goes with worse forecasts).

## What Mandel adopts

- **print-counted-queue-places-streak-bid-between-bounds:** work real prints off the size ahead, to see which bound is near the truth.
- **open-queue-imbalance-next-mid-move:** does the basic stock-market fact hold in this book at all. Read it first among the size tests.
- **open-size-imbalance-separates-good-fills:** one skip rule, cut on the fit days, judged on every accepted order.
- **streak-underpricing-under-averaged-settlement:** check the lean where settlement is an average, as on the US venue. Needs the user to accept a data gate.
- **streak-open-lean-grows-with-run-size:** does the price already know the size of the run.
- **imbalance-flip-cancel-beats-random-cancel:** pull the bid when the book turns over, with a real delay, and beat random cancels. Low prior.

## What Mandel holds loosely or rejects

- Held loosely: T-1058's 1.82c until the averaged settlement is tested.
- Dropped by the verifier: filling the blank outcomes (already read), the late-window drift (follows from numbers already read), depth by side (either sign fits either story), the ten-group table (kept as a report), the joint test (decides nothing) and the US shadow (too small and too early).
- Rejected by the verifier: judging a cancel or skip rule on strict fills alone. Those fills start as losses, so any cancel looks good.
- Held loosely: BTC, ETH and SOL as the good group. It was seen after the read.
- Rejected: hunting for the best coin or hour. A third against a third has a standard error near 1.7c, so luck would win.
- Rejected: following the imbalance as a taker. The live study lost 1.96 bp a trade after fees, and here the fee is 1.74c at 50c.
- Rejected: any use of recorded trade direction from the public feed.
- Not proposed: the breakaway rule again. T-1072 found nothing and its worst-case fills lost 4.62c.
- Not proposed: a larger bid when the book looks good. A rule for live orders may only skip, cancel or shrink.

## Design implications

**1. One fixed split.** Windows that start before 2026-05-04 00:00 UTC are for cuts. 2026-05-04 to 2026-05-18 is held out and read once. The held-out days are clean for sizes and depth. They are not clean for T-1058's prices and outcomes, which were read over the whole period.

**2. Mirror gate first.** Compare Up bid size with Down ask size, second by second, before any price result is printed. If fewer than 95% match, the depth tests stop.

**3. Order of work.** The print-counted queue and the next-move test come first. The cancel rule runs only if the next-move test passes. The size tests use all windows, not just runs, because runs alone have too few rows.

**4. Judge on 60-second marks where possible.** Settled results have a standard error of about 0.68c on all of T-1058's rows. The 60-second mid had about 0.28c (both computed from the stored t values).

**5. One family.** Every judged cell that reads the held-out days counts in one Holm correction.

**6. A pass is not a trade.** The international book is read-only here. A winner must be confirmed on Polymarket US's own stream, on paper, with its cut frozen. Only the user can start a live order.

**7. Data steps.** Sizes must be cut again from the public files. Prints of closed windows come from the venue's keyless v2 trades route, newest first; six pages covered one busy window. The gated recording needs the user to accept its terms.

## Sources used

- Data card: one-second best bid and ask, sizes at both, bid depth within 5c in USDC, outcome inferred from the last bid and null near edges, CC0. https://huggingface.co/datasets/kachoio/polymarket-5-minute-crypto-up-down-markets (full)
- Data card: raw book and trade frames for seven coins from 2026-08-21, settled on a 60-second average, gated, CC-BY-4.0. https://huggingface.co/datasets/polydata5/polymarket-updown-5m-ws (full)
- Data card: ten-level books every 10 seconds from 2026-01-09 and trades from 2026-01-27, both to 2026-03-13, with venue outcomes, MIT. https://huggingface.co/datasets/BrockMisner/polymarket-crypto-5m-15m (full)
- Gould and Bonart: queue imbalance predicts the next mid move; out-of-sample ROC area about 0.7 to 0.8 for large-tick and 0.6 to 0.65 for small-tick Nasdaq stocks. https://arxiv.org/pdf/1512.03492 (full)
- Albers et al.: 232,897 live minimum-size maker orders; fill chance and result after the fill are negatively linked; imbalance rules all lose. https://arxiv.org/pdf/2502.18625 (full)
- Lehalle and Mounjid: imbalance predicts price moves, participants differ in the imbalance at which they are filled, and latency eats the gain. https://arxiv.org/pdf/1610.00261 (full)
- Young: 43 book and flow features give Brier 0.165 against 0.163 for the mid on 15-minute markets; quotes answer large Binance moves after a median 347 ms. https://arxiv.org/pdf/2607.26245 (full)
- Dubach: the YES and NO books are structural mirrors; trade direction read from the public feed agrees with the chain about 59% of the time. https://arxiv.org/pdf/2604.24366 (full)
- Croson and Sundali: casino bets after streaks; no lean after 1 to 4, a significant lean against the streak at 5 or more, 85% at 6 or more. https://www.stat.berkeley.edu/~aldous/157/Papers/croson.pdf (full)
- Cont, Kukanov and Stoikov: order flow imbalance at the best quotes explains short price moves, with average R2 of 65% in 50 US stocks. https://arxiv.org/pdf/1011.6402 (abstract)
- Hendershott and Menkveld: price pressure from intermediary inventory, 0.49% on average with a half life of 0.92 days in NYSE stocks. https://faculty.haas.berkeley.edu/hender/price_pressures.pdf (abstract)
- Bieganowski and Slepaczuk: one-second Binance futures books 2022 to 2025; imbalance matters more where the tick is large (abstract and section 6.1 read). https://arxiv.org/pdf/2602.00776 (abstract)
- Albers et al. 2021: top-of-book imbalance misleads after volatility spikes because the top sizes are tiny (abstract and the feature section read). https://arxiv.org/pdf/2108.09750 (abstract)
- DeLise: limit order fills coincide with adverse price moves. https://arxiv.org/pdf/2407.16527 (abstract)
- Lalor and Swishchuk: realistic fill chances and adverse fills change simulated results. https://arxiv.org/pdf/2409.12721 (abstract)
- Degryse et al.: depth and spread return within about 20 best limit updates after an aggressive order. https://dare.uva.nl/id/84569e65-bf29-4378-aa86-936157b871c3 (abstract)
- Xu et al.: spread and depth recover within 20 best limit updates in Chinese stocks. https://arxiv.org/pdf/1602.00731 (abstract)
- Linnainmaa: contrarian trades and poor results after trades arise mechanically from resting limit orders. https://ideas.repec.org/a/bla/jfinan/v65y2010i4p1473-1506.html (abstract)
- Qin and Yang: on-chain trades; markets with more toxic flow forecast worse. https://arxiv.org/pdf/2606.04217 (abstract)
- Moallemi and Yuan: value of queue position in large-tick stocks (download failed, search result only). https://drupalgsb-test.paas.cc.columbia.edu/sites/default/files-efs/pubfiles/25461/queue-value-2016.pdf (snippet)
- Polymarket US markets stream: full book levels with sizes, and trades with maker and taker sides; needs an API key. https://docs.polymarket.us/api-reference/websocket/markets.md (full)
- Polymarket US fees: taker 0.0695 x p x (1-p) by API, no maker fee, no maker rebate below $10M a month. https://docs.polymarket.us/fees.md (full)
- International venue book fields; in its example the NO bid size equals the YES ask size at the matching price. https://docs.polymarket.com/market-data/prices-order-books.md (full)
- Repos: T-1058, T-1072, T-967, T-1042, T-1011, T-1043 to T-1050, T-1068, T-1069 in the registry; the 2026-12-25 five-minute file; the prediction desk's register (PS-014, PS-016, PS-023, PS-024, PS-033, PS-034, PS-036).
