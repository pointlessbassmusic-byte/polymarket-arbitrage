# Reference-price class, second pass: deep markets on the identical event, and settlements that are fixed before trading stops (web sweep lane "refprice")

- **Authors / kind:** survey of 11 candidate tests. Sources: two Fed/NBER and journal papers on Kalshi macro markets (Diercks-Katz-Wright 2026; Goel 2026), one arXiv paper (Angelini 2026), the Kalshi microstructure paper (Burgi-Deng-Whelan 2026), venue contract terms (Kalshi TNOTE, FED, CPI, SOFR rules; ForecastEx 10YRY terms in a CFTC filing), official data pages (NY Fed SOFR, Treasury par yield curve, OFR repo API, Atlanta Fed Market Probability Tracker) and live Kalshi public API reads.
- **Links:** https://www.federalreserve.gov/econres/feds/files/2026010pap.pdf · https://eprints.gla.ac.uk/390184/1/390184.pdf · https://arxiv.org/pdf/2606.30040 · https://www.karlwhelan.com/Papers/Kalshi.pdf · https://www.cftc.gov/filings/orgrules/rules07312613569.pdf · https://kalshi-public-docs.s3.amazonaws.com/contract_terms/TNOTE.pdf · https://data.financialresearch.gov/v1/
- **Coverage confidence:** 0.60 (12 of 20 cited sources opened in full; 2 at abstract level; 6 seen only as search snippets or not opened).
- **Date researched:** 2026-12-15. **How much was read:** full text of the Diercks-Katz-Wright paper sections on instruments, SOFR options, fed funds futures and forecast accuracy; Goel's abstract and calibration section; Burgi-Deng-Whelan's sample and returns sections; all of the Kalshi TNOTE, FED and CPI terms; the 10YRY block of the ForecastEx filing; live Kalshi series and event reads. Not opened: Piazzesi-Swanson (NBER returned 403), CME FedWatch (503), the Stevens SPX-vs-Kalshi project (404), the Atlanta Fed technical intro (404).
- **Selected because:** the one confirmed member of the reference class (Fed decision buckets vs fed-funds futures) needs siblings, controls and a clearer statement of why it works. The lane brief asked for deep derivative markets pricing the identical event against a thin crowd.

## What it says

- **Kalshi's Fed crowd is not thin.** Live reads on 2026-12-15: KXFEDDECISION-27JAN has 2,986,326 contracts traded; KXRATECUTCOUNT-26DEC31 has 12,918,398; KXCPIYOY-26NOV settled with 2,879,048. The "deep market against a thin crowd" property does not describe the Fed book as a whole. It may still describe the near-certain end of it, which is where the Fed rule fires.
- **Diercks-Katz-Wright (FEDS 2026-010, NBER w34702).** Kalshi's modal Fed forecast had zero error the day before every FOMC in their sample, a significant improvement over fed funds futures. The case that drives it is September 2024, where Kalshi put more weight on the 50 bp cut. Fed funds futures give only a mean, so a probability needs a two-outcome assumption. Fed funds futures options trade only indicatively. SOFR options cover 3-month averages and carry a SOFR-EFFR basis of roughly 6 bp, which biases SOFR-implied probabilities upward. For headline CPI on release day, Kalshi's mean absolute error is about 7 bp against about 8 bp for the Bloomberg consensus. CPI fixings are named as the market-based point forecast for specific CPI releases, but "primarily institutional products with limited retail accessibility". This is the strongest evidence that the futures side does not simply lead Kalshi on Fed outcomes. The paper also notes "the slight improvement with about 60 days to go for Kalshi" over fed funds futures in mean absolute error, which is the horizon of the two-meetings-out candidate. Goel's snapshot (below) uses the last traded price in the 60 minutes before release, not quotes.
- **Goel (IREF 2026).** On 45 headline-CPI releases, the Kalshi-implied density is informative but too narrow. Realized prints fall inside the nominal 10-90 band only 67% of the time, against 80% nominal. Mean PIT is 0.599 (z 2.30, p 0.022), so prints land high. Coverage falls to 59.1% in 2022-23 (N 22); in 2024-26 (N 23) it is 73.9%, not significantly below 80% (p 0.47), and the regime difference is not significant (p 0.29). The implied IQR predicts the size of the surprise (slope 0.75, t 4.44, N 45). The median gets the sign right only 57% of the time.
- **Angelini (arXiv 2606.30040).** 282 CPI and 240 core CPI snapshots across 46 and 39 events. A 0.1 pp positive lagged surprise raises the Kalshi probability of a print above 0.3% by about 4.7 points, controlling for consensus. Upper-tail probabilities predict high prints.
- **Burgi-Deng-Whelan (Kalshi 2021 to April 2025, 313,972 purchase prices).** There is a strong favourite-longshot pattern in every category. Contracts at 10c or less lose over 60% after fees. Contracts above 70c earn small, significant positive post-fee returns. The taker fee was 0.07 x P x (1-P), and makers were charged from April 2025. This matters for the Fed rule: part of its record may be a generic favourite premium, not the reference.
- **Settlements fixed before trading stops.** A different way for a deep market to lead the book is for it to have printed already.
  - Kalshi KXSOFRD "SOFR for December 11, 2026" opened 2026-12-11 14:40Z and closed 2026-12-14 12:59Z, a minute before the NY Fed publishes SOFR at about 8:00 a.m. ET. The repo trades that set it happened on December 11. Last prices were 0.46 on "exactly 4.12%" and 0.27 on the winner, 4.13%. OFR's keyless API shows the preliminary GCF Treasury repo average for December 11 at 4.19, against SOFR at 4.13 (December 10: 4.18 vs 4.15). The proxy is public but noisy at 1 bp resolution. Volumes are small: across the 44 settled KXSOFRD events with markets (back to 2026-10-13), 0 to about 77,600 contracts per event (verifier read 2026-12-16; the original text said 6 to 26,365). *Verifier check:* on OFR's keyless series over 2024-01 to 2026-12 (735 business days), SOFR_{t-1} + (GCF_t - GCF_{t-1}) lands in the exact 1 bp bucket 28.3% of the time against 30.1% for the naive SOFR_{t-1}; shrinking the GCF term (in-sample, 0.25-0.75) never passes 30.9%. The GCF preliminary average carries almost no information about the next SOFR print at 1 bp resolution, and the winning buckets' last prints (0.25-0.38 on the dates read) sit near that naive rate.
  - ForecastEx 10YRY resolves on the H.15 10-year constant-maturity yield (per the CFTC filing as read by the original researcher; the verifier's fetch of that filing returned 403, so it was not opened in verification, and ForecastEx's own public daily prices file for 2026-12-07 lists 501 products and no Treasury-yield product). Its last trading time is 3:00 PM CT (4:00 PM ET). Treasury's par curve, which feeds H.15, is built from bid-side quotes the NY Fed collects at about 3:30 PM ET. So trading runs at least 30 minutes past the quote snapshot. The filing also says H.15 is published "for the prior Business Day", so the date semantics need checking. If "[date]" names the publication day, the value was fixed a day earlier.
  - Kalshi's TNOTE contract stops at 3:25 PM ET, before the snapshot (terms verified; but KXTNOTED's 200 most recent settled events on the live endpoint carry no markets and no event is open, so the series looks dormant). KXWTI closes at 2:30 PM ET, at the CME settlement. KXEURUSD settles on a 10 AM EST open price. These are live-underlying races like the measured hourly ladders, not fixed-value windows.
- **Central banks beyond the recorder.** Kalshi lists KXCBDSWISS (2026-12-10 event: 120,377 contracts), KXCBDSWEDEN (2026-12-16 event: 32,834 so far), KXCBDNORWAY (2026-11-05 event: 17,615) and KXCBDECISIONJAPAN (2026-10-29 event: 68,450). Those crowds are thin next to the OIS and short-rate futures markets that price the same decisions. ForecastEx lists RBA (AUDEC) and Bank of Canada (CADEC) decision contracts and China LPR contracts.
- **Risk premia at short horizons are small.** Diercks et al. (FEDS 2023-061) survey this. Hamilton (2009) finds fed funds futures out to 2.5 months carry premia of little economic importance. Lloyd (2020) finds daily OIS excess returns indistinguishable from zero out to two years. For one-year inflation swaps, the inflation risk premium averages about -1 bp (absolute value 12 bp) in D'Amico-Kim-Wei. Piazzesi-Swanson find positive, countercyclical premia concentrated at turning points (search snippet only). So a short-dated rate or inflation reference needs little premium adjustment, except near turning points.

## Evidence quality

**Rating: mixed.** The forecasting papers are careful but small: 45 CPI releases in Goel, a few dozen FOMC meetings in Diercks-Katz-Wright. None of them is a trading test at executable prices with fees. Goel's under-coverage and Burgi-Deng-Whelan's longshot losses point in opposite directions for tail buckets. The fixed-before-close windows come from contract terms and one live event, not from any study. Nobody has measured whether those windows misprice systematically. The SPX-vs-Kalshi year-end project is a student proof of concept that could not be opened. No source reports a replication or a post-publication decay check for any of these.

## What Mandel adopts

- `fed-cb-rule-vs-generic-favourite-baseline`: the control the confirmed member is missing. Does the reference-backed favourite beat a matched generic Kalshi favourite?
- `cb-rule-norges-riksbank-snb-kalshi`: extend the recorder's rule to the three G10 banks Kalshi lists that the recorder does not cover.
- `fed-next2-meeting-zq-vs-kalshi-brier`: a scoring test of whether futures or the Kalshi book is sharper two and three meetings out.
- `sofr-options-mpt-leads-kalshi-fed-mean`: a lead-lag test of the Atlanta Fed's SOFR-options distribution against the Kalshi Fed ladder, with the SOFR-EFFR basis removed.
- `kalshi-sofr-daily-publication-lag`: the KXSOFRD window between the repo day and the 8 a.m. publication.
- `forecastex-h15-post-quote-window`: the ForecastEx yield contracts trading past the 3:30 PM quote snapshot.
- `cpi-fixings-vs-kalshi-cpi-ladder`: the identical-print reference (CPI fixings) against Kalshi CPI. Blocked on paid data.
- `kalshi-cpi-ladder-tail-underdispersion`: the narrow density reported by Goel, tested as a trade against the favourite-longshot prior.
- `kalshi-weekly-spx-vs-spxw-vertical-digital`: a T-203 successor with a settlement-scored trade.
- `kalshi-tnote-daily-vs-live-10y`: a low-prior control for the yield window.
- `kalshi-wti-daily-vs-cl-settle-window`: a low-prior control.

## What Mandel holds loosely or rejects

- Year-end S&P and gold range ladders against SPX or COMEX option densities (Breeden-Litzenberger): one settlement a year. They cannot reach any sample bar in this decade, so they are rejected as tests. A risk-neutral density also overweights the downside compared with outcomes (T-516 supported). A gap to the option density is not, by itself, a mispricing.
- EUR/USD and USD/JPY daily ladders: they duplicate T-726 (blocked). Implied-vol input would need CME FX option settlements, which T-717 and T-721 are already blocked on. No new candidate is registered for them.
- Number-of-cuts and Fed-level ladders as "thin crowd" targets: the crowd there is deep (millions of contracts), and Diercks-Katz-Wright find Kalshi at least as accurate as futures. Any edge left is at the near-certain end, which the existing rule already covers.
- The Cleveland Fed nowcast and other model references stay rejected (T-360, Result in CLAUDE.md). Inflation fixings differ because they are a traded market on the same print, not a model.
- Treasury-bill auction contracts (Kalshi TBILL series) against when-issued bills: the series exists but listed no events in this read. Parked until it lists.

## Design implications

- Every reference-price rule needs a generic favourite baseline. Burgi-Deng-Whelan's above-70c premium means a 0.90+ rule can win without any reference. The Fed and G10 record should be scored as excess over matched non-reference favourites.
- Add a second mechanism to the reference class: a settlement value fixed by a deep market before the event contract stops trading (a publication lag). It is the reverse of the weather lesson. There, the forecast loses once the outcome is observed. Here, the trader holds the observation and the book may not. Check every contract's last trading time against the time its underlying is actually set.
- Score references by interval coverage and PIT as well as Brier. Goel's finding is about the second moment, which a mean-based comparison misses.
- Remove the SOFR-EFFR basis before comparing SOFR options or SOFR futures with fed-funds-settled contracts. Diercks-Katz-Wright put it at about 6 bp, enough to move a meeting probability a long way.
- Inflation fixings price the NSA index level. Kalshi settles on the SA month-over-month change, rounded to one decimal. BLS publishes seasonal factors in advance, so the map is deterministic, but it must be done before any comparison.
- Capacity is tiny in every fixed-value window found (thousands to tens of thousands of contracts per event). Treat them as tests of the class, not as sizing inputs.

## Sources used

- Diercks, Katz, Wright, "Kalshi and the Rise of Macro Markets", FEDS 2026-010 / NBER w34702. https://www.federalreserve.gov/econres/feds/files/2026010pap.pdf (full)
- Goel, "Measuring macroeconomic surprise magnitude with prediction markets", International Review of Economics and Finance 110 (2026) 105577. https://eprints.gla.ac.uk/390184/1/390184.pdf (full)
- Angelini, "The Shape of Macroeconomic Beliefs", arXiv 2606.30040. https://arxiv.org/pdf/2606.30040 (abstract and data section)
- Burgi, Deng, Whelan, "Makers and Takers: The Economics of the Kalshi Prediction Market", January 2026. https://www.karlwhelan.com/Papers/Kalshi.pdf (full)
- Diercks, Campbell, Sharpe, Soques, "The Swaps Strike Back", FEDS 2023-061. https://www.federalreserve.gov/econres/feds/files/2023061pap.pdf (abstract and literature section)
- ForecastEx contract terms (10YRY, 2YRY to 30YRY and others), CFTC filing. https://www.cftc.gov/filings/orgrules/rules07312613569.pdf (full, 10YRY block)
- Kalshi TNOTE, FED and CPI contract terms. https://kalshi-public-docs.s3.amazonaws.com/contract_terms/TNOTE.pdf (full) and FED.pdf, CPI.pdf (full)
- Kalshi public API, series and events read on 2026-12-15 (KXSOFRD, KXFEDDECISION, KXRATECUTCOUNT, KXCPIYOY, KXCBDSWISS, KXCBDSWEDEN, KXCBDNORWAY, KXCBDECISIONJAPAN, KXWTI, KXEURUSD, KX10YRRATEH). https://api.elections.kalshi.com/trade-api/v2 (full)
- NY Fed SOFR page. https://www.newyorkfed.org/markets/reference-rates/sofr (full)
- Treasury interest rate statistics. https://home.treasury.gov/policy-issues/financing-the-government/interest-rate-statistics (full)
- OFR Short-term Funding Monitor API and the REPO-GCF_AR_T-P and FNYR-SOFR-A series. https://www.financialresearch.gov/short-term-funding-monitor/api/ (full)
- Atlanta Fed Market Probability Tracker, "what to know". https://www.atlantafed.org/research-and-data/data/market-probability-tracker/what-to-know (full)
- Atlanta Fed MPT technical introduction (not opened, 404).
- Piazzesi and Swanson, "Futures Prices as Risk-Adjusted Forecasts of Monetary Policy", NBER w10547 (not opened, 403; search snippet only).
- CME FedWatch methodology (not opened, 503).
- Stevens Financial Stability Center, "Event contract mispricing via options-implied probabilities" (not opened, 404; search snippet only).
- DTCC GCF Repo Index fact sheet (snippet: posted about 3:30 p.m. ET).
- Interactive Brokers / ForecastEx fee pages (snippet: $0.01 per contract exchange fee).
- Fed note on euro-area and UK swap forecasts, 2024 (snippet).
- SUERF Policy Brief 1067 on ECB short-term fixings (snippet).

## Verifier notes (2026-12-16)

- Kalshi KXCBDSWEDEN-26NOV04 (Riksbank) settled "hike 25" with its winner last at 0.94 and 35,813 contracts traded; KXCBDSWISS-26DEC10 and KXCBDNORWAY-26NOV05 settled "hold" at 0.99. Each series has only that one settled event with markets on the live endpoint (the 26SEP24 events carry none), so their record is forward-only.
- ForecastEx publishes keyless daily CSVs at forecastex.com/data (pairs, i.e. matched trades with timestamps, refreshed every 10 minutes; daily open/high/low/close prices and open interest; product summaries), about 86 pages of dates. Its 2026-12-07 prices file includes FF ("US Fed Funds Target Rate" in the summary file) and codes that look like central-bank decision products (FFDEC, EUDEC, JPDEC, CADEC, AUDEC; inferred from the codes, not confirmed) but no Treasury-yield product. A price history therefore exists for ForecastEx, contrary to the candidate note that none is archived.
- Burgi-Deng-Whelan report "some evidence that the bias in prices is diminishing over time", and Makers earn more than Takers (-9.64% vs -31.46% average return).
