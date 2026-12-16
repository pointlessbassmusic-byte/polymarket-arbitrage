# Volatility and density forecasting for range and threshold contracts: option-implied densities, touch markets and event variance on Kalshi and ForecastEx (literature and venue survey)

- **Authors / kind:** survey of 11 candidate claims. Lead papers: Shackleton-Taylor-Yu (JBF 2010), de Vincent-Humphreys and Noss (BoE WP 455), Londono-Samadi (IFDP 1376 and a 2025 FEDS Note), Diercks-Katz-Wright (FEDS 2026-010), Goel (IREF 2026), arXiv 2606.19517, Fan-Wang-Ye (arXiv 2604.02743). Venue documents: a Kalshi CFTC filing, a ForecastEx CFTC filing, and the Kalshi public series and markets API.
- **Links:** https://eprints.lancs.ac.uk/id/eprint/45542/1/10.pdf · https://www.federalreserve.gov/econres/ifdp/files/ifdp1376.pdf · https://eprints.gla.ac.uk/390184/1/390184.pdf · https://arxiv.org/html/2606.19517 · https://api.elections.kalshi.com/trade-api/v2/series
- **Coverage confidence:** 0.69 (11 of 16 cited sources opened in full; 2 seen only as search snippets; 3 refused and not opened).
- **Date researched:** 2026-12-15. **How much was read:** abstract, introduction and conclusions of Shackleton-Taylor-Yu; abstract and the results lines of Goel, Londono-Samadi IFDP and the FEDS Note; the introduction of Diercks-Katz-Wright; the abstract and method of the BoE paper; the arXiv summaries; the contract terms in both CFTC filings. Kalshi API reads were one listing per category plus seven series; the rest returned 429 and were not retried.
- **Selected because:** Mandel's one confirmed edge is a deep market pricing the identical event against a thin crowd. The hourly ladders lost to the book. This lane asks whether the same holds at days to months, where the literature says option densities, corrected for risk premia, are the best forecasts.

## What it says

- **Option densities win at 2 to 12 weeks (Shackleton-Taylor-Yu, S&P 500 1991-2004).** Ranked by out-of-sample likelihood, risk-transformed option densities beat ARCH densities at two and four weeks, and the evidence still favours them out to 12 weeks. At one day, ARCH on 5-minute returns wins. At one week the two tie, and a mixture of historical and option densities beats both at one day and one week. Transformed (real-world) densities always beat raw risk-neutral densities from one day to four weeks. Jump-diffusion risk-neutral densities add nothing.
- **The transform (BoE WP 455).** A beta calibration transform maps the risk-neutral density to a real-world density. It is fitted on past outcomes and applied to 3-month FTSE 100 and short-sterling options. The FTSE correction acts mostly on the body; the short-sterling correction acts on the tails.
- **Event variance is priced in daily expiries (Londono-Samadi).** ATM SPX options whose life spans a CPI, FOMC, NFP or GDP release are up to 7.5% dearer than neighbouring expiries. The variance risk premium for FOMC-spanning options is 44% larger. The CPI forward equity premium ran from 54 bp (May 2017) to 12.2% (January 2023). For September 2023 to July 2025 the FEDS Note reports annualised premia of 53 bp for employment, 49 bp for the policy rate and 45 bp for CPI (its Table 1; the Note's text gives 53 bp for FOMC, so the Note is internally inconsistent on that one number). These are forward equity risk premia (an LVIX-type lower bound), not variance bumps.
- **Kalshi macro densities: informative, maybe too narrow.** Diercks-Katz-Wright find Kalshi's fed-funds median and mode were perfect the day before each FOMC meeting. Kalshi beat the Bloomberg consensus on headline CPI and tied it on core CPI and unemployment. Goel finds the implied IQR predicts the size of the surprise (slope 0.75, t 4.44, N 45). The nominal 10-90 intervals covered only 67% of prints, mostly in 2022-23. Verifier note: the coverage table is headline CPI only (N 45); 2022-23 coverage is 59.1% (p 0.014) but 2024-26 is 73.9% (p 0.47), and the regime difference itself is not significant (p 0.29). Mean PIT 0.599 says the miss is mostly in the upper tail.
- **Prediction markets vs option digitals (arXiv 2606.19517).** On three 2023 Polymarket BTC "above" contracts the Yes price sat +5.6 points above the Binance option digital on the main September contract (214 hourly observations, t 6.46; 6.3 points pooled over three contracts). Against Deribit the main contract shows +12.5 points and the three-contract pool +11.05 points (verifier correction: 12.5 is the single-contract figure, not the pooled one). The gap fell as the implied probability rose (coefficient -0.398). A 16-trade backtest gave alpha 0.067 (t 2.10, p 0.053) with a CI of [-0.008, 0.143]. This is far too small to rely on. Mandel's own T-337 apparent edge of this kind was a placeholder-mid artefact.
- **Volatility models at longer horizons.** Calvet-Fisher (snippet only) report MSM gains over GARCH concentrated at 10 to 50 days. Fan-Wang-Ye add rough-Heston spot variance from SPX options to HAR-RV: one-day MAE falls from 0.2351 to 0.2137, but the test window is six months of 2020.
- **The venue map.** Kalshi lists weekly, monthly and annual range ladders and one-touch max/min series. They cover the S&P 500, Nasdaq-100, BTC, ETH, SOL, gold, silver, WTI, the 10-year yield, EUR/USD and USD/JPY. The November 2026 SP500IDXVALUE filing lets a contract's time period be a close, a range of trading days (week, month, year) or a range of times. That makes path-dependent touch contracts part of the listed class. Live volumes are uneven. KXBTCMAXMON shows about 5.88 million contracts over three events and KXBTCMINMON about 4.93 million. KXINXMAXMON shows about 113,000 over two events, and KXGOLDHIGHM shows 19. KXWTIW lists 53 events from December 2024, with a median market volume of zero. Most series are fee type "quadratic" (no maker fee). KXINXY and KXNASDAQ100Y carry maker fees. Verifier reads (2026-12-16): KXINXMAXMON's rule is "above K at any point after issuance and before 4:00 PM ET", so the window starts at listing, not on the 1st, and the markets close early on a touch; its top strikes showed zero volume and 0.00/0.05 quotes. KXBTCMAXMON settles on CF Benchmarks and lists 23 markets over three events; its predecessor KXBTCMAXM/BTCMAXM has 48 settled markets over 10 events in /historical. KXINXW returned no events and no historical markets; INXW and KXWTIW returned 429 and were not retried. KXNOTE10W's series metadata names the U.S. Department of the Treasury as settlement source, not the Fed H.15 release that ForecastEx uses.
- **ForecastEx.** Its 10YRY, 20YRY, 2YRY and 30YRY contracts ask whether the H.15 constant-maturity yield will be above a level on a date. Expirations and thresholds are at the exchange's discretion.

## Evidence quality

**Rating: mixed.** The core forecasting result (Shackleton-Taylor-Yu) is peer-reviewed and out-of-sample, but it covers one index and ends in 2004. The BoE transform is the same idea on UK data. The event-variance papers are Fed staff work with a replication in the 2025 note. The Kalshi calibration evidence comes from two macro papers that disagree on interval coverage. No study compares Kalshi weekly or monthly financial ladders or touch markets with option densities. The one prediction-market vs options paper is three contracts. Burgi-Deng-Whelan and Calvet-Fisher were read only as snippets. The Stevens year-end project, the Kalshi fee schedule PDF and Wright's FOMC paper were not opened.

## What Mandel adopts

- **kalshi-btc-monthly-touch-vs-deribit-barrier:** the reference-price test on a path-dependent payoff. It uses the archived Deribit surfaces with a beta transform. Its placebo is the terminal digital, so the test isolates the touch mechanism. Successor to T-544 with a different payoff and horizon.
- **kalshi-weekly-index-range-vs-p-density:** the STY horizon (2 to 20 days) applied to Kalshi S&P and Nasdaq range ladders, with the untransformed risk-neutral density as the placebo.
- **kalshi-forecastex-10y-weekly-vs-cme-density:** the Fed-edge property on rates; the H.15 basis is fitted only on past data.
- **kalshi-financial-ladder-interval-undercoverage:** testable now from public endpoints, and a precondition for any tail trade.
- **kalshi-weekly-ladder-event-variance-gap:** does the thin crowd widen event-week ladders as much as daily expiries do?
- **mixture-density-reference-weekly-ladders:** a method claim. If it passes, it becomes the reference for every ladder test at 1 to 5 days.
- **ladder-maker-at-density-fair-value:** paper-only maker arm, gated on a reference candidate passing, strict through-fills.
- **kalshi-touch-terminal-ratio-vs-reflection:** a within-venue relative test, with low liquidity on the S&P side.
- Held at low priority: **msm-har-density-vs-kalshi-weekly-ladders**, **kalshi-commodity-monthly-touch-vs-etf-options**, **kalshi-yearend-index-range-vs-spx-dec-density** (forward record, one event a year).

## What Mandel holds loosely or rejects

- Any model-on-spot density vs the book at short horizons. The hourly lognormal lost (Results 21d and 22), and STY show historical densities lose to options beyond a week anyway. The MSM/HAR candidate is kept only for spike weeks on assets with thin US options access.
- The arXiv BTC result as evidence. Three contracts, 16 trades, and a CI that spans zero. Mandel's T-337 had the same shape of gap and it was a data leak.
- Raw risk-neutral probabilities as forecasts. Both STY and the BoE paper say transform first. T-516 and the supported VRP rows (T-48, T-49, T-50, T-63) say option-implied tails are too fat on average.
- Tail-buying on ladders before the coverage test. Goel says macro ladders are too narrow; the favourite-longshot bias says tails are overpriced; Diercks-Katz-Wright call the densities calibrated. Settled data decides.
- Selling event variance. T-214, T-669 and T-529 failed. The event-variance candidate only compares crowd width with option width.
- Offshore venues and the international Polymarket book as trading venues: never. Deribit and the international book are read-only references.

## Design implications

- Add a density store keyed by (underlying, settlement time, mark time) with risk-neutral density, beta-transformed density, HAR/MSM density and mixture. Every row carries an available_at stamp.
- Add a ladder-to-CDF converter that renormalises bucket mids, refuses one-sided or stale books, and reports coverage, PIT and log score for any series.
- Add a closed-form one-touch barrier probability (reflection principle, with a variance-premium haircut) next to the digital extractor in mandel/options. Build each risk-neutral density with Breeden-Litzenberger on an SVI fit.
- Treat range contracts and threshold bucket ladders as one market class in the graph, separate from option structures.
- Fetch settled ladders through Kalshi /historical endpoints one series at a time. The API refuses bursts (429).
- Forward-capture CME 10-year note option settlements and keep the daily SPX chain captures; both feed the rates and index candidates.

## Sources used

- Shackleton, Taylor, Yu (2010), A multi-horizon comparison of density forecasts for the S&P 500 using index returns and option prices, JBF 34. https://eprints.lancs.ac.uk/id/eprint/45542/1/10.pdf (full: abstract, introduction, conclusions)
- de Vincent-Humphreys, Noss (2012), BoE Working Paper 455. https://www.bankofengland.co.uk/-/media/boe/files/working-paper/2012/estimating-probability-distributions-of-future-asset-prices-emperical-transformations.pdf (full text opened, abstract and method read)
- Diercks, Katz, Wright (2026), Kalshi and the Rise of Macro Markets, FEDS 2026-010. https://www.federalreserve.gov/econres/feds/files/2026010pap.pdf (full: introduction)
- Londono, Samadi (2023), IFDP 1376. https://www.federalreserve.gov/econres/ifdp/files/ifdp1376.pdf (full: abstract and introduction)
- Londono, Samadi (2025), FEDS Note, Which days matter for global equity markets. https://www.federalreserve.gov/econres/notes/feds-notes/which-days-matter-for-global-equity-markets-using-options-to-price-events-in-the-global-calendar-20251003.html (full)
- Goel (2026), IREF 110, 105577. https://eprints.gla.ac.uk/390184/1/390184.pdf (full: abstract and calibration results)
- arXiv 2606.19517, Polymarket BTC threshold contracts vs option digitals. https://arxiv.org/html/2606.19517 (full)
- Fan, Wang, Ye, rough-volatility HAR. https://arxiv.org/html/2604.02743v2 (full, first 100k characters)
- KalshiEX SP500IDXVALUE amendment, 16 Nov 2026. https://www.cftc.gov/filings/orgrules/rules11162653452.pdf (full)
- ForecastEx 10YRY and related terms. https://www.cftc.gov/filings/orgrules/rules07312613569.pdf (full: first contracts)
- Kalshi public API, series by category and markets per series. https://api.elections.kalshi.com/trade-api/v2/series (full)
- Burgi, Deng, Whelan, Makers and Takers. https://www.ucd.ie/economics/t4media/WP2025_19.pdf (snippet; 403)
- Calvet, Fisher (2004), How to forecast long-run volatility. https://hal.archives-ouvertes.fr/hal-00478472 (snippet; bot wall)
- Stevens FSC project on Kalshi year-end buckets. https://fsc.stevens.edu/event-contract-mispricing-via-options-implied-probabilities/ (not opened; 404)
- Kalshi fee schedule PDF. https://kalshi.com/docs/kalshi-fee-schedule.pdf (not opened; 429)
- Wright, NBER w28306. https://www.nber.org/system/files/working_papers/w28306/w28306.pdf (not opened; 403)
