# The last session of the month in bonds: who has to buy, when in the day it happens, and which funds carry it (web sweep, monthendbonds lane)

- **Authors / kind:** survey of papers, index rules and official posts. Lead papers: Hartley and Schwarz (2019); Sialm, Shin and Zhu (November 2026 draft); Martinetti, Soebhag and Verwijmeren (October 2026, seen only through summaries). Official posts: Dyer, Fleming and Shachar (New York Fed) and a Federal Reserve note on dealer balance sheets.
- **Links:** https://seanshin.com/papers/recurring-demand-corporate-bonds.pdf · https://rodneywhitecenter.wharton.upenn.edu/wp-content/uploads/2019/12/17-19.Schwarz.pdf · https://libertystreeteconomics.newyorkfed.org/2026/09/treasury-trading-at-the-close/ · https://assets.bbhub.io/professional/sites/10/Bloomberg-Index-Publications-Fixed-Income-Index-Methodology.pdf · https://github.com/sidrad17/flow-clock
- **Coverage confidence:** 0.69 (18 of 26 cited sources opened in full; the rest are previews, search text or refusals). The count flatters the reading. Several of the full ones are vendor pages or notices, and only two are research papers.
- **Date researched:** 2026-12-27. **How much was read:** the two lead papers were downloaded whole; the abstract, main sections and the tables named below were read, not every appendix. The index rule book was searched and its rebalancing, cash, duration and pricing sections were read. Web pages were read through a page-reading tool. SSRN and one broker page answered 403 and were left alone.
- **Selected because:** T-907 and T-574 are supported, and nobody here had asked where in the day the return sits, what sets its size, or whether other bond funds carry it.

## What it says

- **Who has to buy.** Funds that track a bond index, and insurers judged against one. The index is reset at the close of the last business day. Old short bonds and idle cash leave, new bonds enter, and the index duration jumps. Hartley and Schwarz see life insurers buying the newly added Treasuries on those dates.
- **The cash rule matters as much as the bonds.** Bloomberg's index earns nothing on coupons and redemptions until month end, and then puts them back to work. So reinvestment demand that arrives all month is spent at one time.
- **When in the day: at the index clock.** Bloomberg prices US bonds at 4 p.m. New York. Before 2021-01-14 it was 3 p.m. On early-close days it is 1 p.m.
- **Volume followed the clock.** The New York Fed looked at ten-minute windows on month-end days. The one near 3 p.m. held 12.1% of the day's volume in 2020. The one near 4 p.m. held 11.6% in 2021 and 20.4% in 2025. The post gives volume and not prices.
- **Prices are said to follow too.** A newsletter reports that Buying Duration finds the return peaks just before the pricing snapshot, partly reverses, and moved with the 2021 change in the US but not in Germany. It gives 1.19 bp of duration-scaled return on the last day against 0.07 on others. The paper itself was not opened.
- **The size question has conflicting answers.** Hartley and Schwarz cannot tell the months apart (p 0.31 to 0.89 over the last five days). Flow Clock, a pre-registered student study, rebuilt the index from public records. Its forced duration demand did not explain the ten-year move to 2024-09 (t 0.17). In 24 later months it did (t 2.99).
- **Refunding months are longer, but less so now.** From the Flow Clock file, the mean extension since 2015 is 0.101 years in February, May, August and November and 0.070 in other months. Since 1990 it is 0.102 against 0.044. The contrast has shrunk.
- **Corporate bonds move later.** This is the credit leg, the part of a corporate return beyond Treasuries. The corporate paper finds spreads tighten by 1.2 bp on the last session, 2.0 on the first of the new month and 3.0 by the fifth. Over 2011-2024 VCIT made 0.161% a month over matched Treasuries from T-4 to T+5, and -0.017% in the rest of the month. It finds nothing for 2002-2010.
- **That may explain T-908.** T-908 tested only the last session for corporates and failed after 2014 on LQD. Its record also shows VCIT's hedged residual that day at +2.45 bp (p 0.018), so part of this window has been seen. The spread figures are running totals: 1.2 of the 3.0 bp is there by the last session, 0.8 comes on the first of the month and 1.0 by the fifth.
- **Index funds do buy then.** In the same paper, corporate ETFs cut cash by about 25 bp of assets on the first session of the month.
- **Mortgages and municipals: no paper found.** The same cash rule covers them. LPL's page on municipal cash flows refused to open.
- **Trading is cheaper that day, not dearer.** The New York Fed's 2024 post finds lower price impact on the last day of the month. That argues against a large push from forced buyers.
- **Quarter ends are different.** Hartley and Schwarz find them weaker. A Federal Reserve note finds dealer positions, repo and reverse repo all fall on quarter-end days (2016 to June 2025). Mandel had already seen the IEF deficit in T-859.
- **December is its own case.** The New York Fed puts last-day volume 19% below normal in December and 51% above normal in the other months (2020 to July 2024). December 31 is an early close in 2026.
- **The rules changed in 2025.** Membership is now fixed on a determination date two business days before month end. The first was July 29 2025. The rebalance itself did not move.
- **After publication.** Hartley and Schwarz posted in November 2019. T-911 has the pooled last-session excess at +15.6 bp before that and +4.1 after, and -4.5 on the 21 months from 2025-03. IEF held up best (+10.3 to +7.9). Independent futures work to 2026 still finds the last three days positive. Decay is likely but not settled.

### What the counts can settle

The figures below are standard deviations and counts from the archive, run on 2026-12-27. No new mean or signal was computed, so no test was spent. The last column is about 2.5 standard errors: the true effect that a one-sided 5% test finds four times in five.

| Series | Month ends | Standard deviation, bp | Standard error | Can settle about |
|---|---|---|---|---|
| IEF last session, 2002-2026 | 293 | 38.9 | 2.3 | 6 bp |
| IEF last session, since 2021-01-15 | 71 | 40.8 | 4.8 | 12 bp |
| TLT last session, 2002-2026 | 293 | 84.5 | 4.9 | 12 bp |
| TIP last session, 2003-2026 | 276 | 37.9 | 2.3 | 6 bp |
| IEF day leg less overnight leg | 293 | 39.5 | 2.3 | 6 bp |
| IEF overnight after the last close | 293 | 35.6 | 2.1 | 5 bp |
| VCIT T-4 to T+5, less IEF and SPY betas | 192 | 36.3 | 2.6 | 7 bp |
| VCIT first session, less IEF and SPY betas | 193 | 16.0 | 1.2 | 3 bp |
| MBB last session, less IEF beta | 223 | 15.3 | 1.0 | 2.6 bp |
| MUB last session, raw | 231 | 22.8 | 1.5 | 4 bp |

- IEF has 73 month ends in March, June and September and 24 in December. A December mean has a standard error near 8 bp, so only a 20 bp effect could be settled. December is shown and never judged.
- The hour test has 60 month ends before 2021 and 71 after, fewer once early closes go. TLT's hourly bars have a standard deviation of 11 to 16 bp late in the day. Scaled to IEF, that test settles about 5 bp.
- Two years of forward monthly holds in IEF settle only about 20 bp. That is why the forward rule holds for two hours. By the same scaling its noise is near 11 bp a month, so 36 months settle about 4.5 bp. A true 2 bp would most likely miss.

### What a small account keeps

- IEF's post-2019 excess was +7.9 bp gross on the last session. After about 2 bp of costs that leaves about 6 bp. On $10,000 it is about $6 a month, or $70 a year, if the effect is still there.
- With the pooled estimate of +4.1 bp the same account keeps about $2 a month. With the 2025-2026 figure it loses.
- The hedged credit trade needs three funds and about 5 bp of costs. At the paper's 16 bp, unhedged for stocks, about 11 bp would remain, or $11 a month on $10,000. The stock hedge should cut that.
- None of this pays for attention on its own. It can only be a small rule inside a sleeve that already trades.

## Evidence quality

**Rating: mixed.** The buying rule is written in the index methodology and the volume shift is measured by the New York Fed. The daily Treasury effect has a long paper and Mandel's own two supported tests. The price effect by hour rests on a paper that was not opened. The corporate result is one draft, not peer reviewed as far as seen, with no hedge for stocks in its fund table. Nothing was found on mortgages. Published work on size disagrees. Lou, Yan and Zhang is peer reviewed and supports price pressure from announced flows, but it is about auctions and was seen only in search text.

## What Mandel adopts

Six of the ten candidates survived checking on 2026-12-27.

- `last-session-bond-day-leg-vs-overnight-leg`: on disk now. It splits T-907's and T-574's session in two, and reports quarter ends and the following night as rows. Prior 0.35.
- `month-end-bond-hour-follows-index-snapshot`: the cleanest causal test, once the desk fetches minute quotes. Prior 0.30.
- `ig-corporate-turn-of-month-hedged-credit-leg`: the window must beat ordinary sessions as well as costs. Prior 0.27.
- `ig-corporate-first-session-credit-residual`: one session, small noise, one family with the window test. Prior 0.20.
- `ief-last-session-afternoon-forward-paper`: the frozen forward rule, first day 2027-01-29. Prior 0.15.
- `agency-mortgage-etf-last-session-residual`: a map entry with no literature behind it. Prior 0.10.

Dropped in checking:

- The quarter-end day or night split. It re-describes the deficit T-859 already waits on.
- The premium by rate volatility. The gap asked for is about the size of the whole effect, and no page opened supports it.
- The give-back in the night. Before 2021 the snapshot was an hour before the close, so the window is wrong for most of the sample.
- The forced duration demand slope. A public pre-registered test already found nothing on the same months.

## What Mandel holds loosely or rejects

- **The refunding-month dummy.** Dropped in an earlier sweep and still weak. A measured amount was considered and dropped: it is a known miss to 2024-09.
- **The two-day build and reversal test of 2026-12-19.** Not repeated. The following night is only a reported row.
- **Municipal funds as a test of their own.** MUB was proposed and not kept before. A window from T-4 to T+5 in June and December has 36 cases with a standard deviation near 76 bp over all months, so it settles about 30 bp. MUB is left out.
- **The 2025 lockout as an event.** There are about 17 month ends since it began. Treasuries enter the projected index when announced, if auctioned in the same month, so few bonds change sides. Keep it as a dated note.
- **Leading the auctions.** Independent futures work finds late-month auction trades add nothing beyond month end, and two auction tests failed here.
- **The vendor backtests.** They are unhedged and some count weekdays rather than sessions. Useful as a sign check only.
- **A Friday or stock-bond version.** T-909, T-910 and T-912 closed those.
- **Buying the average of 47% of the month's return in one day** as a plan. That figure is from futures, before costs, and from a summary.

## Design implications

1. Split the session before adding funds. If the return is overnight, the index story is wrong and the forward rule should be expected to fail.
2. Take the clock from the rule book: 3 p.m. before 2021-01-14, 4 p.m. after, 1 p.m. on early closes.
3. Drop SIFMA early closes. Late May, the Friday after Thanksgiving and December 31 can all be month ends.
4. Add dividends back. The archive has no dividend file for IEF, TLT, AGG or MBB, so take them from the ratio of adjusted to raw close. Bond funds often go ex on the first session of the month, and an unadjusted night return would fake a reversal.
5. Hedge corporates for stocks as well as Treasuries. The turn of the month in stocks (T-59) is already known.
6. Treat 2011-2024 as seen for VCIT, VCSH and VCLT. Only months from 2025-01 are fresh.
7. Keep quarter ends and December apart in every table. Dealers shrink then and the sign may differ.
8. Freeze the forward rule now: IEF, last session, buy the 14:00 ET ask, sell the close, first day 2027-01-29, judged at 36 eligible days.
9. Fetch IEF, TLT, TIP and LQD minute bars from 2016 through the desk. Nothing else is missing for the hour test.
10. Deflate the six with T-574, T-907 to T-912, T-859 and T-576 as one family.

## Sources used

- https://rodneywhitecenter.wharton.upenn.edu/wp-content/uploads/2019/12/17-19.Schwarz.pdf (full): Hartley and Schwarz (2019 working paper): 1990-2018 Treasury excess returns sit in the last days of the month; quarter ends are weaker; the months cannot be told apart (p 0.31 to 0.89). Text of the abstract, sections 2 to 4 and the quarter-end and by-month results read.
- https://seanshin.com/papers/recurring-demand-corporate-bonds.pdf (full): Sialm, Shin and Zhu (November 2026 draft): investment-grade spreads compress from the last session to about the fifth of the next month, 2011-2024; ETF test on VCSH, VCIT, VCLT. Introduction, sections I to III and Tables II and III read.
- https://assets.bbhub.io/professional/sites/10/Bloomberg-Index-Publications-Fixed-Income-Index-Methodology.pdf (full): Bloomberg fixed income index methodology, January 8 2026: pricing at 4 p.m. New York (3 p.m. before 2021-01-14, 1 p.m. on early closes), cash held to month end, duration extension, two-day lockout. Relevant sections read.
- https://assets.bbhub.io/professional/sites/27/2024-09-24-Month-End-Lockout-Announcement.pdf (full): Bloomberg notice, 2024-09-24: membership to be fixed two business days before month end.
- https://assets.bbhub.io/professional/sites/27/2025_02_06-Month-End-Freeze-Update1.pdf (full): Bloomberg notice, 2025-02-06: the lockout postponed to July 29 2025; rebalance timing unchanged; municipal and inflation-linked indices included.
- https://libertystreeteconomics.newyorkfed.org/2026/09/treasury-trading-at-the-close/ (full): Dyer, Fleming and Shachar (New York Fed, September 2026): month-end volume share near 3 p.m. and 4 p.m., 2016-2025.
- https://libertystreeteconomics.newyorkfed.org/2024/09/end-of-month-liquidity-in-the-treasury-market/ (full): New York Fed (September 2024): month-end volume, price impact and depth, December exception, 2020 to July 2024.
- https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7601879 (not opened): Martinetti, Soebhag and Verwijmeren, Buying Duration (SSRN, October 2026). The page answered 403 and was left alone.
- https://www.alphainacademia.com/p/recent-academic-research-de8 (full): Newsletter summary of Buying Duration: 1.19 bp duration-scaled on the last day against 0.07, extension about 0.08 years a month, peak just before the snapshot, partial reversal, shift in 2021 in the US and not in Germany. A secondary source.
- https://github.com/sidrad17/flow-clock (full): Flow Clock, a student pre-registered study: forced duration demand did not size the 10-year month-end return to 2024-09 (t 0.17) and did in 24 later months (t 2.99); reversal not supported. Repository page read; not checked against its data.
- https://raw.githubusercontent.com/sidrad17/flow-clock/main/outputs/extension_monthly.csv (full): Flow Clock's monthly index rebuild, 417 months 1990-01 to 2024-09: extension and forced duration demand. Read whole and summarised here.
- https://ohlcv.io/posts/treasury-auction-cycle/ (full): OHLCV: Treasury futures 2010-2026; last three trade dates positive in all four contracts; auction trades add nothing beyond month end.
- https://paperswithbacktest.com/strategies/predictable-end-of-month-treasury-returns (full): Papers With Backtest: TLT version of Hartley-Schwarz, 2002-2026, weaker after publication. Vendor page.
- https://paperswithbacktest.com/strategies/recurring-demand-for-corporate-bonds (full): Papers With Backtest: ETF version of the corporate paper, 2002-2026, unhedged. Vendor page.
- https://www.dimensional.com/us-en/insights/the-hidden-costs-of-index-reconstitution-bond-edition (full): Dimensional: Bloomberg US Corporate index rebalancing cost about 3 to 8 bp a year, 2017-2024; volume peaks on rebalance days.
- https://www.federalreserve.gov/econres/notes/feds-notes/treasury-issuance-and-dealer-balance-sheets-20261030.html (full): Federal Reserve note, 2026-10-30: dealer positions, repo and reverse repo all fall on quarter-end days, 2016 to June 2025.
- https://docs.alpaca.markets/docs/about-market-data-api (full): Alpaca market data plans: free plan has history from 2016, all but the latest 15 minutes, 200 calls a minute.
- https://docs.alpaca.markets/docs/historical-stock-data-1 (full): Alpaca historical bars page: says IEX is the only feed without a subscription, which reads differently from the plans page.
- https://www.sifma.org/resources/guides-playbooks/holiday-schedule (full): SIFMA holiday schedule: early closes for 2026, including December 31 2026 at 2 p.m.; 2027 closes not yet listed.
- https://robotjames.substack.com/p/a-simple-crazy-effective-calendar (abstract): Substack: TLT positive at month end even against rebalancing pressure, negative early in the month. Paid post, preview only.
- https://www.quantseeker.com/p/revisiting-the-end-of-month-effect (abstract): Quantseeker on month-end Treasury returns, 2010-2026. Paid post, introduction only.
- https://www.ml-quant.com/papers/ssrn/7601879/ (abstract): Index page for Buying Duration: one-line summary, released 2026-10-14.
- https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr1188.pdf (abstract): Fleming, Liu and Nguyen, Staff Report 1188: intraday pressure around auctions. Only the month-end passage and design notes were read here.
- https://econpapers.repec.org/RePEc:oup:rfinst:v:26:y:2013:i:8:p:1891-1912 (snippet): Lou, Yan and Zhang (Review of Financial Studies, 2013): Treasury prices fall before auctions and recover after; hidden cost 9 to 18 bp of auction size. Seen in search text.
- https://www.lpl.com/research/blog/summer-seasonal-technicals-in-municipal-bonds-a-reliable-tailwind.html (not opened): LPL on municipal summer cash flows. Answered 403 and was left alone.
- https://papers.ssrn.com/sol3/papers.cfm?abstract_id=5763762 (not opened): SSRN page of the corporate paper. Answered 403; the author's own copy was read.
