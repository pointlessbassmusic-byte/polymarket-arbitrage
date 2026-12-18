# Are Kalshi range ladders too narrow? Publisher sampling error and realised dispersion as width floors (web sweep, ladderwidth lane)

- **Authors / kind:** literature and venue survey. Gurkaynak-Wolfers (FRBSF WP 2005-26, the Economic Derivatives auctions); Burgi-Deng-Whelan (Makers and Takers, Kalshi, Jan 2026 version); Kenny-Kostka-Masera (ECB WP 1446, 2012); Del Negro on Bassetti-Casarin-Del Negro (Liberty Street, Sep 2024); Ben-David-Graham-Harvey (QJE 2013); Czado-Gneiting-Held (Biometrics 2009); BLS CPI variance and Employment Situation reliability pages; Kalshi API docs and /series reads.
- **Links:** https://www.frbsf.org/wp-content/uploads/wp05-26bk.pdf · https://www.karlwhelan.com/Papers/Kalshi.pdf · https://www.ecb.europa.eu/pub/pdf/scpwps/ecbwp1446.pdf · https://libertystreeteconomics.newyorkfed.org/2024/09/are-professional-forecasters-overconfident/ · https://www.bls.gov/news.release/empsit.tn.htm · https://docs.kalshi.com/api-reference/market/get-trades
- **Coverage confidence:** 0.50 (8 of 16 cited sources opened in full; 1 abstract; 3 snippets; 4 not opened: the NBER page for Ben-David et al. (403), the NY Fed staff report 1025, the Kalshi fee schedule PDF (429) and the Kalshi settled-events listing (429 on the second call, left alone)).
- **Date researched:** 2026-12-18. **How much was read:** full text of the Gurkaynak-Wolfers working paper sections on uncertainty (Table 4) and density calibration (PIT histograms, Figures 6-10); the Burgi-Deng-Whelan sample, returns by maker and taker, category and year tables; the ECB paper's abstract and overconfidence section (Table 4 text); the Liberty Street post; the abstract and introduction of Ben-David et al.; two BLS reliability pages; the Kalshi trades endpoint spec; 26 Kalshi /series reads. Goel and Diercks-Katz-Wright were not reopened; their numbers come from repo files A25 and A29 and the T-813 verifier notes.
- **Selected because:** Mandel holds six untested ladder-width theories (T-752, T-784, T-807, T-813, T-832, T-870) and two published sources that point in opposite directions. The lane asked whether under-dispersion is documented, how to measure it without look-ahead, whether a maker could earn it, and for one pooled test instead of many small ones.

## What it says

- **The predecessor market was calibrated.** Economic Derivatives (Goldman Sachs and Deutsche Bank auctions, 2002-05) priced digital ranges on payrolls, ISM, retail sales and initial claims. Over 153 releases the pooled PIT histogram was uniform. Table 4 compares market-implied sd with the realized sd of market forecast errors: payrolls 96.1k vs 100.7k, ISM 2.01 vs 1.40, retail sales ex autos 0.44 vs 0.42, initial claims 12.5k vs 15.1k. Only claims, the least liquid auction, was narrower than its realized error (variance ratio about 1.46 on 64 auctions; the paper does not test that gap). ISM was too wide: its CDF was "too steep in the central section", with too few outcomes in the tails.
- **Gurkaynak-Wolfers also compared width with the agency's sampling error.** Payroll market sd 96.1k sat above the official SE of 81.5k. Retail sales market sd 0.44 and realized error 0.42 both sat below the quoted 0.5 SE. So a published SE can describe a different quantity from the settled one. A floor only binds when the SE is for the exact settled number.
- **Disagreement is not uncertainty.** Gurkaynak-Wolfers find forecaster dispersion a poor proxy for the market's implied sd release by release.
- **Kalshi shows the opposite bias in prices.** Burgi-Deng-Whelan, 313,972 contract prices: contracts under 10c lose over 60% for buyers, the average return is about -20%, Makers return -9.64% and Takers -31.46%. Makers who buy at 50c and over earn 2.6%. Makers who buy at 10c or less still lose, significantly on 5 of 6 days shown. In the Economics category the price slope is 0.034 (s.e. 0.010) with an insignificant constant. The slope fell to 0.021 in 2025 (January-April only; the sample ends April 2025) from 0.048 in 2024. Their Table 6 splits by final-volume quintile: the lowest-volume quintile has the largest favourite-longshot coefficient (verifier addition). Cheap tails overpriced means ladders too WIDE, not too narrow.
- **Kalshi's own macro ladders are contested.** From the repo: Goel finds CPI 10-90 intervals cover about two-thirds of prints, but 59.1% in 2022-23 and 73.9% in 2024-26 (p 0.47). Diercks-Katz-Wright call Kalshi CPI and unemployment densities well calibrated.
- **Surveys are overconfident, mostly at long horizons.** Del Negro (Bassetti-Casarin-Del Negro): US SPF 1982-2022, the squared-error to subjective-variance ratio is about 2 to 4 at long horizons and below one under about four quarters. Kenny-Kostka-Masera (euro SPF): forecasters gave zero probability to outcomes that then occurred in a median 47% (1y) and 53% (2y) of rounds for GDP, 20% and 24% for inflation. Their densities show negative excess kurtosis, and variance barely rises with horizon. This is neglected risk: a calibrated-looking centre with thin tails. The linear opinion pool thickens the tails.
- **Executives are worse.** Ben-David-Graham-Harvey: over 13,300 CFO S&P 500 forecasts, 2001-2011, realized returns fell inside the 80% interval 36% of the time. Miscalibration was worst in high-uncertainty periods.
- **Publisher noise floors.** BLS: the 90% interval for the monthly payroll change is about +-122k (SE about 74k). The unemployment-rate change is about +-0.3 point at a 6% rate. CPI all-items 1-month median SE was 0.03% in 2016, far below Kalshi's 0.1 strike spacing, so it cannot bind. Census (repo A39): new-home-sales level RSE 8% in the October 2026 release. Claims and permits have no sampling error and serve as controls.
- **Measuring without look-ahead.** Use bid and ask from a candle at a fixed time, never last prints. Build the CDF from bids and from asks separately; they bias in opposite directions, so a verdict must hold under both. Ladders are discrete, so use a randomized PIT within the settled bucket, or the Czado-Gneiting-Held nonrandomized PIT histogram. Underdispersed forecasts give a U-shaped PIT histogram. Map u to probit-PIT z = Phi^-1(u); mean z^2 = 1 under calibration.
- **Fees decide who can earn it.** Kalshi /series on 2026-12-18: fee_type quadratic, so makers pay nothing, on KXCPICORE, PAYROLLS, KXJOBLESSCLAIMS, KXNHSALES, KXHOUSINGSTART, KXBUILDPERMS, KXPCECORE, KXTSAW, KXINX, KXINXW, KXINXU, KXNASDAQ100W, KXWTIW, KXGOLDW, KXUSDJPYW, KXNOTE10W, KXBTCD and KXHIGHNY. KXCPI, KXCPIYOY, KXU3 and KXGDP are quadratic_with_maker_fees. The public /markets/trades tape carries taker_outcome_side, so strict through-fills can be simulated.

## Evidence quality

**Rating: mixed.** The calibration literature is rigorous but mostly about surveys, not traded ladders. The one traded-ladder precedent (Economic Derivatives) found calibration, with a single narrow series on 64 auctions. The Kalshi evidence conflicts: Goel says narrow (regime-dependent, not significant after 2023), Diercks-Katz-Wright say calibrated, Burgi-Deng-Whelan say tails overpriced. No source tests a maker tail strategy on ladders. Kalshi settled-event counts were not taken this run (429).

## What Mandel adopts

- **kalshi-ladder-pooled-probit-pit-dispersion:** the one pooled two-sided test across all ladder families, with family random effects, bid-CDF and ask-CDF agreement and a weather positive control. It is the umbrella for T-813, T-807, T-832, T-833, T-870 and T-784. Priority 1.
- **ladder-sd-below-publisher-se-floor-pooled:** a book sd below the agency's sampling SE is a logical violation; pool BLS and Census ladders so T-870 reaches n sooner. Priority 1.
- **kalshi-ladder-maker-tail-selling-strict-fills:** tail-selling as a maker on maker-free series, strict fills from the public tape. The trading leg of the longshot-overpricing side. Priority 2.
- **claims-ladder-unconditional-sd-vs-realized-gw:** replicate Gurkaynak-Wolfers' claims result; it is also T-807's denominator. Priority 2.
- **ladder-width-below-own-trailing-rmse:** a trailing-RMSE floor from the book's own last 12 misses. Priority 2.
- **ladder-maker-tail-bid-on-floor-violation:** buy tails as a maker only where a floor is broken. Priority 3.
- **ladder-width-term-structure-overconfidence:** horizon-dependent overconfidence, T-5d vs T-1h on the same events (a width term structure). Priority 3.
- **ladder-neglected-tail-risk-kurtosis:** calibrated centre, too little outer mass. Priority 3.
- **ladder-dispersion-depth-moderated-sign:** a depth-moderated sign: thin ladders narrow, deep ladders wide. Priority 3.
- **kalshi-vs-polymarket-ladder-width-gap:** cross-venue width gap, Polymarket read-only. Priority 4, not testable now.

## What Mandel holds loosely or rejects

- The premise that Kalshi ladders are too narrow. The only Kalshi-wide evidence on prices (Burgi-Deng-Whelan) says the reverse, and the Economic Derivatives densities were calibrated. Prior on the underdispersion verdict is about 0.25.
- Survey overconfidence as direct evidence. SPF and CFO intervals are elicited, not traded, and the SPF result is on horizons of quarters to years. Short-horizon SPF forecasts were underconfident.
- Taker tail buying (T-813 style). Kalshi takers buying under 10c lose over 60%. Any tail-buying record should be maker-only and floor-conditional.
- CPI sampling error as a floor. At 0.03% it is too small to bind.
- Weather ladders as a trading family. The book is the sharper source (Result 7); they serve only as the positive control.

## Design implications

- Run one pooled test first. It is a diagnostic, not a trade: maker tail-selling has already failed the through-fill check (pointless-repo docs/SURVEY_2026-10-01.md), so an overdispersion verdict does not unlock it, and floor-conditional maker tail buying waits for a floor test to pass first. Put all ten candidates and T-752, T-784, T-807, T-813, T-832, T-833 and T-870 in one Holm family.
- Step 0 is a series census at one request per series with no retry on 429. Record fee_type with each series, because KXCPI, KXCPIYOY, KXU3 and KXGDP charge makers.
- Store per event: bid-CDF, ask-CDF, randomized and nonrandomized PIT, book sd, published SE and the trailing RMSE. Every candidate here reads from that one table.
- Maker tests need the trade tape. Check whether /markets/trades serves pre-cutoff events. If not, start a forward recorder now.
- Any pass goes to a minimum-size paper maker record, never to a taker sleeve, and through the pre-live gate.

## Sources used

- Gurkaynak and Wolfers, Macroeconomic Derivatives, FRBSF WP 2005-26, https://www.frbsf.org/wp-content/uploads/wp05-26bk.pdf (full)
- Burgi, Deng and Whelan, Makers and Takers: The Economics of the Kalshi Prediction Market, Jan 2026, https://www.karlwhelan.com/Papers/Kalshi.pdf (full)
- Kenny, Kostka and Masera, How informative are the subjective density forecasts of macroeconomists?, ECB WP 1446, https://www.ecb.europa.eu/pub/pdf/scpwps/ecbwp1446.pdf (full)
- Del Negro, Are Professional Forecasters Overconfident?, Liberty Street Economics, Sep 2024, https://libertystreeteconomics.newyorkfed.org/2024/09/are-professional-forecasters-overconfident/ (full)
- Bassetti, Casarin and Del Negro, NY Fed Staff Report 1025, https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr1025.pdf (not opened)
- Ben-David, Graham and Harvey, Managerial Miscalibration, QJE 2013, https://people.duke.edu/~charvey/Research/Published_Papers/P110_Managerial_miscalibration.pdf (abstract); NBER page https://www.nber.org/papers/w16215 (not opened, 403)
- Czado, Gneiting and Held, Predictive Model Assessment for Count Data, Biometrics 2009, https://ideas.repec.org/a/bla/biomet/v65y2009i4p1254-1261.html (snippet)
- BLS CPI variance estimates, https://www.bls.gov/cpi/tables/variance-estimates (full)
- BLS Employment Situation technical note, https://www.bls.gov/news.release/empsit.tn.htm (full)
- Kalshi GET /markets/trades spec, https://docs.kalshi.com/api-reference/market/get-trades (full)
- Kalshi public /series reads, https://api.elections.kalshi.com/trade-api/v2/series/KXCPICORE and 25 others (full)
- Kalshi settled events listing, https://api.elections.kalshi.com/trade-api/v2/events?series_ticker=KXWTIW&status=settled (not opened, 429)
- Kalshi fee schedule, https://kalshi.com/docs/kalshi-fee-schedule.pdf (not opened, 429)
- Diercks, Katz and Wright, FEDS 2026-010, https://www.federalreserve.gov/econres/feds/files/2026010pap.pdf (snippet; numbers from repo A25/A29)
- Goel, IREF 2026, https://eprints.gla.ac.uk/390184/1/390184.pdf (snippet; numbers from repo A25 and the T-813 notes)
- Repo: mandel/theories/registry.json (T-752, T-784, T-807, T-813, T-832, T-833, T-870), knowledge/adjacent/A25, A29, A39; pointless-repo CLAUDE.md; sportsbot/exchanges/kalshi.py (fee formulas)

## Adversarial verifier notes (2026-12-18)

- **Maker tail-selling is a measured failure.** pointless-repo docs/SURVEY_2026-10-01.md ran price-band maker bids held to settlement across Kalshi and checked them against the trade tape. NO on longshots with through fills: Economics -1.1c (58 fills), Commodities -0.9c (132), Weather -1.0c (178). "All of the apparent maker edge sits in the bids that never fill." The same survey's calibration table has Economics and Commodities longshots (< 15c) settling 1.3-4.5c below mid, which leans toward overdispersion. kalshi-ladder-maker-tail-selling-strict-fills and ladder-maker-tail-bid-on-floor-violation are dropped.
- **The depth moderator's predicted sign is contradicted at contract level.** Burgi-Deng-Whelan Table 6 puts the strongest longshot bias, i.e. overpriced tails, in the LOWEST-volume quintile. The depth test is kept only as a two-sided exploratory moderator.
- **A sampling SE is not a strict floor.** In Gurkaynak-Wolfers' Table 4 the realized retail-sales error sd (0.42) sat below the official SE (0.5), on 26 auctions. So "logical violation" overstates the case. The BLS unemployment-rate interval (+-0.3 point) is quoted at a 6.0% rate and must be rescaled to the current rate.
- **Mean z^2 is fragile.** A settled bucket that carries zero bid mass gives u = 0 and z = -inf. Every z-based test here clips u to [0.005, 0.995], floors bucket mass at half a tick before renormalising, and weights families equally, so daily S&P ladders do not swamp monthly macro.
- **Duplicates.** The claims replication is the unflagged arm of T-807. The neglected-tail statistic is a secondary of the pooled test, not a separate theory. The cross-venue width gap is dropped: no archive, and Kalshi is the venue Polymarket follows (Result 10; PRs #34-#39, pooled 90 s estimate t 5.3), not the reverse.
