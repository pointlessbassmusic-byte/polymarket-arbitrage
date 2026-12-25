# Five-minute crypto up/down windows: how reversal changes with the horizon, and what is left for a small account (web sweep, fiveminute lane)

- **Authors / kind:** survey of microstructure papers, venue documents and live keyless answers. Lead papers: Kitron and Wengrowicz (15-minute reversal in 183 coins); Kim and Hansen (the quarter-hour effect); Dai, Jia and Yu (settlement manipulation); De Nicola (Bitcoin intraday autocorrelation); Young (OpenMarket).
- **Links:** https://arxiv.org/pdf/2608.21888 · https://arxiv.org/pdf/2607.09426 · https://skbi.smu.edu.sg/sites/skbi.smu.edu.sg/files/Research/Settlement%20Manipulation%20in%20Prediction%20Markets.pdf · https://ledger.pitt.edu/ojs/ledger/article/download/213/212/1232 · https://docs.polymarket.us/fees.md
- **Coverage confidence:** 0.69 (24 of 35 cited sources opened in full; 4 at abstract level, 3 from search results, 4 not opened). Eight of the 24 are papers; the rest are web pages, venue documents or data cards, so the count flatters the reading.
- **Date researched:** 2026-12-25. **How much was read:** the papers were downloaded as full text. The main text of Kitron and most of the introduction and empirical parts of Dai were read. In the others the abstract and the sections used here were read, not cover to cover. Web pages were read through a page-reading tool. About 25 keyless requests went to Polymarket US. No reversal rate, return or price error was computed here, so nothing in this file spends a future test.
- **Selected because:** T-965 is supported at 15 minutes, T-1042 just missed at 5 minutes, and the user asked if the rules can run on 5-minute markets.

## What it says

- **The effect is known, and it is a sign edge.** Kitron and Wengrowicz find 15-minute reversal in 90% of 183 Binance pairs and in 2.7% of 187 US stocks. Return autocorrelation is near zero on the big coins. The reversal is in direction, not in size. BTC accuracy is 52.3%. This sign reversal agrees with T-965.
- **It is too small for spot.** Their gross edge peaks near 1.3 bp a trade against a 5 bp round trip. At 5 minutes it is 0.15 bp. A fixed-payout contract pays on direction alone, so it is the natural place for this effect. The crowd there knows it too.
- **The horizon curve.** Kitron: mean AUC 0.536 at 15 minutes, 0.521 at one hour, 0.496 at four hours. De Nicola, older Bitstamp data: autocorrelation -0.1016 at 5 minutes, -0.0575 at 15, -0.0557 at one hour, -0.0858 at two hours. T-1042 with its reported rows, after runs of three or more: 51.53% at 5 minutes and 53.46% at 15 on averages, and 52.46% and 53.75% on closes. No source opened gives 5, 10, 15, 30 and 60 minutes on one scoring.
- **Bid-ask bounce is a real worry at 5 minutes.** De Nicola says his 1 and 5 minute numbers are mainly microstructure. At 15 minutes Kitron leaves out one bar and keeps 71% of the excess. Quote midpoints also reproduce it. With flat bars dropped as well, only 36% of the gap to stocks is left. Nobody opened here ran the skipped minute check at 5 minutes. Miller's variance ratios from August 2016 disagree between exchanges, so one old month proves little.
- **Bigger moves reverse more.** The flip rate rises from 50.2% to 53.0% across deciles of the last 15-minute move. De Nicola's 5-minute coefficient goes from -0.1027 for all moves to -0.2186 for 6-sigma moves. Against this, jumps on Mt. Gox left a lasting change in price.
- **Flow matters, depth does not.** Reversal is stronger after moves that takers pushed: 0.540 against 0.519 in AUC. How much depth the move used up made no difference. Adding order flow to the sign path added nothing. Bianchi and co-authors read daily reversal as pay for liquidity, larger in quiet coins.
- **The clock.** Volume and volatility jump at every 5-minute mark, more at quarter hours and most on the hour. Kim and Hansen find sharp negative one-minute autocorrelation at the quarter-hour mark. Their forecast of the first 10 seconds is right 56.6% of the time and worth about 0.5 bp. Kitron finds reversal at all grid offsets, with the largest value on the quarter-hour grid. Funding rate and funding hour do nothing. The effect is strongest from 10:00 to 14:00 and at 21:00 UTC.
- **Settlement pushes were real on the international 5-minute contract.** It settled on one price. After its launch on 2026-02-12, order flow in the last 10 seconds rose about 50%, and a tenth of the last move came back in the next 10 seconds. The authors tag 821 wallets with $8.2 million, 93% of it paid by retail. The 15-minute contract showed almost none of this. The study ends 2026-04-08. That venue moved to a 30-second average on 2026-08-07. Two trade sites say 60 seconds from 2026-08-14.
- **Polymarket US is different.** The market record says each end is the simple average of 60 BRTI prices in the minute before, and a tie settles Up. A news page says it uses Chainlink. The venue's own record is preferred here. BTC 5-minute markets answered from 2026-10-26. The news page dates the announcement 2026-10-27, with four coins. DOGE, BNB and HYPE markets existed on 2026-12-24.
- **The averaging minute does two things.** First, the shared averaging minute gives an overlap lean towards continuation: 1.14 points at 5 minutes and 0.36 at 15 for a random walk. Second, at the open the strike is already an old average. The gap to spot moves the fair chance by 8.5 points on average at 5 minutes and 4.8 at 15 (computed here, random walk). A run and the gap usually point opposite ways.
- **The last minute is more certain than it looks.** With 60 seconds left, a lead of one minute's standard deviation wins about 96% of the time under averaging and 84% under a last-price rule (computed here).
- **The crowd is well priced.** Young's 43-feature model of BTC 15-minute markets scores Brier 0.165 against 0.163 for the mid, and its paper trades lose. A blog finds 23,700 pre-open 15-minute mids within about a cent of outcomes. An on-chain count finds the crowd level before fees and down by the fee after them. About 31% of wallets were ahead after one week.
- **Costs at 50c on Polymarket US.** The API taker fee is 1.74c. The 70% rebate cuts it to 0.52c through 2026-12-31. A 1c spread adds 0.5c. So a taker needs about 52.2% right against the mid, or 51.0% while the rebate lasts. T-1042's 51.5% is then a small gain only if the opening lean is zero. At 15 minutes the ask already leans 0.9 to 1.7c. Makers pay nothing on single markets, and a volume tier can earn a small rebate, but they are filled when the run goes on.
- **Same-day options are a weak guide.** Retail lost about $350k a day in one study, and a search summary puts about 60% of an earlier loss figure on costs. That is a cost lesson, not a direction lesson.

## Evidence quality

**Rating: mixed.** The 15-minute reversal is solid: a frozen holdout, several exchanges, quote midpoints and Mandel's own unread sample agree. It is fading: 90% of pairs were significant at first and 60% in the six months after. The 5-minute version has little direct evidence apart from T-1042. The quarter-hour paper and the settlement paper are recent working papers. The venue facts are primary. The crowd-price facts come from another venue and from blogs. No peer-reviewed work was found on five-minute up/down contract prices on a US venue.

## What Mandel adopts

- **updown5-reversal-skip-minute-second-exchange:** settle whether the 5-minute effect is bounce before building on it.
- **updown60-streak-reversal-hourly:** extend the supported result to hours, on four years of BTC.
- **updown5-first-window-after-15m-streak:** test the nested streak, a run inside a run. One judged cell.
- **updown5-streak-move-size-tercile:** keep only large moves. Two judged numbers.
- **updown5-streak-tilt-net-of-open-gap:** remove the strike gap window by window. This is the number a bidder needs.
- **intl-updown5-open-lean-after-streaks:** learn from a public archive how far the crowd price already leans.
- **updown5-quarter-hour-start-contrast:** one contrast with two placebos.
- **updown5-idiosyncratic-streak-vs-common:** one contrast, judged on 2024 and 2025 candles that still have to be fetched.
- **pmus-updown5-up-side-premium:** a cheap price check about one minute into the window. Low prior.

## What Mandel holds loosely or rejects

- Not proposed: the streak rule and the breakaway rule at the venue's 5-minute prices. The prediction desk has them.
- Not proposed: BTC leading the other coins. T-964 and T-424 found nothing usable.
- Not proposed: order flow added to the run. Kitron finds it adds nothing, and T-459 found no 5-minute follow edge.
- Not proposed: funding-time rules. The best study finds them flat.
- Held loosely: active hours. Kitron's peak hours were seen after the fact. Report them, do not judge on them.
- Held loosely: the turn-of-the-candle claim of positive returns at minutes 0, 15, 30 and 45. The page refused me.
- Dropped by the verifier: buying the side whose fair chance beats the opening ask, and buying the leader with one minute left. The stored quotes are stamped a minute early, so neither can be dated. T-982 and T-976 hold the same ideas on Kalshi.
- Dropped by the verifier: looking for settlement pushes in one-minute candles. The expected size is about the size of the bar, and T-1042 shows no change over the period.
- Rejected: any use of the push finding as a trade. Moving spot to win a contract is manipulation. It is studied here only as a source of noise.
- Rejected: reading 51.5% as a trade. It is a direction result. The price already leans against the run at 15 minutes.

## Design implications

**1. Order of work.** Run the skipped minute test first. If the effect dies there, drop the size, clock and coin tests at 5 minutes and keep 15 and 60.

**2. Direction and money stay apart.** Seven tests are direction or structure only. Two look at prices: one at another venue's crowd, one at a lean in the US quotes. None charges a trade.

**3. Cells.** Nine tests are left with ten judged numbers: two for the size test and one for each other. A single test at t 2.5 is not strong evidence in a family of ten. Any pass needs a forward sample.

**4. Unread data.** BTC minutes for 2022 to 2025 have not been scored in windows of this kind, though other tests used them. The other four coins have full minutes only for 2026, which T-1042 read.

**5. Quotes.** The keyless history gives about one point a minute and no size. **A point stamped T is the last quote of that minute, so it is the quote at about T+60 seconds.** Mandel's own stamp check found this on gold and WTI (X-6a48f595). The verifier saw the same on 200 BTC 5-minute and 112 BTC 15-minute windows: the quote stamped at the open correlates 0.89 and 0.92 with the Coinbase close a minute later, and 0.44 and 0.32 with the close at the open. No window had a live quote stamped before its open. So there is no opening quote in this history, and the point stamped 240 seconds is the quote at the end. A signal price is never a fill price. A public book copy can be 30 seconds old.

**6. Fee date.** Every price test must show the full fee and the rebated fee. The rebate ends on 2026-12-31 unless the venue extends it.

## Sources used

- Full: Kitron and Wengrowicz, https://arxiv.org/pdf/2608.21888
- Full: Kim and Hansen, https://arxiv.org/pdf/2607.09426
- Full: Dai, Jia and Yu, SMU link above
- Full: De Nicola, Ledger link above
- Full: Hansen, Kim and Kimbrough, https://arxiv.org/pdf/2109.12142v2.pdf
- Full: Scaillet, Treccani and Trevisan, https://arxiv.org/pdf/1704.08175
- Full: Miller, https://mdpi-res.com/d_attachment/jrfm/jrfm-19-00143/article_deploy/jrfm-19-00143.pdf?version=1770974618
- Full: Young, https://arxiv.org/pdf/2607.26245
- Full: Polymarket US market record, https://gateway.polymarket.us/v1/market/slug/cpc-btc-updown-5m-2026-12-24-1500z
- Full: Polymarket US product terms, https://www.polymarketexchange.com/files/product-terms/CPC.pdf (searched for the settlement rules)
- Full: Polymarket US crypto questions page (covers 15 and 60 minutes only), https://docs.polymarket.us/faqs/crypto-faqs.md
- Full: fees, https://docs.polymarket.us/fees.md
- Full: price history, https://docs.polymarket.us/api-reference/price-history/get-price-history.md
- Full: asset prices, https://docs.polymarket.us/api-reference/asset-prices/overview.md
- Full: Bitquery, https://www.bitquery.io/investigations/polymarket-five-minute-casino
- Full: Dune, https://dune.com/blog/polymarket-fast-markets
- Full: Tsybko, https://viktoriatsybko.substack.com/p/does-polymarket-know-which-way-btc
- Full: dataset card, https://huggingface.co/datasets/kachoio/polymarket-5-minute-crypto-up-down-markets
- Full: https://coinpaprika.com/news/chainlink-twap-feeds-live-polymarket-close/
- Full: https://casatrick.substack.com/p/polymarket-twap-half-fixed
- Full: https://cryptobriefing.com/polymarket-us-five-minute-crypto-markets/
- Full: https://www.casino.org/news/polymarket-us-launches-5-minute-contracts-on-four-major-cryptocurrencies/
- Full: https://www.oddsshopper.com/articles/prediction-markets/polymarket-5-minute-markets
- Full: https://neudata.co/literature-reviews/zero-day-to-expiry-options-a-losing-bet-for-retail-traders
- Abstract: Bianchi, Babiak and Dickerson, Riksbank working paper 413
- Abstract: https://arxiv.org/abs/2003.13517
- Abstract: Bieganowski and Slepaczuk, https://arxiv.org/pdf/2602.00776
- Abstract: Dubach, https://arxiv.org/pdf/2604.24366
- Search result only: Shanaev, Vasenin and Stepanov, turn of the candle (page refused)
- Search result only: Beckmeyer, Branger and Gayda on same-day options
- Search result only: Cointelegraph on the settlement study
- Not opened: CryptoSlate on the settlement change (refused); Cologne working paper 25-09 (not found); a CFTC rule filing of 2026-07-14 (no document came back); Kurihara and Matsumoto on BTC leading other coins (the file could not be read as text)
