# Housing and real-estate data contracts against leading public data (web sweep, housing lane)

- **Authors / kind:** venue survey plus primary data releases and three papers. Kalshi public API (housing series, rules, volumes, quotes); Census New Residential Construction and New Residential Sales releases; NAR pending-sales methodology; Redfin data-center methodology; FHFA HPI page; FRED and ALFRED series pages; Anenberg-Laufer (FEDS 2014-16); Trojanek-Hartigan-Pfeifer-Steurer (CAMA 45/2025).
- **Links:** https://api.elections.kalshi.com/trade-api/v2/series?category=Economics · https://www.census.gov/construction/nrc/pdf/newresconst_202609.pdf · https://www.census.gov/construction/nrs/pdf/newressales.pdf · https://www.nar.realtor/research-and-statistics/housing-statistics/pending-home-sales/methodology · https://www.redfin.com/news/data-center/methodology/ · https://www.fhfa.gov/data/hpi · https://www.federalreserve.gov/pubs/feds/2014/201416/index.html
- **Coverage confidence:** 0.58 (11 of 19 cited web sources opened in full; 1 abstract; 4 search snippets, three of them for pages that refused (the S&P Case-Shiller release, the Wu-Brynjolfsson PDFs, the IBKR ForecastEx note); 3 refused and not opened at all: Zillow user guide, StreetEasy dashboard, MBA survey page).
- **Date researched:** 2026-12-17. **How much was read:** the Kalshi API for every Economics series whose name mentions housing, homes, rents, permits or mortgages (rules, settled volumes, last prints, live quotes); full text of the September 2026 starts release and the October 2026 new-sales release; the NAR and Redfin methodology pages; the FHFA HPI page; FRED pages for ZHVI and the NAR median price; the Anenberg-Laufer FEDS page (first 100k of 115k characters). The Redfin 2026 release calendar was not found on the page.
- **Selected because:** Kalshi now lists more than 100 housing series (Zillow metro and state values, NAR sales and median price, Census starts, permits, new sales and new median price, FHFA state indices, PMMS weekly and annual, MBA applications, StreetEasy rents). The lane asked which public inputs lead these prints, how thin the books are, and how they settle.

## What it says

- **The books are thin.** Settled housing events with volume since October 2026: existing home sales 13,343-27,608 contracts per event; permits 12,227-28,078; new home sales 9,843-16,883; starts 5,338-5,662; NAR median price 3,614-18,337; MBA applications 4 and 71. PMMS weekly is deeper (68,795-161,324). The deepest is StreetEasy NYC asking rent (569,515 contracts, 1c spreads). Zillow metro ladders trade 30k-140k but quote wide (Chicago December lowest strike 0.75/0.96). April-September 2026 events are not served by `/events` (they return no nested markets) but are in `/historical/markets` with real volume (verifier: e.g. KXHOUSINGSTART-26MAY21 77,576 contracts, KXEHSALES-26SEP10 14,961, KXNHSALES-26JUL24 20,659; a few events, e.g. KXNHSALES-26JUN24, return nothing on either endpoint). Last prints on these ladders are often non-monotone across strikes (stale), so only bid/ask candles at a fixed time are usable.
- **Fees.** Every housing series read today has fee_type quadratic with multiplier 1. Takers pay ceil(0.07 x C x P x (1-P)); resting orders pay nothing (repo `sportsbot/exchanges/kalshi.py`).
- **Settlement.** Census, NAR and FRED-based contracts settle on the first print. Permits explicitly exclude the revised permits release a week later. FHFA state contracts use the first FHFA publication. The Zillow ladders do not state a vintage, although FRED says ZHVI data "are subject to revision". That is a resolution-rule risk.
- **Census publishes its own noise floor.** October 2026 new home sales were 701,000, +14.2% (+-22.6%, 90% interval) over September's 614,000. September starts fell 5.2% (+-11.8%). Permits come from a non-probability sample with no sampling error; preliminary permits, starts and completions are revised 3.8% or less on average. Census says six months are needed to establish a starts trend (three for permits). The 90% intervals are on month-on-month changes; the level noise floor is the table's "Average RSE" for the latest six months, 8% for total new home sales in the October 2026 release (verifier), and the preliminary sales estimate is revised about 6.7% on average. New home sales switch to a redesigned sample with January 2027 data (released February 24, 2027).
- **One observed miss.** The October new-sales book last printed P(>700k)=0.02; the print was 701,000 (and the August event, from `/historical/markets`, last printed P(>680k)=0.03 with a print of 684,000; verifier). But on the October ladder the 640k-680k last prints imply a normal sd near 59k, about the 8% level RSE, so these are stale last prints at the tail, not yet evidence of a narrow book. The November existing-sales book printed P(>3.5M)=0.83; it resolved NO. Two events prove nothing; they are why the dispersion test is worth running.
- **Contract-to-closing pipeline.** NAR says over 80% of pending sales settle within two months, from a sample of over 100 MLSs and 60 brokers (about 20% of transactions), (about 50% of the EHS sample). NAR's "less than satisfying" remark is about OTHER purported leading indicators (new-home sales, starts, mortgage applications), not about pending sales, which NAR calls "an accurate and reliable indicator" (verifier correction). Redfin counts closed sales by closing date, publishes rolling 4-week windows every Thursday and monthly existing sales in the second week at 1 pm ET, and calibrates its regions to NAR's 2016-2018 totals. Redfin revises history (upward curing adjustments, under 2% nationally two weeks in).
- **NAR median price is mostly calendar.** Not seasonally adjusted: $436,400 in July 2026 falling to $409,400 in November. FRED posted the November value at 10:05 CST on December 9; the Kalshi event closed at 09:59 ET.
- **Repeat-sales indices lag.** FHFA's monthly purchase-only index runs two months behind (December 29, 2026 release through October; January 26, 2027 through November). Case-Shiller uses a three-month moving average with a two-month lag (S&P snippet; the release PDF refused). Kalshi lists no Case-Shiller contract. Kalshi's state FHFA YoY contracts close February 26-28, 2027, after the January monthly release and after the February 23, 2027 quarterly release that carries the settling 2026Q4 value (FHFA calendar, verifier). The single strike is a fixed index level (IL 327.38), so a restatement of the Q4 2025 base does not move it.
- **ZHVI is smoothed.** FRED calls it a smoothed, seasonally adjusted index of the 35th-65th percentile; US Sep 2026 366,157 and Oct 2026 364,288; ALFRED holds ZHVI vintages from 2022-01-20 to 2026-11-19. Smoothing implies mechanical momentum. Zillow's user guide refused, so the window is unverified. Restatement is large relative to the monthly change (verifier, ALFRED vintage 2026-10-16 vs current FRED): US Sep 2026 first print 366,157, now 364,236 (-0.5%), while current-vintage monthly changes Jul-Oct are about +0.1%. Kalshi's Chicago ladder (Zillow region 17426, single-family, $1k strikes, about 0.3%) names no vintage.
- **List prices lead transaction prices.** Anenberg-Laufer's list-price index forecast Case-Shiller about five months before release in Los Angeles, Phoenix and Seattle (2008-2012): RMSE 48% below an AR(3) at five months and about 50% below CME Case-Shiller futures at five weeks in Los Angeles. Trojanek et al. (Warsaw, Poznan) find list prices lead by one to two months, RMSE down 16-23% and 5-15% (abstract only). Wu-Brynjolfsson report search data beating NAR forecasts by 23% in one draft (snippet).
- **Cross-venue.** ForecastEx (IBKR) priced housing starts and permits in June 2026 (snippet: about 83% and 70% on above 1.4M). No public ForecastEx history was confirmed.
- **Mortgage rates.** T-804 already covers the weekly PMMS realized window. Kalshi's 2027 high ladder settles on any first-published weekly PMMS above the strike (T8.00 quoted 0.26/0.36).

## Evidence quality

**Rating: anecdotal.** Venue rules, volumes and Census error bands are primary and exact. The leading-indicator evidence is one 2014 Fed paper on three metros in a crash period, an abstract from Poland and snippets. No source tests any housing input against a prediction-market price. The two observed misses are single events. Several key pages refused (Zillow, StreetEasy, MBA, S&P).

## What Mandel adopts

- **zhvi-smoothed-momentum-vs-kalshi-metro-ladder:** the smoothed ZHVI's trend against wide metro ladders, first-published vintages only. Priority 1.
- **nhs-ladder-underdispersed-vs-census-sampling-error:** book dispersion against the Census sampling-error floor on the sample-survey ladders, with permits as the control that should fail. Priority 1; one family with T-813.
- **nar-ehs-vs-redfin-weekly-closed-sales:** Redfin weekly closed-sales counts and pending sales against the NAR existing-sales ladder. The realized-window idea of T-804 on a new print.
- **housing-starts-from-permits-sampling-floor:** permits (no sampling error) as the mean, Census sampling variance in the sd.
- **fhfa-state-quarterly-from-monthly-division:** the January FHFA monthly release against single-strike state YoY contracts.
- **nar-median-price-seasonal-yoy-vs-kalshi:** NSA seasonal path plus persistent YoY.
- **list-price-index-leads-zhvi-metro:** listing-price change as an increment over the ZHVI momentum model.
- **pmms-annual-max-barrier-vs-treasury-vol:** the annual PMMS high as a barrier on Treasury implied volatility (VXTLT), forward record.
- **forecastex-kalshi-housing-starts-cross-venue**, **streeteasy-ask-rent-seasonal-vs-kalshi**, **mba-apps-rate-elasticity-vs-kalshi:** low-prior forward records.

## What Mandel holds loosely or rejects

- Public nowcasts as references. The Cleveland Fed nowcast lost to the CPI book, and AAA gas drift lost by Brier 0.245 vs 0.087. Redfin, Zillow and NAR's pending index are read by the same crowd. The edge, if any, is thinness and smoothing, not a secret input.
- Anenberg-Laufer's 50% gain over CME futures. It is from 2008-2012, three metros, a thin futures market, published in 2014. Zillow now uses listing data itself.
- Zillow Nov-event markets still quoted 0.99/0.01 after the print. That is settlement-lag yield, already a separate concept, not a housing edge.
- Scraping StreetEasy or Zillow listings: terms-of-use gate. Not proposed.
- CME Case-Shiller futures as a deep reference: not opened, and Anenberg-Laufer found them beaten by listings, so they are not the Fed-futures analog.
- Anything tested on revised data. Census, NAR, Redfin, Zillow and FHFA all restate history; a back-test on current vintages is look-ahead.

## Design implications

- Archive point-in-time vintages weekly from now: Redfin weekly tracker, Zillow ZHVI metro CSVs, FHFA monthly and quarterly files. ALFRED covers the Census and NAR first prints and some ZHVI.
- Add a per-release "sampling-error floor" feature from Census tables (the 90% intervals and relative standard errors), and a regime flag for the January 2027 sample redesign.
- Record Kalshi housing books at fixed times (T-24h, T-1h) for all ladders, since last prints are stale and most events are too thin for candle-based snapshots.
- Put housing candidates in one multiple-comparison family with T-804, T-813 and the 12-15 shelter CPI candidate. Most need 30 or more forward events, so verdicts are one to three years out.
- Maker side is free on these series. Any pass goes to a minimum-size paper maker record first, never to a taker sleeve.

## Sources used

- Kalshi public API, Economics series and events (KXEHSALES, KXHOUSINGSTART, KXBUILDPERMS, KXNHSALES, KXEXUSHOME, KXUSHOME, KX30YMORTW, KXMORTGAGERATE, KXMBAAPPS, KXCHIHOME, KXLAHOME, KXNYCASKRENT, KXILHPIYOY), https://api.elections.kalshi.com/trade-api/v2/series?category=Economics (full)
- Census, New Residential Construction, September 2026, https://www.census.gov/construction/nrc/pdf/newresconst_202609.pdf (full)
- Census, New Residential Sales, October 2026, https://www.census.gov/construction/nrs/pdf/newressales.pdf (full)
- NAR, Pending Home Sales methodology, https://www.nar.realtor/research-and-statistics/housing-statistics/pending-home-sales/methodology (full)
- Redfin Data Center methodology, https://www.redfin.com/news/data-center/methodology/ (full; 2026 calendar not located; verifier's attempt was rate-limited (429), not opened, so the Redfin claims are unverified by a second reader)
- Redfin Data Center, https://www.redfin.com/news/data-center/ (full)
- FHFA HPI, https://www.fhfa.gov/data/hpi (full)
- FRED ZHVI US, https://fred.stlouisfed.org/series/USAUCSFRCONDOSMSAMID (full)
- FRED NAR median price, https://fred.stlouisfed.org/series/HOSMEDUSM052N (full)
- ALFRED ZHVI release dates, https://alfred.stlouisfed.org/release/downloaddates?rid=503 (full)
- Anenberg and Laufer, FEDS 2014-16, https://www.federalreserve.gov/pubs/feds/2014/201416/index.html (full, 100k of 115k characters)
- Trojanek, Hartigan, Pfeifer, Steurer, CAMA 45/2025, https://crawford.anu.edu.au/sites/default/files/2025-08/45_2025_Trojanek_Hartigan_Pfeifer_Steurer_1.pdf (abstract)
- Wu and Brynjolfsson, NBER chapter c12994, https://www.nber.org/system/files/chapters/c12994/c12994.pdf (snippet; PDF and CORE copy refused, not opened)
- S&P Cotality Case-Shiller methodology, https://www.spglobal.com/spdji/tc/documents/methodologies/methodology-sp-cotality-cs-home-price-indices.pdf (snippet; October 2026 release PDF refused, not opened)
- Zillow existing home sales nowcast, https://www.zillow.com/research/existing-home-sales-nowcast-34313 (snippet)
- IBKR note on ForecastEx housing starts, https://www.interactivebrokers.com/campus/traders-insight/housing-starts-permits-expected-above-1-4-million/ (snippet; page refused, not opened)
- Zillow ZHVI user guide, https://www.zillow.com/research/zhvi-user-guide/ (not opened, refused)
- StreetEasy data dashboard, https://streeteasy.com/blog/data-dashboard/ (not opened, refused)
- MBA Weekly Applications Survey, https://www.mba.org/news-and-research/newsroom/weekly-applications-survey (not opened, refused)
- Repo: /home/user/pointless-repo/sportsbot/exchanges/kalshi.py (fee formula); /home/user/polymarket-arbitrage/mandel/theories/registry.json (T-753, T-804, T-813, T-829, T-836)

## Verifier notes (2026-12-17)

- Corrections made above: NAR's "less than satisfying" attribution; older housing events live in `/historical/markets`, not zero-volume; level RSE (8%) is the right noise floor, not the change interval; ZHVI restatement size; FHFA quarterly release date.
- Dropped in verification: the annual PMMS barrier (same contracts as the 12-15 sweep's cme-ob30c-vs-kalshi-pmms-yearly, about 5.5k contracts and 10c spreads on the 2027 ladder), the ForecastEx cross-venue test (T-829/T-798 family, no ForecastEx history), StreetEasy rents and MBA applications (source sites refused; MBA book near empty), and the NAR median seasonal model (Result 28 design with no new mechanism).
