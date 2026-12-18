# FDA decision and drug-approval contracts: Kalshi's biotech books against regulatory base rates and the sponsor's options

- **Authors / kind:** A lane of Mandel's daily discovery sweep (2026-12-18). Primary sources: Kalshi's public API (series, markets, historical markets, candlesticks, rules text); Kalshi's biotech pilot post and the Kalshi/AppliedXL report "Biopharma's Public Probability"; the AppliedXL resolution FAQ; BIO/Informa/QLS Clinical Development Success Rates 2011-2020; FDA/CDER's first-cycle complete response analysis (FY2008-2024); the openFDA CRL API; CDER's 2026 novel approvals page; Daval et al. (JAMA Health Forum 2023) and Zhang et al. (Milbank Quarterly 2019) on advisory committee concordance; Jorring, Lo, Philipson, Singh and Thakor on FDA hedges (RCFS); Bohmann and Patel on informed options trading before FDA announcements (JBFA 2022, abstract).
- **Links:** https://api.elections.kalshi.com/trade-api/v2/series?category=Companies · https://news.kalshi.com/p/kalshi-biotech-prediction-markets · https://appliedxl.com/research/biopharma-public-probability-report · https://www.fda.gov/media/194858/download · https://api.fda.gov/transparency/crl.json · https://pmc.ncbi.nlm.nih.gov/articles/PMC10329213 · https://carlsonschool-d8.prd.umn.edu/sites/carlsonschool.umn.edu/files/2021-11/FDAHedge_RCFS.pdf
- **Coverage confidence:** 0.59 (13 of 22 cited sources opened in full; 1 at abstract level; 6 from search snippets; 2 not opened).
- **Date researched:** 2026-12-18. **How much was read:** The BIO report, the CDER analysis and the FDA hedges paper were read via pdftotext. Daval et al., Zhang et al., the Kanter commentary, the Kalshi post, the AppliedXL FAQ and most of the AppliedXL report (100,000 of 124,773 characters) were read in full. Kalshi's API was queried keyless for about 37 FDA and trial series, their rules and daily candles for 13 settled markets. The openFDA CRL API and the Polymarket Gamma API (read-only reference) were queried. Not opened: NBER w23344 (403), the Bohmann-Patel full PDF (404), Becker's on RBC's missed-PDUFA count (403), the CBS straddle project (403), Kalshi's fee schedule PDF (429). Kalshi rate limits cut several pulls short, so all Kalshi counts are lower bounds.
- **Selected because:** Kalshi now lists FDA decision, approval-by-date and Phase 3 readout contracts (an AppliedXL pilot since 2026-07-16). An FDA decision on a small sponsor is also priced by that sponsor's stock and listed options. That is the Fed-edge shape: a deeper market pricing the identical event against a thin crowd. The 12-15 equityevents lane touched this market only with a price-band NO rule and dropped it.

## What it says

- **What Kalshi lists.** About 37 FDA or trial series turned up, all one-off, fee type quadratic with multiplier 1 (taker 0.07 x p(1-p); maker fills free on plain quadratic series, per repo sweep A36). Three shapes exist. Single decision contracts ("full or accelerated approval by date D"). Multi-outcome series split into Full Approval, Conditional/Accelerated, Denied (CRL), Withdrawn and No Decision. Approval-by-date ladders (COMP360, lonvo-z, retatrutide, VERVE-102). Trial readouts include KT-621 EASI-75 thresholds, RUBENS obicetrapib and a Samson trial. No advisory committee vote series was found, though the pilot names the vote record as a possible source. Retatrutide's Jul-2027 strike had about 46,000 contracts traded. Most decision books traded 300 to 10,000 contracts in their lifetime. The AppliedXL report puts most biopharma contracts at $3,000-$30,000 lifetime volume and says accuracy is not yet established.
- **How they settled in 2026.** In 10 settled decision events read with candles, the approval-side mid two days before the decision was 0.95, 0.93, 0.83, 0.89, 0.86, 0.88, 0.82 and 0.76 for eight drugs that were approved. Ivonescimab sat near 0.67 and got a CRL (openFDA letter dated 2026-11-13). The cytisinicline series priced its CRL bucket at 0.83 to 0.91 in the week before the CRL. Spreads were mostly 6-8c. Ten events say nothing about calibration.
- **Settlement wording.** The Lorundrostat rule counts full or accelerated approval as YES and conditional approval, a CRL, withdrawal or no decision as NO. The AppliedXL report says a PDUFA extension is not approval, and an accelerated approval resolves NO where the contract asks for full approval. Trial contracts need all prespecified primary endpoints met at the committed significance level, and ambiguity defaults to NO. A Polymarket-sponsored review (snippet) found four of its NO resolutions were pure timing.
- **Base rates.** BIO/Informa/QLS (2011-2020): Phase III to filing 57.8% (n 1,928), oncology 47.5%; NDA/BLA to approval 90.6% (n 1,453), but that counts eventual approval after re-submissions. The likelihood of approval from Phase I is 7.9%. CDER's own first-cycle complete response rate fell from 47% (FY2008) to about 27% (FY2024), averaging 33.7%. For NMEs and new BLAs it fell from 50% to 26%, and original BLA CR rates have risen since FY2019. A Kalshi decision contract settles on the first cycle, so the CDER rate is the relevant prior. The BIO number is not.
- **Advisory committee votes.** Daval et al. (409 meetings, 2010-2021): on initial applications, approval followed 142 of 147 positive votes (97%) and non-approval followed 40 of 60 negative votes (67%). Median time to approval was 74 days after a positive vote and 700 after a negative one. [Verifier correction: the 97% and 67% are measured as of 2022-11-30, years after most votes, so they count eventual approvals after resubmission. Measured one year after the vote, Daval et al. report approval of 127 of 149 positive-vote drugs (85%) and non-approval of 58 of 66 negative-vote drugs (88%, so about 12% approved within a year). A by-date contract should be compared with the one-year rates, not the eventual ones.] Meetings fell from 50 (2012) to 18 (2020 and 2021). Zhang et al. (2008-2015) found 22% discordance, 75% of it with FDA more restrictive. So the direction of disagreement flipped between cohorts.
- **Review clock.** A PDUFA goal date can move 3 months on a major amendment. RBC (snippet) counted missed goal dates at 11% in Q3 2025 against a 4% average, with CRLs at 15%. FDA missed Savara's 2026-11-22 date.
- **Options as the reference.** Jorring et al. find FDA approval risk is idiosyncratic and has low correlation across drug classes and with the market. So an FDA binary would price at the true probability discounted at the risk-free rate, which is the zero-beta argument for reading an option-implied probability as a forecast. No paper found turns a biotech option chain into an approval probability and scores it. A two-point mixture fit to the chain is the obvious estimator, which T-225's notes already suggest. Bohmann and Patel (abstract) find option volume and implied-volatility spreads abnormally high before FDA announcements and predictive of announcement returns. A 2010 dissertation (snippet) used option data to predict trial and FDA outcomes. A CBS student project (snippet) says long straddles around such events lose after frictions.
- **Model priors.** Lo, Siah and Wong (snippet) report AUC 0.78 and 0.81 for phase 2 and phase 3 to approval. That is a ranking model on public data. It is not a price.
- **CRLs are now public.** The openFDA CRL API is keyless. On 2026-12-15 it held 470 letters, 44 with a 2026 letter_date (verifier recount; the lane first counted 43). It confirms NO outcomes after the fact. It is not a real-time feed.

## Evidence quality

**Rating: mixed.** The base rates are rigorous: the regulator's own cohort data, two peer-reviewed concordance studies that agree on the size of the effect, and an industry dataset of about 9,700 programmes. The idiosyncratic-risk result is peer-reviewed but from one group. Everything about how FDA event contracts are priced is unmeasured: about 15 Kalshi decisions settled in 2026, plus about 30 thin international Polymarket markets that serve as a read-only reference. The options-as-reference idea has no published test, and the informed-flow paper was read only at abstract level.

## What Mandel adopts

- `pdufa-contract-vs-option-implied-approval-prob`: a two-point mixture of the sponsor's chain at T-2 trading days, scored against the Kalshi mid in a sponsor-clustered encompassing regression. It is the closest analogue to the Fed edge and sits next to T-772. Prior 0.15, forward only, chain recorder needed.
- `fda-decision-contract-calibration-vs-cder-strata`: pooled Brier of Kalshi and reference-only Polymarket mids against CDER stratum rates. It is a scoring test of the 12-15 dropped idea, not a trade. Prior 0.08 that the base rate adds anything. Testable now.
- `fda-decision-book-maker-strict-fills`: one-lot quotes inside 6-8c spreads, pulled 24 hours before the goal date, strict fills only. It extends the touch-maker near miss. Prior 0.1.
- `sponsor-call-imbalance-predicts-fda-contract`: Bohmann-Patel flow measures as a predictor beyond the Kalshi mid. Prior 0.08.
- `pdufa-iron-condor-when-kalshi-approval-high`: a defined-risk short iron condor when the Kalshi mid is 0.85 or more. It is the conditioned mirror of blocked T-225. Prior 0.12.
- `fda-approval-date-ladder-vs-review-clock`: by-date ladders against the goal date plus the 3-month extension mass. Prior 0.15.
- `adcom-vote-conditional-base-rate-vs-contract`: conditional rates against the post-vote mid. Prior 0.1, underpowered. [Verifier: the 97%/33% first used here are eventual rates; the one-year rates are 85%/12%. Folded into the calibration test as a stratum.]
- `trial-readout-contract-all-endpoints-wording-no`: NO on multi-endpoint or co-primary readouts priced 10 points or more above the BIO phase-transition rate. Prior 0.1.
- `fda-full-vs-accelerated-bucket-basis`: the accelerated bucket and the bucket-sum identity. Prior 0.08.
- `novel-drug-count-ladder-vs-goal-date-calendar`: the CDER year-to-date count (59 on 2026-12-17) plus the goal-date calendar. Prior 0.1, report only.

## What Mandel holds loosely or rejects

- **NO at a fixed price band near the goal date.** This was the 12-15 candidate. It is a price-only rule near T-378 and was dropped. It stays dropped. The scoring test above replaces it.
- **Racing the CRL.** Ivonescimab's book still traded 0.44-0.76 for two days after the CRL letter date. The letter date is not the public announcement, and openFDA posts later. This is the in-play feed race that MLB, NFL and NBA already lost. Rejected.
- **BIO's 90.6% as a prior for a decision contract.** It counts approvals after re-submissions. First-cycle CDER rates (a CR rate near 27-28% for the FY2024 cohort, so first-cycle approval at most about 72-73%) are the right prior, and even those mix headline drugs with generics-like NDAs.
- **Listed CVRs as a reference.** Jorring et al. show one traded CVR (Celgene/Abraxis). Kalshi lists a Rhythm CVR milestone series that could not be read (rate-limited). It is not registered until a traded CVR and a Kalshi contract on the same milestone are both found.
- **Insider and ethics risk.** FDA tells the sponsor before the public. Kalshi bans trading on MNPI and verifies employment, and the CFTC has brought its first event-contract insider case. Mandel uses only public data. The flow candidate measures others' leakage, which is legal to read, but it should be described that way.
- **Long straddles into PDUFA.** The CBS project (snippet) says they lose after frictions. T-225 stays blocked, not promoted.

## Design implications

- A forward recorder for Kalshi FDA and trial series should store rules text, the book every 15 minutes and the trade tape. Markets older than the cutoff live only in /historical/markets. Sleep 3-6 seconds between calls.
- An EDGAR 8-K reader should extract PDUFA goal dates, extensions (major amendment) and decision announcements with acceptance timestamps.
- [Verifier note: Mandel has no permitted keyless equity option-chain source. Cboe's delayed-quote endpoint has refused this client (403) since about 2026-11-19 and its terms prohibit automated extraction, so `mandel/data/options.py` keeps it closed (CBOE_CHAINS_CLOSED). The option candidates wait on a chain feed the user is entitled to (for example a broker data API under the user's own key), and none is opened here.]
- An option-chain recorder for sponsors with a listed contract should capture all strikes of the first expiry after the goal date at T-5..T-1. The two-point mixture fitter belongs in the shared option-density code next to T-835's mixture work.
- Settlement cross-checks: Drugs@FDA approval letters (approval type) and the openFDA CRL API.
- Every statistic should be clustered by drug. Multi-outcome buckets and ladder strikes on one drug are one observation.
- Costs: taker 0.07 x p(1-p) rounded up plus the half-spread, which runs 3-4c here. Maker fills are free on plain quadratic series. Check the fee type from /series at test time.

## Sources used

- Kalshi trade API: series, markets, historical markets, candlesticks and rules, queried 2026-12-18 (full).
- Kalshi, Kalshi biotech prediction markets post, 2026-07-16 (full).
- Kalshi and AppliedXL, Biopharma's Public Probability report (full, 100,000 of 124,773 characters).
- AppliedXL, resolution FAQ for biopharma event contracts (full).
- BIO, Informa Pharma Intelligence, QLS, Clinical Development Success Rates 2011-2020 (full).
- FDA/CDER, First-Cycle Complete Response Rates for CDER NDA and BLA Applications, FY2008-2024 (full).
- openFDA Complete Response Letters API, queried 2026-12-18 (full).
- FDA, Novel Drug Approvals for 2026 (full).
- Daval, Teng, Russo, Kesselheim, JAMA Health Forum 2023 (full).
- Zhang, Schwartz, Ross, Milbank Quarterly 2019 (full).
- Kanter, commentary, JAMA Health Forum 2023 (full).
- Jorring, Lo, Philipson, Singh, Thakor, Sharing R&D Risk in Healthcare via FDA Hedges, RCFS (full; 2021 draft and 2017 AEA draft).
- Polymarket Gamma API, FDA tag, read-only reference (full).
- Bohmann and Patel, Informed options trading prior to FDA announcements, JBFA 2022 (abstract; full PDF returned 404).
- Lo, Siah, Wong, Machine Learning with Statistical Imputation for Predicting Drug Approvals, HDSR 2019 (snippet).
- RBC Capital Markets via Becker's Hospital Review, missed PDUFA dates Q3 2025 (snippet; page 403).
- Copenhagen Business School student project on long straddles around biotech events (snippet; page 403).
- UT Austin dissertation, options data and clinical trial results, 2010 (snippet).
- Polymarket-sponsored review of its FDA markets (snippet).
- Princeton thesis on intraday FDA news reactions (snippet).
- NBER w23344 (not opened, 403).
- Kalshi fee schedule PDF (not opened, 429).
