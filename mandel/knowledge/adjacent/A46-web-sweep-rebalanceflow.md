# Month-end and quarter-end rebalancing flow: fresh assets and a predictable sign

- **Authors / kind:** Survey for the rebalanceflow lane. Three peer-reviewed or working papers read in full (Harvey-Mazzoleni-Melone, Hartley-Schwarz, Etula-Rinne-Suominen-Vaittinen), one NY Fed Liberty Street post, one Bloomberg index methodology, two official data reads (Fiscal Data auctions API, Kalshi series API), one practitioner blog, and news or search snippets for the rest.
- **Links:** https://www.edhec.edu/sites/default/files/2026-03/Scientific%20paper.%20ssrn-5122748.pdf · https://rodneywhitecenter.wharton.upenn.edu/wp-content/uploads/2019/12/17-19.Schwarz.pdf · https://acris.aalto.fi/ws/portalfiles/portal/40965155/hhz054.pdf · https://libertystreeteconomics.newyorkfed.org/2024/09/end-of-month-liquidity-in-the-treasury-market/ · https://www.betashares.com.au/wp-content/uploads/2023/09/UTIP-methodology.pdf
- **Coverage confidence:** 0.44 (8 of 18 cited sources opened in full; 1 abstract-level page; 7 snippets; 2 not opened).
- **Date researched:** 2026-12-19. **How much was read:** the January 2026 Harvey-Mazzoleni-Melone working paper (abstract, sections 1 to 4, Tables 2, 3 and 6); Hartley-Schwarz (abstract, quarter-end discussion, Tables 4, 5 and 8); Etula et al. (introduction, settlement and Friday sections, Figure 3 notes); the NY Fed post; the Bloomberg US TIPS (Series-L) methodology; the Treasury Fiscal Data auction records for TIPS 2024-2026; the Kalshi KXTNOTED and KXNOTE10W series records. The iBoxx iShares corporate guide returned 403 and was left alone. ICE's municipal methodology was not found in search and not opened.
- **Selected because:** T-345 (SPY after a stock-over-bond month, last two days, -45.6 bps net) and T-574 (Treasury last-day extension) are supported, and T-859 (quarter-end bond weakness) waits on forward data. Both supported tests used SPY, TLT, IEF, AGG, SHY and the synthetic 10-year. The open questions are fresh assets (TIP, LQD, VCIT, MBB, BND, MUB, BNDX), the bond leg's sign, the day count, and decay after publication.

## What it says

- **Rebalancing has a sign you can compute.** Harvey-Mazzoleni-Melone (1997-09-10 to 2023-03-17) simulate a 60/40 S&P 500 and 10-year note portfolio. When stocks are overweight, a one-sd Calendar signal lowers next-day equity returns about 16.9 bps and raises 10-year futures returns about 2.3 bps (Threshold: 15.9 and 4.1). The bond leg is small next to the equity leg.
- **The calendar signal lives in the last week.** Calendar predictability peaks in the last four days and is weaker on the very last day. Weeks 1 and 3 carry positive coefficients, which the authors read as a reversal. Their front-running rule uses the sign of the signal four days back on the first business day of the new month.
- **The month-end bond premium is unconditional too.** In their Table 3 the week-4 dummy alone adds about 4 bps a day to 10-year futures (coefficient 0.0004, significant at 1%). That is the index extension, separate from the stock-bond gap.
- **Quarter-end months carry more of the equity signal.** Calendar times week 4 is -0.25 (not significant) in the first month of a quarter and -0.35 and -0.34 (both significant) in the second and third. A footnote says extending the sample through 2025 makes results stronger; I could not tell which table it refers to.
- **Front-running pays in their sample.** Their rule earns 10.2% a year at 9.2% volatility (Sharpe 1.11 gross, close to 1 after their cost assumption), much more in high-VIX and high-MOVE halves (16.5% vs 3.9% by VIX). Positive skew of 5.2 means 2008 and 2020 carry a lot of it.
- **Treasury month-end returns are an index flow.** Hartley-Schwarz (1990-2018): the 10-year zero earns 0.14 (table units, percent) on the last day of the month on average and 0.06 on the second-last. At quarter ends the last-day mean falls to 0.07 and loses significance. Futures: the 10-year contract earns 0.09 on the last day and 0.22 over the last five. Life insurers buy index additions on rebalancing dates. Their last-two-day 10-year mean was 0.28 in 2010-2014 and 0.08 (not significant) in 2015-2019, but in the same 2015-2019 panel of Table 4 the last-day mean is 0.13 and the last-three-day mean 0.27, both significant at 1%; the authors call the final period smaller but still significant. [Verifier correction 2026-12-19: the earlier text read this window as insignificant.]
- **Payment cycles move the timing.** Etula et al. (bonds 1995-07 to 2013-12): Treasury yields rise until T-2 because Treasuries settle in one day; equities peak at T-4. Corporate bond yields behave like a mix of the two. Reversals in equity and bond markets are two to three times larger when the last trading day is a Friday. The authors say the pattern grew stronger over time.
- **Month-end Treasury trading keeps growing.** The NY Fed (BrokerTec, 2020 to mid-2024): last-day volume in benchmark notes is about 46% above the same weekday's average. The effect was essentially absent before 2015. Price impact is about 28% lower on the last day. Treasury ETFs grew more than tenfold from 2013 to mid-2024. December is the exception (about 19% below normal).
- **Index mechanics make the date exact.** The Bloomberg US TIPS (Series-L) index keeps a Returns Universe fixed for the month and a Projected Universe that changes daily. On the last business day of the month the projected set becomes the returns set. New issues qualify if issued, even if not settled, by the rebalancing date. Federal Reserve SOMA holdings are deducted, with float updates on or before T-3. Bonds were priced at 3 pm ET before 2021-01-14 and at 4 pm ET after.
- **TIPS are a separate index flow.** The same document says US TIPS are not eligible for the Bloomberg nominal Treasury or aggregate indices. So TIPS month-end demand comes only from TIPS-benchmarked money, not from the Agg trackers that drive T-574. [Verifier note: the TIP ETF itself tracked this Bloomberg index only until 2023-01-31; iShares' fund page says it has tracked the ICE US Treasury Inflation Linked Bond Index since 2023-02-01, whose rules were not opened. TIPS prices also co-move with nominal Treasuries, so a TIP month-end excess can be T-574's nominal premium carried by correlation; only a residual over a beta-matched IEF position isolates the TIPS-index flow.]
- **A new TIPS issue settles at every month-end.** Treasury Fiscal Data shows a TIPS auction issuing on the last business day of every month from January 2024 to October 2026, $8bn to $26bn each. [Verifier check of the same API, all 270 TIPS records: the every-month, last-business-day pattern starts in 2011. From 1997 to 2003 issues were dated mid-month (mostly the 15th) three or four times a year; from mid-2004 to 2010 there were mid-month issues in January, April, July and October plus month-end reopenings in those months. Under the index rule a security issued before the rebalancing date enters at that month-end whatever its day, so pre-2011 months without an issue have a zero dose.] The term rotates: new 10-year in January and July, new 30-year in February, 5-year in April and October, and reopenings in between (29-year 6-month in August, about 9-year 10-month in March and September). The duration added at month-end therefore varies by month in a known way.
- **Corporate index trackers rebalance on the same day.** Search snippets of index guides say the iBoxx iShares IG corporate index rebalances on the last business day (verifier note: iShares' LQD page names its benchmark as the iBoxx USD Liquid Investment Grade Index; no rule for that index was opened), with membership effective the first business day; J.P. Morgan's corporate index uses the last weekday; MSCI's IG corporate index uses the first business day. Dick-Nielsen and Rossi (RFS 2019, snippet only) find volume in bonds leaving the index at least five times normal on exclusion day.
- **Sell-side quarter-end estimates are public.** News snippets: Goldman estimated $32bn of pension equity sales into the March 2024 quarter end and $33bn into a 2025 quarter end. JPMorgan put a 2020 figure at up to $185bn. These are published doses, but the archive is behind paywalls.
- **Practitioner TLT results agree on the shape.** A Substack backtest of TLT (2016-2025) finds early-month weakness, a negative mid-month, and strength in the last days. It tests only TLT.

## Evidence quality

**Rating: mixed.** The core mechanism has three long-sample academic legs, two of them read in full with tables, and Mandel's own supported T-345 and T-574 confirm it in traded prices. Against it: the bond leg of the stock-bond gap is about one seventh of the equity leg in Harvey-Mazzoleni-Melone; Hartley-Schwarz's 2015-2019 estimates are smaller than earlier windows (the last-two-day 10-year mean is 0.08 and not significant, though the last-day 0.13 and last-three-day 0.27 remain significant); Mandel's T-574 review found the synthetic month-end return at +2.7 bp (t 0.5) for 2023-2026; and T-450 and T-586 (slope and threshold versions of the stock-bond signal) failed. Nothing I opened tests TIPS, corporate, muni or international bond ETFs directly. The NY Fed's growing volume points the other way from decay: more flow, but cheaper to absorb.

## What Mandel adopts

- `tip-month-end-extension-auction-dose`: TIP is an untested asset with its own index and a known, varying monthly supply. Prior 0.22.
- `ig-corporate-etf-month-end-extension`: LQD and VCIT, with the IEF-hedged spread as the part beyond Treasuries. Prior 0.20.
- `bond-leg-sign-by-mtd-stock-bond-gap`: the bond side of T-345 on fresh bond ETFs. Prior 0.15.
- `bond-etf-month-end-build-and-reversal-day-count`: last 1-3 sessions against the first 1-2 of the next month. Prior 0.15.
- `quarter-end-bond-weakness-by-qtd-gap-sign`: tells T-859 when to skip: weakness should sit in a bond-over-stock quarter. Prior 0.12.
- `bond-month-end-post-publication-decay`: a formal before-and-after test across the bond family. Prior 0.35 that decay is real.
- `friday-month-end-bond-dose`: Etula's payment-cycle dose on bond ETFs: Friday month-ends should carry more. Prior 0.08.
- `bndx-hedged-international-month-end`: the foreign aggregate extension through a US-listed hedged ETF. Prior 0.07.
- `mub-municipal-month-end-extension`: no evidence found; registered as a cheap check. Prior 0.05.
- `kalshi-tnote-daily-month-end-yield-drift`: whether the Kalshi daily 10-year yield book prices the month-end drift. Prior 0.05.
- `published-pension-estimate-quarter-end-dose`: a forward record of sell-side estimates. Prior 0.08.

## What Mandel holds loosely or rejects

- **Already tested, not re-proposed:** the slope on the SPY-minus-AGG gap (T-450, failed), the threshold signal (T-586, failed), the T+2 settlement shift (T-585, failed), USD month-end weakness (T-575, failed), quarter-end window dressing (T-346/T-439, failed), and the quarter-end dose inside T-345 (a grid variant: -37.5 bps, n 41, p 0.10).
- **Dropped by the 2026-12-16 verifier and not revived:** the refunding-month dose on the synthetic 10-year. Hartley-Schwarz find no month differences.
- **Front-running Sharpe of 1.1:** an in-sample number from the authors' own signal on futures, with positive skew from two crises. Treat it as an upper bound.
- **Practitioner TLT calendars:** single-asset, unregistered windows. Useful only as a hint for the day-count test.
- **Muni and international ETFs:** muni prices are evaluated and BNDX's underlying markets close before the US close, so ETF prints may lag the flow. Low priors.

## Design implications

- **Fresh means fresh.** The T-574 review already used TLT, IEF, AGG and SHY, and T-859 used IEF, TLT, AGG and MBB at quarter ends. Fresh assets in the archive are TIP, LQD and HYG (daily-history and daily-events files), plus fred-DFII10 for a synthetic TIPS return. BND is not fresh: Vanguard's page names the Bloomberg U.S. Aggregate Float Adjusted Index, the float-adjusted twin of AGG's Bloomberg US Aggregate, and AGG was in the T-574 review and T-859. [Verifier correction 2026-12-19.] VCIT, VCLT, MUB, BNDX and EMB need a Yahoo fetch.
- **Use adjusted closes and check ex-dividend days.** Monthly bond ETF distributions fall near the turn of the month. Read each fund's ex-dates from the daily-events files and flag sessions that are both.
- **Dose over dummy.** The TIPS issue calendar gives a known supply dose every month. Prefer it to a new calendar window.
- **Snapshot time changed.** Bloomberg moved its pricing time from 3 pm to 4 pm ET on 2021-01-14. Close-to-close ETF returns after that date line up with the index snapshot; before it, the last hour falls after the snapshot. Report the split.
- **One family, one deflation.** All candidates here deflate with T-574, T-345, T-859, T-450, T-586 and T-585. A pass on a fresh asset adds weight to the sleeve's bond leg; it does not license a new sleeve.
- **Costs.** Charge 1 bp a side on IEF, TIP, LQD, BND; 2 bp on VCIT, VCLT, MUB, BNDX, HYG; Kalshi fees per the series' quadratic fee.

## Sources used

- Harvey, Mazzoleni, Melone, "The Unintended Consequences of Rebalancing", working paper dated 2026-01-14 (EDHEC-hosted PDF). Full.
- NBER w33554 listing. Snippet.
- Hartley, Schwarz, "Predictable End-of-Month Treasury Returns", 2019 (Rodney White Center PDF). Full.
- Etula, Rinne, Suominen, Vaittinen, "Dash for Cash", RFS 2020 (Aalto author copy). Full.
- NY Fed Liberty Street, "End-of-Month Liquidity in the Treasury Market", 2024-09. Full.
- Bloomberg US Treasury Inflation-Linked Bond Index (Series-L) methodology, 2023-01-11 (Betashares-hosted). Full.
- Bloomberg index catalogue (PNC-hosted). Snippet.
- iBoxx iShares $ IG Corporate Bond Index Guide (S&P DJI). Not opened (403).
- ICE Bond Index Methodologies (municipal section). Not opened.
- Dick-Nielsen, Rossi, "The Cost of Immediacy for Corporate Bonds", RFS 2019. Snippet.
- Valuelytica, "The Hidden Calendar Pattern in Bonds" (Substack). Full.
- CXO Advisory, seasonal effects in government bonds worldwide (Zaremba-Schabek summary). Abstract-level.
- CXO Advisory, term premium end-of-month summary. Snippet.
- ITC Markets, month-end extensions note. Snippet.
- Treasury Fiscal Data auctions_query API, TIPS 2024-2026. Full.
- Kalshi public series API, KXTNOTED and KXNOTE10W. Full.
- Reuters via Investing.com, US pension rebalancing (Goldman $33bn). Snippet.
- Bloomberg, Goldman sees pension funds offloading $32bn (2024-03-27). Snippet.
- Repo: mandel/theories/registry.json (T-345, T-450, T-574, T-575, T-576, T-585, T-586, T-859) and knowledge/adjacent/A24-web-sweep-flowcal.md.
