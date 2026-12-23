# Short put spreads in small accounts: the last weeks before expiry, broker closeouts, and an exit that keeps the loss inside the declared maximum (literature and rules survey)

- **Authors / kind:** survey of 33 sources: broker and exchange rules (Alpaca, FINRA, OIC, Cboe), papers (Tosi and Ziegler; Santa-Clara and Saretto; Andersen, Fusari and Todorov; Zhang), and vendor backtests marked anecdotal.
- **Links:** https://docs.alpaca.markets/us/docs/options-expiration-0-dte-faq-1 · https://docs.alpaca.markets/us/docs/index-options · https://optionmetrics.com/?p=460 · https://escholarship.org/content/qt0499w44p/qt0499w44p_noSplash_a53c67820225e4ebff79454eb60c5447.pdf · https://arxiv.org/pdf/2611.06607
- **Coverage confidence:** 0.58 (fraction of cited sources opened in full: 19 of 33; 2 at abstract level, 7 as snippets or in part, 5 not opened).
- **Date researched:** 2026-12-23. **How much was read:** the Alpaca and OIC pages in full; the cost section and Table 9 of Santa-Clara and Saretto; section 3 of Zhang; the CNDR method document. The key paper on timing, Tosi and Ziegler, was read only as an abstract and a partial summary, because SSRN refused the request.
- **Selected because:** T-568 failed on 2026-12-23. A GLD 340/335 put spread lost 437 dollars against a declared maximum of 415 when the broker closed it on expiry day. A new version must be registered before 2027-01-05.

## What it says

- **Why the loss passed the maximum.** The broker paid 5.22 to close a 5.00-wide spread. The declared maximum was width minus credit. It had no closing cost in it. Two faults kept it open. The sleeve sent one closing order at the mid on 2026-11-05, which did not fill, and then stopped checking the spread. The box was then off from mid-November to mid-December, so the 21 DTE exit was missed too. When it came back, closing orders at the mid on 2026-12-15 to 12-18 did not fill either. On 2026-12-18 at 15:50 ET the broker bought the 340 put at 5.70 and sold the 335 put at 0.48.
- **Mid orders rarely fill.** In the T-568 journal, 4 of 19 accepted opening orders and 1 of 12 accepted closing orders at the mid were filled.
- **Alpaca's expiry-day rule.** Auto-liquidation starts around 15:30 ET for stocks and equity options and 15:45 ET for broad-based ETFs. It targets strikes within about 0.5% of the price when the account cannot carry the exercise. It is best efforts and may cancel a working closing order and send a market order.
- **How spreads are treated.** Both legs in the money by more than 0.5%: exercise and assignment offset. Both out by more than 0.5%: they expire. A credit spread with both legs inside 0.5% is closed whole. With only the short leg inside 0.5% and the long leg further out, only the short leg is closed.
- **Exercise is decided after the close.** Exercise by exception covers options 0.01 or more in the money. FINRA lets holders decide until 17:30 ET on expiry day. OIC warns that a seller near the strike may not know until Monday, and then carries a stock position over the weekend.
- **Early assignment.** OIC says it generally occurs only when a put is deep in the money.
- **The cash-settled way out.** XSP is European, settles in cash at the 16:00 ET index close, and has no early exercise. Alpaca lists it for paper, and T-560 already trades it there. Alpaca says index options are generally outside the sell-out logic. It covers the S&P 500 only. Alpaca's list has no cash-settled twin for GLD, TLT or USO.
- **The premium sits late.** Tosi and Ziegler: returns from shorting out-of-the-money S&P 500 puts are concentrated in the few days before expiry, and back-month options earn almost nothing. A partial summary gives 8.7% a year with Sharpe 2.8 for the last week against 5.5% and 0.66 for the last four weeks, 1996 to August 2015, sold at the bid.
- **The danger sits there too.** The same abstract says convexity risk rises sharply near expiry. Mandel's own XSP 716/713 spread showed a buy-back mid of 2.75 on 2026-12-16 and was closed at 0.73 on 2026-12-17, as SPY's close went from 696.15 to 719.14.
- **Shocks come first.** Zhang tested SPY same-day put spreads. They paid before the bar was applied, but failed it. Losses came on the first day of a shock, and a filter on the prior day's move made results worse. A related QQQ rule fell from +5.69% of width in discovery to +0.52% in the holdout.
- **Costs grow near expiry.** Santa-Clara and Saretto, 1996-2002: a 5% out-of-the-money S&P put was quoted 13.9% of mid wide at 45 days and 3.7% at 180 days. Holding to expiry pays only half of the round trip.
- **Vendor backtests (anecdotal).** Option Alpha: Sharpe 0.77 with a 50% target, 25% stop and 15 DTE exit, against 0.62 held to expiry, commissions excluded. tastylive: a 21 DTE exit cuts the largest losses by almost half, on undefined-risk trades, with no method stated.
- **What the archive can price.** Count made on 2026-12-23 without any P&L. Of 369 weekly SPY 5%/10% entries, both strikes are bracketed by listed strikes at 12-17 DTE for 354, at 18-24 DTE for 8, and inside 8 days to expiry for none. Median one-way quoted cost at entry is 1.6% of the mid credit. Median credit is 6.4% of width. The verifier's recount, one entry a week nearest 30 days, gives 401 entries, 380 bracketed and 19 with both strikes listed exactly. The strikes around a missing one are about 2% of spot apart, so the exit price is known only within a band. A bid-side credit floor of 10% of width would accept about 21% of the 5%-wide entries and 34% of the 2%-wide ones.

## Evidence quality

**Rating: mixed.** The broker and FINRA rules are primary documents. The cost evidence is a careful paper on an old sample. The central timing paper was not opened in full, is a working paper, and ends in 2015. Exit rules for defined-risk spreads rest on vendor pages without stated fills. No peer-reviewed test of exit day for one-lot put spreads was found.

## What Mandel adopts

- **put-spread-exit-control-weekly-forward:** the successor to T-568, on GLD, USO and XSP. Exit at 21 DTE with a same-day price ladder at 11:00, 14:00 and 15:30 ET, repeated every session until the broker shows no legs. A second host that can only close. A closing allowance of 10% of width. Entry climbs from the mid to the quoted credit, since mid orders alone would take more than a year to reach 60 spreads. TLT is left out: its mid credits were 0.07 to 0.21 on a 2-point width. The read is at 60 ended spreads, at least 20 weeks with no skips. The profit leg waits for 156 and will most likely be inconclusive.
- **cboe-short-vol-premium-by-days-to-roll:** needs no new data. It shows whether the last two weeks carry the premium. Since 2015-09 the PUT index earned only about 0.2 bp a day beyond its beta, so there is little to divide.
- **spy-put-spread-exit-14dte-convexity-bounds:** needs no new data. The archive can price a two-week exit within a band. It cannot price 21 DTE or expiry week.
- **gld-tlt-uso-put-spread-exit-bars-2024:** needs a one-time fetch with the existing key, and a coverage count first.
- **xsp-vs-spy-spread-close-above-width:** needs forward quotes in expiry week. It informs the fallback only.

Dropped by the verifier: the width and credit floor test (entry quotes already answer it), the breach-close test (its model decides the answer), the broker closeout cost from trade prints (prints carry no quotes), the paper fill selection test (too few fills), and the early assignment count (now one line inside the two-week exit test; near T-191).

## What Mandel holds loosely or rejects

- "Exit at 21 DTE is better." It trims the tail. It may also give up most of the premium. The successor uses it for safety, and says so.
- Selling only the last week. Guide test 6.2 (10-day 2%/4% spread) failed at t 0.87. The weekly put-write index trailed the monthly one, 5.6% against 6.6% a year over 2006-2015, before costs.
- A mid order as a closing plan. Alpaca paper fills an order only when it is marketable. The page does not describe multi-leg matching.
- A resting GTC order as the full fallback. GTC on multi-leg orders is not confirmed, and a profit target does nothing for a losing spread.
- Paper P&L as proof. Paper ignores size at the quote and regulatory fees, and the page is silent on options.
- Adding to or rolling a losing spread. T-155 failed, and the house rule forbids it.
- Fees as settled fact. Alpaca's fee schedule was not opened. OCC's 0.025 and the Cboe XSP rates come from search results or a fee table that may change.

## Design implications

- Write the declared maximum at entry as width minus credit plus a closing allowance plus fees. Size on that number.
- Give each option sleeve its own account. Alpaca refused two GLD openings in November because a new leg matched a held one.
- Never hold an American spread into expiry week. If one is stuck there, cross the spread before 15:00 ET on the day before expiry. Do not leave it to the broker's closeout.
- Cross on the exit day itself. The rule in force since 2026-12-22 pays the quoted cost only at 5 days or fewer.
- Put the fallback on a second host with a heartbeat check. It may close and never open. The journal shows no spread check from 2026-11-17 to 2026-12-14, so a fallback on the same box is no fallback. The plan must survive an outage of weeks.
- Judge safety and profit apart. Sixty clean exits bound the breach rate near 5%. They say little about the mean.
- Use a credit floor: bid-side credit of at least 10% of width and one-way quoted cost of at most 10% of the mid credit. For one-lot SPY or XSP spreads this means narrower than 5%/10%, since the median 5%/10% credit is only 6.4% of width. Even at 2% of spot the floor skips about two weeks in three.
- Use XSP where the index is the S&P 500. Keep GLD, TLT and USO small and out of expiry week.
- Store quote, limit and fill together. The free feed is not OPRA.

## Sources used

- Alpaca expiration and 0DTE FAQ: opening cutoffs 15:15 / 15:30 ET, auto-liquidation from about 15:30 ET (stocks, equity options) or 15:45 ET (broad-based ETFs), the 0.5% zone, spread treatment, index options outside the sell-out logic (full): https://docs.alpaca.markets/us/docs/options-expiration-0-dte-faq-1
- Alpaca index options: XSP is PM-settled, European, cash-settled at the 16:00 ET index close; same-expiry multi-leg allowed; XSP exchange fee 0.00 below 10 contracts; Day and GTC listed (full): https://docs.alpaca.markets/us/docs/index-options
- Alpaca paper fills: orders fill only when marketable, at NBBO, with no check of size and no regulatory fees; the page does not mention options or assignment (full): https://docs.alpaca.markets/us/docs/paper-trading
- Alpaca multi-leg orders: every example is a day limit order; GTC for multi-leg is not confirmed (full): https://docs.alpaca.markets/us/docs/options-level-3-trading
- OIC bull put spread: maximum loss, early assignment when deep in the money, unknown assignment until the Monday after expiry (full): https://www.optionseducation.org/strategies/all-strategies/bull-put-spread-credit-put-spread
- OIC on exercise by exception: 0.01 in the money for equity and index options, in customer accounts too (full): https://www.optionseducation.org/referencelibrary/faq/options-exercise
- FINRA Rule 2360(b)(23): holders decide until 17:30 ET on the expiry day; random or first-in-first-out allocation of assignments (paragraph (b)(23) read, the end of the page was not) (snippet): https://www.finra.org/rules-guidance/rulebooks/finra-rules/2360
- tastylive, anecdotal: a 21 DTE exit cuts the largest losses by almost 50% on undefined-risk SPY trades; no trade count or method stated (full): https://www.tastylive.com/news-insights/Options-Trading-How-to-Cut-Your-Losses-in-Half
- Tosi and Ziegler, The Timing of Option Returns (2017): short OTM S&P 500 put returns are concentrated in the few days before expiry; back-month options earn almost nothing (abstract): https://optionmetrics.com/?p=460
- CXO summary of Tosi and Ziegler: January 1996 to August 2015, opened at the bid and closed at the ask; 8.7% a year, Sharpe 2.8 (one week) against 5.5%, 0.66 (four weeks); rest paywalled (snippet): https://www.cxoadvisory.com/short-selling/when-to-sell-equity-index-put-options/
- the paper itself (SSRN answered 403) (not opened): https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2909163
- Andersen, Fusari, Todorov, Short-Term Market Risks Implied by Weekly Options (abstract): https://www.kellogg.northwestern.edu/faculty/todorov/htm/papers/wo.pdf
- CNDR methodology: short 20-delta, long 5-delta SPX options, third-Friday roll, marked daily at the bid-ask midpoint before 16:00 ET, settled at the opening quotation, bills equal ten times the maximum loss (full): https://cdn.cboe.com/api/global/us_indices/governance/CNDR_Methodology.pdf
- Option Alpha vendor backtest, anecdotal: hold to expiry Sharpe 0.62 against 0.77 with 50% target, 25% stop and 15 DTE exit (10% allocation, 5 years, commissions excluded, fills not described) (full): https://optionalpha.com/blog/spy-put-credit-spread-backtest
- tastylive, anecdotal: 30/10-delta SPY put spreads at 15, 45, 75 DTE, average P&L rises with duration; fills not stated (full): https://www.tastylive.com/news-insights/backtesting-duration-in-credit-spreads
- Santa-Clara and Saretto, 2004 working paper of the 2009 Journal of Financial Markets article: full text opened, abstract, cost section and Table 9 read (5% OTM put quoted spread 13.9% of mid at 45 days against 3.7% at 180 days, 1996-2002) (full): https://escholarship.org/content/qt0499w44p/qt0499w44p_noSplash_a53c67820225e4ebff79454eb60c5447.pdf
- personal blog, anecdotal: SPY put spreads at mids, no costs, held to expiry; the author says fills would eat the 0-7 DTE number (full): https://dev.to/tomasz_dobrowolski_35d32c/i-priced-18-million-spy-put-spreads-across-8-years-every-bucket-was-ev-every-year-made-money-4i3k
- CXO summary of Muravyev and Pearson: timed option trades pay 1.3 cents effective against 8.1 cents quoted (37 stocks, 2 ETFs, 2003-2006) (snippet): https://www.cxoadvisory.com/equity-options/timing-option-trades-to-suppress-trading-frictions/
- Zhang, Hard to Fool (arXiv preprint): full text opened, section 3 read. SPY 0DTE put credit spreads pay, are not promoted, and lose on the first day of a shock; QQQ rule fell from +5.69% to +0.52% of width in the holdout (full): https://arxiv.org/pdf/2611.06607
- tastylive rules for short verticals, anecdotal: 50% target, review at 21 DTE (full): https://www.tastylive.com/news-insights/managing-short-vertical-spreads
- Alpaca historical option data from February 2024; the free indicative feed's quotes are not OPRA quotes (full): https://docs.alpaca.markets/us/docs/historical-option-data
- Cboe XSP page: multiplier 100, expiring series stop at 15:00 Chicago time (snapshot of June 13, 2025; several values did not load) (full): https://cboe.com/tradable-products/sp-500/xsp-options/specifications
- Barraclough and Whaley (2012), summary in search results: puts on stocks are often not exercised when they should be (snippet): https://blogs.owen.vanderbilt.edu/vanderbiltbusiness/wp-json/wp/v2/posts/3611
- Alpaca options overview: ITM by 0.01 is exercised, otherwise sold within 1 hour before expiry; paper activities sync at the start of the next day (full): https://docs.alpaca.markets/us/docs/options-trading
- Alpaca support on automatic exercise (full): https://alpaca.markets/support/what-is-automatic-exercise
- Alpaca: XSP is in the paper launch list (full): https://alpaca.markets/blog/alpaca-introduces-index-options-paper-trading/
- CXO: weekly put-write index 5.6% a year against 6.6% monthly, February 2006 to December 2015, before costs (snippet): https://www.cxoadvisory.com/equity-options/performance-of-cboe-putwrite-indexes
- OCC clearing fee 0.025 a contract, from search results (snippet): https://www.theocc.com/membership/schedule-of-fees/
- Cboe 2026 filing on XSP customer fees, from search results (snippet): https://cdn.cboe.com/resources/regulation/rule_filings/approved/2026/SR-CBOE-2026-065.pdf
- paper on American put returns (503) (not opened): https://livrepository.liverpool.ac.uk/3173543/1/AcceptedVersion.pdf
- Schwab on credit spread assignment (refused) (not opened): https://www.schwab.com/learn/story/money-due-handling-credit-spread-assignment
- E*TRADE on assignment risk (503) (not opened): https://us.etrade.com/knowledge/library/options/understanding-assignment-risk
- IBKR on pin risk (403) (not opened): https://www.interactivebrokers.com/campus/traders-insight/securities/options/understanding-special-exercises-and-pin-risk/
