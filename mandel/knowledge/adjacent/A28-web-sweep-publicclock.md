# Scheduled public data with a known clock: Kalshi contracts settled by agency and company prints whose inputs are public first (web sweep 2)

- **Authors / kind:** survey of Kalshi contract terms (CFTC self-certifications, public API rules text), official data pages (Freddie Mac, FRED, Treasury Fiscal Data, TSA, DOL, NY Fed, USGS, SEC), one Fed staff paper (Diercks, Katz and Wright, FEDS 2026-010), one Chicago Fed note, and this run's own measurements on FRED and Treasury data.
- **Links:** https://www.freddiemac.com/pmms/about-pmms · https://fred.stlouisfed.org/series/OBMMIC30YF · https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/dts/operating_cash_balance · https://www.federalreserve.gov/econres/feds/files/2026010pap.pdf · https://api.elections.kalshi.com/trade-api/v2/series
- **Coverage confidence:** 0.69 (20 of 29 cited sources opened in full; 7 seen as search snippets only; 2 not opened: the IBKR claims note returned 403 and the 2001 St. Louis Fed paper redirected).
- **Date researched:** 2026-12-15. **How much was read:** full rules text for the Kalshi mortgage (KX30YMORTW) and TGA (KXTGAW) events, the TSAW, TSAPEAKDAY and BIGGESTQUAKE certifications, the 2026-12-10 DOL claims release, Tables 1 and 3 of the Fed paper. Kalshi's public API rate-limited (429) part of the settled-event counts; those counts are marked missing. The TSA page opened once by fetch but a later direct download was refused, and it was left alone.
- **Selected because:** the Fed bucket edge is the one confirmed member of the reference class, and the gas and weather ladders are the reverse class. This lane looks for Kalshi contracts where the settlement is a scheduled print whose inputs are public before the market closes, so the known clock of publication, not a forecast, decides.

## What it says

- **Mortgage rates (PMMS).** Freddie Mac's 30-year rate averages loan applications from Thursday 00:00 to Wednesday 23:59 ET and is released Thursday at noon. Kalshi's weekly ladder (0.01-point strikes) closes at 11:59 ET, after the window is over. Optimal Blue's daily lock-rate index is on FRED by about 08:00 ET the next day. In this run, over 196 weeks since the November 2022 method change, PMMS minus the Thursday-to-Wednesday window mean had mean +0.001 and sd 0.026 points; weekly changes had beta 0.91 and correlation 0.97; the last 26 weeks had residual sd 0.014. The Dec 10 print (7.23) sat 0.007 above its window mean. So the settlement is close to a realized window. [Verifier, 2026-12-16: recomputed from the same FRED download with the window Thu..Wed before each print, 210 weeks 2022-12-08..2026-12-10: mean +0.001, sd 0.025, change beta 0.98, corr 0.98, last 26 weeks sd 0.015, so the direction is confirmed. But a residual sd of 0.015 is wider than the 0.01 strike spacing: in 62% of the last 26 weeks the print missed the window mean by more than 0.01. The window narrows the answer to a few strikes; it does not make it arithmetic. FRED showed Monday's OBMMI value posted Tuesday 07:02 CST, so Wednesday's value is public before a 10:30 ET Thursday snapshot. When Thursday is a holiday, PMMS publishes on Wednesday, and the window then differs.]
- **Treasury cash (TGA).** KXTGAW settles on the Daily Treasury Statement closing balance for one date, first published value, 25bn strikes. The Dec 11 event closed Monday 15:59 ET, one minute before that day's statement. In 2026 the daily change had sd 37.5bn (238 changes), bigger than the strike spacing. [Verifier correction, 2026-12-16: the original text said the large moves are auction settlements and cited Dec 10 deposits of 301.8bn. Gross deposits do not measure the move. On Dec 10 withdrawals were 319.3bn, so the balance fell 17.5bn, and on Dec 11 it rose 5.9bn. The twelve largest 2026 moves fell on tax dates (Mar 16, Apr 15, Jun 15, Sep 15) and on month-start or month-end outlay days (May 1, Jul 1, Oct 1, Dec 1, Jul 31, Oct 30), not on auction settlements. Same-day net marketable debt cash (DTS public-debt issues minus redemptions) explains about 29% of the daily change (corr 0.54, 239 days), leaving a residual sd of about 32bn, still above the strike spacing. The flows are calendared (taxes, benefit dates, auctions), but most of the variance is not scheduled auction cash.]
- **TSA throughput.** TSA posts each day's national checkpoint count on weekdays by 9 a.m. KXTSAW settles on the Monday-to-Sunday average. By Friday morning four of seven days are known. More than 200 weekly events have settled since 2023-02. Kalshi listed a new busiest-day contract on 2026-12-01.
- **Jobless claims.** The seasonally adjusted figure is the raw count divided by seasonal factors that DOL publishes in advance. In the 2026-12-10 release the raw count rose 45.1% against an expected 36.0%, which is how holiday weeks turn small filing-timing errors into large adjusted surprises. 68 KXJOBLESSCLAIMS events have settled since 2025-06.
- **Kalshi macro accuracy.** Diercks, Katz and Wright find the Kalshi mean matches the Bloomberg consensus for core CPI and unemployment, beats it for headline CPI (RMSE 0.080 vs 0.100, significant for the Kalshi mean; MAE 0.069 vs 0.081 for the mean is not marked significant, while the median and mode MAE of 0.063 are), and is never significantly worse. Claims, mortgage, TSA and TGA were not studied. A Bloomberg headline (snippet only) says Kalshi did no better than experts on a jobs test.
- **Leads that are not usable keyless.** The API crude inventory report leads EIA by about 18 hours but is sold only through LSEG and ICE. FlightAware, which settles the airport cancellation markets, forbids scraping its website; only its paid API is allowed. Spotify charts and Netflix's weekly list have third-party daily proxies whose terms of use were not checked.
- **Natural processes.** USGS feeds update every minute; the biggest-earthquake contract settles on the highest USGS magnitude in the period, and revisions after expiration are ignored. A Gutenberg-Richter rate gives a Poisson tail for the rest of the period. NHC publishes 7-day genesis probabilities; their 7-day reliability is not published in what was found.
- **Company filings.** Kalshi lists 10-Q/10-K filing-date markets for about twenty companies. EDGAR's JSON APIs are keyless but SEC asks for a declared User-Agent with contact details and caps access at 10 requests per second.

## Evidence quality

**Rating: anecdotal.** The two strongest items are this run's own measurements (PMMS tracks the realized window of a public daily index, sd 0.026; TGA daily changes run on a calendar of taxes, outlays and auctions, of which net auction cash explains about 29% per the verifier) and the Fed paper's evidence that Kalshi macro means are as good as consensus. Neither is a test of a trading rule against a Kalshi book. Everything else is contract terms, data documentation, or snippets. No paper studies any of these ladders directly. The repo's gas result is the best guide to the prior: when the inputs are public, the crowd tends to price them.

## What Mandel adopts

- `pmms-realized-window-vs-kalshi-mortgage`: test the Kalshi mortgage ladder at 10:30 ET on release day against the Optimal Blue window mean, first-release values only. Highest priority; testable now on 16 KX events plus legacy FRM events reported separately.
- `tga-scheduled-flows-vs-kalshi-tga`: model the TGA from the last published statement plus auction settlements and redemptions; backtest the model on Treasury data now and start a forward record of the book (10 settled events).
- `tsa-weekly-partial-week-known`: Friday-noon weekly-average model with four days known; holiday weeks reported apart.
- `claims-ladder-width-holiday-seasonal-weeks`: a width test, not a level test, in weeks where the seasonal factors expect large raw swings.
- `cme-ob30c-vs-kalshi-pmms-yearly`: the Fed-bucket shape (futures on a near-identical quantity vs a thin crowd), parked until CME open interest and settlement history are confirmed.
- `sofr-daily-anchor-calendar-vs-kalshi`: SOFR ladder vs policy anchor plus month-end and settlement-day pressure.
- `biggest-quake-realized-max-poisson-tail`: realized maximum plus Poisson tail; testable now on 106 settled events.
- `filing-date-lag-history-vs-kalshi-10qk`: filing-date ladder vs the company's own lag history on EDGAR.
- `faa-ground-delay-vs-kalshi-flight-cancellations`: FAA advisories as a public lead; low prior, data not yet archived.
- `nhc-genesis-outlook-vs-kalshi-storms`: NHC outlook vs storm markets; expected to fail like NWS weather.
- `tomatometer-post-embargo-drift`: post-embargo score drift; anecdotal, needs a hand-kept record.

## What Mandel holds loosely or rejects

- Rejects an EIA-vs-API inventory candidate: the lead is a paid feed, and quoting it from news is not a clean keyless input.
- Rejects scraping FlightAware, Spotify charts, FlixPatrol or Rotten Tomatoes until each site's terms of use allow it; the TSA direct download was refused and is left alone.
- Rejects COVID case and booster markets: the series look dormant and the CDC data cadence has changed.
- Holds loosely the idea that "the window is already realized" means an edge. The gas ladder shows a crowd with the same public inputs prices them. A realized window removes forecast risk; it does not remove the crowd.
- Holds loosely every quake and storm tail claim: the Kalshi longshot loss is fee and spread, not a bias anyone can earn.

## Design implications

- Build one recorder for scheduled-print ladders (mortgage, TGA, TSA, claims, SOFR) that stores the book at fixed offsets before close and the first-published input values with their publication times. That gives a publication clock for each input and makes look-ahead checkable.
- Use first-release vintages (ALFRED, DTS publication dates) for every input. A revised history scored as if known on the day is the leak most likely to make these tests look good.
- Score every candidate as Brier against the book plus taker net after Kalshi's quadratic fee, clustered by event, both halves. The gas study is the template.
- Treat a contract whose answer is a realized window mean as the cleanest test of whether thin Kalshi crowds do arithmetic. If the mortgage ladder fails, demote the rest of this lane.
- Keep a terms-of-use gate in the data registry: a lead is usable only if it is keyless and permitted, or paid and licensed.

## Sources used

- Freddie Mac, About PMMS (full). https://www.freddiemac.com/pmms/about-pmms
- FRED OBMMIC30YF series page (full) and fredgraph CSV for OBMMIC30YF and MORTGAGE30US (full, measured in this run). https://fred.stlouisfed.org/series/OBMMIC30YF
- Kalshi public API: series list, settled-event counts, KX30YMORTW-26DEC10 and KXTGAW-26DEC14 rules (full; later calls rate-limited). https://api.elections.kalshi.com/trade-api/v2/series
- Treasury Fiscal Data DTS operating cash balance API (full, measured in this run). https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/dts/operating_cash_balance
- TSA passenger volumes (full once; a later direct download refused, left alone). https://www.tsa.gov/travel/passenger-volumes
- Kalshi TSAW certification (full). https://assets.kalshi.com/regulatory/product-certifications/TSAW.pdf
- Kalshi TSAPEAKDAY self-certification, CFTC (full). https://www.cftc.gov/filings/ptc/ptc12012660707.pdf
- DOL weekly claims release, 2026-12-10 (full). https://www.dol.gov/ui/data.pdf
- Diercks, Katz, Wright, Kalshi and the Rise of Macro Markets, FEDS 2026-010 (full; Tables 1 and 3 read). https://www.federalreserve.gov/econres/feds/files/2026010pap.pdf
- Chicago Fed Insights 2023, UI claims and Google Trends (full). https://www.chicagofed.org/publications/blogs/chicago-fed-insights/2023/ui-claims-google-trends
- NY Fed SOFR page (full). https://www.newyorkfed.org/markets/reference-rates/sofr
- DTCC GCF Repo Index page (full; no timing or terms stated). https://www.dtcc.com/charts/dtcc-gcf-repo-index
- USGS GeoJSON feeds (full). https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php
- Kalshi BIGGESTQUAKE certification (full). https://assets.kalshi.com/regulatory/product-certifications/BIGGESTQUAKE.pdf
- FlightAware terms of use (full). https://www.flightaware.com/about/termsofuse
- SEC webmaster FAQ on EDGAR access (full). https://www.sec.gov/about/webmaster-frequently-asked-questions
- API Weekly Statistical Bulletin page (full). https://www.api.org/energy-insights/statistics/wsb
- CME, correlation between mortgage benchmarks (snippet; page timed out; the verifier's one request got 403, not opened). https://cmegroup.com/articles/2024/correlation-between-mortgage-benchmarks.html
- CME, API and EIA data (snippet). https://cmegroup.com/openmarkets/energy/2025/What-API-and-EIA-Data-Reveal-About-Crude-Oil-Markets.html
- Aaronson et al. 2022, IJF (snippet). https://ideas.repec.org/a/eee/intfor/v38y2022i2p567-581.html
- Bloomberg, Kalshi and a jobs forecasting test (headline snippet). https://www.bloomberg.com/news/articles/2026-05-07/kalshi-does-no-better-than-experts-on-key-jobs-forecasting-test
- NHC 2022 presentation on genesis outlooks (snippet). https://noaa.gov/sites/default/files/2022-05/2Blake-SECARTwebinar-20220517.pdf
- WhatCulture, Tomatometer drops (snippet). https://whatculture.com/film/10-movies-that-had-massive-tomatometer-drops
- Netflix, new Top 10 (snippet). https://about.netflix.com/en/news/new-top-10-on-netflix
- IBKR, Thursday claims with ForecastEx and Kalshi (not opened, 403). https://www.interactivebrokers.com/campus/traders-insight/prediction-market/thursday-claims-with-forecastex-and-kalshi/
- St. Louis Fed WP 2001-004 on Treasury balance forecasts (not opened, redirect). https://files.stlouisfed.org/files/htdocs/wp/2001/2001-004.pdf
