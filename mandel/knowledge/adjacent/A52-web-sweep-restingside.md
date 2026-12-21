# What the resting side earns on Kalshi short-horizon BTC markets, and how fast it is picked off (web sweep 8, lane restingside)

- **Authors / kind:** Kalshi venue documentation and live API reads (series fee types, dated fee changes, market maker program, Liquidity Incentive Program, crypto settlement rules, trades, candles, orderbook and WebSocket specs, rate limits); Bartlett and O'Hara on adverse selection at Kalshi; Zang, Andrade and Nakajima on Polymarket BTC 5-minute makers; Conrad and Wahal on the term structure of realized spreads; Fu, Li, Musto and Pearson on 0DTE customer limit orders; a self-reported Polymarket crypto maker replay; and Mandel's own CRYPTO15 and Result 18 records.
- **Links:** https://api.elections.kalshi.com/trade-api/v2/series/KXBTC15M · https://api.elections.kalshi.com/trade-api/v2/series/fee_changes?show_historical=true · https://help.kalshi.com/en/articles/13823819-fees · https://help.kalshi.com/incentive-programs/liquidity-incentive-program · https://conference.nber.org/conf_papers/f243677.pdf · https://arxiv.org/pdf/2609.20017 · https://docs.kalshi.com/websockets/orderbook-updates
- **Coverage confidence:** 0.76 (19 of 25 cited web sources opened in full, 3 at abstract or partial level, 2 as search snippets, 1 not opened).
- **Date researched:** 2026-12-21. **How much was read:** Bartlett and O'Hara was read as extracted full text (abstract, introduction, data section, section 4.1 and section 5.2). Zang et al. was read for its introduction and its data appendix. Conrad and Wahal and Fu et al. were read for abstract and introduction. Settlement Manipulation in Prediction Markets was read to 100,000 of 262,426 characters. All Kalshi documentation pages and API reads were read in full; the incentive programs read covers the first page of 200 active rows only. The Kalshi fee schedule PDF returned 429 and was left alone. Cheung et al. and Dubach are search snippets.
- **Selected because:** T-933 was registered today from a private trade record that was not chosen at random. It needs a random-ticker replication, a strict version that counts the queue ahead, and a forward recorder before anything else. Mandel already has two measured fails next door (CRYPTO15 S3 and the Up/Down paired maker), and one near miss (touch maker +0.8c at queue front, 0 on strict fills).

## What it says

- **Makers pay nothing on these series.** KXBTCD and KXBTC15M both report fee_type quadratic with fee_multiplier 1. Kalshi's get-series docs list four fee types; only quadratic_with_maker_fees and quadratic_with_combo_maker_fees carry maker fees. The dated fee-change list (125 rows) has only two crypto rows, KXBTCY and KXETHY set to multiplier 0 on 2026-02-26. The repo's CRYPTO15 pre-registration says the same: quadratic fees, so makers pay nothing. T-933 charges a 0.0175 p(1-p) maker fee. That is conservative and cannot make a false pass, but the replication should charge the series' own fee and show the 0.0175 row as a sensitivity.
- **Settlement is a 60-second average.** KXBTC15M settles on the simple average of 60 seconds of CF Benchmarks BRTI before close, against the same average before open. KXBTCD settles hourly on the same rule: per its series page, 60 RTI prices are collected in the last minute before expiration and averaged (verifier correction; the earlier text said only "BRTI hourly"). Inside the last minute part of the outcome is already observed, on both series.
- **Tick grids differ.** A live KXBTC15M market reads price_level_structure tapered_deci_cent: 0.001 ticks below 0.10 and above 0.90, 0.01 ticks in between. KXBTCD reads linear_cent. A tick-regime discontinuity at 0.10 and 0.90 is a free natural experiment on queue value.
- **Incentive programs.** The market maker program page lists KXBTC and KXBTCD among covered products (98% of each 1h increment), not KXBTC15M. Designated makers get reduced fees and adjusted position limits after a review of resources, experience and reputation. The Liquidity Incentive Program is open to most regular US members, excludes affiliates, introducing brokers, FCMs and their customers, scores 1-second random snapshots, and ends 2027-01-01. The first page of 200 active programs showed no BTC or ETH market.
- **What public data can and cannot see.** Trades are keyless and carry taker_outcome_side, taker_book_side, price, count and created_time; the docs do not state the timestamp precision, but live reads on 2026-12-21 carry microseconds (e.g. 03:35:30.137557Z; verifier check, live endpoint only, historical precision unchecked). One-minute candles are keyless, stamped by end_period_ts, 5,000 periods per request. The REST orderbook is keyless but gives aggregate level sizes only, bids only, with no timestamp or sequence number. The orderbook WebSocket needs an API key and gives level deltas with seq and ts_ms; individual orders are never shown. So the queue ahead can be counted from public level sizes, but cancels at a level are visible only with a key. The Basic read budget is about 20 requests a second; unauthenticated limits are separate and unstated.
- **Kalshi makers earn little on broad-based markets.** Bartlett and O'Hara (41.6 million trades, July 2021 to March 2026) find makers on broad-based markets (index, crypto, economic ranges) earn 0.82 cents per contract to settlement before fees, with a 53.9% win rate, against 1.91 cents on single-name markets. On broad-based markets VPIN does not predict maker losses (OLS t 0.56), because one-sided flow on a Bitcoin contract follows a moving price that can reverse. They could not measure a 5 to 30 minute realized spread: with hourly candles over 91% of trades share the same mid at 5 minutes.
- **On Polymarket BTC 5-minute, skilled makers earn at settlement.** Zang et al. (738,393 trades in about 24 hours) find 91.4% of persistent makers' profit arrives at settlement, almost all of it from buying the side priced 0.50 to 1.00, and their held inventory wins 56.8% of the time. This is the international book, a read-only reference.
- **The markout horizon decides the answer.** Conrad and Wahal show realized spreads fall with horizon from 100 ms to 600 s, and that the slope steepens with speed competition; in 2012 aggregate realized spreads were negative beyond one second. Cheung et al. (snippet) fix each stock's horizon where the signed markout reaches 90% of its terminal value. A self-reported Polymarket crypto replay had +6c of model edge at the decision and -7c by settlement.
- **Missed fills are cheap in 0DTE.** Fu et al.: customer limit orders at the mid fill 50% early and 62% late; replacing an unfilled order after a second adds $0.006 to $0.007 of adverse selection to a $0.05 half-spread, so all-in cost is about half a marketable order.
- **Mandel's own record.** CRYPTO15 (2026-10-05): a two-sided 100-lot maker at the best bid on KXBTC15M/ETH/SOL, requoted each minute and held to settlement, lost $31.62 per market on through fills (t -10.21, -2.9%), FAIL. Result 18b: the Polymarket Up/Down paired maker lost in all 60 cells, 0 of 701 unpaired legs won. On a single Kalshi book YES and NO are one book, so pairing is not a separate idea there. Also (verifier addition): CRYPTO15 S3 on "touch" fills lost -$13.12 per market (t -6.19), and the 2026-10-01 Kalshi survey (docs/SURVEY_2026-10-01.md, ledger FAIL) found crypto YES-favourite maker bids lost -3.1c per contract on through fills (107 fills) held to settlement.

## Evidence quality

**Rating: mixed.** The venue facts are documentation and live API reads and are solid. The Kalshi adverse selection paper is careful but measures to settlement with hourly quotes and ignores fees, and lumps crypto with index and macro markets. The Polymarket maker evidence is one day on another venue. The equity horizon and 0DTE results are rigorous but from markets with millisecond quoting. No source measures short-horizon maker markouts on Kalshi BTC series. Mandel's CRYPTO15 fail is the closest direct evidence, and it points against the resting side.

## What Mandel adopts

- `kxbtc-maker-markout-random-ticker-replication`: T-933 on a seeded random-ticker draw outside the private windows, clustered by event close, ETH twin, series' own maker fee. This removes the selection-chosen sample problem. Upper bound only.
- `kxbtc-queue-counted-strict-fill-recorder`: forward, keyless REST recorder with virtual joins at random times; queue ahead from public level sizes; queue-counted fills decide. Keyed upgrade via the WebSocket.
- `kxbtc15m-maker-price-signature-to-settlement`: does the maker markout keep falling after +5 minutes? Fixes T-933's horizon by the price-signature rule.
- `kxbtc-maker-pickoff-curve-after-spot-move`: markout after a 10 bp Coinbase move in the prior 30 s, then a 30 s stand-aside rule on strict fills.
- `kxbtcd-multi-strike-sweep-maker-markout`: fills inside multi-strike sweep strings against isolated fills.
- `kxbtc-maker-markout-by-digital-gamma`: markout by distance to strike in sigma units near expiry; the digital gamma (binary gamma) pick-off.
- `kxbtc15m-averaging-window-maker-loss`: fills inside the final 60 s against fills 2 to 5 minutes out.
- `kxbtc15m-tapered-tick-tail-markout`: tick-regime discontinuity at 0.10 and 0.90 on the tapered_deci_cent grid (low prior).
- `kxbtc15m-passive-then-take-entry-cost`: the missed-fill cost of a passive-then-take entry against taking at once. Execution only.
- `kxbtc15m-resting-favourite-buy-to-settlement`: one-sided maker buys of the 0.50-0.80 side (low prior).

## What Mandel holds loosely or rejects

- Bartlett and O'Hara's 0.82c is before fees and to settlement, on all broad-based markets. It is not a crypto 15-minute number.
- The Polymarket 5-minute maker profits come from persistent makers who quote in a way Mandel cannot reproduce, and on a venue barred to US persons for trading.
- Rejected: any paired YES plus NO maker on Kalshi BTC. Result 18b and the single-book structure already settle it.
- Rejected: LIP-driven quoting on crypto. No active BTC program was seen on the first page and the program ends 2027-01-01 (T-851 covers the sunset).
- Rejected: joining the market maker program. It needs a review and obligations Mandel cannot meet, and KXBTC15M is not covered.
- Held loosely: Coinbase as a BRTI proxy. BRTI is a multi-exchange index; licensing of a real-time feed was not checked.

## Design implications

- Order: random-ticker replication first (keyless, now). If it fails, park the maker idea on these series and skip the recorder. If it passes, run the price-signature check on the same prints before starting the recorder.
- Cluster by event close time, not ticker. KXBTCD strikes in one event share one BTC path.
- Charge maker fee 0 on fee_type quadratic, by trade date from /series/fee_changes; show the 0.0175 row.
- Check Kalshi created_time precision before any seconds-level test (pick-off curve, sweep strings).
- Keyless now: trades, 1-minute candles, settlement, fee changes, REST orderbook polling, Coinbase public trades. Needs keys: the Kalshi WebSocket (level deltas with ts_ms, cancels visible) and real fills from a Kalshi account for true queue position. Nothing here needs an order.
- Report at-or-through, front-of-queue and queue-counted rows every time. Only queue-counted decides.

## Sources used

- Kalshi KXBTC15M series (full): https://api.elections.kalshi.com/trade-api/v2/series/KXBTC15M
- Kalshi KXBTCD series (full): https://api.elections.kalshi.com/trade-api/v2/series/KXBTCD
- Kalshi get-series docs (full): https://docs.kalshi.com/api-reference/market/get-series
- Kalshi fee changes (full): https://api.elections.kalshi.com/trade-api/v2/series/fee_changes?show_historical=true
- Kalshi fee schedule PDF, not opened (429): https://kalshi.com/docs/kalshi-fee-schedule.pdf
- Kalshi market maker program page (full): https://help.kalshi.com/en/articles/13823819-fees
- Kalshi Liquidity Incentive Program (full): https://help.kalshi.com/incentive-programs/liquidity-incentive-program
- Kalshi incentive programs, first page (full): https://api.elections.kalshi.com/trade-api/v2/incentive_programs?status=active&limit=200
- Kalshi crypto markets help (full): https://help.kalshi.com/en/articles/13823838-crypto-markets
- Kalshi open KXBTC15M and KXBTCD markets (full): https://api.elections.kalshi.com/trade-api/v2/markets?series_ticker=KXBTC15M&status=open&limit=2 ; https://api.elections.kalshi.com/trade-api/v2/markets?series_ticker=KXBTCD&status=open&limit=3
- Kalshi candlesticks, orderbook, trades, orderbook WebSocket, rate limits, fee rounding docs (full): https://docs.kalshi.com/api-reference/market/get-market-candlesticks ; https://docs.kalshi.com/api-reference/market/get-market-orderbook ; https://docs.kalshi.com/api-reference/market/get-trades ; https://docs.kalshi.com/websockets/orderbook-updates ; https://docs.kalshi.com/getting_started/rate_limits ; https://docs.kalshi.com/getting_started/fee_rounding.md
- Bartlett and O'Hara (full): https://conference.nber.org/conf_papers/f243677.pdf
- Settlement Manipulation in Prediction Markets (partial, first 100,000 characters): https://arxiv.org/html/2606.31675
- Zang, Andrade, Nakajima (full; introduction and data appendix read): https://arxiv.org/pdf/2609.20017
- Conrad and Wahal (abstract and introduction): https://conference.nber.org/conf_papers/f90128/f90128.pdf
- Fu, Li, Musto, Pearson (abstract and introduction): https://www.sec.gov/files/dera-hope-reasonable-prc-2503.pdf
- suhjy1 trading_crypto_showcase README (full, self-reported): https://github.com/suhjy1/trading_crypto_showcase
- Cheung et al. (snippet): https://arxiv.org/pdf/2612.12087
- Dubach (snippet): https://arxiv.org/abs/2604.24366
- Repo: /home/user/pointless-repo/docs/CRYPTO15_2026-10-05.md ; /home/user/pointless-repo/docs/CRYPTO15_PREREG_2026-10-05.md ; /home/user/pointless-repo/research/crypto15/analyze.py ; /home/user/pointless-repo/docs/EDGE_VERDICT_2026-09-23.md (Results 15, 18b, 24) ; /home/user/polymarket-arbitrage/mandel/theories/registry.json (T-933, T-917, T-794, T-763, T-848, T-851).
