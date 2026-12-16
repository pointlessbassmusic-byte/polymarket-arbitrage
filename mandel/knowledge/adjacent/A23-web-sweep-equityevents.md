# Company and equity event contracts: Kalshi's company markets against the deep markets and public rules that price the same events

- **Authors / kind:** A lane of Mandel's second web sweep. Primary sources: Kalshi's public trade API (series, markets, rules text, settled counts) and its Public Companies Hub post; Van Tassel, Merger Options and Risk Arbitrage (NY Fed SR 761, 2016); Jetley and Ji (FAJ 2010); FDA/CDER's first-cycle complete response analysis (FY2008-2024); FactSet Earnings Insight (2026-11-13); the SEC staff FAQ on draft registration statements; Bartlett and O'Hara on Kalshi adverse selection (summary page); Deleep et al. on mention markets (Quantpedia summary); Agrawal et al. on S&P 500 addition forecasts (arXiv abstract).
- **Links:** https://api.elections.kalshi.com/trade-api/v2/series?category=Companies · https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr761.pdf · https://www.fda.gov/media/194858/download · https://www.sec.gov/corpfin/voluntary-submission-draft-registration-statements-faqs · https://advantage.factset.com/hubfs/Website/Resources%20Section/Research%20Desk/Earnings%20Insight/EarningsInsight_111326.pdf
- **Coverage confidence:** 0.47 (9 of 19 cited sources opened in full; 2 at abstract level; 4 from search snippets; 4 not opened).
- **Date researched:** 2026-12-15. **How much was read:** SR 761, the FDA analysis and the FactSet report were read via pdftotext. The SEC FAQ, the Kalshi hub post and two summary pages were read in full. Kalshi's API was queried keyless for series, rules and settled counts. Not opened: the full Bartlett-O'Hara paper (503), NBER w18914 (403), Tesla IR consensus pages (403), the S&P DJI consultation PDF (403). The Kalshi TESLA terms PDF came back unreadable. Several loops of API requests were rate-limited, so the settled counts for EPS, revenue, M&A, FDA and Tesla series are partial.
- **Selected because:** Kalshi now lists 1,591 company series. They include 216 earnings-call mention series, EPS and revenue ladders, IPO-by-date, M&A, FDA approval and S&P 500 addition markets. Some of these events are priced at the same time by a deep market (the target's merger-arb spread) or bounded by a public rule (the SEC 15-day filing rule, the S&P addition screen). That is the property that made the Fed edge real.

## What it says

- **Kalshi's company catalogue.** The Companies category has 1,591 series. Kalshi's hub groups them as KPI markets, mention markets and non-market history. The mention family alone has 216 series and 2,133 markets settled in the current endpoint: 1,063 YES and 1,070 NO, median volume 1,501 contracts. EPS ladders settle on GAAP diluted EPS; non-GAAP and adjusted figures are excluded. The source hierarchy starts with the company's own release and filings, then AP, WSJ, Bloomberg, CNBC, the SEC and Reuters (verifier, METAEPS contract terms, 2026-12-16). IPO-by-date markets resolve YES if the SEC declares the S-1 effective, the IPO prices, or an exchange assigns a ticker. The Tesla delivery ladder has 9 settled quarters (2024Q1 to 2026Q1), with 37k to 1.5M contracts traded per quarter. No single-stock price-threshold series was found on Kalshi. So the "stock threshold vs listed options" idea has no US-legal venue today. The international Polymarket book stays a read-only reference.
- **Merger arbitrage is a deep market on the identical event.** In SR 761, 22% of 1,094 deals with listed target options failed, and 19% of 3,836 deals from 1996 to 2012. The median target trades 3.5% below the offer. A risk-neutral success probability from target stock and options gets adj R2 34% for outcomes in cash deals. The share-implied probability gets 14%. The spread formula the M&A candidate uses is this weaker share-implied one (verifier). Deal risk is priced, so the risk-neutral probability sits below the true one. Jetley and Ji report that the merger arbitrage spread fell by more than 400 bp after 2002, and they expect part of that fall to be permanent.
- **FDA decisions have a published base rate.** CDER's own analysis shows the first-cycle CR rate falling from 47% for the FY2008 cohort to about 27% for FY2024, averaging 33.7%. The median first-cycle approval rate is about 64%. A snippet puts novel-drug first-cycle approval at 74-85% in 2023-2025. No paper turning biotech option prices into approval probabilities was found.
- **Earnings beats are the norm.** In Q3 2026, 84% of S&P 500 companies beat the mean EPS estimate (5-year average 78%, 10-year average 77%), and 74% beat on revenue. FactSet mixes GAAP and non-GAAP actuals. Meta's GAAP EPS, for example, included a $9.89B litigation charge.
- **IPO timing is bounded by a filing rule.** An IPO issuer must make its registration statement public at least 15 days before the road show, or 15 days before effectiveness if there is no road show.
- **S&P 500 additions follow a rule screen plus committee discretion.** Snippets give a US$22.7B minimum market cap and a GAAP viability screen. An ML paper (abstract only) reports F1 0.85 from public data.
- **YES bias on Kalshi.** Bartlett and O'Hara (41.6M trades) find that traders overbet YES in markets that mostly settle NO, and that makers earn twice as much per contract. Deleep et al. report a YES bias in mention markets. They say the favourite-longshot pattern there is a lifecycle-timing artifact. The summary gives no magnitudes. Their examples are political-speech mention markets ("Will Trump say X on Fox News?") with wallet-level data, i.e. Polymarket, not Kalshi earnings calls (verifier). The Kalshi earnings-call mention markets sampled here settle about half YES, so the "mostly settle NO" condition of Bartlett and O'Hara does not hold for them.

## Evidence quality

**Rating: mixed.** The merger-arbitrage and FDA base-rate evidence is rigorous: a Fed staff paper on 3,836 deals and the regulator's own cohort data. The Kalshi catalogue and rules come straight from the exchange. Everything about how these specific event contracts are priced is unmeasured. No accuracy study of mention, KPI, IPO, M&A or FDA contracts exists. The YES-bias papers were read only as summaries. The Tesla tracker accuracy figures are self-reported snippets.

## What Mandel adopts

- `ma-completion-contract-vs-arb-spread`: Kalshi deal-completion and close-by-date markets against the target's spread-implied probability. This is the closest analogue to the Fed edge. Prior 0.2. The settled n is likely too small, so it may need a forward record.
- `mention-market-maker-no-side`: resting YES asks in mention markets, strict through-fills only. It extends the touch-maker near miss into a category with a documented YES bias. Prior 0.15.
- `ipo-by-date-contract-vs-edgar-15-day-rule`: NO when no public S-1 is on EDGAR 15 days before the date. This is a mechanical bound, not a price pattern. Prior 0.3, small capacity.
- `ma-announce-by-date-contract-no-side`: NO in a fixed YES band on takeover-rumour markets. It measures the YES bias and starts from a negative prior. Prior 0.1.
- `sp500-addition-contract-vs-eligibility-screen`: NO on screen-fail names priced at 0.05 or more. Prior 0.2.
- `mention-market-vs-transcript-base-rate`: the prior-4-call base rate against the mid at T-1h. Prior 0.15. Transcripts are not archived yet.
- `kalshi-gaap-eps-ladder-basis-mismatch`: GAAP settlement against an adjusted consensus. Prior 0.15.
- `fda-approval-contract-vs-first-cycle-base-rate`: NO at 0.85 or more near the PDUFA date. Prior 0.1, forward-only.
- `kalshi-revenue-ladder-vs-own-guidance`: YES at the strike nearest the company's own guidance. Prior 0.12.
- `tesla-delivery-ladder-vs-nowcast`: a measurement, with the ladder expected to be the sharper source. Prior 0.3 that it is. Underpowered at 9 quarters.

## What Mandel holds loosely or rejects

- **Stock-price threshold contracts vs listed options.** No Kalshi single-stock price series exists. The Polymarket main-book versions are reference-only. Not registered.
- **Live in-call mention trading** (speech-to-text faster than the book). This is the in-play feed race that MLB, NFL and NBA already showed nobody outside the room wins. Rejected without a new mechanism.
- **Beat-rate carry as a taker.** The beat rate is public and stable (77-78%). If the crowd prices it, the trade is the fee. The guidance and consensus candidates stay at low priors for this reason.
- **Merger-arb spread as a probability.** The spread is a risk-neutral price. It understates completion odds because deal risk is priced. Any Kalshi gap toward higher completion odds may be the risk premium, not a mispricing. Test both directions and do not read a gap as an edge.
- **Partial counts.** API rate limits cut several counts short. Treat every n here as a lower bound until it is pulled from /historical/markets.

## Design implications

- A Kalshi company-market collector should archive rules text, candlesticks and the trade tape for the KXEARNINGSMENTION, EPS, REV, IPO, ACQ, TAKEOVER, COMPANYACTION, FDA and SP500 families. Markets older than the cutoff exist only in /historical/markets.
- An EDGAR reader (XBRL companyfacts, 8-K exhibits, S-1/F-1 acceptance timestamps) supplies the settlement basis, guidance, eligibility and filing-calendar inputs. It needs only a User-Agent.
- Mention candidates need a transcript archive, captured before each call and never back-filled.
- Strike ladders within one event are not independent. Cluster by event (call, deal, company-quarter) in every statistic.
- Fees: Kalshi taker fee 0.07 x p x (1-p), rounded up. Maker fee as Kalshi publishes it at test time.

## Verifier notes (2026-12-16)

- **Kept, fixed:** `ipo-by-date-contract-vs-edgar-15-day-rule`. Exclude non-US listings, Reg A offerings, de-SPACs and series that resolve on an announcement. Cluster by company.
- **Kept, fixed:** `ma-completion-contract-vs-arb-spread`. Run it as a forward recorder counted in deals. Only one cash completion series has settled so far (KXCOMPANYACTIONEA, 8 markets, 6 YES). Score it with an encompassing regression, not a one-sided trade, because the risk-neutral spread is biased low.
- **Kept, fixed:** both mention-market candidates, the S&P addition screen, the GAAP-basis ladder and the revenue-guidance ladder.
- **Kept, fixed: the base-rate reference.** It now comes from Kalshi's own settled results for the same phrase on earlier calls. That source is keyless and inside Kalshi's terms, so no transcripts need scraping.
- **Kept, fixed: the S&P addition screen.** Kalshi's INDEXMEMBERSHIP terms count any addition mechanism, special additions included, announced during the period. So a screen-fail at the start of the quarter is not a hard bound.
- **Dropped:** `ma-announce-by-date-contract-no-side` (a price band only, near T-378). `fda-approval-contract-vs-first-cycle-base-rate` (a price band near T-378, the CDER all-application base rate does not fit headline drugs, and only about 6 series exist). `tesla-delivery-ladder-vs-nowcast` (the reference consensus page refused access, and the answer would not change any trade).

## Sources used

- Kalshi trade API, series and markets endpoints, queried 2026-12-15 (full).
- Kalshi, Public Companies Hub launch post, 2026-08-04 (full).
- Van Tassel, Merger Options and Risk Arbitrage, FRBNY SR 761, 2016 (full).
- Jetley and Ji, The Shrinking Merger Arbitrage Spread, FAJ 2010 (abstract).
- NBER w18914, merger return timing (not opened, 403).
- FDA/CDER, First-Cycle Complete Response Rates for CDER NDA and BLA Applications, FY2008-2024 (full).
- Umbrex approval-outcomes benchmark, novel-drug first-cycle rates (snippet).
- FactSet Earnings Insight, 2026-11-13 (full).
- SEC, Voluntary Submission of Draft Registration Statements FAQs (full).
- S&P DJI MegaCap consultation results, 2026-06-04 (not opened, 403); S&P Composite 1500 market cap guideline update (snippet).
- Agrawal et al., arXiv 2412.12539 (abstract).
- Quantpedia summary of Deleep et al., SSRN 6322678 (full summary page).
- Stanford Law page on Bartlett and O'Hara, Adverse Selection in Prediction Markets: Evidence from Kalshi (full page); full paper at NBER conference site (not opened, 503).
- Tesla IR delivery consensus (not opened, 403); Troy Teslike and Electrek tracker figures (snippet); Kalshi TESLA contract terms PDF (snippet; text unreadable).
- Repo note `research_notes/Beating prediction market prices/prediction_market_inefficiencies.md` (full).
