# Closed-end funds: discounts to net asset value, year-end tax selling and the January rebound (web sweep, closedend)

- **Authors / kind:** literature and data survey of a market with one blocked theory (T-380). Lead papers: Starks, Yong and Zheng (Journal of Finance 2006, read as the 2002 draft); Carrion and Zhang (Journal of Financial Research 2024, read as the 2021 draft). Around them: Lee, Shleifer and Thaler; Pontiff; Berk and Stanton; Cherkes, Sagi and Stanton; Flynn; Bradley, Brav, Goldstein and Jiang. Market facts: the CEFMX index fact sheet and a First Trust quarterly note. Data: a coverage probe of Yahoo's NAV symbols.
- **Links:** https://bondcasebriefs.com/wp-content/uploads/2021/08/SSRN-id3907044.pdf · https://www.bus.umich.edu/pdf/mitsui/workshopdocs/ZhengJanuaryEffect.pdf · https://index-docs.vettafi.com/Factsheets/CEFMX%20Factsheet.pdf · https://www.vassar.edu/sites/default/files/2021-07/economics-VCEWP69.pdf
- **Coverage confidence:** 0.26 (8 of 31 cited sources opened in full, counting the Yahoo data probe; 14 at abstract or introduction level, 7 from search extracts, 2 not opened).
- **Date researched:** 2026-12-26. **How much was read:** both January papers with their tables (the final part of the 2002 draft was not read), the First Trust note, the CEFMX fact sheet, the main sections of the sister-index methodology and one Alpaca page through a page reader. Six papers (Flynn, Bradley, Reichert, Shao, Day, Lochstoer) were opened but only their openings, conclusions or a results section were read, so they count as abstract. NBER, SEC, ICI, SSRN, Morningstar, BlackRock's commentary and VanEck refused or looped and were left alone. Pontiff's 1995 paper and the published 2024 article were not opened.
- **Selected because:** a closed-end fund has a public daily reference price for the identical portfolio against a mostly retail crowd. That is the property of the one confirmed edge here. The seasonal claim is also about this week.

## What it says

### The January claim

- **The first study.** 168 municipal funds, 1990 to 2000. January averaged +2.21%, the other months -0.19%. The bond index did not have the seasonal. January returns were higher after heavy November and December volume, and that volume was higher after losses.
- **The replication.** Carrion and Zhang reproduce it and extend it to 2019 with 512 municipal closed-end funds. The January coefficient is 2.36 points for 1990-2000, 3.05 for 2001-2019 and 3.40 for 2007-2019. Net of the bond index it is 2.07, 2.04 and 2.12.
- **What does not fit.** December returns are not reliably negative in any period. The link from year-end volume to January return is gone in 2007-2019. The bonds have a January of their own since 2001, +0.52 points. Municipal ETFs show +0.79 raw and +0.10 net. The authors still favour tax-loss selling, now spread over more of the year.
- **An older result.** Brauer and Chang (1990) find the January seasonal in fund shares and not in their net asset values.
- **Sponsors.** BlackRock counted narrower discounts in 16 of 20 Januaries (search extract, 2019).

### This year

- 2026 is a loss year. CEFMX was down 8.3% for the year to 30 September and 12.4% in the third quarter.
- The municipal discount was 4.69% on 30 September. That is narrower than its 10-year average of 5.45%. The municipal bond index lost 6.57% in the third quarter and most of these funds are leveraged. It was 2.26% on 30 June, so the discount widened by 2.43 points in the quarter. The bonds and their leverage drove most of the loss and the discount a smaller part. The inference is that some discount had opened by the end of September, but less than usual was there to win back. (Corrected by the verifier.)
- First Trust wrote that some tax-loss selling was possible in the fourth quarter. No December figure was found.

### Discounts in general

- Lee, Shleifer and Thaler: discounts of different funds move together, with small stocks and individual mood.
- Pontiff 1996: hard-to-copy portfolios, small dividends, small size and high rates go with larger mispricing. Pontiff 1995 (extract): a 20% discount goes with 6% more expected return over twelve months.
- Berk and Stanton; Cherkes, Sagi and Stanton: a discount can be fair. It can be the price of fees against skill or liquidity. Then nobody is paid for buying it.
- Flynn: funds at 25% to 30% discounts earned 2.12% a month in excess, funds at 0% to 5% earned -0.15%. Spreads and volume rise at the extremes. His data held only funds alive in June 2001. An earlier Flynn paper with the opposite conclusion carries its author's own note that it is wrong, so it is not used.
- Patro, Piccotti and Wu (summary): 14.9% a year gross for a long-short sort, 1984 to 2011. Reichert and Timmons: simple yearly rules do not survive costs and taxes.
- Nothing was opened that tests discount reversion after costs since 2011. That is the main gap.

### Events

- **Open-ending.** Targets sat 6 to 7 points wider than peers in the years before an attempt. The gap fell to zero when it came. Extracts give a two-day gain near half the discount.
- **Tender offers.** The fund industry's trade group says the discount comes back within about a year. It has an interest in saying so.
- **Rights offerings.** 120 cases, 1988 to 1998. Funds announce them at a premium and end at a discount.
- **New funds.** They return -4.75% in six months, 8.52% below seasoned funds. Do not buy them at issue.
- **Distributions.** One draft says the change in the overhanging tax liability at distributions explains 70% of the variation in discounts in its event study. No study of cuts was found. The verifier counted 318 cuts of 10% or more, in 121 months, in Yahoo's payment records of live funds.

### The data

- **The block on T-380 is lifted for live funds.** Yahoo serves daily net asset values under X + ticker + X. The probe asked for 104 municipal tickers. 55 have both price and NAV up to 24 December 2026. Older series start in 1998 or 1999. The verifier repeated it from a dated public list, the Nasdaq Trader symbol directory, and found 64 funds with both. That list is the one to freeze.
- **How many funds per turn of year:** 28 in 1999, 41 in 2003, 52 in 2007, 54 from 2012 to 2024.
- **The stamp looks right but the NAV is slow.** On eight funds since 2015 the daily NAV change correlates 0.62 to 0.69 with MUB on the same date, 0.45 to 0.49 with MUB one day earlier and 0.12 to 0.15 with MUB one day later. Municipal NAVs are matrix-priced. MUB may be the faster reference.
- **Publication.** The NAV of day t is a value after the close. Treat it as known on day t+1. The exact hour was not confirmed on a sponsor page.
- **Survivorship is bad.** Tickers of merged funds return nothing. No free dated list of dead funds was opened. The SEC publishes yearly lists, but it refused this machine.
- **XMPT and PCEF are the way round it.** They are funds of closed-end funds and owned the ones that died. XMPT starts 2011-07-13 and PCEF 2010-02-19.
- **Alpaca** can serve prices, closing quotes and spreads of the listed shares. Its history from all exchanges is free when the query ends at least 15 minutes ago. It has no NAV.
- **Costs.** One cent on a 10 dollar fund is 10 basis points. No published spread for municipal funds was found. 10 basis points per side is an assumption to be checked by the forward record.

## Evidence quality

**Rating: mixed.** The January effect in municipal funds is one of the better replicated seasonals: two teams, 30 years, a control for the bonds. But the control is an index, not each fund's own NAV. The volume evidence for the cause has faded. Nothing after 2019 was found. The case for discount reversion after costs since 2011 rests on no source opened here.

## What Mandel adopts

- **muni-cef-january-discount-not-nav:** price return minus NAV return, January against other months, 26 turns of year (only 12 funds have a full February 1999 to January 2000 year). Seven Januaries (2020-2026) are out of every sample. Runs on free data now.
- **muni-cef-january-xmpt-vs-mub:** the same thing as one order in one ETF, 15 Januaries, no survivorship problem. Runs on free data now.
- **muni-cef-yearend-forward-record-2026:** paper only. The rule is committed by 2026-12-30. Entry is the official close of 2026-12-31 and exit that of 2027-01-29. The names are XMPT and the top ten of the CEFMX sheet of 30 September. No verdict before ten Januaries, so it is a record and not a test.
- **muni-cef-loser-january-gradient:** bigger losers must rebound more, inside the year and beyond ordinary reversion. This is the test of the cause.
- **muni-cef-long-only-discount-z-monthly:** T-380 with its data block removed, sorted on the discount z-score among peers, long only, from 2012.
- **muni-cef-nav-gap-next-session:** does yesterday's NAV lead today's price, with the fund's own last price moves held fixed. Midpoints decide, because bid-ask bounce fakes a pass.
- **pcef-january-vs-lookthrough-etfs:** the January in taxable funds, as a placebo. Shares a budget with the XMPT test.
- **muni-cef-distribution-cut-discount-drift:** what the discount does after a cut. A pass is a rule for what not to hold.
- **term-cef-terminal-discount-convergence:** long only, blocked on a dated list of term trusts.
- **cef-free-nav-stamp-and-survivorship-audit:** needs a machine that EDGAR accepts. Until it runs, every panel verdict is labelled 'survivors only'. The XMPT test does not wait for it.

## What Mandel holds loosely or rejects

- **Claims these samples cannot settle.** There are 26 turns of year with enough NAVs, 15 with XMPT and 7 after the last paper. The papers imply a spread of about 2.6 points from year to year. The standard error is then 0.67 points on 15 years and 0.98 on 7. A true effect of 2 points needs about 10 or 11 Januaries for a fair test. A true effect of 1 point needs about 42.
- So the data cannot say whether loss years pay more than gain years, whether the effect has shrunk since the 2021 draft (5 Januaries), or whether the first week or the whole month is better.
- **One good January proves nothing.** If the effect is real, a given January is positive about 78% of the time. If it is not, 50%.
- A large number of funds does not help. They all move in the same January.
- The average discount as a timer (muni-cef-aggregate-discount-times-xmpt) was dropped by the verifier: about ten episodes, and the only direct source is a sponsor's note that was not opened.
- Short legs are rejected. Borrow for small funds cannot be counted on.
- Rights offerings, new issues and ex-dividend moves are left out. The first two need a short or announcement dates. The third is a small wiggle against a wide spread.
- Preferred stock and call-date pricing were a side topic. No source was opened, so nothing is proposed.
- The discount is not free money. If it is a fair price for fees, waiting pays nothing.
- Activist campaigns are a cause of narrow discounts, not a signal a small account can time.

## Design implications

- Score the discount change, price return minus NAV return. A return on price alone is mostly a bet on bonds.
- One year is one event. Report one number per year and permute month labels inside the year.
- Freeze the fund list from a dated public document before reading any outcome. The probe list of this lane was typed from general knowledge. It is good enough for coverage and not for a verdict.
- Lag the NAV one session. Check MUB's return of the day before as a rival explanation.
- CEFMX rebalances on the last business day of December and leans toward wide discounts. That flow meets the entry close. Report the entry one session earlier.
- Total returns only. Funds pay monthly, so a price-only return is short by one payment every month.
- The two January tests, the PCEF test and the forward record are one family. Apply Holm, and count T-444, T-440 and T-783 as earlier looks at the turn of the year.
- The forward record runs whatever the history says. No order for real money follows from any of this.

## Sources used

- Starks, Yong and Zheng, November 2002 working paper of the 2006 Journal of Finance article: 168 municipal closed-end funds 1990-2000, January +2.21% against -0.19% in other months (full): https://www.bus.umich.edu/pdf/mitsui/workshopdocs/ZhengJanuaryEffect.pdf
- Carrion and Zhang, August 2021 working paper: 512 municipal closed-end funds and 93 ETFs, 1990-2019; January coefficient net of the bond index +2.04% (2001-2019) and +2.12% (2007-2019) (full): https://bondcasebriefs.com/wp-content/uploads/2021/08/SSRN-id3907044.pdf
- Published version, Journal of Financial Research 2024: the January effect in municipal closed-end funds became stronger in recent years (snippet): https://ideas.repec.org/a/bla/jfnres/v47y2024i4p1207-1227.html
- Brauer and Chang 1990: fund shares show the January seasonal, their net asset values do not (abstract): https://ideas.repec.org/a/oup/rfinst/v3y1990i2p255-80.html
- Lee, Shleifer and Thaler 1991: discounts move together with individual investor sentiment (abstract): https://ideas.repec.org/a/bla/jfinan/v46y1991i1p75-109.html
- Pontiff 1996: arbitrage costs explain a quarter of the cross-sectional variation in mispricing (abstract): https://ideas.repec.org/a/oup/qjecon/v111y1996i4p1135-1151..html
- Pontiff 1995: funds at 20% discounts have expected twelve-month returns 6% greater than nondiscounted funds (snippet): https://academicnewsletter.sufe.edu.cn/info/358172
- Berk and Stanton 2007: ability and fees can produce the main features of the discount (abstract): https://ideas.repec.org/a/bla/jfinan/v62y2007i2p529-556.html
- Cherkes, Sagi and Stanton 2009: discount as liquidity benefit against fees (abstract): https://ideas.repec.org/a/oup/rfinst/v22y2009i1p257-297.html
- Flynn 2005: 462 funds alive in June 2001, 1985-2001; excess return -0.15% a month at 0-5% discounts and 2.12% a month at 25-30% discounts; volume and spreads widen with mispricing. Introduction, data and conclusion read (abstract): https://www.vassar.edu/sites/default/files/2021-07/economics-VCEWP69.pdf
- Summary of a draft of Patro, Piccotti and Wu: 377 funds, August 1984 to December 2011, long-short quintiles, 14.9% a year gross for the plain discount sort and 18.2% for the regression sort. Rest of the page needs an email (abstract): https://www.cxoadvisory.com/mutual-hedge-funds/enhanced-exploitation-of-closed-end-fund-discounts/
- Reichert and Timmons 1998: simple yearly rules that buy discounted funds do not beat the S&P 500 after 1% costs and taxes. Introduction, results text and conclusion read (abstract): https://openjournals.libs.uga.edu/fsr/article/download/3851/3298
- Bradley, Brav, Goldstein and Jiang 2006: targets have discounts 6-7 points above peers one to three years before an open-ending attempt; the difference drops to zero when it happens. Introduction and event section read (abstract): https://rodneywhitecenter.wharton.upenn.edu/wp-content/uploads/2014/04/0623.pdf
- US funds that open-end: two-day abnormal return about one half of the pre-announcement discount (snippet): https://link.springer.com/article/10.1007/s11156-017-0634-0
- Working paper on open-ending: average abnormal return 6.6%, average discount from 11.25% to 6.22% (snippet): https://interim.business.utsa.edu/wps/fin/0049FIN-092-2008.pdf
- Fund industry trade group: after a tender offer the discount returns within a year or so to about its earlier level (snippet): https://www.ici.org/25-view-academic-literature-support-cef-activism
- Khorana, Wahal and Zenner 2002: 120 rights offerings 1988-1998; premium turns into a discount over the offering (abstract): https://ideas.repec.org/a/cup/jfinqa/v37y2002i02p177-200_00.html
- Shao and Ritter 2018: new funds return -4.75% in six months, 8.52% below seasoned funds (abstract): https://site.warrington.ufl.edu/ritter/files/2018/06/CEF_IPOs_June15_2018.pdf
- Day, Li and Xu, 2007 draft: changes in the overhanging tax liability at distributions explain 70% of the variation in discounts in their event study (abstract): https://www.ou.edu/dam/price/Finance/CFS/paper/pdf/92107.pdf
- Lochstoer and Tetlock 2023: the simple average US discount has insignificant univariate links to stock returns; relative discounts do better (abstract): https://business.columbia.edu/sites/default/files-efs/citation_file_upload/Lochstoer%20Tetlock%20Feb%2023%20Model-Free%20Mispricing%20Factors_0.pdf
- First Trust commentary dated 9/30/26: municipal funds -11.99% in the third quarter; municipal discount -4.69% against a 10-year average of -5.45%; expects some tax-loss selling (full): https://www.ftportfolios.com/Commentary/Insights/2026/10/6/third-quarter-2026
- CEFMX fact sheet, 30 September 2026: 36 funds, top ten with weights, -8.3% for the year to date, rebalanced on the last business day of March, June, September and December (full): https://index-docs.vettafi.com/Factsheets/CEFMX%20Factsheet.pdf
- S-Network custom closed-end fund index methodology, March 2024: universe and quarterly dates of the sister indexes (full): https://index-docs.vettafi.com/Documents/1c0e1b6e-29e6-4f6f-b17a-b3ac4597dc25/S-Network%20Custom%20Closed-End%20Fund%20Index%20Family%20Methodology.pdf
- VanEck note on using the municipal discount to time XMPT (redirect loop from this machine) (not opened): https://www.vaneck.com/us/en/insights/blogs/municipal-bonds/muni-cef-discounts-a-timing-framework-for-xmpt/
- BlackRock 2019: discounts narrowed in January in 16 of the last 20 years (snippet): https://www.advisorperspectives.com/commentaries/2019/12/10/sifting-through-the-froth
- Yahoo daily chart data for the NAV symbols of 104 municipal fund tickers; coverage and stamps probed in this run, no returns by month computed (full): https://query1.finance.yahoo.com/v8/finance/chart/XNEAX
- Alpaca market data FAQ: without a subscription SIP history is served when the query ends at least 15 minutes ago (read through a page reader) (full): https://docs.alpaca.markets/us/docs/market-data-faq.md
- Nasdaq Trader symbol directory, file stamped 2026-12-24: keyless list of listed names, opened by the verifier (full): https://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt
- Durmaz, Kim, Lee and Sun, May 2025 working paper: 31 discounts move around trends that shift over time; opened by the verifier (abstract): https://cla.auburn.edu/econwp/Archives/2025/2025-02.pdf
- SEC yearly closed-end fund lists (refused this machine, 403) (not opened): https://www.sec.gov/data-research/sec-markets-data/closed-end-fund-information
- A 2024 distribution increase at Nuveen municipal funds was followed by narrower discounts, one author (snippet): https://seekingalpha.com/article/4734276-nvg-distribution-increase-leads-to-expected-discount-narrowing
- Registry and library of this desk: T-324, T-327, T-380, T-395, T-430, T-440, T-444, T-449, T-472, T-740, T-783, T-935 (read).
