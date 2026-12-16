# Politics, elections and news markets: favourite-longshot bias, time value, mention markets and political calendars (web sweep 2, 2026-12-15)

- **Authors / kind:** survey of 24 cited sources: two calibration papers opened in full (Le 2026 on Kalshi and Polymarket; Page and Clemen 2013 on Intrade), four working-paper abstracts (Cardozo and Rivero-Wildemauwe; Burgi, Deng and Whelan; Zitzewitz twice; Sethi et al.), one analytics report on mention markets, venue help pages, official shutdown records, a law-review note on a Supreme Court market, and Mandel's own resolved-market, LIP and Polymarket US studies.
- **Links:** https://arxiv.org/html/2602.19520v1 · https://people.duke.edu/~clemen/bio/Published%20Papers/45.PredictionMarkets-Page&Clemen-EJ-2013.pdf · https://arxiv.org/abs/2609.12878 · https://ideas.repec.org/p/cpr/ceprdp/20631.html · https://econpapers.repec.org/RePEc:nbr:nberwo:35846 · https://www.legalsportsreport.com/?p=288803 · https://history.house.gov/Institution/Shutdown/Government-Shutdowns/
- **Coverage confidence:** 0.38 (9 of 24 cited web sources opened in full; 6 at abstract level; 5 from search snippets; 4 refused or failed and not opened: the UCD full text and the VoxEU column (403), the Gelman blog post (403), Kalshi's midterm research PDF (429), NPR (503), and the GWU PDF (unreadable text layer). Repo files were read in full and are not counted.)
- **Date researched:** 2026-12-15. **How much was read:** Le 2026 to Appendix A; Page and Clemen sections 4.2-6 and the abstract; the mention-market analysis, Roosevelt post, Kalshi and Polymarket help pages, the House funding-gap table, CRS R41759 and the Pierry note in full. The Burgi-Deng-Whelan and Zitzewitz papers only at abstract level.
- **Selected because:** Mandel's resolved study found news and geopolitics favourites overpriced (-11% to -37%), the one strong category finding outside the Fed edge. This lane asks whether that holds on a US-legal venue, why published work finds the opposite sign in politics, and what political calendars and mention markets add.

## What it says

- **Kalshi politics is underconfident, not overconfident (Le 2026, full).** On 292M trades and about 327,000 contracts to 2025-12-31, the recalibration slope for Kalshi politics is 1.32 to 1.83 at every horizon beyond 3 hours (mean 1.64). A 70c contract one week out wins about 83%. Polymarket politics is 1.31. Slopes rise with horizon in every domain (0.99 within an hour to 1.32 beyond a month). No costs, no trading test, unreviewed preprint.
- **The favourite-longshot bias grows with time to expiry (Page and Clemen 2013, full).** Intrade, 1,787 markets. Political markets show the strongest bias: a 0.20 price won 10.9% and a 0.80 price won 92.8%. The mechanism is time value: favourite buyers face a capital lock, committing more money for the same gain, and abstain. Out of sample, simple strategies returned 5.25% and 9.55%, cancelled by discount rates of 15% and 25%.
- **Polymarket longshots lose, favourites earn little (Cardozo and Rivero-Wildemauwe 2026, abstract).** 588M trades: under 10c lose about 19.3c per $1; at 90c or above earn about 0.83c. Robust in politics and crypto, absent in sports. The sign flips when contracts are grouped by parent event.
- **Makers lose less than takers on Kalshi (Burgi, Deng and Whelan, abstract; VoxEU snippet).** Favourite-longshot bias on 300,000+ contracts, for both roles. Snippet only: takers lose almost 32%, makers about 10%.
- **No partisan bias, but a favourite-longshot bias (Zitzewitz, NBER w35846, abstract).** 1880-2025 political market returns. Near-term polling-average markets slightly overprice left-leaning outcomes. PredictIt's $850 cap left bid sums above 110 and larger longshot overpricing (w35845, abstract).
- **Mention markets ("will X say Y") carry a YES premium that is shrinking (Resolve Markets via LSR, full).** 9,303 Kalshi Trump mention markets, Feb 2025 to Nov 2026: a 50c word was said 47% of the time; every bucket from 10c to 80c was said less often than its price; favourites won 72% rising to 76%; the YES premium fell by a quarter and spreads by a third. 236 markets traded at 99c or 1c and settled the other way. Kalshi paused these markets on Nov 13 at the CFTC's direction. A WSJ count of 35,000+ markets (not opened) put YES at 50% paying about 40%.
- **Mandel already tested the maker side of mentions.** The pre-registered confirmation failed: through-fill P&L -$1,533, t -0.16 on 393 programs. Only Trump series under touch fills stayed positive.
- **Interest on positions now exists.** Kalshi pays a variable 3.50% APY on cash and open positions (positions valued at last traded price, accrued daily, paid monthly, US users only). International Polymarket pays 3.25% annualised holding rewards on 18 listed long-dated events, "to keep long-term pricing accurate". Page and Clemen note Intrade paid interest above $20,000 and the bias remained.
- **Shutdown base rates are countable but few.** 23 funding gaps FY1977-FY2026, 8 at the October 1 start. The 2025 gap ran Oct 1 to Nov 12 (43 days by the House count, 42 full days by CRS), and FY2026 had two more partial gaps (Jan 31 to Feb 3 2026, 3 days; Feb 14 to Apr 30 2026, 76 days). Kalshi's implied duration moved from 9.5 to 21 to 46.7 days (snippets) against 43 actual. (Verifier correction: an earlier draft said every recent shutdown ended through a continuing resolution; the House table lists only the restoring bills and does not say that, so the claim is unsourced.)
- **Supreme Court markets.** The tariff-case market (about $10M) ignored the briefs, fell to about 25% at argument, and the government lost in February 2026 (Pierry, full). Reversal rate 74.6% in OT2024 against 71.4% since 2007 (Ballotpedia snippet). The Court schedules few June opinion days and adds more late (snippets).
- **Models against markets.** Sethi et al. (abstract) scored 538, The Economist and Silver Bulletin: no model beat Polymarket on the 2024 presidency, some beat it on less visible races. Kalshi's own 2026 midterm report (not opened) claims its Brier beat the best model.

## Evidence quality

**Rating: mixed.** The two full papers are careful but one is an unreviewed preprint with no costs and the other uses Intrade data from 2003-2008. The maker-taker and polling-average results are abstracts. The mention evidence comes from an analytics firm and a newspaper count, and both concern a category now paused. The sign of the political favourite bias differs between published work (favourites underpriced on Kalshi) and Mandel's own resolved study (news favourites overpriced on Polymarket), so category definitions decide the answer.

## What Mandel adopts

- **kalshi-news-favourite-fade-forward:** the forward, US-legal test of Mandel's own news-favourite finding, anchored on the scheduled end, one band, one horizon.
- **pmus-politics-follows-kalshi-maker:** the Fed property in politics: deep Kalshi book, thin Polymarket US book, strict-fill maker only.
- **approval-average-replication-vs-kalshi:** polling average markets settle on a function of public polls; expected to fail like AAA gas, registered because Zitzewitz finds a bias there.
- **kalshi-politics-underconfidence-oos:** Le's slope out of sample, registered beside the fade test so the category split is measured, not chosen.
- **interest-on-positions-shrinks-flb:** a structural test of the time value mechanism using Kalshi interest and Polymarket holding rewards.
- **political-deadline-action-yes-premium:** NO on mid-priced action deadlines (shutdowns, confirmations, bills signed).
- **discretionary-resolution-tail-risk:** reversal rate of 97c prices under discretionary settlement, where the settlement source is editorial.
- **kalshi-politics-no-maker-fade:** held behind the fade test; strict fills only.
- **mention-transcript-base-rate-reference**, **models-beat-market-downballot-only** (refines T-410) and **scotus-late-june-release-underpriced:** low priority, blocked on archives or market counts.

## What Mandel holds loosely or rejects

- A favourite-longshot bias as a price-only rule. T-02, T-359 and T-378 already failed on resolved data, and Page and Clemen's gains vanish at plausible discount rates.
- Le's slopes as a trading signal: no costs, no execution, and a cutoff before the 2026 surge in volume.
- The mention YES premium as a maker trade. Mandel's own confirmation failed out of sample, the premium is shrinking, and the markets are paused.
- Shutdown and Supreme Court timing markets as a source of sample size. A handful of events per year cannot pass a pre-registered bar quickly.
- Company-authored accuracy claims (Kalshi's midterm report) and affiliate-site counts of Polymarket US political listings. (Verifier note, 2026-12-16: the keyless Polymarket US gateway `/v1/events` did list 37 politics and 4 geopolitics events among its first 500 active events, e.g. cabinet-departure markets with 1c spreads and millions of shares traded, so the listings exist; matched Kalshi pairs still need a hand audit.)

## Design implications

- Define news, politics and elections categories from contract rules before any data, because the published sign and Mandel's sign disagree.
- Charge time value explicitly: Kalshi's 3.50% on positions is both a hurdle and part of the return; long-dated favourites must beat it.
- Classify every Kalshi series by settlement source (mechanical, transcript, editorial) as a stored field; resolution-rule risk is a tail no price filter sees.
- Point the Polymarket US tape recorder at political contracts that Kalshi also lists, so the lead-lag and maker tests have strict fills.
- Treat polls-plus models and polling averages as candidate reference prices only where the settling number is the identical quantity.

## Sources used

- Le 2026, arXiv 2602.19520 (full).
- Page and Clemen 2013, Economic Journal 123(568) (full).
- Cardozo and Rivero-Wildemauwe 2026, arXiv 2609.12878 (abstract).
- Burgi, Deng and Whelan, CEPR DP 20631 (abstract); VoxEU column (snippet; page 403); UCD WP 2025/19 (not opened, 403); GWU WP 2026-001 (not opened, text unreadable).
- Zitzewitz 2026, NBER w35846 and w35845 (abstracts via EconPapers; NBER pages 403).
- Legal Sports Report on Resolve Markets' Kalshi Trump mention analysis (full); WSJ mention count as relayed there (snippet).
- Roosevelt Institute on Kalshi retail losses (full).
- Kalshi APY help page (full); Polymarket holding rewards help page (full).
- House History funding-gap table (full); CRS R41759 via EveryCRSReport (full); Kalshi shutdown duration posts (snippets).
- Pierry 2026, University of Chicago Law Review Online (full); Ballotpedia reversal rates (snippet, body did not load); SCOTUSblog and press on June opinion days (snippets).
- Sethi et al. 2025, ACM CI '25 (abstract); Gelman blog (not opened, 403); Kalshi 2026 midterm research PDF (not opened, 429); NPR on the CFTC mention review (not opened, 503); Polymarket US CFTC filing (snippet).
- Repo: pointless-repo docs RESOLVED_MARKET_STUDY_2026-09-23, LIP_HIST_2026-10-03, PMUS_KALSHI_RESULT_2026-10-14; Mandel registry T-02, T-47, T-359, T-378, T-410, T-411, T-557 and REPORT-2026-10-19-cycle4.
