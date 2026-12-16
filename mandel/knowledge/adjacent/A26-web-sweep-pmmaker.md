# Market making and liquidity provision on prediction markets: where a resting order can still be paid (web sweep 2, lane pmmaker)

- **Authors / kind:** survey of two working papers on Kalshi makers (Burgi-Deng-Whelan; Bartlett with O'Hara), one theory paper on binary quoting (Feil-Nendel), three arXiv studies of Polymarket microstructure, a TUM master's thesis, venue documentation (Kalshi LIP, Kalshi DLP filing, Polymarket rewards and rebates, Polymarket US fee filing, Gemini Predictions rewards and rebates) and one practitioner blog.
- **Links:** https://www.ifo.de/DocDL/cesifo1_wp12122.pdf · https://law.stanford.edu/publications/adverse-selection-in-prediction-markets-evidence-from-kalshi/ · https://arxiv.org/abs/2607.17991 · https://arxiv.org/html/2606.04217v1 · https://help.kalshi.com/incentive-programs/liquidity-incentive-program · https://developer.gemini.com/prediction-markets/liquidity-rewards-program
- **Coverage confidence:** 0.50 (11 of 22 cited sources opened in full, 5 at abstract level, 2 as search snippets, 4 not opened).
- **Date researched:** 2026-12-15. **How much was read:** full text of Burgi-Deng-Whelan (Sections 1, 4, 5 and Table 10 checked), the Polymarket US fee filing, the cover letter of Kalshi's DLP amendment (appendices are confidential or not read), the TUM thesis abstract and its CLOB section, and the venue rule pages. Bartlett-O'Hara could not be opened (NBER 503, SSRN 403); only its abstract was read. Kalshi's fee schedule PDF and incentives page returned 429 and were left alone.
- **Selected because:** the touch maker is Mandel's closest near miss (+0.3 to +0.9c a fill at the queue front, about zero on strict fills, 1% fill share behind a real queue), and Polymarket's book follows Kalshi's. This lane asks what the literature and the venues' own rules say about the gap between the queue front and a new order.

## What it says

- **Makers beat takers on Kalshi, but both lose on average.** Burgi-Deng-Whelan: 313,972 contract-price observations from 46,282 Kalshi contracts. Sample: Kalshi from inception in 2021 through April 2025, last trade before the same clock time on each of up to 11 days before close. Mean post-fee return for makers -11.99%, for takers -31.46%. Makers who bought at 50c and over earned +2.6% before and +1.9% after commission. Losses on cheap contracts are largest for takers; maker losses on cheap contracts grow on the final day. Their data are daily prices, not strict fills, so the maker number is an upper bound for a new order.
- **Adverse selection is higher in single-name markets, yet makers earn more there.** Bartlett-O'Hara (abstract only; the Stanford page lists Robert Bartlett as sole author, SSRN 2026-04-21, and O'Hara's co-authorship is from the unopened NBER listing): 41.6 million Kalshi trades. Single-name markets show more informed price impact, but effective spreads are only modestly wider and makers earn about twice as much per contract. Traders overbet YES in markets that mostly settle NO, and that surplus offsets adverse selection. One-sided flow (a VPIN adaptation) predicts maker losses in single-name markets only.
- **Optimal binary quotes depend on time to resolution.** Feil-Nendel model the price as a conditional probability driven by a latent belief diffusion. The maker carries mark-to-market inventory risk and settlement risk. Their optimal quotes beat a myopic benchmark on downside protection while keeping most of its expected profit. No empirical data.
- **Polymarket's microstructure, on-chain.** The Polymarket-v1 database: 1.20 billion trades from 2022-11 to 2026-04 with the true aggressor side. The tick rule is right 49.83% of the time, so trade-classification shortcuts are useless here. The top 1% of makers hold 84.1% of maker volume. After the staggered 2026 fee reform (crypto January, sports February, other categories March; maker rebates from February), the Gibbs spread rose about 0.008 in the main group; the authors report stable pre-trends for the Gibbs spread but pre-trend violations for VPIN and Amihud. Tsang-Yang: Kyle's lambda in the 2024 election market fell from about 0.518 to 0.01 as volume grew. Nechepurenko: public fills cannot reveal the quote lifecycle, so on-chain data alone cannot identify market makers.
- **Reward income concentrates.** The TUM thesis counts about $9.3M of Polymarket liquidity rewards over 1.5 years, with the top 5 addresses taking 22%. It finds an average maker spread of about 2.3c and 69.7% of makers profitable on spread capture, using a flat-inventory approximation that ignores settlement.
- **Venue rules.** Kalshi LIP: reference price at one fifth of a 100-20,000 contract target size, snapshots once per second at a random moment, $1-$1,000 per market per day, ends 2027-01-01. Kalshi DLP (amended 2026-10-19): fixed per-market rewards set by public bidding, two-sided obligations, public disclosure of incentivized series and the number of DLPs. Polymarket US: taker fee theta raised from 0.06 to 0.0695 on 2026-09-17, at-trade maker rebate theta -0.0125 unchanged at that date (the repo records that it became volume-tiered and zero below $10M a month from 2026-10-19). Polymarket international: rewards sampled once a minute at a random offset; maker rebates 0% below $200k a month. Gemini Predictions: rewards from 2026-11-10, one snapshot a minute at fixed clock times, two-sided within $0.10, at least 100 contracts a side; maker rebate 0.30 x taker rate x p(1-p) for fills at $0.20-$0.80. Gemini's own example table nets the rebate against a maker fee: at $0.50 on 100 contracts with a 0.07 taker rate the rebate is $0.52 and the maker fee $0.44 (a 0.0175 coefficient), so the maker nets +$0.08, i.e. +0.08c a contract.
- **Practitioners.** One blog reports a cloned Polymarket reward bot ran net negative after directional hits. No audited maker P&L for these venues was found.

## Evidence quality

**Rating: mixed.** The Kalshi maker-versus-taker gap rests on two working papers, one read in full and one only at abstract level; neither measures strict fills or queue position, which is exactly what decided Mandel's own results. The theory paper has no data. The Polymarket studies are rigorous about data but discuss market quality, not maker profit, and the fee-reform DiD has disclosed pre-trend problems for VPIN and Amihud (not for the Gibbs spread). Venue rules are primary documents but change often: Gemini's maker fee after its promo and Polymarket US's current tiers were seen only in snippets. The Institutional-liquidity paper is a synthetic simulation and is not evidence.

## What Mandel adopts

- `fed-bucket-maker-bid-to-settlement`: the maker leg of the one confirmed edge; same fires as T-742, bid one tick under, strict fills, held to settlement. Testable now on Kalshi's public tape.
- `kalshi-improve-only-touch-maker`: pre-register the "first at a new price" variant that the queue-counted touch result names as the last one standing.
- `pmus-maker-quote-on-follower-kalshi-move`: quote on the follower venue in the leader's direction; the maker version of the Polymarket-follows-Kalshi lag.
- `kalshi-maker-toxicity-pull-filter`: test whether one-sided flow predicts maker markouts in single-name markets only, as Bartlett-O'Hara report.
- `maker-markout-by-time-to-resolution`: a diagnostic and a filter; late fills should be worse.
- `kalshi-favorite-side-maker-to-settlement`: out-of-sample, strict-fill version of Burgi-Deng-Whelan's +1.9% for maker-bought favourites.
- `kalshi-lip-reward-on-reference-class-markets`: the LIP test restricted to markets with a deep reference, with a fixed skew rule.
- `kalshi-dlp-uncovered-series-realised-spread`: where nobody is paid to stand at the queue front.
- `gemini-predictions-reward-share-breakeven` and `gemini-rebate-band-touch-maker`: a new US-regulated venue whose reward crowd may still be thin.
- `fee-change-maker-realised-spread-response`: a method row so every later fee change is read the same way.

## What Mandel holds loosely or rejects

- Burgi-Deng-Whelan's maker returns are not a queue-aware number. Every Mandel measurement shows the gap between front-of-queue and strict fills is the whole edge, so +1.9% is a ceiling.
- Bartlett-O'Hara's YES-overbet surplus overlaps the Mentions pattern that failed out of sample on strict fills (-$1,533, t -0.16). It is a reason to test the favourite side, not a result.
- Verifier addition (repo, missed by the first pass): `docs/SURVEY_2026-10-01.md` already ran price-band maker bids held to settlement on Kalshi, and every maker cell died at the through-fill check (YES favourites: weather -6.8c, commodities -3.2c to -13.2c, crypto -3.1c per contract). `docs/SETTLE_VPIN_2026-10-08.md` (FAIL) split pre-match maker fills held to settlement by VPIN on MLB and ATP/WTA: VPIN separated nothing because 89% of taker contracts are YES-buys, and the powered ATP/WTA confirmation was -0.89c (t -1.03) on 1,723 markets. Both bear directly on the favourite-side and toxicity rows.
- Verifier addition: on Polymarket US the follow of Kalshi is an in-play effect (beta 0.925 within 20 s, t 33.4); pre-game it is beta +0.016 at 180 s (`docs/PMUS_KALSHI_RESULT_2026-10-14.md`), and that doc's maker leg (+0.70c marked to mid at 180 s, n = 2,069) claims no fill model.
- T-463 found that on Kalshi the mid does not move against the side takers bought. That cuts against a strong toxicity filter overall; only the single-name split is new.
- Reward farming as such is rejected as a strategy class: the Kalshi LIP test failed in all 10 categories, the TUM thesis and Polymarket-v1 show reward income concentrates in a few addresses, and the one practitioner account is net negative.
- Quoting only around Gemini's fixed snapshot minutes is not proposed. It could breach the venue's bona fide order rules, and Mandel does not test strategies that depend on it.
- The international Polymarket book is a read-only reference. Its rewards and rebates are cited only to understand fee-driven spreads.
- Synthetic results (Dalen's institutional-liquidity simulator) are not evidence.

## Design implications

- Every maker test must use strict fills plus the queue in front, as the touch work does. Burgi-Deng-Whelan and the TUM thesis both measure fills that a new order would not have received.
- Use the exchange-flagged aggressor side only. On Polymarket the tick rule is a coin flip (49.83%).
- Measure maker returns to settlement as well as at short markouts. Binary inventory carries settlement risk that a 5-minute markout hides.
- Maker rebates and liquidity rewards belong in a separate column from spread capture, and each venue's rate must be read on the fill date. A rebate can change the sign of a near-zero strict-fill markout only by its margin over the venue's maker fee (on Gemini about +0.08c a contract at p = 0.5 net of its 0.0175 maker fee); rewards mostly do not, because the pool share is crowded.
- The most promising lines combine the touch with a reference Mandel already trusts: the Fed buckets (futures), and Kalshi as the leader for Polymarket US. A maker without a reference is quoting against the informed side.
- Fee-change dates from the CFTC filings are free natural experiments; log them as events.

## Sources used

- Burgi, Deng, Whelan, Makers and Takers: The Economics of the Kalshi Prediction Market, CESifo WP 12122 (full): https://www.ifo.de/DocDL/cesifo1_wp12122.pdf
- Bartlett (with O'Hara), Adverse Selection in Prediction Markets: Evidence from Kalshi, 2026 (abstract): https://law.stanford.edu/publications/adverse-selection-in-prediction-markets-evidence-from-kalshi/
- Same paper, NBER conference version (not opened, 503): https://conference.nber.org/conf_papers/f243677.pdf
- Same paper, SSRN (not opened, 403): https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6615739
- Feil and Nendel, Optimal Market Making in Prediction Markets, arXiv 2607.17991 (abstract): https://arxiv.org/abs/2607.17991
- Dalen, Toward Black Scholes for Prediction Markets, arXiv 2510.15205 (abstract): https://arxiv.org/abs/2510.15205
- Dalen, What Happens When Institutional Liquidity Enters Prediction Markets, arXiv 2604.10005 (full; synthetic): https://arxiv.org/html/2604.10005v1
- Qin and Yang, Polymarket-v1 Database, arXiv 2606.04217 (full): https://arxiv.org/html/2606.04217v1
- Tsang and Yang, The Anatomy of Polymarket, arXiv 2603.03136 (full): https://arxiv.org/html/2603.03136v1
- Nechepurenko, Fill-Side Behavioral Concentration on Polymarket, arXiv 2605.11640 (abstract): https://arxiv.org/abs/2605.11640
- Singh, Market Making Mechanisms and Liquidity Dynamics in Blockchain-Based Prediction Markets, TUM MSc thesis 2025 (full): https://www.cs.cit.tum.de/fileadmin/w00cfj/sebis/_my_direct_uploads/20250903_Parshant_MA_Thesis.pdf
- Polymarket liquidity rewards documentation (full): https://docs.polymarket.com/market-makers/liquidity-rewards.md
- Polymarket maker rebates documentation (full): https://docs.polymarket.com/market-makers/maker-rebates.md
- QCX LLC d/b/a Polymarket US, fee schedule weekly notification 2026-09-21 (full): https://www.cftc.gov/filings/orgrules/rules09212628660.pdf
- Trade press on Polymarket US taker tiers (snippet): https://rg.org/news/prediction-markets/polymarket-us-taker-fee-tiers-cftc-filing-public-fee-page
- Kalshi Liquidity Incentive Program help page (full): https://help.kalshi.com/incentive-programs/liquidity-incentive-program
- KalshiEX DLP Market Making Program amendment 2026-10-19 (abstract: cover letter read): https://www.cftc.gov/filings/orgrules/rules10182634499.pdf
- Kalshi fee schedule (not opened, 429): https://kalshi.com/docs/kalshi-fee-schedule.pdf
- Kalshi incentives coverage page (not opened, 429): https://kalshi.com/incentives/coverage
- Gemini Predictions Liquidity Rewards Program (full): https://developer.gemini.com/prediction-markets/liquidity-rewards-program
- Gemini Predictions Maker Rebate Program (full): https://developer.gemini.com/prediction-markets/maker-rebate-program
- Practitioner blog, cloned Polymarket market-making bot (snippet): https://dev.to/fatherson/i-cloned-a-polymarket-market-making-bot-and-ran-it-heres-what-i-learned-46ag
- Repo: pointless-repo docs/EDGE_VERDICT_2026-09-23.md (Results 15, 24), docs/QUEUE_ADJUSTED_TOUCH_RESULT_2026-10-19.md, docs/LIP_HIST_2026-10-03.md, docs/MAKER_TEST.md, docs/research_ledger.json; polymarket-arbitrage mandel/theories/registry.json (T-02, T-378, T-409, T-411, T-463, T-742) and REPORT-2026-10-19-cycle4.md (T-411 replay -$0.0755 a market-day, realised spread -1.13c a fill).
