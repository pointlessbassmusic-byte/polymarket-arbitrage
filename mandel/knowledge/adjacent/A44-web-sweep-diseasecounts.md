# Disease-count and public-health contracts: Kalshi and Polymarket US case-count ladders against CDC counters, FluSight ensembles and wastewater

- **Authors / kind:** A lane of Mandel's daily discovery sweep (2026-12-19). Primary sources: Kalshi's public API (Health series, KXMEASLES live and historical markets, daily candles, rules); Kalshi's MEASLES and DISEASECASECOUNT contract terms; the Polymarket US public gateway; the international Polymarket Gamma and v2 price-history APIs (read-only reference); CDC FluSight evaluation reports for 2023-24 and 2024-25; Mathis, Webber et al. on FluSight 2021-23 (Nat Commun 2024); Burnor et al. on wastewater lead-lag (EID 2026); CDC's measles wastewater, NHSN and NNDSS datasets on data.cdc.gov; Delphi Epidata FluSurv vintages.
- **Links:** https://api.elections.kalshi.com/trade-api/v2/series?category=Health · https://assets.kalshi.com/contract_terms/MEASLES.pdf · https://assets.kalshi.com/contract_terms/DISEASECASECOUNT.pdf · https://gateway.polymarket.us/v1/search?query=measles · https://www.cdc.gov/flu-forecasting/evaluation/2024-2025-report.html · https://pmc.ncbi.nlm.nih.gov/articles/PMC11282251/ · https://wwwnc.cdc.gov/eid/article/32/13/26-0306_article · https://data.cdc.gov/resource/akvg-8vrb.json · https://api.delphi.cmu.edu/epidata/flusurv/
- **Coverage confidence:** 0.66 (19 of 29 cited sources opened in full; 8 from search snippets; 2 not opened).
- **Date researched:** 2026-12-19. **How much was read:** Kalshi's API was queried keyless for all 98 Health series and a keyword scan of 18,208 series, every KXMEASLES market (live and historical, 2023-2027) and daily candles for two Dec 2025 strikes. Both Kalshi contract PDFs were read in full. The Polymarket US measles and HPAI events and the international measles and 23 weekly flu events were read, with v2 price history for one flu week. Both CDC FluSight evaluation pages were read. Mathis et al. was read to 100,000 of 113,067 characters. Burnor et al. was read in full. Delphi FluSurv vintages and three data.cdc.gov datasets were queried. Not opened: the CDC measles counter (403, left alone) and the Wayback CDX index (no response). The Cramer et al. PNAS PDF was too large to fetch, so it is cited from a snippet. Oregon and Wisconsin MMWR wastewater notes, the Axios and ABC year-end counts, the later CDC 2025 total and the Newsweek projection are snippets.
- **Selected because:** Kalshi and Polymarket US both list measles case-count ladders that settle on the CDC counter, and the international Polymarket book on the same counter is far deeper. That is the nearest thing in this domain to the Fed shape (a deep market on the identical event against a thin crowd). The lane also asks whether public epidemic ensembles are a reference price, and how backfill sets the settlement value.

## What it says

- **What US-legal venues list.** Kalshi's live disease ladders are KXMEASLES (2026 and 2027) and KXFLDENGUE (Florida locally acquired dengue 2026). KXCDCSTATFLU (FluSurv-NET cumulative hospitalization rate in FluView week 11) listed nine strikes and traded zero. About 60 COVID, mpox, H5N1 and PHEIC series exist but are dormant. KXUSAMEASLESELIMINATE settled Yes in Nov 2026. Polymarket US lists "US Measles Cases in 2026?" and "in 2027?" ladders in its science category, and HPAI-in-an-Iowa-commercial-flock contracts settled by USDA APHIS diagnosis date. No US-legal venue lists NHSN influenza or COVID admission counts, so FluSight has no matching contract today.
- **Measles settlement wording.** Kalshi MEASLES is one-touch. It closes the first 10:00 AM ET after the CDC count passes the strike, and otherwise expires after the data for the year are released. "Revisions to the Underlying made after Expiration will not be accounted for." Polymarket US settles Yes if the count is "greater than X at any point by December 31, 2026, 11:59PM ET". The international book resolves on "the specified amount or more" on the CDC counter "at the resolution time". Kalshi's generic DISEASECASECOUNT terms put WHO above CDC in the source hierarchy and resolve all strikes No if no data are available.
- **Backfill is the whole game at year end.** The CDC count for 2025 was 2,065 at the Dec 30 2025 update (snippet). A later CDC figure for 2025 is 2,289 (snippet). Kalshi's 2025 strike above 2,050 settled Yes and above 2,100 settled No, with 265,510 contracts traded on the 2,100 strike. So the settlement vintage ran about 224 cases (10%) below the eventual total. In Dec 2025 the 2,050 strike's daily close fell from 0.71 to 0.30, rose to 0.72, sat at 0.59 and then closed at 0.91. Kalshi daily candles are stamped at period END (05:00 UTC = midnight ET), so these are the ET sessions of Dec 16, Dec 21, Dec 23, Dec 29 and Dec 30. The 0.91 close is the Dec 30 session, the day of the 2,065 update, not Dec 31 (verifier correction: the research dated each candle by its end stamp).
- **2026 so far.** CDC counted 7,828 cases as of Dec 10 2026, up 885 (12.7%) in a week; the prior update spanned 9 days after Thanksgiving. Wisconsin added 990 of 1,990 cases since Nov 21 (snippet). In October experts projected 6,000 to 6,500 for the year (snippet). By Dec 19 the international >=9k strike had closed Yes and the 9.5k strike was 0.961/0.978. Kalshi's above-11,000 strike was 0.28/0.33 against the international 11k at 0.26/0.34. The international event has traded $8.7M, $6.6M of it on the 10k strike. Kalshi's busiest live 2026 strike (above 10,000) has about 305,000 contracts traded and the above-8,000 strike about 282,000; the above-9,000 strike has about 53,500 (verifier correction, Kalshi events API 2026-12-19). The international book is still roughly an order of magnitude deeper in dollars.
- **Flu bracket markets.** The international book ran weekly FluSurv-NET cumulative-rate brackets for weeks 12 to 34 of 2026, about $225k in total, and then stopped. Delphi's FluSurv vintages show week 11 first issued at 1.1 per 100,000 and revised to 1.4. Summed weekly rates at issue 202616 give 85.2, matching the week-15 resolution in the 85-90 bracket. That bracket traded 0.235 on Apr 23 and resolved Yes the next day. This is a single anecdote.
- **FluSight ensemble skill.** FluSight is CDC's influenza forecast hub; teams submit quantiles and are ranked by weighted interval score (WIS) relative to a baseline. In 2021-22 and 2022-23 the ensemble had relative WIS 0.82 and 0.77, 95% coverage 86% and 81%, and ranked 2nd and 5th. Lowest 1-week 95% coverage was 29% (Nov 21 2022). Ensembles underpredicted steep rises and overpredicted steep falls. In 2023-24 it beat 27 of 28 models; Flusion beat it. In 2024-25 it ranked first of 35 models, but only 6% of 2-week intervals covered the Jan 4 2025 peak. NHSN revisions were usually small (94% and 83% of weekly updates moved state counts by under 10). For COVID-19 deaths, Cramer et al. found the ensemble best of 23 models, with 20-week accuracy more than 5 times worse than 1-week (snippet).
- **Wastewater.** In Oregon 2024 the first measles-positive wastewater sample came 10 weeks before the first confirmed case, with 20 of 94 samples positive (snippet). In Wisconsin 2026 the standard assay missed genotype B3 (snippet). For influenza A, Burnor et al. found no consistent wastewater lead across 18 California sewersheds and no clear lead against hospital admissions in any of 8 counties. CDC's measles wastewater table has 90,907 rows and is updated Fridays. Its only date-of-posting field, `date_updated`, holds the same value (2026-12-18T11:00) on every row, so there is no per-row posting date. It has 785 positive wild-type detections with sample dates from 2025-04-01 to 2026-12-11 (verifier query).

## Evidence quality

**Rating: mixed.** The venue facts (rules, strikes, volumes, settlements) are primary and read in full. The ensemble evaluations are rigorous for what they measure, but none compares a public ensemble with a market price. Every market-edge claim here rests on one or two anecdotes (the 2025 year-end swing, one flu bracket, one cross-venue snapshot). Measles gives about one settled ladder per year, so any test is slow. No source documents a published trading premium in disease markets, so there is no decay literature either way.

## What Mandel adopts

- `measles-us-venues-follow-deep-intl-book`: the Fed-shaped question, run as a maker markout record on Kalshi and Polymarket US after each CDC update, with the international book as a read-only reference.
- `measles-yearend-settlement-vintage-race`: price year-end strikes from the remaining scheduled updates and the settlement vintage, not the eventual total.
- `measles-ladder-width-vs-increment-dispersion`: PIT test of the ladder-implied year total against overdispersed weekly increments.
- `measles-cross-venue-same-counter-bounds`: detect-only fee-net bounds between two venues on the same CDC counter.
- `flusurv-cumulative-bracket-vintage-nowcast`: one-increment nowcast for cumulative-rate brackets from Delphi first-release vintages.
- `flusight-ensemble-reference-for-admissions-contracts`: pre-registered expectation that the FluSight ensemble does not beat a price on the identical event.
- `flusight-coverage-recalibrated-reference`: method only; fit interval inflation on settled vintages.
- `measles-wastewater-new-site-lead`: forward record of NWSS first detections against later national increments.
- `fl-dengue-backdated-report-window`: the opposite late-report rule on a sister contract.
- `hpai-commercial-flock-seasonal-base-rate`: APHIS base rates against new Polymarket US contracts.

## What Mandel holds loosely or rejects

- Rejected: selling longshot PHEIC, "new pandemic" and outbreak-declaration contracts. The NO side is the favourite, and favourites in news markets are already measured as overpriced (-10% to -37%).
- Rejected: any taker trade on the deep international book. It is barred and is a reference only.
- Held loosely: FluSight as a reference. It is a public model the crowd can read each Wednesday, the Cleveland Fed and NWS pattern, not a deep market on the same event. Its own evaluations show overconfidence at turning points.
- Held loosely: wastewater as a lead. The measles lead time is one outbreak, assays miss genotypes, and influenza A showed no consistent lead.
- Held loosely: measles samples. About one ladder settles per year, so a pass will stay provisional for years.

## Design implications

- Late reports raise a count after its period ends. Record the settlement vintage. The CDC counter refused direct fetches, so vintages must come from dated venue closures (Kalshi's one-touch closing timestamps), news reports and forward snapshots taken by a recorder.
- Keep an update calendar per source (CDC measles weekly, FluView Fridays, NWSS Fridays) with holiday shifts. Price threshold contracts from the remaining scheduled updates.
- Map strike definitions exactly: Kalshi "above", Polymarket US "greater than", international "or more", and FluSurv brackets resolving a boundary to the higher bracket.
- Never score against a revised series. NHSN and RESP-NET on data.cdc.gov carry the latest vintage only; use Delphi issues or hub target-data snapshots.
- Start a weekly keyless recorder for the measles ladders on both US venues and the international book before the 2027 season builds volume.

## Verifier notes (2026-12-19)

- Kalshi's one-touch strikes do not close at a fixed time after a CDC update. KXMEASLES-26-7500 closed 2026-12-13 19:32 UTC, although the count passed 7,500 in the update published Dec 10-11 (7,828). On Dec 19 the Kalshi 8,000 and 9,000 strikes were still active at 0.99/1.00, while the international 8k-9k strikes had resolved Yes on Dec 18. Kalshi closing timestamps are therefore a lagged and imprecise proxy for the CDC update times.
- The verifier could not open the CDC FluSight evaluation pages (403) or the Mathis et al. PMC page (captcha), so it left them alone. Their numbers here rest on the research pass alone. Burnor et al. (EID), the Delphi FluSurv vintages (week 11 issued 1.1, then 1.3, then 1.4; issue-202616 sum 85.2), the Kalshi MEASLES terms, the KXFLDENGUE and KXCDCSTATFLU rules, and the Contagion Live counts were re-checked and agree.
- The Polymarket US search for "measles" returned no HPAI contracts in the verifier's run, so the HPAI listing is unverified.

## Sources used

- Kalshi API, Health series list and all-series keyword scan (full). https://api.elections.kalshi.com/trade-api/v2/series?category=Health
- Kalshi KXMEASLES markets, historical markets, Dec 2025 candles (full). https://api.elections.kalshi.com/trade-api/v2/markets?series_ticker=KXMEASLES
- Kalshi MEASLES contract terms (full). https://assets.kalshi.com/contract_terms/MEASLES.pdf
- Kalshi DISEASECASECOUNT contract terms (full). https://assets.kalshi.com/contract_terms/DISEASECASECOUNT.pdf
- Kalshi KXFLDENGUE market rules (full). https://api.elections.kalshi.com/trade-api/v2/markets/KXFLDENGUE-27JAN24-A750
- Kalshi KXCDCSTATFLU market rules (full). https://api.elections.kalshi.com/trade-api/v2/markets/KXCDCSTATFLU-26-80
- Polymarket international measles 2026 event, read-only (full). https://gamma-api.polymarket.com/events?slug=measles-cases-in-us-in-2026
- Polymarket international weekly flu events and v2 price history, read-only (full). https://gamma-api.polymarket.com/events?slug=flu-hospitalization-rate-week-15-2026
- Polymarket US gateway, measles and HPAI (full). https://gateway.polymarket.us/v1/search?query=measles
- CDC measles counter (not opened, 403). https://www.cdc.gov/measles/data-research/index.html
- Contagion Live, measles update Dec 11 2026 (full). https://www.contagionlive.com/view/measles-update-december-11-2026
- Axios, Dec 11 2026 (snippet). https://www.axios.com/2026/12/11/measels-cases-worst-since-1991
- ABC7/CNN, 2025 year-end count (snippet). https://abc7.com/post/2k-measles-cases-reported-us-2025-ongoing-outbreaks-threaten-elimination-status/18339323/
- CDC full-year 2025 total via search (snippet). https://www.cdc.gov/measles/data-research/
- CDC FluSight 2023-24 evaluation (full). https://www.cdc.gov/flu-forecasting/evaluation/2023-2024-report.html
- CDC FluSight 2024-25 evaluation (full). https://www.cdc.gov/flu-forecasting/evaluation/2024-2025-report.html
- Mathis, Webber et al., Nat Commun 2024 (full, 100k of 113k characters). https://pmc.ncbi.nlm.nih.gov/articles/PMC11282251/
- Cramer, Ray, Reich et al., PNAS 2022 (snippet). https://par.nsf.gov/servlets/purl/10338216
- Burnor et al., EID 2026 (full). https://wwwnc.cdc.gov/eid/article/32/13/26-0306_article
- MMWR Oregon measles wastewater (snippet). https://www.cdc.gov/mmwr/volumes/75/wr/mm7502a1.htm
- MMWR Wisconsin measles wastewater genotype (snippet). https://www.cdc.gov/mmwr/volumes/75/wr/mm7527a1.htm
- CDC Wastewater Data for Measles, NWSS (full). https://data.cdc.gov/resource/akvg-8vrb.json
- NHSN Weekly Hospital Respiratory Data metadata (full). https://data.cdc.gov/api/views/ua7e-t2fy.json
- Delphi Epidata flusurv with issues (full). https://api.delphi.cmu.edu/epidata/flusurv/
- NNDSS Weekly Data (full). https://data.cdc.gov/resource/x9gk-5huc.json
- Newsweek, October 2026 projection (snippet). https://newsweek.com/us-measles-cases-may-hit-6500-2026-vaccine-skepticism-12580146
- Wayback CDX for the CDC measles page (not opened, no response). https://web.archive.org/cdx/search/cdx?url=www.cdc.gov/measles/data-research/
- Flusion, arXiv 2407.19054 (snippet). https://arxiv.org/pdf/2407.19054
- Repo CLAUDE.md, measured results (full). /home/user/pointless-repo/CLAUDE.md
