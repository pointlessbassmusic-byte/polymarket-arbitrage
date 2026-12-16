# Economic release contracts: which public inputs lead the consensus and the Kalshi ladders, and where the crowd is thin enough to matter (web sweep 2, macrodata lane)

- **Authors / kind:** survey of 11 strategy claims on Kalshi macro release ladders. Lead sources: Diercks, Katz and Wright (FEDS 2026-010, two versions); Goel (IREF 2026); Felix, Kraussl and Stork (J. Forecasting 2021); Knotek and Zaman (Cleveland Fed WP 24-06); Campbell and Sharpe (FEDS 2007-12); Richmond Fed EB 26-08; Kalshi's public API read on 2026-12-15.
- **Links:** https://www.federalreserve.gov/econres/feds/files/2026010pap.pdf · https://eprints.gla.ac.uk/390184/1/390184.pdf · https://openaccess.city.ac.uk/id/eprint/33252/ · https://www.clevelandfed.org/publications/working-paper/2024/wp-2406-nowcasting-inflation · https://api.elections.kalshi.com/trade-api/v2/series?category=Economics
- **Coverage confidence:** 0.38 (8 of 21 cited sources opened in full; 2 at abstract level; 8 from search snippets; 3 not opened because the site refused: Zillow, UCD, VoxEU).
- **Date researched:** 2026-12-15. **How much was read:** full text of both versions of the Diercks-Katz-Wright paper (Tables 3 and 4 and the calibration section), Goel's paper (abstract, data funnel, liquidity table), Felix et al. (Table 5 out-of-sample), Knotek-Zaman (abstract, gasoline section, Table 1), the Richmond Fed brief, a Forex.com ADP note, and Kalshi's series and event listings with per-event volume for 30 macro series. Bürgi-Deng-Whelan, Zillow's ZORI note and the Atlanta Fed 2017 GDPNow post could not be opened.
- **Selected because:** the user asked to grow the map from what has worked. The one confirmed edge (Fed decision buckets) came from a deep market pricing the identical event against a thin crowd. Kalshi now lists many thin macro ladders next to deep ones, and some settle on numbers that are almost fully public before the close.

## What it says

- **Kalshi's headline ladders are as good as or better than the consensus.** On the day of the release (before it), Kalshi's median has year-over-year headline CPI MAE 0.063 against Bloomberg's 0.081 (significant at 10%). Core CPI (Kalshi mean 0.070, median 0.080, vs Bloomberg 0.070) and unemployment (0.107 vs 0.109) show no difference. Kalshi is never significantly worse. Fed funds: Kalshi median MAE 0.000 vs futures 0.010.
- **The headline ladders are calibrated.** The September 2026 version finds price bins on the 45-degree line for CPI, core CPI, unemployment and FOMC, with no significant favourite-longshot bias, and PITs close to uniform (unemployment borderline). Volume does not improve accuracy.
- **Error persistence.** First-order serial correlation of errors (year-over-year CPI, not the MoM ladder): Kalshi mean 0.26 (SE 0.15, not significant), Kalshi median 0.19 (SE 0.16), Bloomberg consensus 0.32 (significant at 5%).
- **Width carries information, location barely.** Goel: the ladder's implied IQR predicts the absolute headline-CPI surprise (slope 0.75, t 4.44, N 45). The implied median's sign hit-rate is only 57%. Nominal 10-90 intervals cover only two-thirds of prints. The effect is concentrated in 2022-23.
- **Survey consensus is biased, but markets already price it.** Campbell-Sharpe (1990-2006): consensus forecasts anchor toward the previous release, and bond yields react only to the unpredictable part of the surprise. Felix et al. (1997-2016) add forecaster skewness as a strategic bias. Out of sample their models hit 49.2% to 54.8% on direction.
- **Nowcasts beat surveys on headline inflation because of gasoline.** Knotek-Zaman: CPI nowcast RMSE 0.262 vs Blue Chip 0.425 for quarterly annualized CPI inflation at the month-4 survey, after the quarter ends and before its CPI data (1999-2022). Weekly gasoline prices drive the gain. Mandel already measured that the Cleveland nowcast does not beat Kalshi's headline CPI ladder (T-360, -3.7c per contract).
- **Private payroll data track BLS but do not forecast its surprise.** Richmond Fed (2022-25): ADP correlation 0.798, Revelio 0.691, LinkUp 0.530, with no consensus comparison. A Forex.com note finds ADP's month-over-month direction matches NFP in 47.7% of months (2007-2024). The Fed's ADP-FRB work (abstract) improves BLS employment forecasts but does not report a comparison against the consensus.
- **Leads for components.** Cox says Manheim leads CPI used-vehicle prices by about two months (search snippet only; the Cox Manheim insights page the verifier opened on 2026-12-16 does not state it). Rent research says new-tenant rents lead CPI rent by about four quarters (BLS, snippet) or six months (Kansas City Fed, snippet).
- **Where the crowd is thin (Kalshi, events since 2026-10, contracts per event):** CPI YoY 1.1M to 2.9M; core CPI MoM about 560k; core CPI YoY about 500k; unemployment about 380k; payrolls about 350k; GDP 96k to 370k; PPI 1k to 125k; CPI combo about 43k; gasoline CPI about 44k; core PCE about 31k; claims about 23k; CPI-U index level about 19k; used-car CPI about 14k; headline PCE about 14k; core-vs-headline about 10k; ADP about 8.6k; retail sales about 7k; continuing claims about 4k; JOLTS about 2.6k; shelter CPI about 2.2k; airfares about 1.4k; core goods about 1k. Component contracts settle on FRED SA index levels (gasoline CUSR0000SETB01, used cars SETA02, airfares SETG01, shelter SAH1).
- **ForecastEx** lists payrolls, retail sales, CPI, housing starts and claims contracts (IBKR snippet). No public history was confirmed in this run.

## Evidence quality

**Rating: mixed.** The forecast-accuracy evidence for Kalshi's deep ladders is rigorous and recent (Diebold-Mariano tests, PIT tests, a peer-reviewed IREF paper). Everything about the thin ladders comes from venue data read today. No paper tests them. The behavioural evidence on consensus bias is old, from surveys, and weak out of sample (hit ratios near 50%). Campbell-Sharpe also show that markets already strip the anchored part out. Component leads (Manheim, rents) come from vendor and Fed blog snippets, not out-of-sample tests. No source shows any public input beating the consensus on payrolls, and the Bloomberg headline says Kalshi itself does no better there.

## What Mandel adopts

- `kalshi-cpindex-vs-cpiyoy-bracket`: the CPI-U index-level ladder (about 19k contracts) and the YoY ladder (over 1M) settle on the identical event up to rounding. Bracket violations are the Fed-bucket property inside one venue. Prior 0.30. Forward capture needed.
- `kalshi-cpicombo-frechet-bounds`: combo and core-vs-headline contracts against Frechet bounds from the deep marginal ladders. Prior 0.20.
- `kalshi-gas-cpi-vs-eia-weekly`: gasoline CPI ladder vs a month of EIA weekly pump prices plus seasonal factors. Prior 0.25. Closest to Result 28 (AAA gas daily, failed), but here the month is already observed.
- `kalshi-core-pce-after-cpi-ppi`: core PCE ladder after the CPI and PPI components are public. Prior 0.20. Translation accuracy was not verified in this run.
- `kalshi-claims-seasonal-factor-weeks`: weekly claims ladder vs NSA ratio and pre-published seasonal factors, holiday weeks split. Prior 0.15. n grows weekly.
- `kalshi-shelter-cpi-ar-vs-ladder`: slow shelter series, very thin ladder. Prior 0.15.
- `kalshi-usedcar-cpi-vs-manheim`: Manheim two-month lead vs the used-car ladder. Prior 0.15. Needs a first-release Manheim archive.
- `thin-macro-ladder-tail-calibration`: are outer strikes on thin ladders underpriced (Goel) or overpriced (Bürgi-Deng-Whelan)? Prior 0.10.
- `kalshi-cpi-error-persistence`: last month's Kalshi error sign predicts this month's. Prior 0.08.
- `kalshi-ladder-vs-anchored-consensus`: anchoring residual in payroll and CPI ladders. Prior 0.07. Needs a forward consensus archive.
- `kalshi-gdp-vs-gdpnow-blend`: registered to record an expected failure. It duplicates the mechanism of T-360. Prior 0.05.

## What Mandel holds loosely or rejects

- Any public nowcast against a deep headline ladder (CPI, core CPI, payrolls, unemployment, GDP). T-360 failed. The Cleveland CPI nowcast lost to Polymarket. Kalshi beats the Bloomberg consensus on headline CPI. The deep ladder is the sharp source there.
- ADP, Revelio, LinkUp, Indeed or Homebase as a payroll-surprise signal. No source shows any of them beating the consensus, and ADP's direction hit rate is 47.7%.
- Forecaster-skewness and anchoring rules as stand-alone trades. Out-of-sample hit ratios are 49-55% on surveys, and bond markets already price the anchor.
- Kalshi's self-published "40% lower error" claim. It is vendor marketing and was seen only in a snippet.
- Airfare CPI (about 1.4k contracts): too thin for more than a calibration row, and no leading public input was found.

## Design implications

- The best ideas here are structural, not forecasting: the thin contract settles on the same number as a deep contract on the same venue. Test bracket and Frechet-bound violations first. They need only Kalshi data.
- For component ladders, the reference must already observe most of the settled quantity before the close (a month of gasoline prices, published CPI and PPI components). A forecast of an unrealised number (Manheim lead, rent lead) is the weaker class.
- Record order books forward for KXCPINDEX, KXCPICOMBO, KXCPICOREHEADMOM, KXUSGASCPI, KXPCECORE and KXJOBLESSCLAIMS now. Kalshi's event listing returns volume only for recent events, and the young series have under ten settled events.
- Charge the Kalshi taker fee 0.07*p*(1-p) and require executable depth. On ladders with 1k to 20k contracts per event, executable size is the binding constraint, so any edge is a minimum-size pre-live-gate experiment.
- Use first-release (ALFRED) vintages and the seasonal factor files in force at the time. Revised data are look-ahead.
- Kalshi's API rate-limits bursts (429). Pace the recorder.

## Verifier notes (2026-12-16)

- A live read of Kalshi on 2026-12-16 found a bracket violation of the kind the first candidate looks for. KXCPINDEX-27JAN13-T334.900 (NSA index above 334.9, which is a December 2026 YoY of 3.347% on the December 2025 base of 324.054 from FRED CPIAUCNS) had a YES ask of 0.35-0.36. That index outcome is implied by KXCPIYOY-26DEC above 3.3%, which was bid at 0.39 for 4,920 contracts. Buying the index contract in this one snapshot carried about 4c of expected value against the deep ladder, before the 1.6c taker fee. The hedged pair (index YES at 0.36 plus YoY NO at 0.61) locked 3c gross but lost about 0.3c after both legs' taker fees. KXCPINDEX charges no maker fee (fee_type quadratic), while KXCPIYOY does (quadratic_with_maker_fees). This is one snapshot, not evidence.
- KXCPINDEX has three finalized events with volume (Sep, Oct and Nov 2026 data: 9,430, 30,045 and 23,219 contracts). The Kalshi event listing has no KXCPIYOY event for October 2026 data, so only two settled months pair up so far.
- KXUSGASCPI finalized events: 7,747, 80,614 and 189,059 contracts. The legacy KXCPIGAS/CPIGAS series (17 events, 2023-12 to 2025-05) settled on the monthly percent change ("gas prices increase by more than 2%"), not on the SA index level.
- KXCPICOMBO and KXUSEDCARCPI event listings were not opened by the verifier (the API rate-limited the request; it was not retried).
- Cross-lane overlaps in this sweep: the commodities lane's gasoline-cpi-ladder-vs-retail-price-nowcast is the same test as kalshi-gas-cpi-vs-eia-weekly. The publicclock lane's claims-ladder-width-holiday-seasonal-weeks and the refprice lane's kalshi-cpi-ladder-tail-underdispersion are close to the claims and tail rows here.

## Sources used

- Diercks, Katz, Wright, "Kalshi and the Rise of Macro Markets", FEDS 2026-010 (Feb 2026), https://www.federalreserve.gov/econres/feds/files/2026010pap.pdf (full)
- Same paper, version of 2026-09-20, ECB conference copy, https://www.ecb.europa.eu/press/conferences/shared/pdf/20261005_monpolconf/Wright_paper.pdf (full)
- Goel, "Measuring macroeconomic surprise magnitude with prediction markets", IREF 110 (2026) 105577, https://eprints.gla.ac.uk/390184/1/390184.pdf (full)
- Felix, Kraussl, Stork, "Strategic bias and popularity effect in the prediction of economic surprises", J. Forecasting 40(6) 2021, https://openaccess.city.ac.uk/id/eprint/33252/ (full)
- Knotek, Zaman, "Nowcasting Inflation", Cleveland Fed WP 24-06, https://www.clevelandfed.org/-/media/project/clevelandfedtenant/clevelandfedsite/publications/working-papers/2024/wp2406.pdf (full)
- Richmond Fed Economic Brief 26-08, "Monthly Job Reports: How Do Private Sources Fare?", https://www.richmondfed.org/publications/research/economic_brief/2026/eb_26-08 (full)
- Forex.com, "So how good is ADP at predicting NFP anyway?", https://www.forex.com/en-sg/news-and-analysis/so-how-good-is-apd-at-predicting-nfp-anyway/ (full; commentary)
- Kalshi public API, Economics series and events, read 2026-12-15, https://api.elections.kalshi.com/trade-api/v2/series?category=Economics (full)
- Campbell, Sharpe, "Anchoring bias in consensus forecasts and its effect on market prices", FEDS 2007-12, https://www.federalreserve.gov/pubs/feds/2007/200712/200712abs.html (abstract)
- Cajner et al., "Using Payroll Processor Microdata to Measure Aggregate Labor Market Activity", FEDS 2018-05, https://www.federalreserve.gov/econres/feds/using-payroll-processor-microdata-to-measure-aggregate-labor-market-activity.htm (abstract)
- Cox Automotive, Manheim insights, https://www.coxautoinc.com/insights-hub/manheim-insights/ (snippet)
- Kansas City Fed Economic Bulletin on rents, https://www.kansascityfed.org/documents/9821/EconomicBulletin23McAdam0929.pdf (snippet)
- BLS research paper on new-tenant rents, https://www.bls.gov/osmr/research-papers/2022/pdf/ec220100.pdf (snippet)
- Bürgi, Deng, Whelan, "Makers and Takers", CESifo listing, https://www.ifo.de/en/cesifo/publications/2026/working-paper/makers-and-takers-economics-kalshi-prediction-market (snippet)
- BLS, seasonal adjustment for weekly UI claims, https://www.bls.gov/lau/seasonal-adjustment-for-weekly-unemployment-insurance-claims.htm (snippet)
- IBKR, ForecastEx forecast contracts FAQ, https://www.interactivebrokers.com/support/faq/content/forecastex-forecast-contracts-663032320 (snippet)
- Higgins, GDPNow, Atlanta Fed WP 2014-07, https://www.atlantafed.org/research/publications/wp/2014/07 (snippet)
- Econbrowser, "Betting on 2.5%", https://econbrowser.com/archives/2025/07/betting-on-2-5 (snippet)
- Bloomberg, "Kalshi Does No Better Than Experts on Key Jobs Forecasting Test", 2026-05-07 (snippet, headline only)
- Zillow, CPI and ZORI, https://www.zillow.com/research/cpiandzori/ (not opened: 403)
- Bürgi, Deng, Whelan, UCD WP2025_19, https://www.ucd.ie/economics/t4media/WP2025_19.pdf (not opened: 403); VoxEU column (not opened: 403)
- Repo: /home/user/pointless-repo/kalshi-engine/src/crypto_hourly_study.py (Kalshi taker fee 0.07*p*(1-p)); /home/user/polymarket-arbitrage/mandel/theories/registry.json (T-360, T-336, T-409, T-203, T-378, T-742)
