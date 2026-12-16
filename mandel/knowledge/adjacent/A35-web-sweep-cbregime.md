# Central bank decision buckets priced from the deep rates market, not a price threshold (web sweep, lane cbregime)

- **Authors / kind:** survey of venue methodology pages, Federal Reserve research notes and papers, exchange product notices and one practitioner critique. Lead sources: Diercks, Katz and Wright (FEDS 2026-010); Piazzesi and Swanson (JME 2008); Kim and Tanaka (FEDS Note 2016); Diercks and Carl (FEDS Note 2019); the ASX Target Rate Tracker worksheet; the Montreal Exchange CORRA expectations tool; Eurex on ECB-dated €STR futures.
- **Links:** https://www.federalreserve.gov/econres/feds/files/2026010pap.pdf · https://web.stanford.edu/~piazzesi/fff.pdf · https://www.asx.com.au/data/trt/rate_tracker_calc.htm · https://www.m-x.ca/en/trading/tools/canadian-interest-rate-expectations · https://dune.com/blog/pricing-the-fed-kalshi-polymarket-cme-fedwatch
- **Coverage confidence:** 0.70 (fraction of cited sources opened in full: 16 of 23, counting three keyless data reads; 1 read at abstract level, 3 from search snippets, 3 refused or truncated and not opened).
- **Date researched:** 2026-12-16. **How much was read:** Diercks-Katz-Wright and Piazzesi-Swanson read as extracted text (tables checked); the three Fed notes, the ASX, MX, Eurex, Dune, Firstlinks and investinglive pages read in full. CME's FedWatch methodology, probability tree and €STRWatch pages returned 503 and were not opened; Kalshi's October FOMC preview returned 429 and was not opened. The Bank of England note was read for its first fifth only. Keyless reads of the NY Fed EFFR API, Kalshi's KXFEDDECISION series and a Yahoo ZQ quote confirmed that those inputs are public.
- **Selected because:** the Fed bucket rule (buy at >= 0.90 within 7 days, hold) is Mandel's one confirmed reference-price edge, but the rule uses only the bucket's own price. The forward record (T-742) reads 12 two_venue rows, 10 paid, 2 lost, -12.47% a row. This lane asks whether the reference itself (fed-funds futures, OIS, the venue rate trackers) can be turned into the entry rule, and which known biases of futures-implied probabilities would fake an edge near a meeting.

## What it says

- **How FedWatch turns futures into probabilities (snippet only).** Each fed funds futures contract settles to 100 minus the month's average daily EFFR. FedWatch takes P(move) = [EFFR(end of month) - EFFR(start of month)] / 25 bp, assumes moves come in 25 bp multiples, and builds a binomial tree from the nearest month with no FOMC meeting. A late-month meeting moves few days of its own month, so the next contract carries the cleaner signal. The CME pages refused the fetch; these points come from search snippets.
- **The same arithmetic abroad.** The ASX worksheet solves r_t*nb + {r_(t+1)*p + r_t*(1-p)}*na = X for p, with nb and na the fractions of the month before and after the RBA announcement, and with the target rates taken net of the target-vs-actual cash rate spread. The Montreal Exchange tool splits each CORRA contract into segments between Bank of Canada dates and backs out 25 bp move probabilities from one-month CORRA (COA) futures; the user supplies the expected CORRA spread to target. It showed current CORRA at 2.75%. Eurex launched ECB-dated €STR futures on 15 December 2025, each settling on one of the eight reserve maintenance periods a year, so one contract isolates one decision. Japan's three-month TONA futures span two BoJ meetings; TFX said in an investinglive article dated 8 October 2026 ("this month"; launch not confirmed in this run) that it would list meeting-by-meeting TONA futures and that three-month TONA volume fell nearly 50% year on year in September. The Bank of England publishes a daily OIS curve, with no API. [Verifier: the yield-curves page links daily OIS zip archives (oisddata.zip, oismonthedata.zip) and announces a re-fitted curve method, with historical data up to Thursday 17 December unchanged and new-vs-old differences of about 0.5 to 2 bp over January-June 2026; 2 bp is about 8c on a 25 bp step, so the fitted short end is a noisy one-meeting reference.]
- **Bias 1: term premium.** Piazzesi and Swanson (1988:10 to 2005:12) find positive excess returns on fed funds futures at every horizon: 2.9 bp unannualized at one month (t 3.7, bootstrap p 0.001) rising to 30.7 bp at six months; post-1994 the annualized one-month figure is 24.9 bp. Bid-ask is about 1 bp. If a 2.9 bp bias in the rate fell wholly on one 25 bp step, it would shift the implied probability by about 0.12 (my arithmetic, not the paper's). Kim and Tanaka find front-end premia nonlinear: near zero for the next meeting or two, larger at intermediate horizons, so a linear -2 bp a month rule overstates the adjustment for the next two to three meetings. Diercks and Carl estimate about -1 bp a month at 3 to 9 months since 2000 and do not estimate 1 to 2 months.
- **Bias 2: the two-outcome tree.** Diercks, Katz and Wright: fed funds futures must assume only two outcomes, so for September 2025 the futures put 0.75 on a 25 bp cut while Kalshi spread weight onto larger cuts. On the day of the FOMC, Kalshi's median and mode had MAE 0.000 against 0.010 for fed funds futures (Diebold-Mariano p < 0.05); the difference comes from September 2024, when Kalshi favoured the 50 bp cut that happened. Fed funds futures options have not traded since 2008, and SOFR options are less traded than SOFR futures.
- **Bias 3: the overnight-rate spread.** SOFR options price three-month average repo, not a meeting, and SOFR ran about 6 bp above EFFR in late 2025, which Diercks, Katz and Wright say biased the SOFR-options distribution upward. In Australia the cash rate sits about 3 bp from target; Firstlinks (Isaac Gross, 1 November 2023) says the ASX tracker showed 50-50 for the November 2023 RBA meeting where a spread-corrected reading gave about 65% for a hike, with Betfair and Sportsbet above 60%. [Verifier: the same article concludes that the betting markets had already "factored in this statistical bias", i.e. the crowd was not anchored on the raw tracker; and the ASX calculation page's formula already carries a target-vs-overnight differential term, so the error is in the value ASX used, not the formula.] The NY Fed API showed EFFR at 4.14% inside a 4.00-4.25% range on 2026-12-14.
- **Bias 4: OIS risk premia in a shock.** The Bank of England (Bank Insights, 17 July 2026) says the short-end steepening after the February 2026 Iran war was largely risk premia, not expected hikes; before the war the three-month OIS rate sat a mean -17 bp from the Consensus forecast (sd 27 bp).
- **Where the venues stand against the reference.** Dune: for the January, March and April 2026 FOMC meetings, Polymarket and Kalshi priced "no change" 5 to 15c, 8 to 14c and over 20c richer than FedWatch about three months out, then all three sat within 1 to 2c in the last two to three weeks and within 1c the day before April 29. Volumes over the period: Kalshi about $12M, Polymarket about $232M. [Verifier: the Dune page returned 403 to the verifier and was not opened; these Dune figures are unverified in this run.] A Crypto Briefing piece (August 2026) claims CME's no-change probability exceeded Polymarket's at five meetings, without naming them.
- **Costs.** Kalshi's KXFEDDECISION series reports fee_type quadratic_with_maker_fees with multiplier 1, so resting orders pay too. The recorder charges 0.07 x p x (1 - p): about 0.33c a contract at 0.95.

## Evidence quality

**Rating: mixed.** The futures-bias literature is rigorous (Piazzesi-Swanson's table checked; the Fed notes are careful) but old or about horizons longer than a week. Diercks-Katz-Wright is a careful working paper whose headline day-of-meeting result rests on one meeting. The venue-vs-FedWatch comparisons (Dune, Crypto Briefing) are anecdotal and cover three to five meetings. The ex-US tools are methodology pages, not evidence of any edge. No source tests a rule that buys a decision contract when the futures-implied probability exceeds its price.

## What Mandel adopts

- **fed-zq-implied-minus-ask-entry-rule:** replace the 0.90 price gate with a reference gate: futures-implied bucket probability minus ask minus fee at least 3c, within 7 days. Fees and the term premium sit in the threshold.
- **fed-080-090-band-zq-confirmed:** the untested 0.80-0.90 band, entered only when the futures put the same bucket at 0.95 or more.
- **fed-rule-exit-before-decision:** hold the confirmed rule's position from fire to decision minus one hour, then sell at the bid. It harvests the convergence Dune describes without carrying the announcement jump.
- **g10-rule-ois-reference-gate:** the G10 rule, scored apart on fires where the bank's own free reference (ASX, MX, BoE OIS) agrees with the bucket versus where it does not.
- **fed-tail-bucket-two-outcome-lumping:** sell the 50 bp tail bucket when the futures-implied move sits near the modal step; the two-outcome tree cannot price tails, so tail weight is the crowd's.
- **fed-zq-term-premium-adjusted-brier:** a method test: does subtracting Kim-Tanaka or Diercks-Carl premia from raw ZQ improve its Brier against settled buckets in the last week?
- **rba-asx-tracker-cash-spread-correction:** the spread-corrected ASX probability against the raw tracker and the event-contract price.
- **boc-coa-implied-vs-kalshi-bucket:** one-month CORRA futures against Kalshi's Bank of Canada bucket.
- **boe-ois-curve-premium-vs-kalshi-hold:** Brier race between the BoE OIS-implied path and Kalshi's BoE mid, then a hold rule only if the OIS reference wins.
- **ecb-dated-estr-vs-ecb-bucket** and **boj-meeting-dated-tona-vs-boj-bucket:** meeting-dated futures are the cleanest references abroad; both need a price archive first.

## What Mandel holds loosely or rejects

- Reading the futures as a forecast at a month or more. The Dune gaps three months out are the term premium and the path question, not mispricing, and the second-meeting Brier race is already yesterday's candidate (fed-next2-meeting-zq-vs-kalshi-brier).
- SOFR-options densities as a per-meeting reference: three-month averaging plus a moving SOFR-EFFR basis. Yesterday's sofr-options-mpt-leads-kalshi-fed-mean covers the lead question.
- Any claim that the futures lead Kalshi on the decision day: Diercks-Katz-Wright find Kalshi at least as accurate there.
- Lowering the 0.90 threshold on price alone. CLAUDE.md forbids it on two meetings; the band candidate keeps the reference as the gate.
- RBNZ: no free OIS source found in this run, so the one G10 loss bank has no reference here.

## Design implications

- A daily (better hourly) recorder of the references, stamped at read time: Yahoo per-contract ZQ quotes, NY Fed EFFR and percentiles, ASX tracker and 30-day cash rate futures, MX COA settlements, BoE OIS curve spreadsheets, Eurex ECB-dated €STR settlements where public. Expired-contract ZQ history was not found free, so most reference rules are forward records.
- One shared converter: meeting-weighted EFFR arithmetic from the next clean contract, overnight-rate spread taken from the last 20 sessions, a term-premium switch (0, Kim-Tanaka, -1 bp a month), output a probability per Kalshi bucket.
- Controls in every test: the reference must be stamped before the venue price it is compared to; daily settlement prices are compared with venue prices at the same hour, not at close; meetings are the unit of resampling; all banks and rules share one multiple-comparison budget.

## Sources used

- Diercks, Katz, Wright, "Kalshi and the Rise of Macro Markets", FEDS 2026-010 (full).
- Piazzesi, Swanson, "Futures prices as risk-adjusted forecasts of monetary policy", JME 2008 (full).
- Kim, Tanaka, FEDS Note 2016-11-18 on front-end term premiums (full).
- Diercks, Carl, FEDS Note 2019-01-08 on risk premia in fed funds futures (full).
- Dune, "Pricing the Fed: Kalshi, Polymarket, CME FedWatch" (full).
- ASX, Target Rate Tracker calculation page (full); Firstlinks critique (full).
- Montreal Exchange, Canadian Interest Rate Expectations tool (full).
- Eurex, "Precision hedging around ECB decisions" (full).
- investinglive, TFX meeting-by-meeting TONA futures (full).
- Atlanta Fed, Market Probability Tracker "what to know" (full); data page (not opened, truncated).
- Bank of England, Bank Insights 17 July 2026 (abstract level); yield curves page (snippet).
- Crypto Briefing, CME vs Polymarket, 20 Aug 2026 (full, anecdotal).
- Kalshi docs, fee rounding (full); Kalshi API series KXFEDDECISION (opened); NY Fed EFFR API (opened); Yahoo ZQF27.CBT quote (opened).
- CME FedWatch methodology article and probability tree calculator (not opened, 503; snippet); CME €STRWatch methodology (not opened, 503); Kalshi October FOMC preview (not opened, 429).
- Repo: arb-scanner/src/fed_watch.py, cb_watch.py, config.yaml; EDGE_VERDICT Result 20; registry T-742, T-790, T-810, T-811, T-829.

## Verifier notes (2026-12-16)

- Kalshi settled-event counts read keylessly by the verifier: KXFEDDECISION/FEDDECISION 30 events (May 2023 onward in the live listing; older events sit behind the historical endpoint); KXCBDECISIONENGLAND 8, KXCBDECISIONEU 8, KXCBDECISIONJAPAN 8, KXCBDECISIONAUSTRALIA 9, KXCBDECISIONCANADA 10 (all from December 2025 or October 2025). Per-bank tests at n = 16 are two years of forward record each and cannot resolve a Brier difference; the bank rows are merged into one pooled forward record.
- Crowd depth: the BoE November 2026 event traded about 36,000 contracts across five buckets and the BoC October 2026 event about 640,000, against DKW's 'frequently above a million' and close to 100 million for one Fed meeting. The thin-crowd property plausibly holds abroad; it does not hold for the Fed.
- Yesterday's verifiers dropped the two Fed futures-vs-Kalshi candidates (fed-bucket-futures-logit-pool-forward-record, fed-next2-meeting-zq-vs-kalshi-brier) on Diercks-Katz-Wright Table 3 (Kalshi median and mode MAE 0.000 vs fed funds futures 0.010 on FOMC day, Diebold-Mariano p < 0.05). The Fed gap-entry, band and term-premium rows here fall to the same paper.
