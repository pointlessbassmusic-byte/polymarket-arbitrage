# Mutual funds that reprice late: next-day values in loan, junk bond and municipal funds, and what a small account may do with them (literature survey)

- **Authors / kind:** survey of peer-reviewed papers, working papers, two SEC rules, fund prospectuses and free data files. Lead papers: Chalmers, Edelen and Kadlec; Choi, Kronlund and Oh; Kuong, O'Donovan and Zhang; Maehlmann; Blume and Keim; Rappoport and Tuzun.
- **Links:** https://ideas.repec.org/a/eee/jfinec/v145y2022i2p296-317.html · https://rodneywhitecenter.wharton.upenn.edu/wp-content/uploads/2014/04/0106.pdf · https://anderson-review.ucla.edu/wp-content/uploads/2024/05/Zhang-Bond-Fund-Outflow.pdf · https://www.ku.de/fileadmin/160115/Paper/Negative_externalities_of_mutual_fund_instability_Evidence_from_leveraged_loan_funds · https://www.sec.gov/Archives/edgar/data/754915/000174177324003347/c497.htm
- **Coverage confidence:** 0.58 (21 of 36 cited sources opened in full; 6 at abstract level, 5 as search snippets, 4 not opened).
- **Date researched:** 2026-12-30. **How much was read:** "full" means the whole text was open and the sections and tables used here were read, not every page. The central paper on this subject (Choi, Kronlund and Oh) was read only as its abstract. Data was probed for coverage, volatility, signal counts and dividend dates. No return after a signal was read.
- **Selected because:** the registry has no theory on prices of open-end funds. T-1136 found that some closed-end fund prices lag their own value. Here the value itself lags, and the investor deals at it.

## What it says

- **The wildcard option.** A mutual fund sells and buys back its shares at one value a day. If that value leaves out today's news, the buyer holds a wildcard option against the other holders. In the late 1990s this paid in foreign and small stock funds. Chalmers and co-authors found an insignificant value in bond funds when note futures were the trigger. Bond fund returns had autocorrelation of 11%, and five-year note futures had 12%.
- **Credit funds were different.** Zitzewitz (abstract) reports 10% to 25% a year in small-cap, junk and convertible bond funds. Those are numbers from before 2003, when limits were looser.
- **The lag is still there.** Choi, Kronlund and Oh (abstract) find that bond fund values are extremely stale and that returns are predictable over days and weeks, most in crises. They put the dilution of long-term holders at about 1.2 billion dollars a year. They argue the rules after the 2003 scandal did not cure it.
- **How long it lasts.** Kuong and co-authors study 2009 to 2019. In funds with many unchanged-value days, values go on adjusting to rate news until five days after an FOMC meeting, and not beyond. Corporate bond fund values did not move on 33% of the days before meetings.
- **Loans.** The daily index of the 100 largest leveraged loans has partial autocorrelation of 0.224 at one day and 0.105 at two days (2013 to 2019). Nothing is left by day three. The author calls none of these large.
- **Late or sticky?** Blume and Keim show that predictable returns of large-stock funds came from momentum in the market and not from late prices. The same doubt applies to trend rules in junk funds.
- **Trend rules in credit.** Bektic and Regele time bond portfolios with a three-month average, 1996 to 2016. The gain sits in the riskiest bonds: the break-even cost is 367 bp in the riskiest junk fifth by spread and 21 bp in the safest. CXO (public part) looked at PRHYX to 2010 and found timing about equal to holding.
- **ETF price against value.** For bond ETFs the gap has a half-life of 1.36 days, against 0.37 days for equity ETFs. On 18 March 2020 MUB closed 5.9% below its value.
- **Smoothing.** Marks of the same bond differ between funds, and the pattern fits smoothing of returns (Cici and co-authors, abstract). A later paper finds signs of smoothing in about a quarter of structured product funds (abstract).
- **The rules.** Rule 22c-2 (2005) lets a board set a redemption fee of up to 2% and makes brokers hand over customer trades on request. Swing pricing was proposed in 2022 and not adopted in 2024. We found no later action.

### What is allowed

- **Late trading is illegal.** An order after 4 pm at that day's value is never proposed here.
- **The next-day trade is ruled out.** The lag pays over one to five days. To use it you must sell within days. Fidelity counts any sale within 30 days of purchase as a round trip, and two of those in one fund in 90 days block purchases for 85 days. T. Rowe Price allows no purchase for 30 calendar days after a sale from the same fund. It can also refuse a trader who disrupts a fund. So the best documented part of the effect is not open to us, and we do not look for a way around it.
- **What is left.** Stays of at least 31 calendar days in and out. That keeps to both written limits. T. Rowe Price exempts trades of 5,000 dollars or less held direct, but this survey does not lean on that. A broker can add its own fee: Fidelity charges one on other sponsors' no-fee funds held under 60 days, so a 91-day version is reported too.
- **Checked a second time:** the verifier could not open the SEC and Fidelity pages (refused), so the limits above rest on one reading. Read the current text before any use.
- **Not read:** Vanguard's current policy (refused), the redemption terms of Fidelity's own loan fund, and the prospectus of PRFHX. Read each before any use. The 2011 filings of the T. Rowe Price loan fund listed a 2% fee for 90 days (snippet); the August 2026 summary lists none.

### What the free data looks like

- **Dividends.** These funds accrue income daily and pay once a month with no fall in value. Yahoo's adjusted series books the month on one day. The median adjusted change on dividend days since 2016 was 41 bp for FFRHX, 52 bp for PRHYX, 47 bp for NHMAX and 47 bp for VWEHX, while the raw value did not move. This false jump would pass for a month-end effect.
- **Rounding.** One cent is 11 bp on FFRHX and 19 bp on VWEHX. Since 2016 the value was unchanged on 58% of days for FFRHX, 40% for PRHYX and 21% for NHMAX. SRLN's official value, which is not rounded, was unchanged on 0.1% of days (2 of 3,455 since 2013). State Street's file may not be passed on to others. Much of what looks stale is rounding.
- **History.** Loan funds go back to 2000 and 2001, junk funds to 1980 and 1984, high-yield municipal funds to 1985 and 1999.
- **Junk index.** FRED serves three years of the ICE junk bond series since April 2026.

## Evidence quality

**Rating: mixed.** That values lag is well shown in journals. That a holder who obeys the trading limits can earn from it after 2016 is not shown in anything we read. The trend evidence is a conference draft, a blog without costs, a sponsor and one independent look that found nothing. The key paper was read as an abstract only.

## What Mandel adopts

- **late-credit-value-does-not-lead-own-etf:** the test of whether a late value foretells the live price. The expected answer is no. Days with a deep ETF discount are a reported line in it.
- **late-value-fund-trend-31-day-hold:** the main money test. One rule, three classes, hold-out from 2016, all trades inside the written limits read.
- **fund-trend-minus-etf-trend-same-rule:** splits lateness from plain trend. If the ETF does as well, use the ETF.
- **etf-day-move-completed-in-fund-value:** the measurement that comes first. The first day after may be a clock effect, so days two to five must count alone. It shows how large the lag still is after the 2022 valuation rule.
- **junk-fund-month-leads-loan-fund-month:** a monthly lead inside credit, with holds the policies allow.
- **planned-fund-purchase-day-by-etf-move:** a cost saving on one purchase a month, with no sale and so no round trip.
- **free-open-end-fund-value-audit:** run it before any fund test. A fail blocks the rest.

## What Mandel holds loosely or rejects

- **Dropped in checking (2026-12-30):** loan closed-end funds after a jump in SRLN's value (close to T-1136, and only 100 separate dates in 60 months); buying a credit ETF at a deep discount (the value does most of the moving, and the claim ran against our own next test); ranking funds by unchanged days (the correction removes the lag it looks for); and a 36-month forward paper rule (too short to decide, and the trend test's frozen rule keeps its own forward record).
- **Next-day trades in open-end funds are rejected.** They break the frequent-trading policies we read. It does not matter how strong the measurement is.
- Moving from one fund family to the next to stay under each limit is rejected too. It is the same abuse in small pieces.
- Funds built for active traders are not a way in. A search result showed that the Rydex junk fund charges 2% within 90 days on some classes, and its sponsor's policy page moved to a login. Without the written terms it is out.
- Trading around FOMC meetings on late values is not registered. It needs holds of one to two weeks. It stays a reading of the measurement test.
- International stock funds are left out. Fair value pricing was aimed at them, and T. Rowe Price's prospectus says it adjusts foreign shares.
- The 10% to 25% a year of the old papers is not a forecast. It assumed trades that are now blocked.
- A trend rule that shines in 2020 only is one event. Every test shows 2020 apart.

## Design implications

- Run the audit first, then the measurement, then the trend test and its ETF twin as one family. The trend rule is frozen at registration, so its months from 2027 on are its forward record.
- Never use Yahoo's adjusted daily change for a fund that accrues daily. At month ends it is nearly right, because the whole month is in.
- The value of day t is known in the evening, after the 4 pm cut-off. The first value you can deal at is that of t+1, so the first return you can earn is that of t+2. A test that earns t+1 from the value of t is look-ahead.
- Use the ETF price as the predictor where possible. Cent rounding pushes a fund's own daily autocorrelation down.
- Take fund names from the SEC file of the year before the test. That site refused the verifier's machine, so a fixed fallback list of 14 funds is written into the tests. Say how many have no data. All results carry "survivors only".
- Count months, not fund-months. The hold-out has 131 months to November 2026. With yearly volatility of 5% to 9%, a true gain of 1% a year cannot be seen.
- If the ETF arm does as well as the fund arm, prefer the ETF. It has no limit on trades and a live price.
- By the dilution papers, holders who stay in a fund pay when others leave at a late value. That is an argument for holding illiquid bonds through an ETF, even with no trade at all.

## Sources used

- [full] Chalmers, Edelen and Kadlec, Wharton working paper 06-01 (closely related to their 2001 Journal of Finance article, which we did not open): daily fund return autocorrelation 8% US equity, 18% foreign equity, 11% bond funds, against 12% for five-year note futures; bond fund exercise value insignificant with the note future as trigger: https://rodneywhitecenter.wharton.upenn.edu/wp-content/uploads/2014/04/0106.pdf
- [abstract] Choi, Kronlund and Oh, Journal of Financial Economics 2022: bond fund values are extremely stale, returns predictable over days and weeks, most in crises; dilution about 1.2 billion dollars a year: https://ideas.repec.org/a/eee/jfinec/v145y2022i2p296-317.html
- [full] Kuong, O'Donovan and Zhang, working paper of a Journal of Financial Economics 2024 article: values unchanged on 33% of days before FOMC meetings; high-staleness funds keep adjusting until five days after the meeting; January 2009 to December 2019: https://anderson-review.ucla.edu/wp-content/uploads/2024/05/Zhang-Bond-Fund-Outflow.pdf
- [full] Maehlmann, Journal of Banking and Finance 2022: daily LLI100 loan index partial autocorrelation 0.224 at lag 1 and 0.105 at lag 2, August 2013 to December 2019, 1,627 days: https://www.ku.de/fileadmin/160115/Paper/Negative_externalities_of_mutual_fund_instability_Evidence_from_leveraged_loan_funds
- [full] Rappoport and Tuzun, Federal Reserve 2020-097: 75 bond ETFs 2012 to 2017, half-life of the gap between price and value 1.36 days for bond ETFs and 0.37 days for equity ETFs: https://www.federalreserve.gov/econres/feds/files/2020097pap.pdf
- [full] Bektic and Regele 2017 draft: three-month moving average timing of junk and investment grade portfolios, December 1996 to November 2016; break-even cost 367 bp in the riskiest junk fifth by spread and 21 bp in the safest: https://efmaefm.org/0EFMAMEETINGS/EFMA%20ANNUAL%20MEETINGS/2017-Athens/papers/EFMA2017_0289_fullpaper.pdf
- [full] Blume and Keim 2006: predictability of large-stock funds comes from momentum in the market, not stale prices: https://faculty.wharton.upenn.edu/wp-content/uploads/2014/03/Stale-or-Sticky-Stock-Prices_6Oct2006.pdf
- [full] Goetzmann, Ivkovic and Rouwenhorst: a simple day-trading rule on 391 US-based international funds paid well before fair value pricing: https://depot.som.yale.edu/icf/papers/fileuploads/2447/original/00-03.pdf
- [full] SEC Rule 22c-2 adopting release 2005: boards decide on a redemption fee of up to 2%, shareholder data shared with funds, seven-day minimum period for the fee: https://www.govinfo.gov/content/pkg/FR-2005-03-18/pdf/05-5318.pdf
- [full] He, July 2026: municipal ETFs in March 2020; MUB closed at a 5.9% discount and VTEB at 9.4%: https://www.brookings.edu/wp-content/uploads/2026/07/Stress_Tested__Municipal_Bond_ETFs_During_Market_Turmoil__Paper_.pdf
- [full] MSRB 2026: effective spreads of municipal ETFs 2023 to 2025; about one cent for MUB and VTEB, 3 to 8.5 cents a share on average for all: https://www.msrb.org/sites/default/files/2026-03/MSRB-Trading-Volume-and-Transaction-Costs-for-Municipal-Bond-ETFs.pdf
- [full] T. Rowe Price High Yield Fund prospectus of 1 August 2024: no purchase for 30 calendar days after a sale from the same account; trades of 5,000 dollars or less exempt when held direct; orders priced at the 4 pm value: https://www.sec.gov/Archives/edgar/data/754915/000174177324003347/c497.htm
- [full] T. Rowe Price Floating Rate Fund summary prospectus of 1 August 2026: no redemption fee listed, Investor class cost 0.77%, minimum 2,500 dollars, dividends declared daily and paid monthly: https://www.sec.gov/Archives/edgar/data/0001520245/000199937126016159/fri-497k_080126.htm
- [full] Fidelity Income Fund prospectus, SEC filing 2023 (first half of the document): a round trip is a sale within 30 days of purchase; two in 90 days in one fund block purchases for 85 days: https://www.sec.gov/Archives/edgar/data/751199/000075119923000224/filing6983.htm
- [full] K&L Gates, September 2024: SEC did not adopt swing pricing or a hard close; both stayed on the agenda for spring 2025: https://www.klgates.com/thought-leadership/Checked-SwingSEC-Does-Not-Adopt-Swing-Pricing-or-a-Hard-Close-for-Now-but-Only-Provides-Liquidity-Guidance-and-Amendments-to-Forms-N-Port-and-N-Cen-9-11-2024
- [full] Systematic Investor blog 2014: junk bond series held above its 20-day average, 1996 to 2014, no costs: https://systematicinvestor.github.io/High-Yield-Bond-Timing
- [full] Counterpoint, a fund sponsor, 2020: 200-day average rule on the high-yield municipal fund category; no figures in the text: https://counterpointfunds.com/can-you-time-risky-muni-bonds/
- [full] FRED page of the ICE BofA US High Yield total return index: from April 2026 only three years of observations are served: https://fred.stlouisfed.org/series/BAMLHYH0A0HYM2TRIV/
- [full] SEC investment company series and class files, one CSV a year 2010 to 2026, with fund names and tickers: https://www.sec.gov/open/datasets-investment_company
- [full] Yahoo daily fund values, coverage and dividend probe in this run on 47 symbols; no conditional return was read: https://query1.finance.yahoo.com/v8/finance/chart/FFRHX
- [full] State Street official daily net asset value files for SRLN, JNK, SJNK and HYMB, unrounded, to 28 December 2026; probed in this run: https://www.ssga.com/library-content/products/fund-data/etfs/us/navhist-us-en-srln.xlsx
- [full] Fidelity broker page: short-term trading fee on other sponsors' no-fee funds held under 60 days; not on Fidelity funds: https://www.fidelity.com/mutual-funds/all-mutual-funds/fees
- [abstract] Zitzewitz 2002, later in the Journal of Law, Economics and Organization: 10% to 25% a year in small-cap, junk and convertible bond funds from stale values, 35% to 70% in international funds: https://econpapers.repec.org/RePEc:ecl:stabus:1749
- [abstract] Cici, Gibson and Merrick, later in the Journal of Financial Economics 2011: month-end marks of the same bond differ between funds; patterns fit return smoothing: https://ideas.repec.org/p/zbw/cfrwps/1020.html
- [abstract] Atanasov, Merrick and Schuster, Management Science 2023: odd-lot mismarking in structured product funds; about a quarter of funds show smoothing: https://ideas.repec.org/a/inm/ormnsc/v69y2023i2p1275-1300.html
- [abstract] CXO Advisory 2010, public part only: PRHYX September 1990 to July 2010; six-month past return explains about 2% of the next month; timing about equal to buy and hold: https://www.cxoadvisory.com/momentum-investing/momentum-timing-of-junk-bond-fund
- [abstract] Greene and Hodges, Journal of Financial Economics 2002: dilution of 0.48% a year in international funds, none in domestic equity funds on the whole: https://ideas.repec.org/a/eee/jfinec/v65y2002i1p131-158.html
- [snippet] Hao, Kim, Sul and Wang: bond ETF returns predict their own net asset value and same-style bond fund returns at a monthly horizon; the page refused: https://papers.ssrn.com/author=3570309
- [snippet] Fulkerson, Jordan and Riley, Journal of Fixed Income 2014: cheap minus rich bond ETFs by premium earned 0.96% a month in 2007 to 2011: https://econbiz.de/Record/predictability-in-bond-etf-returns-fulkerson-jon/10010388890
- [snippet] Allen and Gottesman: loan returns follow lagged equity returns; the server answered 503: https://archive.nyu.edu/bitstream/2451/26524/2/FIN-04-017.pdf
- [snippet] Marlowe 2020: MUB price against value, usually within 10 bp, hit -577 bp on 18 March 2020: https://www.brookings.edu/wp-content/uploads/2020/07/Marlowe.pdf
- [snippet] SEC Rule 2a-5 release: evaluated prices and matrix prices are fair values, not readily available quotations: https://www.govinfo.gov/content/pkg/FR-2021-01-06/html/2020-26971.htm
- [not opened] BIS Bulletin 6 on bond ETFs in 2020: the server returned a script page: https://www.bis.org/publ/bisbull06.pdf
- [not opened] Advisor Perspectives summary of Choi, Kronlund and Oh: refused with 403: https://www.advisorperspectives.com/articles/2022/09/25/stale-pricing-and-the-risk-to-bond-fund-investors
- [not opened] Vanguard high-yield prospectus: refused with 403: https://personal1.vanguard.com/pub/Pdf/p029.pdf
- [not opened] Guggenheim frequent trading page: moved to a login: https://www.guggenheiminvestments.com/mutual-funds/frequent-trading-restrictions
