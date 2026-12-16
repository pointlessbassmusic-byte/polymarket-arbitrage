# Within-venue structural consistency: ladders, sums, combos and carry (web sweep 2, lane "structure")

- **Authors / kind:** survey of consistency relations that need no forecast. Two peer-reviewed papers (Rothschild-Pennock 2014; Saguillo et al., AFT 2025), three 2026 preprints (Moshrefi on Kalshi parlays; a UCLA paper on Polymarket NBA arbitrage; Portnaya on BTC thresholds), venue documentation (Kalshi, Polymarket), FRED, and Mandel's own combo and basket results.
- **Links:** https://arxiv.org/html/2508.03474v1 · https://arxiv.org/html/2607.14430 · https://researchdmr.com/files/PriceMisalignment.pdf · https://arxiv.org/html/2605.00864v1 · https://docs.kalshi.com/changelog.md · https://help.kalshi.com/navigating-the-exchange/your-portfolio/apy-on-kalshi
- **Coverage confidence:** 0.64 (14 of 22 cited sources opened in full; 2 at abstract level; 4 from search snippets; 2 refused and not opened).
- **Date researched:** 2026-12-15. **How much was read:** full text of Rothschild-Pennock, Moshrefi, the UCLA NBA paper and Saguillo et al. (first 100k of 115k characters); the Kalshi APY page, fee rounding page, RFQ guide and changelog (first half); Polymarket negative risk and combos pages; the repo's COMBO and SURVEY documents. The Burgi-Deng-Whelan PDF did not parse; the UCD version, the CEPR column, the IBKR ForecastEx FAQ and a Stevens page refused (403/404) and were left alone.
- **Selected because:** the user asked to start from what worked or came close. Two near misses sit in this lane: T-378's short-hold carry slice and the Kalshi combo maker test's confirmation half (+1.11c, t 2.04). Kalshi also shipped new combo mechanics in Sep-Dec 2026 (sub-cent ticks, allowed_leg_misses) that no study covers.

## What it says

- **Sums of mutually exclusive outcomes (Saguillo et al.).** On Polymarket, Apr 2024-Apr 2025, 7,051 conditions had at least one rebalancing opportunity at |1 - VWAP sum| > 0.02 (both sides: single-condition extraction was about $5.9M buying below $1 and $4.7M selling above $1; verifier correction, the earlier text said all on the long side), and 662 of 1,578 negRisk markets had one. Estimated extraction across all types was about $39.6M at $1 per trade, with fees off. Combinatorial pairs were rare: 46,360 election pairs tested, 13 true dependent pairs (11 NegRisk-NegRisk, 2 NegRisk-Single); the verifier saw dollar extraction listed for four of them (about $95k in all) and did not re-check the 1%-taken figure. Opportunities sat in volatile, thin periods. Prices are block VWAPs carried forward up to about 2.5 hours, so this is an upper bound, not an executable count.
- **How fast they close (UCLA NBA paper).** 173 NBA games, Feb 4-Mar 4 2026, 75 million book snapshots polled every 3.6-5.5 s. Only 7 valid single-market YES+NO episodes, median life 3.6 s. 290 moneyline-vs-spread episodes, median 16 s, median yield 101 bp, and in 76.9% of them a $100 budget could not be filled. NBA fees were zero then.
- **Misalignment clusters at information events (Rothschild-Pennock).** Intrade 2012: the second-place bundle could be sold for $1.082 and later bought for $0.591, both around poll closes. The sum of asks sat further from $1 than the sum of bids on 153 of the sampled days against 100, and 92 of 159 in-game snapshots. Their reading: traders think in buys and neglect secondary contracts when news arrives. Identical cross-exchange contracts showed 1-5% net gaps that lasted months.
- **Parlays against the product of their legs (Moshrefi).** About 23 million Kalshi moneyline trades. On 12,639 cross-game parlay trades (Apr 29-May 13 2026, legs 30-240 minutes from expiry, each leg traded within 300 s), median R = price / leg product is 0.991 at 2 legs, 1.005 at 5, 1.066 at 8 and 1.305 at 11, about 3% per leg. Parlays priced 0.30 won about 24%. Leg calibration was near perfect in that window, so the markup sits at the combo stage.
- **Mandel's own combo record disagrees in part.** The repo's Kalshi combo maker test (6,297 trades, Aug-Oct 2026) found takers paid 12.9c for 12.5% hits, and the house-side test (15,224 combos, Aug 17-30) found YES settled 20.1% at a 19.5c mean price, NO side -3.7% per $ after the taker fee, CI spanning zero. Neither conditioned on leg count or on R.
- **New combo mechanics (Kalshi changelog and RFQ guide).** Combos are priced by private RFQ quotes for full size, then rest on the public book. Since Sep 3 2026 combo ticks are $0.001 between $0.01 and $0.99 and $0.0001 outside, so longshot combos can print below a cent. Maker fees started Aug 20 2026, with the quoter paying the maker fee. Since Dec 4 2026 combos carry allowed_leg_misses (k-of-n payoffs), and quoters are told to price from that field.
- **Carry and interest.** Kalshi pays a variable 3.50% APY on cash and open positions valued at last traded price. DTB3 was 4.28% on 2026-12-14. ForecastEx pays an incentive coupon on closing market value at the IBKR benchmark minus 50 bp (search snippet only). Polymarket's 4% holding rewards are on the international venue and not US-legal to earn.
- **Fee rounding at the rails.** Kalshi computes the trade fee from 0.07 x C x P x (1-P) (snippet of the fee filing), ceils it to 6 dp, then aligns balances with a rounding fee: to $0.01 for non-direct (FCM-cleared) members and to $0.0001 for direct members, i.e. anyone who opened the account on the Kalshi app or website. Derived from the worked example: for a non-direct member a 1-contract fill at $0.99 or $0.01 can cost a full cent, the whole remaining edge at the rail. For a direct member the same fill costs about $0.0007. (Verifier correction: the full-cent case applies to FCM-cleared accounts only.)
- **Threshold digitals against options (Portnaya, abstract).** Polymarket BTC thresholds sat 5.6-6.3 points above Binance option-implied values on 214-287 hourly points in 2023, half-life about 4 hours. Mandel's own 17,425-digital study found no such gap against Deribit, so this is held loosely.

- **Post-final trading (Kalshi help, market FAQs, full).** Displayed close time "may not equal determination time", and "trading may continue while we await official confirmation". Most markets settle within a few hours of the outcome. Combos go through a separate review after their legs finish. A search snippet (not opened) reports that Kalshi settled a September 2026 Western Michigan-Michigan market early and wrongly, then reversed it: a settlement-lag buyer carries that tail. (Verifier addition.)

## Evidence quality

**Rating: mixed.** The two peer-reviewed papers are careful but old (Intrade 2012) or fee-free (Polymarket 2024-25), and both measure at VWAP or observed books rather than executed fills. The 2026 preprints are single-author or single-group, short windows (15 days, 1 month), and unreplicated. Moshrefi's parlay calibration conflicts with Mandel's own settled combo record from three months later. Nothing published measures Kalshi bracket sums, ladder identities, sub-cent combos, allowed_leg_misses combos or the post-final settlement lag.

## What Mandel adopts

- **kalshi-post-final-settlement-lag-yield:** the winning side bought 120 s after the official final and held to settlement. This isolates T-378's short-hold slice with a public, non-price entry rule. Entry 120 s after the final so it is not a feed race. Prints are an upper bound on fills.
- **kalshi-combo-legcount-markup-no-side:** NO on cross-game combos with 5+ legs and R >= 1.05. It is the conditioned version of the pooled combo tests. It joins their DSR family as the third trial.
- **kalshi-bracket-ask-overround-asymmetry:** whether Rothschild-Pennock's ask-side overround shows on Kalshi bracket ladders, and whether a resting offer there marks out positive under strict fills.
- **mutex-ask-sum-information-window-halflife:** the Kalshi and Polymarket US form of T-335, conditioned on information windows, with half-life as the statistic. Detection only. The verifier dropped it as a separate theory: it is better run as a venue arm of T-335's collector.
- **kalshi-threshold-range-ladder-consistency:** the identity between above-threshold and range families on one close. No model is needed, so Result 22 does not answer it.
- **by-date-calendar-monotonicity-violations:** later-date YES plus earlier-date NO below $1 on US venues.
- **kalshi-subcent-longshot-combo-overpricing:** YES frequency against price for combos printed below a cent on the new grid. Testable now.
- **kalshi-allowed-leg-misses-pricing-bound:** k-of-n combos against a Poisson-binomial from leg prices, once 90 days have settled.
- **kalshi-same-game-combo-correlation-pricing:** dropped by the verifier. The cited study (Davis, Dawson and Krieger, J. Prediction Markets 12(2), 2018, abstract) concludes that sportsbooks were too conservative in refusing correlated parlays and gave up profit, which runs against the mechanism. Same-game collections on Kalshi are also unconfirmed.
- **kalshi-apy-vs-dtb3-long-dated-hold:** dropped by the verifier as a duplicate of T-378, whose controls already credit Kalshi's APY. The 90-365 day bucket is a re-cut of a not_supported result in which Kalshi alone was -0.17.

## What Mandel holds loosely or rejects

- Taker basket arbitrage on mutually exclusive sets as a strategy. The 2026-10-01 Kalshi survey (4,983 events), T-04 and the UCLA lifetimes (3.6 s median) all say the opportunity is rare and gone in seconds. Kept only as a measurement.
- Saguillo's $40M figure as a sign of open edge. It is VWAP-based with fees off and a 2024 election regime, and the extractors were bots already there.
- Polymarket negRisk conversion and holding rewards. They are international-venue mechanics and are read only.
- Portnaya's 5.6-6.3 point BTC wedge. It is a 2023 sample of under 300 hours, and Mandel's Deribit study on 17,425 digitals contradicts it.
- Weather bracket ladders. They are structurally tempting, but the repo keeps weather out of trading.
- Near-certain carry as a favourite bias. T-378 and T-359 already answered it. Only the settlement-lag slice is new.

## Design implications

- One forward collector serves four candidates: 60 s snapshots of all open Kalshi and Polymarket US exhaustive events and paired ladders, plus 5 s polling inside pre-registered information windows. Store sums, depth per leg and violation lifetimes.
- A combo leg-matcher: for each KXMVE (multivariate event) trade, read mve_selected_legs and allowed_leg_misses, attach each leg's last trade within 300 s, and compute R and the Poisson-binomial fair value. Use the *_dollars fields; integer-cent fields read 0 below a cent.
- A cost model that charges Kalshi fee rounding per order. At the rails, a 1-contract fill pays a full cent for non-direct members, so every rail test reports the 1-contract and 100-contract costs separately.
- The carry hurdle is DTB3 minus venue interest on positions (Kalshi 3.50% APY on last price), not DTB3. It needs a dated rate history, because the APY is variable.
- Combos created after Aug 20 2026 (maker fees) and after Sep 3 2026 (sub-cent grid) are separate regimes. Report them apart.

## Sources used

- Saguillo, Ghafouri, Kiffer, Suarez-Tangil, "Unravelling the Probabilistic Forest: Arbitrage in Prediction Markets", arXiv 2508.03474 / AFT 2025 (full, first 100k characters).
- Moshrefi, "Prices, Probabilities, and Parlays: Systematic Bias in Sports Prediction Markets", arXiv 2607.14430 (full).
- Rothschild and Pennock, "The extent of price misalignment in prediction markets", Algorithmic Finance 3 (2014) 3-20 (full).
- Polymarket NBA arbitrage paper, arXiv 2605.00864 (full).
- Portnaya, "Do Prediction Markets Match Option Prices?", arXiv 2606.19517 (abstract).
- Le, "Decomposing Crowd Wisdom", arXiv 2602.19520 (abstract).
- Kalshi help, APY on Kalshi (full). Kalshi docs: fee rounding (full), RFQs (full), changelog (full, first half).
- Polymarket docs: negative risk (full), combos for market makers (full).
- FRED DTB3 (full).
- Burgi, Deng, Whelan, "Makers and Takers" (GWU WP 2026-001: snippet only, the PDF did not parse; UCD WP2025/19 and CEPR column: not opened, 403).
- IBKR ForecastEx incentive coupon FAQ (snippet; page 403). UWF "Correlated parlay betting" (snippet). Kalshi fee filing at cftc.gov (snippet). Stevens FSC event-contract page (not opened, 404).
- Repo: docs/COMBO_2026-10-05.md, docs/COMBO_HOUSE_SIDE_PREREG_2026-10-14.md, docs/SURVEY_2026-10-01.md, docs/research_ledger.json; Mandel registry T-04, T-203, T-335, T-359, T-378 (full).
