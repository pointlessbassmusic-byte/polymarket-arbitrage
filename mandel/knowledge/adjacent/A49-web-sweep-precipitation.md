# Rain and snow contracts: Kalshi and Polymarket US precipitation ladders against NWS CLI reports, NBM guidance and climatology

- **Authors / kind:** A lane of Mandel's daily discovery sweep (2026-12-20). Primary sources: Kalshi's public API (684 Climate and Weather series, open and settled rain and snow events, market rules, one order book); Kalshi contract terms RAINM, RAINGLOBALPERIOD, SNOWOVERTIME, RAINNYCM and PRECIPDAYSSCALAR; a CFTC filing of the RAINM redline; the Polymarket US gateway and its RAINCLID terms; NWSI 10-1004; the IEM archives of NWS CLI, CF6 and NBM text products; NCEI GHCN-Daily; Stovern, Hamill and Smith (MWR 2023); Bickel and Kim (MWR 2008); Bickel, Floehr and Kim (MWR 2011); the NWS 2016 blizzard snowfall evaluation; CPC monthly outlook verification.
- **Links:** https://api.elections.kalshi.com/trade-api/v2/series?category=Climate%20and%20Weather · https://assets.kalshi.com/contract_terms/RAINM.pdf · https://assets.kalshi.com/contract_terms/SNOWOVERTIME.pdf · https://gateway.polymarket.us/v1/search?query=rain · https://www.polymarketexchange.com/files/product-terms/RAINCLI.pdf · https://mesonet.agron.iastate.edu/api/1/nws/afos/list.json?pil=CLILAX&date=2026-12-10 · https://mesonet.agron.iastate.edu/api/1/mos.json?station=KLAX&model=NBE · https://www.weather.gov/media/directives/010_pdfs/pd01010004curr.pdf · https://utw10181.utweb.utexas.edu/Papers/TWC_Calibration.pdf · https://repository.library.noaa.gov/view/noaa/54781/noaa_54781_DS1.pdf
- **Coverage confidence:** 0.61 (20 of 33 cited sources opened in full; 6 read in part; 7 from search snippets or refused).
- **Date researched:** 2026-12-20. **How much was read:** Kalshi's series list was read in full and filtered to 198 rain, snow and precipitation series. Open and settled event volumes were queried for all 198; the API rate-limited part of the sweep, so 84 series have only one of the two calls and all volume totals are lower bounds. The RAINM, RAINGLOBALPERIOD, SNOWOVERTIME and RAINNYCM terms were read in full; PRECIPDAYSSCALAR and the CFTC redline in part. The Polymarket US rain search and RAINCLID terms were read (terms in part). The three MWR papers and the blizzard evaluation were read from extracted full text, focused on the skill and findings sections. NWSI 10-1004 was read for the CLI and CF6 sections. Not opened: the Kalshi calibration PDF (429), Kalshi fee schedule (429), WPC verification (403), CME advisories and press release (503), the Cabrera et al. full text (403), Bloomberg. weather.com/kalshi loads as a JavaScript shell with no readable values.
- **Selected because:** Kalshi lists about 200 rain and snow series and Polymarket US now copies several on the same NWS stations. Precipitation is partly observed during the month, so the remaining-days nowcast is the natural model. The lane asks whether any reference leads these books, and whether the CLAUDE.md weather lesson (the book beat NWS on temperature) carries over.

## What it says

- **What Kalshi lists.** Of 684 Climate and Weather series, 198 are rain, snow or precipitation. By terms: 28 daily RAINGLOBALPERIOD rain series, 24 monthly RAINM city rain series (plus 12 custom), 21 monthly and 14 annual SNOWOVERTIME snow series, 25 season snow-day count series (SNOWDAYSSCALAR), wet-day count scalars, first-snow dates, ski-resort totals and holiday events. 65 series had an open event on 2026-12-20.
- **Volume (contracts, lower bounds).** About 3.0 million contracts on visible settled events and 2.3 million on open events. The largest: KXRAINLAXM 624k settled over 14 months plus 132k open; KXRAINTHANKSGIVING 485k; KXRAINCHRISTMAS 385k open; KXSNOWCHRISTMAS 300k open; KXSNOWTHANKSGIVING 261k; the daily multi-city KXRAIN 542k on two open days. Most single-city monthly ladders trade a few thousand to 50k contracts.
- **History.** KXRAINNYCM has 35 settled months back to Feb 2024. [Verifier: KXRAINCHRISTMAS and KXSNOWCHRISTMAS have no settled event yet and KXRAINTHANKSGIVING has one (2026-11-26, 51 cities). Daily KXRAIN markets list at 10:10Z the day before, about 19 h before an Eastern climatological day starts, so no T-24 h price exists.] Seattle and Miami monthly have 14 (from Nov 2025), Chicago 15 (from Jun 2025). KXRAIN daily has 152 settled multi-city days from 2026-07-15. Monthly snow series have about 4 settled events each.
- **Kalshi monthly rain wording (RAINM).** The underlying is the monthly total in the first NWS Daily Climate Report that covers every day of the month. Trace and missing days count 0.00. Later corrections, including final LCD data, do not count unless Kalshi judges a material error. Above and at-least strikes expire early once the most recent CLI, including a correction, shows a month-to-date total past the strike. A CFTC filing carries this early-determination wording as a redline. Position accountability is $25,000 per strike.
- **Kalshi daily rain wording.** Yes if precipitation at the CLI station is strictly greater than 0 inches, as reported by The Weather Company (weather.com/kalshi); trace counts 0. Chicago is O'Hare (CLIORD).
- **Kalshi snow wording (SNOWOVERTIME).** Source hierarchy: The Weather Company, then NWS, then OnTheSnow. A trace counts as above 0.00. If no data at the latest expiration, all strikes resolve No.
- **Fees.** Kalshi's series endpoint shows rain series at fee_type quadratic, multiplier 1: taker 0.07 p(1-p); plain quadratic series charge makers nothing (A36). Polymarket US markets carry feeCoefficient 0.095; its meaning was not verified here.
- **Polymarket US.** Lists daily "Where will it rain" events on 11 stations, a KLAX December ladder (at least 3, 4, 5, 6, 8 in), a San Francisco Dec 12 to Jan 1 window, "Will California have a wetter or drier winter?" settled on NCEI, Christmas snow and ski-resort season snow. Its terms use the NWS CLI first and NCEI second, the climatological day in local standard time, and 0.01 in or more for a rain day. The governing daily report is the last one issued by 2:00 PM ET the next day.
- **Same event, different rules.** Kalshi daily rain uses The Weather Company and "greater than 0"; Polymarket US uses the NWS CLI and "0.01 in or more". In practice both mean measurable rain, but the sources differ. Chicago is O'Hare on Kalshi and Midway on Polymarket US: a wrong-question pair. On 2026-12-20, for Dec 20: Kalshi NYC 0.08/0.09 vs Polymarket US 0.07/0.08; LAX 0.17/0.18 vs 0.16/0.18; Chicago 0.01/0.02 (O'Hare) vs a single 0.60 price (Midway, likely a stale print).
- **A live snapshot, not evidence.** KLAX had 2.37 in for December by the Dec 19 CLI against a normal-to-date of 1.17, almost all from 2.37 in on Dec 1. Kalshi's above-1 and above-2 strikes closed on Dec 2 at 13:00Z, after the 08:51Z final CLI. [Verifier: Kalshi's public trade tape for KXRAINLAXM-26DEC-2 shows 3,000 contracts at 0.99 at 00:19Z on Dec 2, before the 01:52Z preliminary CLI, and only 0.99 prints after it; above-1 printed only at 0.99 from Nov 29. The book had priced the observed storm before the CLI in this one episode.] Above 3 in was 0.62/0.69 and above 4 in 0.23/0.27. Polymarket US quoted at least 3 in at 0.46/0.62 and at least 4 in at 0.02/0.34. The NBE run of 2026-12-20 00Z showed 24 h QPF values summing to 53 through Dec 30 12Z; if the unit is hundredths of an inch (not verified), that is 0.53 in against the 0.64 in still needed for above 3 in.
- **Settlement data is point-in-time recoverable.** NWSI 10-1004 says the CLI is issued at least twice daily: 12:30-5:00 a.m. local for the previous midnight-to-midnight local standard time day, and 3:00-5:30 p.m. for the current day so far. The data are preliminary. IEM archives every CLI issuance with its timestamp (for KLAX on Dec 2: 01:52Z and 08:51Z), so month-to-date as published at any moment can be rebuilt without look-ahead. CF6 reports and NBM text guidance (NBE runs back to at least 2025-01) are archived too.
- **The natural model.** A monthly total is observed-to-date plus the climatology of the rest of the month. Rain arrives in wet spells, so the days left are not independent draws; a block bootstrap of GHCN-Daily keeps that persistence.
- **First CLI vs later QC.** In my own check of 6 stations for 2025, the CLI month-to-date on the last day matched the later GHCN-Daily monthly sum in 69 of 71 station-months; NYC Feb differed by 0.01 in and Denver Jan by 0.04 in. So the settlement-vintage effect is small, unlike measles.
- **Forecast skill by lead.** NWS 1, 2 and 3 day PoP skill scores over 2008-2010 at 734 stations were 0.469, 0.409, 0.329 in the cool season and 0.358, 0.295, 0.223 in the warm season. TWC was about 5 points lower in the cool season, and its 8 and 9 day PoPs had negative skill. For a GEFSv12 calibration method proposed for NBM PQPF (validated on December 2017 to November 2019 forecasts), post-processing raised the eastern warm-season PoP BSS at the 24 h lead from about 0.1 to 0.37 and the eastern cool-season from 0.4 to 0.54 [Verifier: corrected from '24 h BSS' on 'NBM PQPF'; the figure is a lead time, and the method was proposed for NBM, not the operational product]; skill fell fast with lead and the method added little for the heaviest amounts. CPC's November 2026 monthly precipitation outlook scored HSS 34 (original) and 48 (updated) against 85 and 84 for temperature. Monthly precipitation is much less predictable than temperature.
- **Consumer wet bias.** Bickel and Kim found TWC PoPs of 0.4-0.9 well calibrated, but PoPs below 0.3 biased wet with negative skill: a same-day 0.2 PoP verified at 5.5% (169,000 forecasts, 42 sites, 2004-06). The bias was strongest in the warm season. [Verifier: the 2011 follow-up (13 million PoPs, 2008-10) reports TWC under-forecasting the mean PoP at 3-7 day leads in the cool season and 2-7 days in the warm season, so the wet bias is a low-PoP, short-lead feature of 2004-06, not a general overforecast.]
- **Snow measurement practice.** The 2016 blizzard review raised Central Park from 26.8 to 27.5 in (a phone transcription error) and invalidated Newark's 28.1 in because observers summed hourly measurements instead of 6-hourly snowboard readings. NWS allows 24-hour or 6-hourly measurement, so the settled number depends on site practice.
- **No deep reference market.** CME listed rainfall contracts in nine cities from 2010 and snowfall from 2006 (snippets). Rainfall and snowfall binary options were delisted on Dec 2 2013 and the futures chapters in 2014 with no open interest (snippets). No US-legal deep market prices the identical precipitation event today, so the Fed shape is absent. ForecastEx and Nadex were not checked.

## Evidence quality

**Rating: mixed.** Venue facts (rules, strikes, volumes, history) are primary and read in full, with volume totals as lower bounds. Forecast-skill evidence is rigorous for what it measures (NOAA and MWR verification), but none of it compares a forecast with a market price on precipitation. Every market-edge statement here rests on one snapshot. No peer-reviewed study of rain or snow prediction markets was found. The one academic weather-market paper opened (abstract only) is on temperature and finds most error at the favourite end late in the day. The CME rainfall pricing literature measures a market price of risk on a dead contract.

## What Mandel adopts

- `pmus-rain-follows-kalshi-same-cli-maker`: maker markout on Polymarket US rain quotes in the direction Kalshi moved, same station and rule only.
- `kalshi-rain-ladder-touch-maker-zero-fee`: forward touch-maker record on rain and snow ladders where makers pay nothing.
- `rainm-early-determination-stale-above-strikes`: recorder of asks left below 0.96 after a published CLI month-to-date passes the strike.
- `monthly-rain-remaining-days-nowcast-vs-ladder`: month-to-date as published plus remaining-days climatology from GHCN, scored against the mid.
- `rain-ladder-upper-tail-pit`: PIT test of whether heavy-tailed monthly totals land above the ladder's 90th percentile too often.
- `nbm-pop-vs-daily-rain-mid-preregistered`: pre-registered expectation that NBM PoP adds nothing to the daily rain mid.
- `holiday-rain-snow-novelty-yes-premium`: novelty premium on YES in holiday contracts, against same-city ordinary days.
- `daily-rain-low-pop-wet-bias-no-side`: NO side of cheap daily rain YES, motivated by the consumer wet bias.
- `daily-rain-intraday-asos-observed-lag`: forward record of quotes after the first measurable hourly METAR.
- `snow-ladder-station-measurement-practice`: snowboard measurement practice as a settled-station bias.
- `season-snow-ladders-enso-climatology`: ENSO-conditioned climatology against season snow contracts.

## What Mandel holds loosely or rejects

- Held loosely: NBM or WPC QPF as a reference. They are public models the crowd can read, the NWS and Cleveland Fed pattern. On temperature the book beat NWS by a wide margin.
- Held loosely: the wet bias. It was measured in 2004-06 on TWC. Whether 2026 apps still have it, and whether traders read them, is unknown.
- Rejected: taking a forecast view once most of the month is realized. The weather lesson applies: past that point the book prices observed values.
- Rejected: Chicago and any other pair where the venues name different stations. That is a wrong-question match, not a gap.
- Rejected: any trade on the international Polymarket book. It is a read-only reference.

## Design implications

- Rebuild month-to-date from IEM AFOS issuance timestamps, never from the parsed daily table, which holds the latest issuance.
- Keep the climatological day in local standard time; it ignores DST, as the CLAUDE.md weather invariant says.
- Map each contract's source and threshold before pairing: The Weather Company vs NWS CLI, strictly greater than 0 vs 0.01 in or more, trace above 0.00 for snow.
- Kalshi candles are stamped at period end; take the candle ending before the decision time.
- Cluster by date: cities share storms, so city-days are not independent.
- Expect small samples. Monthly ladders give about one event per city per month; snow and season contracts far fewer. Use forward recorders for anything that needs books.

## Sources used

- Kalshi series list, Climate and Weather (full): https://api.elections.kalshi.com/trade-api/v2/series?category=Climate%20and%20Weather
- Kalshi events API, open and settled (full): https://api.elections.kalshi.com/trade-api/v2/events?series_ticker=KXRAINNYCM&status=settled
- Kalshi market rules, KXRAIN daily (full): https://api.elections.kalshi.com/trade-api/v2/markets/KXRAIN-26DEC20-NYC
- Kalshi order book, KXRAINLAXM-26DEC-4 (full): https://api.elections.kalshi.com/trade-api/v2/markets/KXRAINLAXM-26DEC-4/orderbook
- Kalshi RAINM terms (full): https://assets.kalshi.com/contract_terms/RAINM.pdf
- Kalshi RAINGLOBALPERIOD terms (full): https://assets.kalshi.com/contract_terms/RAINGLOBALPERIOD.pdf
- Kalshi SNOWOVERTIME terms (full): https://assets.kalshi.com/contract_terms/SNOWOVERTIME.pdf
- Kalshi RAINNYCM terms (full): https://assets.kalshi.com/contract_terms/RAINNYCM.pdf
- Kalshi PRECIPDAYSSCALAR terms (part): https://assets.kalshi.com/contract_terms/PRECIPDAYSSCALAR.pdf
- CFTC RAINM redline (part): https://www.cftc.gov/filings/orgrules/rules11102650793.pdf
- Polymarket US gateway rain search (full): https://gateway.polymarket.us/v1/search?query=rain
- Polymarket US RAINCLID terms (part): https://www.polymarketexchange.com/files/product-terms/RAINCLI.pdf
- IEM parsed CLI (full): https://mesonet.agron.iastate.edu/json/cli.py?station=KLAX&year=2026
- IEM AFOS CLI issuance list (full): https://mesonet.agron.iastate.edu/api/1/nws/afos/list.json?pil=CLILAX&date=2026-12-10
- IEM NBM NBE archive (full): https://mesonet.agron.iastate.edu/api/1/mos.json?station=KLAX&model=NBE
- IEM CF6 retrieve (full): https://mesonet.agron.iastate.edu/cgi-bin/afos/retrieve.py?pil=CF6NYC&limit=1&fmt=text
- NCEI GHCN-Daily daily summaries (full): https://www.ncei.noaa.gov/access/services/data/v1?dataset=daily-summaries
- NWSI 10-1004 Climate Records (part): https://www.weather.gov/media/directives/010_pdfs/pd01010004curr.pdf
- Stovern, Hamill and Smith 2023 (full): https://repository.library.noaa.gov/view/noaa/54781/noaa_54781_DS1.pdf
- Bickel and Kim 2008 (full): https://utw10181.utweb.utexas.edu/Papers/TWC_Calibration.pdf
- Bickel, Floehr and Kim 2011 (full): https://utw10181.utweb.utexas.edu/Papers/NWS_Calibration.pdf
- NWS 2016 blizzard snowfall evaluation (full): https://www.weather.gov/media/publications/assessments/2016_blizzard_snowfall_evaluation.pdf
- CPC monthly outlook verification (full): https://www.cpc.ncep.noaa.gov/products/predictions/90day/tools/briefing/mon_veri.grid.php
- UT student blog on Kalshi temperature calibration (full; no rain, no numbers): https://www.cs.utexas.edu/~kavish/blog/kalshi-weather-calibration.html
- Qiu and Qiu 2026 (abstract): https://arxiv.org/abs/2610.13593
- Le 2026 (abstract): https://arxiv.org/abs/2602.19520
- Lopez Cabrera, Odening and Ritter 2013 (snippet; full text 403): https://ideas.repec.org/a/eee/jbfina/v37y2013i11p4286-4298.html
- CME SER-6935 delisting (snippet; 503): https://www.cmegroup.com/tools-information/lookups/advisories/ser/SER-6935.html
- CME 2010 rainfall launch (snippet; 503): https://www.cmegroup.com/media-room/press-releases/2010/10/14/cme_group_to_launchrainfallcontractsinnineuscities.html
- Kalshi calibration research (snippet; 429, not opened): https://kalshi.com/research/kalshi-research-calibration.pdf
- WPC QPF verification (snippet; 403, not opened): https://www.wpc.ncep.noaa.gov/html/hpcverif.shtml
- weather.com/kalshi (shell only): https://weather.com/kalshi
- Oddsshopper on Kalshi weather tails (snippet): https://www.oddsshopper.com/articles/prediction-markets/kalshi-favorite-longshot-bias
