# Country funds: does the fund give back the US session once its home market opens? (web sweep, countryfunds)

- **Authors / kind:** literature and data survey that extends T-332, T-549 and DT-32. Lead paper: Levy and Lieberman (Journal of Banking and Finance 2013, read as the 2012 paper). Around it: Hughen and Mathew; Ou; Pandey and Joshi; two Quantpedia audits of December 2026; Kansoy; Filippou, Gozluklu and Rozental; Engle and Sarkar. Market facts: iShares fund pages. Data: a coverage and quality probe of Yahoo bars.
- **Links:** https://econ.biu.ac.il/sites/econ/files/shared/riedp_1-13.pdf · https://arxiv.org/pdf/2306.12434 · https://quantpedia.com/buy-the-panic-skip-the-euphoria-the-internal-bar-strength-effect-thirteen-years-later-2013-2026/ · https://ideas.repec.org/a/eee/finana/v18y2009i1-2p40-49.html
- **Coverage confidence:** 0.33 (11 of 33 cited sources opened in full, counting the eight iShares pages as one and the Yahoo probe as one; 8 at abstract level or in part, 9 from search extracts or one passage, 5 not opened). The verifier added four sources, one of them the closest earlier test.
- **Date researched:** 2026-12-28. **How much was read:** Levy and Lieberman and Pandey and Joshi with all tables; the Quantpedia, New York Fed, MDPI, iShares and French pages through a page reader. Kansoy, Filippou, Engle and Sarkar and the Cape Town thesis were opened but read only in part. Jares and Lavin, Tse and Martinez and two papers on foreign openings were not opened. The etf.com closure list refused and was left alone. No conditional return was computed in this run.
- **Selected because:** the supported reversal rules all live in US index funds. A fund on Tokyo shares trades in New York while its home market is shut. That gives a reason for an overshoot, a clock for its end and a clean control group.

## What it says

### The overshoot claim

- **The lead paper.** 17 iShares funds, 15-minute bars, 2000 to 2010. During the US session the S&P moves Asia funds by 0.89 for each 1.00. Europe funds move 0.20 while Europe trades and 0.81 after it closes. Asia funds have no such break at 11:30.
- **The comparison.** Open to close, Asia funds move 0.92 for each 1.00 of the S&P. Their home indices move 0.49 the next day. For Europe the two figures are 0.92 and 0.38. The authors call the difference overreaction.
- **The correction.** About 58% of the lagged premium is undone at the next US open in Asia funds, and almost none later in the day.
- **An older paper agrees.** Hughen and Mathew (abstract) say funds overreact to the US market and underreact to their own basket. Their rule pays only if a round trip costs less than about 0.71% in ETFs.
- **The closest earlier test, found by the verifier.** Ma (McMaster thesis 2015, first chapter; a version appeared in Emerging Markets Finance and Trade in 2018) uses seven Asian funds, 2005 to 2013. The fund's close-to-open return has a slope of -0.07 to -0.21 on the S&P's return of the day before. The seven slopes average -0.14 by our arithmetic. Canada (+0.08) and Mexico (+0.01) show no give-back: this is the open-market placebo, already run once.
- **Its trading rule.** Sell or buy half the position at the close after a large S&P move, and undo it at the next open. After a 0.05% round trip it adds 0.19% (Malaysia) to 0.86% (China) a month. Most funds peak in 2008 or 2009. There is no SPY hedge, and nothing after 2013.
- **A newer one disagrees.** Ou (abstract) studies six Asia Pacific funds from 2006 to 2020. The author reads the move as expectations about the home market, not as overreaction, but also sees a price correction in daytime trading.

### Why the headline number is too big

These three points are this file's own inference, not the papers'.

- The home beta of 0.49 uses the full S&P day. Part of that day came before the US open, and Asia had already traded on it. So 0.49 is too low as a measure of what the US session is worth.
- A naive reading says 0.40 or more of each US session comes back. The paper's own open equation says less. The fund takes 0.77 of the new home value and gives back 0.58 of the premium. If the home market delivers 0.53 of the premium, the fund loses 0.18 of it, or about 16 bp for a 1% US session.
- If the home market delivers 0.76 of the premium, the loss is zero. The whole claim rests on that one ratio.

### Two ideas that must stay apart

- **The stale value.** The published net asset value uses home prices. A US move predicts its next change. Nobody can trade at a stale value in a listed fund. Open-end funds once sold shares at it, and that profit came from the other holders.
- **The overshoot.** The fund price itself goes too far. Only this can be traded.
- **The official value has changed.** On 24 December 2026 the iShares page for EWT showed two values, 75.1352 and a non-fair-valued 74.88. The stated premium of 0.43 fits the first. A study that uses the published premium today does not measure what the 2013 paper measured.

### The fund move carries news

- Kansoy: around FOMC statements, a 1 point move in a country fund goes with a 0.197 point gap in the home index where the home market is closed, and 0.010 where it is open. The fund knows something. The author puts the low 0.197 down to noise in the fund return.
- Filippou and co-authors: weekly order imbalance in country funds predicts higher home index returns, 2006 to 2018. That is news, not pure noise.

### Range position in country funds

- Pandey and Joshi, 15 funds, 2009 to 2019. Their best ten baskets score Sharpe ratios of 2.7 to 3.7 from close to close. The same baskets score -0.27 to 0.36 from open to open. So the gain sits in the hours just after the New York close, when Asia trades. A bad closing print would look the same.
- Quantpedia froze the 2013 rule on 15 funds. The long side fell from 18.19% to 5.05% a year. The short side fell from 14.36% to 1.77%, with a loss of 20.88% from peak. No costs and no US hedge.
- These numbers have now been read. The unhedged rule after 2013 is no longer fresh data.

### Decay

- The New York Fed says the overnight drift in S&P futures was near zero in 2021 to 2025. The spread of closing imbalances fell from 6.5% to 2.9%. If country funds overshoot because of closing flow, the effect should have shrunk too.
- Ma's test ends in 2013 and has no US hedge. No test after 2013 and no hedged test was found. That is the gap this lane fills.

### The data

- **A list without survivors' bias.** The Federal Register names seventeen countries for the first series, trading since 18 March 1996. All seventeen funds still answer on Yahoo from that date. This launch cohort has no dead members. EWT, EWY and EWZ came in 2000 and also survive.
- **Dead funds.** ERUS, RSX, HEWG, PGAL and EGPT return nothing on Yahoo. No free dated closure list could be opened.
- **Old opens are bad.** Before 2010 the open equals the prior close on 9% to 16% of days in the five oldest Asia funds. Since 2010 it is 2% to 5%. Tests are judged from 2010.
- **Home index opens.** Yahoo's ^AXJO open equals the prior close on 64% of days since 2010, and ^STI on 16%. Do not use them.
- **Power.** Since 2010 the seven Asia funds together have an overnight standard deviation of 91 bp, and 54 bp after a SPY hedge (beta 1.06). SPY's session has 81 bp. A slope has a standard error near 0.01 before clustering. This test can settle the question.
- **Home holidays.** Between 188 and 393 New York nights per fund since mid-2000 have no home session in the index bars. That is an upper bound, since some bars are missing.

### What a small account can trade

| Fund | 30-day median spread | Median daily value traded |
|---|---|---|
| EWJ | 0.01% | $479 million |
| EWT | 0.01% | $497 million |
| EWY | 0.01% | $2,538 million |
| EWA | 0.04% | $79 million |
| EWH | 0.05% | $74 million |
| EWS | 0.04% | $29 million |
| EWM | 0.04% | $6.5 million |
| THD | 0.15% | $4.0 million |

- Spreads are from iShares on 24 December 2026, values from the last 250 Yahoo bars. Spreads are median quotes over the day. The opening auction is probably worse, and Lachance finds wider overnight spreads flatter ETF overnight returns.
- EWJ, EWT and EWY are cheap. EWA, EWH and EWS can bear a 0.75% US move but not a daily rule. EWM and THD are for study only.

## Evidence quality

**Rating: mixed.** One peer-reviewed intraday study and one older one support an overshoot on data to 2010 or before, and a thesis chapter supports it to 2013 with an open-market placebo. A later abstract disputes the reading. The range-position evidence is a short student paper with chosen baskets and two vendor articles, all without spreads. No source opened here tests a US-hedged reversal after costs, or any reversal of this kind after 2013. A review of 120 country anomalies (Zaremba and Andreu, 1996 to 2017) finds that trading costs remove most of them.

## What Mandel adopts

Eight of eleven proposals survive, all with a changed test.

- **asia-funds-overnight-giveback-after-us-session:** the main test. Hedged close-to-open return on SPY's session, seven Asia funds, Canada and Mexico as the open-market placebo. Judged on 2014 to 2026 only, since 2005 to 2013 has been published. Prior 0.28.
- **ibs-country-funds-spy-hedged-closed-vs-open-home:** T-332's signal with the US part removed. Judged on 2020 to 2026, since the closed-against-open pattern to 2019 is already in Pandey and Joshi's table. Prior 0.17.
- **country-fund-giveback-done-by-new-york-open:** the exit clock. It runs only if the main test passes. Prior 0.30.
- **country-fund-giveback-needs-a-home-session:** the natural experiment, from 2010 and only after a pass. Prior 0.15.
- **country-fund-close-gap-to-trailing-home-pass-through:** only the excess over each home market's own pass-through should reverse. The currency step was removed because daily currency bars do not match the New York session. Prior 0.13.
- **europe-funds-giveback-only-after-1130-move:** the same fund before and after the European close. Asia funds are the control. Prior 0.15.
- **ewj-close-gap-to-cme-nikkei-reverts-by-open:** the futures as a reference price for the fund. Clocks changed to 10:00 and 16:00, because Yahoo's futures bars start on the hour and its fund bars on the half hour. Prior 0.07.
- **asia-funds-us-session-fade-forward-paper:** the one frozen paper rule. It reads the signal at 15:45, since Alpaca rejects closing-auction orders after 15:50. It starts only if the main test passes. Prior 0.12.

Dropped by the verifier:

- **country-fund-minmax-ibs-after-costs-post-2020:** a pure price rule with two legs traded every day. T-319 and the other cross-sectional rules on country funds failed on costs.
- **country-twin-funds-close-gap-next-day:** T-895 found no gap between twin funds in metals, a stale close fakes the result, and the spread of the small fund was never measured.
- **premium-predicts-nav-not-fund-price:** its fund half is the main test and its home half is long known. The home slope is now a reported line of the main test.

## What Mandel holds loosely or rejects

- **An effect of 40 bp per 1% US move is not believed.** At that size it would beat costs many times over in funds that trade hundreds of millions a day. If a test shows it, look first for a date error or a shared closing print.
- Unhedged country fund reversal is not proposed. It is T-332 with extra noise.
- The published premium as a signal is rejected. Its definition changed and its history cannot be checked for free.
- Triple-leveraged Korea fund (KORU) rebalancing as a cause of late moves in EWY is not proposed. The fund's page refused, so its assets are unknown, and T-985 failed on US funds.
- Currency-hedged pairs are left out. T-863 tried the currency split and was not supported.
- Weekly and monthly country rotation is left out. T-319 and T-471 failed.
- Klibanoff, Lamont and Wizman (abstract) find closed-end country funds underreact to home values. That is a different market with no redemption.

## Design implications

- Use SPY's session as the signal in the main test. The fund's own close must not appear on both sides.
- Hedge every return with SPY over the same night. Report the unhedged number only for comparison.
- Always run the open-market placebo: Canada, Mexico and Brazil trade while New York does.
- Count dates, not fund-days. Seven Asia funds on one night are close to one bet.
- Judge the main test from 2014. Show 2010 to 2013 as a replication of the thesis, not as evidence.
- US funds began to trade overnight more widely in December 2026 (T-1062, T-1063). Report nights from then on apart: the home market is no longer open while the fund is shut.
- Order of work: the main test and the range test first, as one family with Holm. The clock and holiday tests explain a pass; they cannot rescue a failure.
- The forward paper rule starts only after the main test passes. If the main test fails, the arm is never opened.
- 120 forward dates take about two years. They can find an effect of about 20 bp per date and not one of 5 bp. A slope of -0.10 on a 1% session is worth 10 bp before costs, so the rule runs to 250 dates.

## Sources used

- [full] Levy and Lieberman, Journal of Banking and Finance 2013, read as the March 2012 paper with all tables. 17 iShares country funds, 15-minute data, 2000-2010: https://econ.biu.ac.il/sites/econ/files/shared/riedp_1-13.pdf
- [full] Ma 2015, McMaster thesis, first chapter with its tables (rest of the thesis not read): seven Asian country funds against seven American funds, 2005-2013: https://macsphere.mcmaster.ca/bitstream/11375/18108/2/Ma_Zhe_201509_PhD.pdf
- [abstract] Ma, Ho, Yang and Chu 2018, Emerging Markets Finance and Trade: the journal version; the page gives no sample or costs: https://ideas.repec.org/a/mes/emfitr/v54y2018i11p2455-2471.html
- [snippet] Zaremba and Andreu 2018: 120 anomalies in 42 country indices 1996-2017, trading costs remove most: https://zaguan.unizar.es/record/130945/files/texto_completo.pdf
- [full] Alpaca order rules: closing-auction orders are rejected after 15:50 and opening-auction orders after 09:28: https://docs.alpaca.markets/docs/orders-at-alpaca
- [abstract] Hughen and Mathew 2009: ETFs and closed-end funds underreact to their portfolios and overreact to the US market; a simple rule profits if round-trip cost is below about 0.71% for ETFs: https://ideas.repec.org/a/eee/finana/v18y2009i1-2p40-49.html
- [abstract] Ou: six Asia Pacific country ETFs 2006-2020; concludes expectations rather than overreaction, with a price correction in daytime trading: https://nisc.com/products/abstracts/36915/price-discovery-or-overreaction-a-study-on-the-reaction-of-asia-pacific-country-etfs-to-the-us-stock-market
- [full] Pandey and Joshi 2023: range position (IBS) on 15 country and regional ETFs 2009-2019; close-to-close against open-to-open: https://arxiv.org/pdf/2306.12434
- [full] Quantpedia, December 2026: IBS rules frozen at 2013 on 15 funds, mostly country funds, no costs: https://quantpedia.com/buy-the-panic-skip-the-euphoria-the-internal-bar-strength-effect-thirteen-years-later-2013-2026/
- [full] Quantpedia follow-up: weekday, month slot and trend splits after 2013, no costs: https://quantpedia.com/the-internal-bar-strength-effect-revisited-ii-calendar-and-trend-robustness-of-the-ibs-after-2013
- [abstract] Kansoy, Oxford working paper, December 2025: country ETF moves at FOMC predict the home index gap only where the home market is closed: https://ora.ox.ac.uk/objects/uuid:ff7cb246-7307-4650-88fb-cc40a229622a/files/sbk128d32q
- [abstract] Filippou, Gozluklu and Rozental 2021: weekly country ETF order imbalance predicts higher home index returns: https://www.aeaweb.org/conference/2022/preliminary/paper/HBBydZy8
- [abstract] Engle and Sarkar 2006: premiums of 16 international ETFs to September 2000, spreads and premium size: https://web-static.stern.nyu.edu/rengle/jod.2006.635418.pdf
- [full] Journal of Risk and Financial Management 2020: 56 iShares funds 2010-2019; overnight and intraday returns, premium persistence: https://www.mdpi.com/1911-8074/13/8/169
- [full] New York Fed, July 2026: overnight drift in S&P futures near zero in 2021-2025; closing imbalance dispersion fell from 6.5% to 2.9%: https://libertystreeteconomics.newyorkfed.org/2026/07/the-disappearing-overnight-drift/
- [abstract] Lachance 2021: order imbalances and wider overnight spreads inflate ETF overnight returns by over 6% a year on average: https://ideas.repec.org/a/eee/finmar/v52y2021ics138641812030032x.html
- [abstract] Valle, Cape Town thesis 2015: literature review and intraday volatility of country funds by overlap of hours: https://open.uct.ac.za/server/api/core/bitstreams/760e6492-14d7-4b60-a3cb-f61df36845a5/content
- [snippet] Rapach, Strauss and Zhou 2013: lagged US returns predict other markets, monthly data: https://econpapers.repec.org/RePEc:bla:jfinan:v:68:y:2013:i:4:p:1633-1662
- [snippet] Petajisto 2017: price of a fund against its peer group, 2007-2014; band about 100 bp after the stale-price correction: https://rpc.cfainstitute.org/research/financial-analysts-journal/2017/inefficiencies-in-the-pricing-of-exchange-traded-funds
- [snippet] Zitzewitz: stale prices in open-end funds dealt at NAV; the profit belonged to those who could trade at NAV: https://ideas.repec.org/p/ecl/stabus/1749.html
- [snippet] Brown, Davies and Ringgenberg 2021: fund flows as non-fundamental demand that later reverses: https://ideas.repec.org/a/oup/revfin/v25y2021i4p937-972..html
- [snippet] Klibanoff, Lamont and Wizman: closed-end country fund prices underreact to home values in ordinary weeks: https://www.nber.org/papers/w5588
- [snippet] Federal Register 1996: the seventeen countries of the first series of country funds: https://www.govinfo.gov/content/pkg/FR-1996-02-12/html/96-3045.htm
- [snippet] Federal Register 1999: the seventeen series have traded on the Amex since March 18, 1996: https://www.govinfo.gov/content/pkg/FR-1999-04-29/html/99-10760.htm
- [full] iShares fund pages for EWJ, EWY, EWT, EWA, EWH, EWS, EWM and THD: 30-day median spread, volume, price, two NAV figures, 24 December 2026: https://www.ishares.com/us/products/239665/ishares-msci-japan-etf
- [full] Yahoo daily chart data: coverage, quality and volatility probe in this run; no conditional return was read: https://query1.finance.yahoo.com/v8/finance/chart/EWJ
- [full] Kenneth French library: daily factor files for Japan, Asia Pacific ex Japan, Europe and developed markets: https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html
- [snippet] CME on dollar Nikkei futures hours, 18:00 to 17:00 New York time, Sunday to Friday: https://www.cmegroup.com/articles/2024/equity-trading-opportunities-in-nikkei-225-futures-at-cme-group.html
- [not opened] Jares and Lavin 2004: Japan and Hong Kong ETFs, discounts and trading strategies: https://doi.org/10.1023/B:FINA.0000008665.55707.ab
- [not opened] Tse and Martinez 2007: price discovery in international iShares: https://doi.org/10.1016/j.gfj.2007.02.001
- [not opened] Cross-market overnight momentum: last US half hour and the next first half hour abroad: https://research-repository.griffith.edu.au/items/77d29c70-c6f9-426e-a28a-fca4c540dedd
- [not opened] Nikkei and TOPIX futures: overnight return against the next day session: https://acfr.aut.ac.nz/__data/assets/pdf_file/0009/291654/Intraday_Overreaction_Extended_session_201907Blind.pdf
- [not opened] etf.com closure list, needed for dead funds: https://www.etf.com/tools/etf-closures?nopaging=1
