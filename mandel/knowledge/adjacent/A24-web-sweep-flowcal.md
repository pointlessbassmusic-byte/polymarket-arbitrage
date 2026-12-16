# Predictable flows and calendars beyond the supported set: refunding-month duration extension, quarter-end rebalancing, refunding announcements, target-date funds, index reconstitution days, tax-loss selling and funding turns

- **Authors / kind:** Survey of 24 sources for the flowcal lane: one JF paper (Parker-Schoar-Sun), three working papers opened or abstracted (Hartley-Schwarz, Baltussen-Da-Soebhag, Wang-Zhao), two Fed publications, one NY Fed blog post, a Dimensional practitioner study, a CFTC contract filing, sell-side notes and practitioner blogs.
- **Links:** https://rodneywhitecenter.wharton.upenn.edu/wp-content/uploads/2019/12/17-19.Schwarz.pdf · https://www.dimensional.com/chmedia/383623/source/measuring-the-costs-of-index-reconstitution-a-10-year-perspective.pdf · https://www.federalreserve.gov/econres/notes/feds-notes/repo-rate-sensitivity-to-treasury-issuance-and-quantitative-tightening-20250212.html
- **Coverage confidence:** 0.33 (8 of 24 cited sources opened in full; 3 abstracts; 12 snippets; 1 not opened).
- **Date researched:** 2026-12-15. **How much was read:** full text of Hartley-Schwarz, Dimensional's reconstitution study, Baltussen-Da-Soebhag (abstract, results and LETF sections), the FEDS Note on repo sensitivity, the NY Fed Liberty Street and Teller Window posts, the ITC extension note and the CFTC S&P contract terms. NBER (Parker-Schoar-Sun, Cong et al.), S&P DJI and Alpha Architect returned 403 and were left alone. The Wang-Zhao preprint page gave only its abstract.
- **Selected because:** Mandel's calendar sleeve rests on flows that are known in advance (turn of month, month-end rebalancing, Treasury month-end extension, pre-holiday). The useful question is whether the size of a known flow predicts the size of the effect, and which scheduled flows are not yet registered.

## What it says

- **Treasury month-end returns are an index flow.** Hartley-Schwarz (1990-2018): coupon Treasury excess returns sit in the last few days of the month, about 25 bps a month on the 10-year, Sharpe about 1. Life insurers buy the securities added to the Bloomberg Barclays index on the rebalancing date. A quarter-end split weakens the effect. (Verifier: their Table 5 cannot tell the months apart on any of the last five days, p 0.31-0.89, and the months with the highest estimates are January, July, October and November. Three of those four are not refunding months.)
- **The duration extension is larger in refunding months.** Practitioner notes put the Treasury index month-end extension at 0.11-0.12 years in refunding months and 0.06-0.07 otherwise (ITC); a Morgan Stanley relay gives 0.14 for an average August vs 0.085 for an average month.
- **Month-end Treasury trading crowds the index strike.** NY Fed (BrokerTec, 2016-2025): the 10 minutes around 4 pm hold 11.6% (2021) to 20.4% (2025) of month-end daily volume, and 3:45-4:15 pm is over a quarter of month-end volume in 2025.
- **Pension and target-date rebalancing.** Harvey-Mazzoleni-Melone: a one-sd calendar signal lowers equity returns about 17 bps (snippet). A CFA blog cites about $20 trillion in pension and target-date funds under fixed-target rules. Parker-Schoar-Sun (JF 2023, 2008-2018): target-date funds trade macro-contrarian; 0.6 pp more TDF ownership in a 10% market quarter goes with 0.24% lower next-quarter return (snippet). Their glide path makes the flow mechanical.
- **Refunding announcements.** Wang-Zhao (preprint 2025): medium and long Treasuries gain on the day before the quarterly refunding announcements, larger after FOMC meetings and near the debt ceiling. Hartley-Rigon (Hoover 2026): a supply surprise of 1% of GDP lifts the 10y-3m spread 0.07-0.20 pp. Somogyi-Wallen-Xu: the auction-window yield decline faded after 2010. (Verifier: refunding statements often fall on the last or first session of a month, e.g. Wednesday 30 April 2025 and Wednesday 30 July 2025 per Treasury's own releases (snippet). The eve is then inside T-574's supported month-end window, so any test must control for day-of-month position and for FOMC overlap.)
- **Index reconstitution days.** Dimensional (10 US indices, 2014-2023): adds and deletes move 4% over the 20 days before and reverse 5.7% the next month. With 2019-2023 TAQ data, the 4 pm to auction move is +9 bps for adds and -30 bps for deletes, reversing -13 and +63 bps by the next open. (Verifier: the study excludes index migrations and corporate-action events, pools all 10 indices with Russell 2000 changes the most numerous, and notes that without the two CRSP large-cap indices the 20-day reversal is -2.0%, not -5.7%.) Bogousslavsky-Muravyev: auction volume spikes on rebalance and month-end days; close deviations mostly reverse overnight.
- **End-of-day reversal.** Baltussen-Da-Soebhag (1993-2024): the last-half-hour cross-sectional reversal is 3.55 bps a day value-weighted (t 11.05). LETF rebalancing and gamma do not explain it.
- **Equal-weight reset.** S&P DJI describes the quarterly equal-weight reset as anti-momentum: it trims winners and adds to laggards. No study of its price pressure was found.
- **Coupon settlement and the turn.** FEDS Note (2016-2024): $100bn of coupon issuance (measured as the daily change in amounts outstanding) raises the TGCR repo spread over ON RRP about 5-6 bps, less when reserves are ample. NY Fed: SOFR rose about 20 bps around the September 2024 quarter-end, the largest since 2019. One-month SOFR futures settle on the month average, so they can price the turn.
- **Tax-loss selling.** Cong et al.: US crypto traders harvested more losses after 2018 IRS scrutiny (snippet). The wash-sale rule's absence for crypto is from commentary, unverified. Older evidence finds December sellers repurchase the same stocks, and an institutional study finds little tax-loss selling.
- **Buyback blackout.** Repurchase volume rises about 50% from the first to the second fiscal-quarter month (snippet). One practitioner test found no return difference in the blackout window.
- **Kalshi index contracts.** The CFTC-filed S&P 500 contract settles on the official close designated by S&P Dow Jones Indices, which on flow days is set by the closing auction.

## Evidence quality

**Rating: mixed.** Two strong legs: Hartley-Schwarz and the FEDS Note, both full text with long samples, and Parker-Schoar-Sun in the JF (read only as a snippet). The refunding-month extension split, the equal-weight reset, the buyback blackout and the crypto year-end effect rest on sell-side notes or commentary. Wang-Zhao is one unrefereed preprint I could not read past the abstract. Dimensional is a fund manager's study. The standing lesson holds: scheduled flow premia decay after publication (auction windows after 2010, pre-FOMC after 2015), and Mandel's unconditional auction and end-of-day reversal tests (T-662, T-664) already failed.

## What Mandel adopts

- `treasury-month-end-extension-refunding-months`: a dose test inside the supported T-574. Refunding months should show the larger last-day return. Testable now on FRED DGS10. Prior 0.30.
- `month-end-rebalancing-flow-quarter-end-dose`: the quarter-end interaction inside the supported T-345. Hartley-Schwarz's weaker quarter-ends in Treasuries are a reason to doubt it. Prior 0.15.
- `pre-refunding-announcement-treasury-gain`: a debt-management event, unlike the decayed pre-FOMC drift (T-341). Testable now from the Treasury refunding archive. Prior 0.15.
- `tdf-ownership-macro-contrarian-xs`: the cross-sectional, dose-based version of T-450. Needs an N-PORT build. Prior 0.15.
- `recon-day-auction-overnight-reversal-sp1500`: deletions bought at the reconstitution day close, sold at the next open. Needs only effective dates, unlike blocked T-340/T-453. Prior 0.12.
- `sp500-december-ytd-loser-pressure`: tax-loss selling inside large caps, which T-351/T-444 at index level cannot see. Prior 0.10.
- `equal-weight-quarterly-reset-pressure`: reversal conditioned on the equal-weight reset weeks with a placebo. Prior 0.08.
- `sr1-coupon-settlement-turn-premium`: whether one-month SOFR futures price the coupon settlement calendar. Blocked on settlement history. Prior 0.08.
- `kalshi-kxinx-flow-day-close-dispersion`: the Kalshi S&P official-close book on month-end and rebalance days. Result 22 says the book is good; this asks only about auction days. Prior 0.06.
- `crypto-yearend-tax-loss-xs-coinbase`: eight years only; run as a forward record. Prior 0.06.
- `buyback-blackout-calendar-proxy`: a fixed blackout window proxy on SPY. Prior 0.05.

## What Mandel holds loosely or rejects

- **Already registered by the 2026-10-20 sweep, not re-proposed:** LETF rebalancing (T-658, T-707), VIX ETP rebalancing (T-704 to T-709), GSCI, BCOM and USO rolls (T-710 to T-715, futuresflow), Russell and Nasdaq-100 reconstitutions and S&P 400/600 additions (T-729 to T-740, russellrecon), auction concession (T-589), dividend payday (T-587), threshold rebalancing (T-586), quarter-end window dressing (T-346/T-439).
- **Measured failures not re-proposed:** options-expiry week (T-353/T-438) and pinning (T-192/T-502); January small caps (T-351/T-444); unconditional auction and end-of-day reversal (T-428, T-662, T-664).
- **Corporate bond issuance calendar:** only news reports that pre-issuance Treasury locks push yields up in heavy weeks; no daily issuance data is free. Not registered.
- **Refunding supply surprises (Hartley-Rigon):** need the primary-dealer expectation series; held until archived.
- **MSCI and Nasdaq special rebalances:** too few events and no free change lists. Not registered.

## Design implications

- **Calendar utility:** add refunding months, QRA dates, coupon settlement dates, equal-weight reset dates, index reconstitution effective dates and a buyback blackout window proxy.
- **Dose over dummy:** prefer tests where the flow size is known ex ante (index duration extension, TDF ownership, settlement dollars). A dose-response that matches the mechanism is harder to fake than a new calendar window.
- **Execution:** several arms trade at the closing auction and exit at the open. Charge half-spreads both ways and log MOC fills in paper first.
- **Data to archive forward:** SR1 daily settlements, Kalshi KXINX books near 15:50 ET on flow days, N-PORT quarterly files, Bloomberg extension estimates when published.
- **Gate:** each candidate deflates with its predecessor family (T-574, T-345, T-341, T-334, T-319). Nothing joins the calendar sleeve (T-559) before a pass and a forward shadow.

## Verifier decisions (2026-12-16)

- **Dropped:** the refunding-month dose test (Hartley-Schwarz Table 5 already finds no month differences, and a 1 bp gap is far below the standard error of about 7 bps implied by T-574's own run). The quarter-end dose of T-345 (already a declared grid variant in X-a500a4a7: quarter-end -37.5 bps, n 41, p 0.10, weaker than the pooled -49.6 bps, so the evidence points the wrong way). The equal-weight reset (price-only reversal, the flow source was not opened, and T-319/T-604 failed). Crypto year-end tax-loss (eight years, so no verdict is possible, and the crypto loser rules T-608/T-702 failed). The buyback blackout proxy (a practitioner test is negative, there is no dose, and the window overlaps T-59 and T-345).
- **Fixed:** the refunding-announcement eve (adds day-of-month and FOMC controls); reconstitution-day overnight (uses the last session before the effective date, excludes migrations within the S&P 1500 and M&A deletions, and is blocked on the same change lists as T-738); target-date-fund ownership (uses Parker-Schoar-Sun's stock-minus-bond signal over all quarters); December year-to-date losers (contiguous windows and separate year-level tests); SR1 settlement (removes the policy-rate surprise); the Kalshi S&P close on flow days (a variance-ratio calibration test instead of P&L on 60 days).

## Sources used

- Hartley and Schwarz, Predictable End-of-Month Treasury Returns (2019). Full.
- ITC Markets, EGB, Gilt and UST month-end extensions (2019). Full.
- MNI relay of Morgan Stanley extension note. Snippet.
- NY Fed Liberty Street, Treasury trading at the close (2026-09). Full.
- Harvey, Mazzoleni, Melone, rebalancing paper (EDHEC copy). Snippet.
- CFA Institute Enterprising Investor, rebalancing's hidden cost (2025). Snippet.
- CNBC, quarter-end pension selling estimates (2020). Snippet.
- Parker, Schoar, Sun, target-date funds (NBER w28028; JF 2023). Snippet (403).
- Wang and Zhao, Pre-Refunding Announcement Gains (OSF 2025). Abstract.
- Hartley and Rigon, quarterly refunding high-frequency identification (Hoover 2026). Abstract.
- Somogyi, Wallen, Xu, What Treasury Auctions Reveal (2025). Snippet.
- Dimensional, Measuring the Costs of Index Reconstitution. Full.
- Bogousslavsky and Muravyev, Who Trades at the Close? Snippet.
- Baltussen, Da, Soebhag, End-of-Day Reversal (2026 draft). Full.
- S&P DJI, S&P 500 Equal Weight FAQ. Snippet.
- S&P DJI, equal-weight liquidity ecosystem. Not opened (403).
- FEDS Note, repo rate sensitivity to Treasury issuance (2025, corrected 2026). Full.
- NY Fed Teller Window, money markets around year-end (2025). Full.
- CME, SOFR futures and quarter-end repo volatility. Snippet.
- Cong, Landsman, Maydew, Rabetti, crypto tax-loss harvesting (NBER w30716). Snippet (403).
- NBER w8745, December loss sellers and repurchases. Snippet.
- Alpha Architect, buyback blackout periods (2019). Snippet (403).
- ECGI, corporate calendar and timing of share repurchases. Snippet.
- CFTC filing, S&P 500 index-value contract terms (2026-11-16). Full.
