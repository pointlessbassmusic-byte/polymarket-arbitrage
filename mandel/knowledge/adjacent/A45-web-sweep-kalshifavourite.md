# Is the favourite side of Kalshi daily ladders underpriced net of fees? (web sweep, kalshifavourite lane)

- **Authors / kind:** literature, venue and power survey. Burgi-Deng-Whelan (Makers and Takers, Kalshi, Jan 2026); Le (arXiv 2602.19520, calibration decomposition on Kalshi and Polymarket); Moshrefi (arXiv 2607.14430, Kalshi sports); Kampakis-Sun-Firoozye (arXiv 2612.15568, Polymarket efficiency); Cardozo and Rivero-Wildemauwe (arXiv 2609.12878, Polymarket favourite-longshot bias); Qiu and Qiu (arXiv 2610.13593, Polymarket weather); Snowberg-Wolfers (JPE 2010); Kalshi API docs, /series and /historical/cutoff reads; a Kalshi CFTC fee filing; the IEM ASOS one-minute archive. Repo: pointless-repo docs/SURVEY_2026-10-01.md, Hurst's forward-test metrics in mandel/state/children/registry.json.
- **Links:** https://www.karlwhelan.com/Papers/Kalshi.pdf · https://arxiv.org/html/2602.19520v1 · https://arxiv.org/abs/2609.12878 · https://arxiv.org/abs/2612.15568 · https://docs.kalshi.com/api-reference/market/get-trades · https://api.elections.kalshi.com/trade-api/v2/historical/cutoff
- **Coverage confidence:** 0.44 (8 of 18 cited sources opened in full; 5 abstracts; 1 snippet; 4 not opened: the GWU working-paper PDF (text not extractable), the VoxEU column (403), the Kalshi fee schedule PDF (429) and a Kalshi settled-events listing (429, left alone). The CFTC taker-rebate filing returned 403 and was left alone; its numbers below come from the repo's 2026-12-15 sweep.)
- **Date researched:** 2026-12-19. **How much was read:** the Burgi-Deng-Whelan data section, return figures, Tables 4 to 10 and the model set-up in full; Le's results tables (the first 100,000 of 112,535 characters); four arXiv abstracts; seven Kalshi /series reads; the historical-cutoff endpoint; two Kalshi doc pages; one CFTC filing; the IEM download page. Repo: SURVEY_2026-10-01.md in full, the children registry metrics, CLAUDE.md, theories T-02, T-378, T-763, T-771, T-797, T-810, T-885 and sweeps 2026-12-15 to 2026-12-18.
- **Selected because:** Hurst's kalshi-btc-daily-favourite-oos read on 2026-12-13 was inconclusive (493 trades, 53 days, +1.10% per dollar, cluster t +0.53, hit 94.7% vs 93.3% paid; re-read 2027-02-11). The lane asked whether the favourite side is underpriced across Kalshi daily and weekly families after fees, how big the documented bias is, what sample resolves a 1% per dollar edge, and how to pool families without re-using Hurst's in-sample days.

## What it says

- **The bias is documented on Kalshi, but it is small at the favourite end and shrinking.** Burgi-Deng-Whelan use last trades on 46,282 Yes contracts in 12,403 events, Kalshi's start to April 2025, volume at least $1,000, final spread at most 20c, hourly markets excluded. Contracts under 10c lose over 60%. Contracts above 70c show "statistically significant, though small, positive post-fee returns". A 95c contract that wins 98% returns 3.1% pre-fee (their worked example, not an estimate).
- **The regression gives the size.** Their Mincer-Zarnowitz fit is (Y - P) = a + b P in cents. Full sample: a = -1.736, b = 0.034. My arithmetic from that: the implied pre-fee excess at 95c is +1.49c, at 90c +1.32c, at 85c +1.15c. By category (Table 8) at 95c: Financials +1.61c, Climate and Weather +1.95c, Crypto +3.57c (b = 0.058), Economics +2.25c. By year (Table 9): 2024 gives +2.77c at 95c; 2025 (January to April only, b = 0.021, significant at 10%) gives +0.14c. The favourite excess may already be gone. (Verifier, 2026-12-19: all these coefficients checked against the PDF. Caveats: a + 95b extrapolates a straight line fitted over every price, so it is driven mostly by the longshot end, not measured in the 85c-99c band; the 2025 slope has SE 0.011, so +0.14c is imprecise, not proof of decay; Economics' intercept (-0.978) is not significant; the paper uses last trades before close, which for markets that close when the event happens condition on the outcome.)
- **Makers beat takers, and makers lean to favourites.** Makers return -9.64% on average, takers -31.46%. Makers who buy at 50c and over earn 2.6%. In the 90c-99c band makers bought 60,024 of 106,209 contract prices (56.5%). Taker fee in the sample: ceil(0.07 x C x P x (1 - P)) per order, no maker fee.
- **The volume moderator is modest.** Table 6 slopes run 0.045 in the lowest final-volume quintile to 0.032 in the highest. Table 7: the largest-trade quintile has the largest slope (0.043). The bias does not vanish in deep markets in their data.
- **Mandel's own survey already measured the toll.** pointless-repo SURVEY_2026-10-01 (20 sampled days, June to September 2026): in Weather, Commodities, Crypto and Economics, favourites at 85c and over settle 1.5c to 4c above mid. The quoted spread is 3c to 5c and the fee up to 1.75c, so a taker pays about 2c to 4c. No taker cell passed confirmation. Maker favourite bids lose on through-fills: Weather -6.8c (61 fills), Commodities -13.2c (54) and -3.2c (120), Crypto -3.1c (107). "All of the apparent maker edge sits in the bids that never fill."
- **Calibration slopes vary by horizon and domain.** Le (trades priced 5c to 95c only, cutoff 31 Dec 2025, 58.7 million Kalshi trades): Crypto slopes 0.99 to 1.36, Finance 0.82 to 1.42, both with intercepts near zero. Weather is overconfident within 48 hours (slopes 0.69 to 0.97), which means short-horizon weather favourites are overpriced, and underconfident at long horizons (1.20 to 1.37). Le excludes prices above 95c, so it says nothing on the 95c-99c band.
- **Near-expiry is different.** Moshrefi (abstract, 23 million Kalshi sports moneyline trades): in the final ten minutes the calibration curve turns step-like, with a Prelec curvature above one. Qiu and Qiu (abstract, Polymarket daily-high weather): favourite overpricing becomes much stronger in the final 1 to 12 hours and is nearly an order of magnitude larger than the longshot overpricing, which sits mainly at distant horizons. (Verifier, 2026-12-19: the abstract does not say what the 1-12 hours count down to; settlement is the likelier anchor, not the daily peak, which the abstract mentions only for event-level scores.)
- **Weighting decides the sign elsewhere.** Kampakis-Sun-Firoozye (abstract, 491,202 Polymarket markets): the 0.90-0.95 favourite gap is -12.3 points count-weighted and +6.3 points volume-weighted. Taker strategies lose 14% to 53% after costs. Cardozo and Rivero-Wildemauwe (abstract, 588 million Polymarket trades): purchases at 90c and over earn +0.83c per dollar, under 10c lose 19.3c; the pattern holds in Crypto and Politics and is absent in Sports.
- **Mechanism.** Snowberg-Wolfers (snippet) attribute the classic bias to probability misperception, not risk-love. Burgi-Deng-Whelan reproduce the Kalshi pattern with modest disagreement and a small tendency to overstate small probabilities: takers with extreme beliefs buy the longshot, so the favourite is the residual side.
- **Venue facts read today.** /series on 2026-12-19: KXBTCD, KXETHD, KXBTC, KXINX, KXNASDAQ100 and KXHIGHNY are fee_type quadratic (no maker fee), multiplier 1; KXCPI is quadratic_with_maker_fees. KXBTCD and KXETHD list frequency hourly, so a daily rule must pick the 17:00 ET event explicitly. KXHIGHNY lists The Weather Company as settlement source. /historical/cutoff: markets and trades settled before 2026-10-21 come only from /historical endpoints. The trades endpoint carries taker_outcome_side and taker_book_side. Kalshi's 2026-07-12 CFTC filing amends RFQ fees for KXMVE combos only.

## Power calculation

- **Per independent trade.** At a 94% hit rate and a 93c price, the return per dollar has sd sqrt(0.94 x 0.06) / 0.93 = 0.255. A minimum detectable edge of 1% per dollar at 80% power and two-sided 5% needs ((1.96 + 0.84) x 0.255 / 0.01)^2 = 5,118 independent trades. A point estimate at t = 2 needs 2,608. At 90% hit and 89c: 8,918. At a 2% edge: 1,280.
- **Hurst's data are clustered.** +1.10% at t 0.53 means SE 2.08% per dollar. With 53 days that is a per-day sd of 15.1%. An iid SE on 493 trades would be 1.08%, so the design effect is about 3.7 and the effective sample size about 134, not 493.
- **In days.** At 15.1% per-day sd, a 1% edge needs 913 independent days for t = 2 and 1,792 days for 80% power. One BTC ladder gives one day per day, so KXBTCD alone takes about five years. Hurst's 2027-02-11 re-read (about 110 days) can only detect an edge above roughly 2.8% per dollar at t 2.
- **Pooling.** If k roughly independent families trade each day, the per-day sd falls by about sqrt(k). With four effective families, 1,792 / 4 = about 450 day-clusters, which the post-BDW window (May 2025 to December 2026, about 590 days) can supply. Crypto pairs and index pairs count as one family each because they co-move.
- **Fee rounding matters as much as the bias.** The ceil applies per order. At 95c one contract pays 1c, which is 1.05% of the stake: the whole edge. Ten contracts pay ceil(3.325c) = 4c, 0.42% per dollar. Every test here prices fills at a fixed 10-contract order.

## Evidence quality

**Rating: mixed.** Burgi-Deng-Whelan is a careful working paper on Kalshi's own maker and taker labels, but it uses last trades, closes in April 2025, and its own 2025 column implies the favourite excess is near zero. The Polymarket papers were read only as abstracts and pull in both directions depending on weighting. Le gives slopes, not returns, and excludes the 95c-99c band. Mandel's survey measured the toll exceeding the bias on 20 days and maker fills losing. Hurst's forward read is underpowered by construction. No source measures favourite returns on Kalshi after mid-2025 net of fees.

## What Mandel adopts

- **kalshi-daily-favourite-pooled-holdout:** one pooled taker test across daily and weekly families except KXBTCD, on a disjoint holdout, with family random effects and a group-sequential read plan. Priority 1.
- **kalshi-mz-favourite-slope-post-bdw:** replicate the Burgi-Deng-Whelan regression after April 2025; it decides whether any favourite test is worth running. Priority 1.
- **kxethd-favourite-twin-forward:** Hurst's frozen rule on ETH, forward only, pooled with new BTC days. Priority 2.
- **kalshi-favourite-one-tick-spread-taker:** the same rule only where the spread is one tick, attacking the toll. Priority 2.
- **kalshi-favourite-excess-thin-vs-deep-volume:** volume-weighted versus count-weighted excess. Priority 2.
- **kalshi-favourite-excess-horizon-sign-map:** a two-sided sign map by horizon on weather ladders. Priority 3.
- **kalshi-favourite-after-longshot-taker-flow:** favourites conditioned on longshot-side taker flow. Priority 3.
- **kxhigh-post-peak-observed-bucket-favourite:** weather favourites after the daily peak is observed. Priority 3.

## What Mandel holds loosely or rejects

- A favourite edge of 1% per dollar as a planning number. Burgi-Deng-Whelan's 2025 coefficient implies 0.14c at 95c, and the survey's confirmation half found no taker favourite cell.
- Maker favourite bids held to settlement. Measured: they lose on through-fills in every category the survey tested. Not re-proposed.
- Near-certain carry at 95c to 99c over days to weeks (T-378, not_supported). Not re-proposed.
- Economics release ladder favourites. That is T-810's baseline A; this lane adds nothing new there.
- Polymarket results as Kalshi evidence. Different fee, different crowd, and the sign flips with weighting.
- Reading Hurst's KXBTCD days again inside a pooled test. Those are in-sample days for this question.
- (Verifier, 2026-12-19) Hurst has two more favourite reads this note missed, both in mandel/state/children/registry.json: the hourly KXBTCD favourite at 0.85-0.97 (17,614 markets, 2026-09-13 to 10-13; +0.63% per dollar at 30 min, cluster t 1.0, halves -0.10% / +1.26%) and crypto binaries at every horizon (20,640 markets, 14 series; daily BTC 17:00 ET + SHIB +1.3 / +3.2 / +2.4% at t 0.7 / 1.8 / 1.6, after the first 29 days had shown +4.6% at t 3.7). The early-window decay is the standing lesson in miniature, and those crypto days are also in-sample for any pooled test.

## Design implications

- Run the regression replication first. If the implied excess at 95c is below 0.5c with its upper bound below 1c, park the trading candidates.
- Partition the data once, before any read. Hurst owns KXBTCD. The 20 survey days (June 7 to September 29, 2026) are excluded. The pooled test reads events settling 2025-05-01 to registration, then continues forward. This is a disjoint holdout from both earlier looks.
- Use one entry per event, the highest-priced contract in band, so threshold ladders with several deep strikes do not inflate n. Cluster by calendar day across all families.
- Use a group-sequential plan with O'Brien-Fleming alpha spending: looks at 150, 300 and 450 day-clusters, with futility if the estimate is below zero at the second look. That replaces ad hoc re-reads.
- Price every fill at the ask, at a 10-contract order, with the per-order ceil fee from each series' fee_type and fee_multiplier on the entry date.
- Report count-weighted and volume-weighted results side by side. A count-weighted edge alone is not tradable.
- Any pass goes to a minimum-size paper record and the pre-live gate, never straight to money.

## Sources used

- Burgi, Deng and Whelan, Makers and Takers: The Economics of the Kalshi Prediction Market, Jan 2026, https://www.karlwhelan.com/Papers/Kalshi.pdf (full)
- Same paper, GWU Forecasting Program WP 2026-001, https://www2.gwu.edu/~forcpgm/2026-001.pdf (not opened: PDF text not extractable)
- VoxEU column on the paper, https://cepr.org/voxeu/columns/economics-kalshi-prediction-market (not opened, 403)
- Le, calibration decomposition on Kalshi and Polymarket, https://arxiv.org/html/2602.19520v1 (full, first 89% of the text)
- Moshrefi, Prices, Probabilities, and Parlays, https://arxiv.org/abs/2607.14430 (abstract)
- Kampakis, Sun and Firoozye, How Efficient Are Prediction Markets?, https://arxiv.org/abs/2612.15568 (abstract)
- Cardozo and Rivero-Wildemauwe, The Favorite-Longshot Bias in Prediction Markets: Evidence from Polymarket, https://arxiv.org/abs/2609.12878 (abstract)
- Qiu and Qiu, Time-Varying Favorite-Longshot Bias in Polymarket Weather Markets, https://arxiv.org/abs/2610.13593 (abstract)
- Snowberg and Wolfers, Explaining the Favorite-Long Shot Bias, NBER w15923, https://www.nber.org/papers/w15923 (snippet)
- Kalshi fee schedule, https://kalshi.com/docs/kalshi-fee-schedule.pdf (not opened, 429)
- Kalshi RFQ fee filing to the CFTC, 2026-07-12, https://www.cftc.gov/filings/orgrules/rules0712269458.pdf (full)
- Kalshi taker rebate filing, https://www.cftc.gov/filings/orgrules/rules10142633445.pdf (not opened, 403; numbers from the repo 2026-12-15 sweep)
- Kalshi /series reads for KXBTCD, KXETHD, KXBTC, KXINX, KXNASDAQ100, KXHIGHNY, KXCPI, https://api.elections.kalshi.com/trade-api/v2/series/KXBTCD (full)
- Kalshi /historical/cutoff, https://api.elections.kalshi.com/trade-api/v2/historical/cutoff (full)
- Kalshi settled KXINX events, https://api.elections.kalshi.com/trade-api/v2/events?series_ticker=KXINX&status=settled (not opened, 429)
- Kalshi historical data guide, https://docs.kalshi.com/getting_started/historical_data (full)
- Kalshi GET /markets/trades spec, https://docs.kalshi.com/api-reference/market/get-trades (full)
- IEM ASOS one-minute archive, https://mesonet.agron.iastate.edu/request/asos/1min.phtml (full)
- Repo: pointless-repo docs/SURVEY_2026-10-01.md and CLAUDE.md; mandel/state/children/registry.json (Hurst metrics); mandel/theories/registry.json (T-02, T-378, T-763, T-771, T-797, T-810, T-821, T-885); knowledge/adjacent/A42 and web_sweep_2026-12-15 to 2026-12-18.
