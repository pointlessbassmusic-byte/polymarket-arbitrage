# Order-book imbalance and lead-lag on US-legal crypto perpetuals: what survives the fee (web sweep, perpsmicro lane)

- **Authors / kind:** survey of microstructure papers and venue documents. Lead papers: Cont-Kukanov-Stoikov (order flow imbalance), Gould-Bonart (queue imbalance), Stoikov (microprice), Albers-Cucuringu-Howison-Shestopaloff (Bitcoin fragmentation, with net-of-fee and live results), Kim-Hansen (quarter-hour effect in crypto perps). Venue sources: the KalshiEX perpetuals fee filing to the CFTC and the Kalshi perps API docs; Coinbase US perp-style futures from secondary sources only.
- **Links:** https://www.cftc.gov/filings/orgrules/rules10182634487.pdf · https://arxiv.org/abs/2108.09750 · https://arxiv.org/html/2607.09426 · https://docs.kalshi.com/margin · https://arxiv.org/abs/1512.03492
- **Coverage confidence:** 0.44 (11 of 25 cited sources opened in full; 4 at abstract level; 6 from search snippets; 4 not opened because the site refused: two Kalshi pages with HTTP 429, two Coinbase pages with 403 or a bot challenge).
- **Date researched:** 2026-12-17. **How much was read:** the full Kalshi fee filing (16 pages, via text extraction), the Albers et al. paper's fee table, PnL sections and live trading section, the Bieganowski-Slepaczuk paper, the first 100k of 176k characters of Kim-Hansen, seven Kalshi perps doc pages. Abstracts of Cont-Kukanov-Stoikov, Gould-Bonart, Cont-Cucuringu-Zhang and Jeon.
- **Selected because:** Hurst's Kalshi perps lead-lag test (BTC perp leads the US500 perp off-session) was killed on 2026-12-10 (1,051 hours, t +1.38, follow rule -3.84 bp an hour). Its order-book imbalance test on 8 Kalshi perps is overdue and unread. This lane asks what the literature says that test should find, and which variant could still pay.

## What it says

- **Order flow imbalance is mostly a same-time effect.** Cont-Kukanov-Stoikov find price change is linear in OFI at the best quotes, with a slope that falls as depth grows. That is explanation, not forecast. Cont-Cucuringu-Zhang find lagged cross-asset OFI does improve forecasts, but only at short horizons, and it decays quickly. Kolm-Turiel-Westray (snippet) put the useful horizon at about two average price changes.
- **Queue imbalance and the microprice predict the next tick.** Gould-Bonart: queue imbalance predicts the direction of the next mid move on 10 Nasdaq stocks, strongly for large-tick books. Stoikov's microprice (snippet) beats the mid and the weighted mid as a short-horizon estimate. Cartea-Donnelly-Jaimungal (snippet): L1 book imbalance predicts the sign of the next market order, and using it to place limit orders cuts adverse selection.
- **The only net-of-fee crypto study read in full says takers lose.** Albers et al. (14 BTC markets, February 2021) forecast 500 ms returns with R^2 of 10% to 37%. Their taker rule makes about +11000 bp gross over two test days. At default taker fees (4 to 7.5 bp) every cell is negative, mean -18899 bp. At the lowest VIP fees (1.5 to 7.5 bp) the mean is still -9621 bp. They also build a leader-lagger network and find a market's fee regime decides whether it leads or lags.
- **Their live maker paid only through the rebate.** A signal-driven maker on the Bybit BTC perpetual (2021-07-08 to 07-13, 1.537M USD filled) lost 4.4749 bp per round trip before rebates and made +0.5251 bp after a 5 bp rebate. A naive maker lost 6.8184 bp. Kalshi pays no maker rebate on perps.
- **Slow clock-phase flow is real but small.** Kim-Hansen (six Binance USDT perps, 2021-01 to 2024-10): bursts at one-minute, five-minute and quarter-hour boundaries come from scheduled algorithms. Quarter-hour opening order imbalance predicts returns over four to twelve hours (95% significant for four of six contracts). Openings at one and five minutes show little. Their own estimate of the predictable part of the quarter-hour OPENING return is about 0.5 bp per boundary, about one-tenth of a 5.0 bp taker fee (a 2.0 bp maker fee over the sample). The 4-12 hour imbalance effect is a separate, second-stage number: the interquartile effect of the "public" component of opening imbalance is 0.9, 9.8 and 16.9 bp at 4, 8 and 12 hours (Appendix Table A.10, cross-asset means, block-bootstrap t 0.4, 2.0, 2.5; the lagged-flow component 5.0-6.4 bp, t 2.6 to 1.6), with R^2 of 0.05% to 0.18%. [Verifier, 2026-12-17: unit confirmed from the PDF; the earlier text conflated the 0.5 bp opening-return figure with the 4-12 h imbalance effect.]
- **A result that looks too good.** Bieganowski-Slepaczuk (Binance perps, 1 s data, 3 s target) report taker annualised returns of 0.13 for BTC and 4.06 to 7.00 for ENJ, ETC and ROSE, without a stated fee in the tables. Makers were not significant. By the house rule this is a leak until found.
- **Order flow is second to book state.** Jeon (abstract, Binance BTC and ETH futures 2023-2026): order flow adds value only on top of the L2 liquidity state; for BTC only in isolated five-minute passes. Silantyev (snippet, BitMEX 2018): trade flow explains price change better than OFI on a thin, slow-updating book.
- **Kalshi perps fees (KalshiEX filing, self-certified 2026-10-19, effective on or after 2026-10-30).** Crypto, self-clearing members, tier 0: taker 0.0400% (4 bp), maker 0.0200% (2 bp). Crypto through an FCM, tier 0: taker 0.1200% (12 bp), maker 0.0200%. Makers pay 0 from the $10M tier. Index and metals perps are charged 0.06x base: FCM tier 0 taker 0.0072% (0.72 bp), maker 0.0012%. The fee tier API returns the account's own rate. Mandel's earlier cost note of 16 to 18 bp round trip for Kalshi perps sits between the SCM (8 bp) and FCM (24 bp) taker round trips.
- **Already measured on Kalshi perps (Hurst, RESEARCH addendum 29, added by the verifier from the repo).** On the public tape with taker side (6.0 million trades), a maker's 5-minute markout net of a 2 bp fee is negative on every crypto perp: BTC -2.0 bp (t -25, 1.07M trades), ETH -2.2 (t -54), SOL -2.3, XRP -3.0, DOGE -1.6, SHIB -13.1; gold -1.8, silver -3.7; US500 +1.4 (t 0.8, 8 days only). Gross of fee, makers earn about 0. Hurst's taker-flow rules had |t| <= 2.5. Hurst's books are snapshots every 15 s, held on the desk's server, and the registered kalshi-book-imbalance read (due 2026-11-12) is still overdue. Live fills: BTC book spread 0.2 bp at first snapshot; $50-$500 US500 orders filled about 1 bp from mid.
- **Kalshi perps data.** Public trades with a taker side, order book snapshots and historical funding rates declare no security scheme. There is no book history endpoint, so only Hurst's recorder has books. Crypto perps fund every 8 hours at 12:00 AM, 8:00 AM and 4:00 PM ET. Price banding anchors on an external reference "such as the NBBO or Pyth".
- **Coinbase US perp-style futures.** Nano BTC (0.01 BTC, five-year term, from 2025-07-21; CFTC certification, snippet). The Block says fees start at 0.02% per contract. Funding is hourly per a Coinbase help snippet; the page itself returned 403. The repo's own note records an hourly funding_rate of 0.000015 on BIP-20DEC30-CDE on 2026-10-14. The exact US exchange fee was not confirmed this run.

## Evidence quality

**Rating: mixed.** The same-time OFI and queue imbalance results are rigorous and replicated in equities. The net-of-fee evidence in crypto is thin: one full study with a two-day test window and one week of live trading (Albers et al.), one paper whose own numbers say the effect is a tenth of the fee (Kim-Hansen), and one paper with returns too large to trust (Bieganowski-Slepaczuk). Nothing published covers Kalshi or Coinbase US perps. The fee facts are primary (a CFTC filing and venue docs).

## What Mandel adopts

- **kalshi-us500-perp-follows-es-globex:** the same-underlying version of Hurst's killed test. ES is the deep market on the identical index; measure the follower lag at one minute first.
- **kalshi-btc-perp-follows-coinbase-spot:** the same structural measurement for crypto, Coinbase spot as the deep reference.
- **kalshi-us500-perp-maker-follow-es:** the maker version, where the index fee is near zero and a lag could pay.
- **kalshi-crypto-perp-maker-follow-coinbase:** the crypto maker version, low prior because Kalshi charges makers 2 bp where Bybit paid 2.5 bp.
- **kalshi-perp-imbalance-skip-maker:** a touch maker that steps out of the thin side, the book-state cousin of T-793.
- **kalshi-perp-queue-imbalance-next-move:** the Gould-Bonart check on Hurst's books, a prerequisite with no trade.
- **kalshi-perp-ofi-taker-fee-breakeven:** Hurst's overdue imbalance test, pre-registered to fail, with the break-even fee as the main output.
- **kalshi-perp-own-flow-vs-outside-price:** whether Kalshi perps are price-takers, which decides which book any imbalance test should read.
- **quarter-hour-opening-imbalance-8h-oos:** Kim-Hansen's slow clock-phase flow, out of their sample on Coinbase, executed on Kalshi perps.
- **kalshi-perp-pre-funding-premium-decay:** premium path in the hour before each funding stamp (needs a forward record).
- **kalshi-us500-perp-es-reopen-gap:** the perp's gap to ES at the CME reopen (needs off-session coverage confirmed).

## What Mandel holds loosely or rejects

- Any taker rule on raw imbalance at seconds horizons on Kalshi crypto perps. At 8 to 24 bp round trip it is dead on arrival given Albers et al. and Kim-Hansen. It is registered once, to read the break-even fee, not as a strategy.
- Bieganowski-Slepaczuk's large taker returns. No fee in the tables and a 3 s horizon on Binance. Not a prior for anything.
- Cross-asset lead-lag between different perps (BTC to US500). Hurst's test killed it; the literature says cross-asset OFI decays fast.
- Offshore venues (Binance, Bybit) are evidence only, never venues.
- Coinbase US perp fees until the filing or the fee page is read.

## Design implications

- Report every imbalance result as a break-even fee. One gross number then answers every tier (SCM 4 bp, FCM 12 bp, index 0.72 bp) and the post-$10M zero maker fee.
- On a thin venue the leader's book is the signal and the thin book is the execution venue. Test the follower lag before any own-book imbalance.
- Index perps are the cheap place to test. Their taker fee is 0.06x the crypto fee, and CME supplies a deep leader on the identical index. This is the Fed-edge property in perp form.
- Makers need strict through-fills with queue counted (Result 15 addendum 3). Albers et al.'s signal maker beat a naive one by about 2.3 bp but was still negative before the rebate.
- Keep the clock-phase and funding stamps in the event design: Kalshi crypto perps fund at 00:00, 08:00 and 16:00 ET, so an 8-hour hold always crosses one stamp.
- Key every candle feed by close time (Yahoo stamps intraday bars by open time).

## Sources used

- KalshiEX, Exchange Fee Schedule (Perpetual Futures Contracts) Update, CFTC filing, 2026-10-19. https://www.cftc.gov/filings/orgrules/rules10182634487.pdf (full)
- Kalshi docs: fee tier rates https://docs.kalshi.com/margin-rest/fees/get-fee-tier-rates.md ; perps overview https://docs.kalshi.com/margin ; trades https://docs.kalshi.com/margin-rest/market/get-trades ; order book https://docs.kalshi.com/margin-rest/market/get-market-orderbook ; historical funding https://docs.kalshi.com/margin-rest/funding/get-historical-funding-rates ; price banding https://docs.kalshi.com/margin/price-banding (all full)
- Albers, Cucuringu, Howison, Shestopaloff (2021), Fragmentation, Price Formation, and Cross-Impact in Bitcoin Markets. https://arxiv.org/abs/2108.09750 (full: fee table, PnL and live sections)
- Kim, Hansen (2026), The Quarter-Hour Effect. https://arxiv.org/html/2607.09426 (full, first 100k of 176k characters)
- Bieganowski, Slepaczuk (2026), Explainable Patterns in Cryptocurrency Microstructure. https://arxiv.org/html/2602.00776v1 (full)
- The Block, Coinbase launches perpetual futures (2025-07-22). https://www.theblock.co/post/363796/coinbase-launches-perpetual-futures (full)
- Jeon (2026), When Does Order Flow Matter? https://arxiv.org/abs/2607.09230 (abstract)
- Cont, Kukanov, Stoikov, The Price Impact of Order Book Events. https://arxiv.org/abs/1011.6402 (abstract)
- Gould, Bonart, Queue Imbalance as a One-Tick-Ahead Price Predictor. https://arxiv.org/abs/1512.03492 (abstract)
- Cont, Cucuringu, Zhang, Cross-Impact of Order Flow Imbalance in Equity Markets. https://arxiv.org/abs/2112.13213 (abstract)
- Kolm, Turiel, Westray (2023), Deep Order Flow Imbalance. https://papers.ssrn.com/abstract=3900141 (snippet)
- Stoikov (2018), The micro-price. https://ideas.repec.org/a/taf/quantf/v18y2018i12p1959-1966.html (snippet)
- Silantyev (2019), Order flow analysis of cryptocurrency markets. https://link.springer.com/doi/10.1007/s42521-019-00007-w (snippet)
- Cartea, Donnelly, Jaimungal (2018), Enhancing trading strategies with order book signals. https://econpapers.repec.org/RePEc:taf:apmtfi:v:25:y:2018:i:1:p:1-35 (snippet)
- Price Discovery in Cryptocurrency Markets (thesis). https://arxiv.org/abs/2506.08718v1 (snippet)
- Coinbase Derivatives nano Bitcoin Perp Style Futures certification. https://www.cftc.gov/sites/default/files/filings/ptc/25/06/ptc06262524818.pdf (snippet)
- Not opened: https://help.coinbase.com/coinbase/derivatives/us-perpetual-futures-overview (403); https://www.cftc.gov/filings/orgrules/rules08032613651.pdf (bot challenge); https://kalshi.com/perpetuals/learn/funding-rate (429); https://kalshi.com/research/kalshi-research-american-perpetuals.pdf (429)
- Repo: /home/user/pointless-repo/CLAUDE.md (measured results); /home/user/polymarket-arbitrage/mandel/theories/registry.json; mandel/theories/THEORIES.md (Kalshi perps cost note); mandel/strategies/underlying.json (Coinbase CDE funding note).
