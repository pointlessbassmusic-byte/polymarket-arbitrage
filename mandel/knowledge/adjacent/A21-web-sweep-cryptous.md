# US-legal crypto: carry, flows and event contracts (second web sweep)

- **Authors / kind:** Survey of 10 candidate tests from about 27 sources: one working paper read in full (Chi, Chu, Hao 2025, arXiv), one Kalshi market-structure paper read in full (Burgi, Deng, Whelan, GWU 2026-001), one peer-reviewed abstract (Onishchenko, JBEF vol 50), venue documentation (Kalshi funding rules, Kalshi funding API, Kalshi crypto settlement, a Coinbase-hosted Deribit API page), a CF Benchmarks note on Kalshi ladders, practitioner research (Keyrock, Glassnode, Quantpedia) and press.
- **Links:** https://www.cfbenchmarks.com/blog/implied-weekly-bitcoin-2026-11-25 · https://www2.gwu.edu/~forcpgm/2026-001.pdf · https://help.kalshi.com/en/articles/15357613-how-funding-works · https://arxiv.org/pdf/2411.06327 · https://keyrock.com/from-locked-to-liquidity-what-16000-token-unlocks-teach-us/ · https://research.glassnode.com/ibit-options-metrics-live-on-glassnode/
- **Coverage confidence:** 0.41 (11 of 27 cited sources opened in full; 1 at abstract level; 7 from search snippets only; 8 refused or redirected and left alone).
- **Date researched:** 2026-12-15. **How much was read:** the Kalshi paper and the on-chain flows paper were extracted to text and their numbers checked. The Kalshi funding page, the Kalshi funding API spec, the Kalshi crypto settlement page, the CF Benchmarks note, Keyrock, Glassnode, Quantpedia and the Daily Upside article were read in full. Not opened: Kaiko (login redirect), Coinbase's perpetual-style futures explainer (403), Tokenomist (403), the CoinDesk unlock story (login redirect), the DWF flow study (403), two CME pages (503), Kalshi's perpetuals research note (429) and the UCD and VoxEU copies of the Kalshi paper (403).
- **Selected because:** Mandel's supported crypto results are carry and volatility (BTC VRP, staking carry, CME carry, BTC weekend theta) plus two short-horizon reversals. In 2026 the US-legal set grew: onshore perps at Kalshi and Coinbase, IBIT options, CME Bitcoin Friday futures, Kalshi BTC ladders and touch markets, and an overnight bitcoin ETF (NGHT). This lane maps which of those carry a new mechanism rather than a re-run of a measured failure.

## What it says

- **IBIT's return sits outside US hours.** The NGHT issuer says IBIT made about +200% overnight and -50% intraday from launch through March 2026, against +66% overall. NGHT (issuer: Nicholas Wealth's XFunds, per The Daily Upside) launched about 2026-04-08 at a 0.97% fee to hold bitcoin from close to open. Quantpedia (Gemini hourly BTC, 2015-10-08 to 2024-10-15) says 10:00-16:00 ET returns were strong until about 2021 and plateaued after, with most BTC return realised overnight since then, but its numbers are only in figures. [Verifier: so a 2018-2021 sign check on Coinbase may disagree by construction; the verify file splits it out.] Both are marketing or practitioner work. NGHT's launch makes everything after April 2026 post-publication.
- **Kalshi's perp funding is premium only.** The premium compares impact bid and ask ($1,000 notional each side, sampled every second) to the reference. There is no interest component. A deadband zeroes small premiums, and each event is capped (the help page sets the cap per market; the 2% per 8h crypto figure comes from the BTC perp spec snippet and Mandel's venue file). Crypto funding is set at 12am, 8am and 4pm ET. Historical rates come from `GET /margin/funding_rates/historical`, whose spec lists no security. Mandel's venue file adds a 6x limit on BTC. A Coinbase-hosted endpoint serves Deribit perp funding hourly without keys, but it does not cover Coinbase's US nano contract. I found no public funding history for that contract.
- **The CME basis trade has largely unwound.** Search summaries of CFTC data put leveraged-fund CME BTC net shorts about 89% below the December 2024 peak, at 1,084 contracts on 2026-11-24, with the basis near 4.8% annualised. Snippets only.
- **Kalshi BTC ladders show a longshot bias on the upside.** The CF Benchmarks note (2026-11-25) covers 691 settled KXBTCD expiries since January 2025. Since June 2026, upside strikes averaged 11.4c and settled YES 8.4% of the time over 176 expiries (after the note removes the period's average move, so the 3.0-point gap depends on that detrending). Buying YES at the ask lost 4.7c per contract after the taker fee (t -4.1). Taking NO gained only 1.5c (t 1.3). The ladder's implied vol was 92-100% of BVX. The quote's Brier score (0.0968) beat a BVX lognormal (0.0981) and a realised-vol lognormal (0.0973). The note's 65 internal-consistency checks across Kalshi's ranges, thresholds, touches and brackets showed no gap after taker fees. The note reports taker results only; it says nothing about maker fills.
- **Kalshi's favourite-longshot bias is broad and shrinking.** Burgi, Deng and Whelan use 46,282 Yes contracts in 12,403 events (2021 to April 2025). They exclude hourly crypto and index markets. Makers averaged -9.64% and takers -31.46%. Contracts at 10c or below lose over 60%, those above 70c earn small but significant positive returns, and makers buying at 50c or more earn 2.6%. The taker fee was 0.07P(1-P), and makers paid nothing in the sample; Kalshi began charging makers after April 2025, which is why the sample stops there. Returns are computed on the last traded price, not an executable quote. The authors see some evidence that the bias is shrinking.
- **Touch markets price the path.** The CF Benchmarks note had "below $55,000 by year-end" at 70.5c against 78% and 84% from two lognormal models. Kalshi's settlement page says high and low markets use averages taken through the period, not single prints. That lowers the true touch probability below a continuous-barrier figure, so part of any gap is a contract rule.
- **Settlement and fixing differ by venue.** Kalshi crypto settles on a 60-second simple average of the CF BRTI before the named time. IBIT's NAV uses the CF BRR New York Variant at 4pm ET (fact-sheet snippet). CME BFF options settle to the BRR at 4pm London (snippet). Deribit fixes at 08:00 UTC. Only Kalshi's 16:00 ET ladder and IBIT's same-day options price nearly the same event.
- **IBIT put skew runs richer than Deribit's.** Glassnode says that on May 5, Deribit's 1-month 25-delta skew was modestly call-biased while IBIT's was about 15 points more put-skewed. Its metrics need a paid plan. A MerQube note (snippet) warns that American and European exercise make the two surfaces not directly comparable.
- **IBIT short sellers may be informed.** Onishchenko (abstract) uses FINRA shorting flows. These predict negative spot BTC ETF returns for up to five trading days, and the short sellers are not contrarian. The abstract gives no magnitudes and does not say which FINRA series (daily short volume or short interest) is used. Published 2026-05-17, open access; the full text was not opened in this run (the Elsevier link returned only a redirect page).
- **Token unlocks bring pressure ahead of the date.** Keyrock covers 16,000+ unlock events across 40 tokens, ETH-normalised over windows from 30 days before to 30 days after. Pressure often starts 30 days before a large unlock and prices stabilise about 14 days after. Team unlocks are worst. Investor unlocks (106 events) decline slowly, and ecosystem unlocks turn positive. The 90%, 2.4x, -25% and +1.18% headline figures appear only in the takeaways, with no tables. Keyrock sells OTC and hedging services. A 36-38 event study (snippet only) reports a CAR of -15.05% over [-30, +30] that did not make a tradable factor. The DefiLlama emissions dataset may be keyless, but one wrapper reports HTTP 402.
- **USDT exchange inflows (Chi, Chu, Hao).** On 2017-12-16 to 2023-01-20 data, USDT net inflows to exchanges positively predict BTC and ETH returns at some 1-6 hour intervals. ETH net inflows predict negative ETH returns. Their stated magnitude ($1m of ETH net inflow predicting -1.70% the next hour) is far too large for a liquid asset. The authors also say some USDT results are not consistent across periods.
- **ETF flows trail price.** A DWF study (snippet; 403 on open) reports flows correlating 0.54 with the prior five-day return and 0.03 with the next five days.

## Evidence quality

**Rating: anecdotal.** The two numerically checked sources are the Kalshi paper, which is rigorous but excludes hourly crypto markets, and the CF Benchmarks note, which reports t-statistics on 691 expiries but is a vendor blog. Everything about IBIT overnight drift, IBIT skew, unlocks and US perps comes from issuers, vendors or market makers with something to sell. The one peer-reviewed flow paper was read at abstract level only. The arXiv flow paper reports magnitudes that look like a leak.

## What Mandel adopts

- `ibit-overnight-session-drift`: testable now on daily bars, with a Coinbase 2018-2024 sign check. It extends T-549 and sits in the calendar-sleeve DSR family. The post-NGHT sample is reported apart.
- `kxbtcd-upside-longshot-maker-fade`: the near miss. Taker NO was +1.5c (t 1.3), so only the maker side, judged on strict fills, adds anything. The child's favourites test and T-544 enter the DSR.
- `ibit-weekend-variance-trading-day-clock`: stage 1 (realised variance ratio) is testable now. Stage 2 needs Friday and Monday IBIT chain snapshots.
- `ibit-put-skew-excess-vs-deribit`: blocked on chain history. It is a premium trade, not the direction signal that failed in T-616.
- `us-perp-funding-vs-cme-basis`: Kalshi's funding history is public from 2026-05-29. Expect deadband zeros. H-ibit-carry is the nearest live test and should share its DSR count.
- `token-unlock-pre-event-underperformance`: start first-seen capture of unlock schedules now, and do not test until a point-in-time record exists.
- `kalshi-btc-touch-vs-barrier-model`: the model must simulate the 60-second averaging rule.
- `ibit-finra-short-volume-next-5d`: low prior, keyless data.
- `kalshi-4pm-btc-ladder-vs-ibit-options`: the only candidate with the Fed-edge shape (a deep US options market pricing nearly the same 16:00 ET event against a thin ladder). It needs forward Friday chain capture. Prior 0.07.
- `usdt-exchange-netflow-hourly-btc`: registered only so the failure is counted. It needs paid data and post-2023 samples, and fees likely kill it.

## What Mandel holds loosely or rejects

- **Halving cycle.** Rejected for new work. There are four events, and T-355 is already blocked on that.
- **ETF flows as a return predictor.** Held loosely. T-611 and T-716 are blocked, the DWF snippet says flows follow price, and Mazur and Polyzos (snippet) model levels, not returns.
- **Deribit as a reference for Kalshi ladders.** Not re-proposed. T-544 failed, and the CF Benchmarks Brier comparison says the quote beats lognormal models. Only a same-clock, same-index reference is worth a further trial.
- **Funding as a sentiment signal.** T-423 failed. Kalshi's deadband and cap censor the series further.
- **Asia-session and weekend return effects on spot BTC.** T-62, T-354, T-610 and T-668 cover these. Only the IBIT wrapper's clock mismatch is new.
- **Keyrock's 90% figure.** Not used as a prior. It has no method behind it, and the author sells unlock hedging.

## Design implications

- Store each venue's settlement index and fixing window with every contract (BRTI 60-second average, BRR London, BRR NY, Deribit 08:00 UTC). A reference-price test is only valid when these match.
- The wrapper clock is a new variable. IBIT trades about 6.5 hours on trading days, while its underlying trades 24/7. Overnight drift, weekend variance and option theta all follow from that mismatch. An option desk decaying IBIT on a trading-day clock prices an underlying that moves in calendar time.
- Treat vesting cliff unlocks as dated flow events, like index reweights. A one-touch market needs a reflection-principle model adjusted for the averaging rule.
- New captures: Kalshi perp funding (keyless, from launch), Friday and Monday 15:55 ET IBIT chains, the Friday intraday same-day IBIT chain, first-seen unlock schedules, and FINRA daily short volume for IBIT and ETHA.
- Path contracts (touch, high/low) need simulation under the venue's own averaging rule, never a textbook barrier formula.
- Maker-side tests on Kalshi use strict trade-through fills. The touch-maker result shows queue position decides.

## Sources used

- CF Benchmarks, implied weekly bitcoin (2026-11-25), full: https://www.cfbenchmarks.com/blog/implied-weekly-bitcoin-2026-11-25
- Burgi, Deng, Whelan, Makers or Takers (GWU 2026-001), full: https://www2.gwu.edu/~forcpgm/2026-001.pdf
- Kalshi, how funding works, full: https://help.kalshi.com/en/articles/15357613-how-funding-works
- Kalshi API, historical funding rates, full: https://docs.kalshi.com/margin-rest/funding/get-historical-funding-rates
- Kalshi, crypto markets settlement, full: https://help.kalshi.com/en/articles/13823838-crypto-markets
- Coinbase-hosted Deribit funding history endpoint, full: https://docs.cdp.coinbase.com/api-reference/market-data/public-get_funding_rate_history.md
- Chi, Chu, Hao (2025), on-chain flows, full: https://arxiv.org/pdf/2411.06327
- Keyrock, 16,000+ token unlocks, full: https://keyrock.com/from-locked-to-liquidity-what-16000-token-unlocks-teach-us/
- Glassnode, IBIT options metrics, full: https://research.glassnode.com/ibit-options-metrics-live-on-glassnode/
- Quantpedia, bitcoin overnight sessions, full (numbers only in figures): https://quantpedia.com/how-to-profitably-trade-bitcoins-overnight-sessions/
- The Daily Upside, NGHT launch, full: https://www.thedailyupside.com/etf/thematics-sectors/morgan-stanleys-bitcoin-etf-launches-as-a-new-vampire-fund-rises-from-the-crypto
- Onishchenko, Betting Against Bitcoin, abstract: https://ourarchive.otago.ac.nz/esploro/outputs/journalArticle/Betting-Against-Bitcoin-Evidence-from-Spot/9926869882101891
- Mandel venue file (repo): knowledge/venues/US-LEVERAGE-VENUES-2026-10-20.md
- Snippets only: Bloomberg on NGHT (bgov), hedgeweek on the basis unwind, CME BFF options press release, IBIT fact sheet, Kalshi KXBTC page, Kalshi BTC perp specification, DefiLlama emissions wrappers (oanor.com).
- Not opened: Kaiko IBIT protection note, Coinbase perpetual-style futures 101, Tokenomist unlock study, CoinDesk on The Tie's unlock study, DWF Labs ETF flow study (AlphaMaven), CME OpenMarkets basis article, Kalshi American perpetuals research, UCD and VoxEU copies of the Kalshi paper.
