# Treasury yield markets on US venues: does the bond market lead them on the identical event? (web sweep, treasuryladders lane)

- **Authors / kind:** survey of contract terms, official data and one new measurement. Lead papers: Fleming, Liu and Nguyen (New York Fed Staff Report 1188); Dyer, Fleming and Shachar (Liberty Street Economics). Venue sources: Kalshi and Polymarket US contract terms, the Polymarket US gateway, Pyth's symbol list.
- **Links:** https://assets.kalshi.com/contract_terms/10YRDIR.pdf · https://www.polymarketexchange.com/files/product-terms/TENYC.pdf · https://home.treasury.gov/policy-issues/financing-the-government/interest-rate-statistics/treasury-yield-curve-methodology · https://history.pyth-lazer.dourolabs.app/history/v1/symbols?query=US10Y · https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr1188.pdf
- **Coverage confidence:** 0.70 (19 of 27 cited sources opened in full; 2 at abstract or introduction level, 4 from search text, 2 refused). Most of the full ones are contract terms and data files, so the count flatters the reading. Only two are research.
- **Date researched:** 2026-12-24. **How much was read:** six Kalshi term sheets and one Polymarket US term sheet as text. The Staff Report was downloaded whole, but only the abstract, introduction, data notes and Table 2 were read. Treasury, Pyth and broker pages were read through a page-reading tool. Kalshi's public API answered 429 on the first call and was not called again. cftc.gov answered 403 and was left alone.
- **Selected because:** the one confirmed edge came from a deep market pricing the identical event. Treasuries are the deepest market there is, and no lane had looked at yield contracts.

## What it says

- *Verifier note (2026-12-24): lines marked "Verifier" below were added or corrected on a second reading.*
- **There are two settlement families.** Kalshi's 15-minute, hourly, after-event and 20-year daily series settle on Pyth's live yield of the on-the-run note. The other daily, weekly, monthly and how-high series settle on Treasury's par yield. The two numbers differ and they stop at different clocks.
- **The par yield is one snapshot a day.** Treasury fits a par yield curve to indicative bid-side quotes taken at or near 15:30 ET by the New York Fed. It is posted later. It is rounded to 0.01.
- **The daily Kalshi ladder closes at the snapshot.** A settled 10-year event opened at 15:30 ET on December 9 and closed at 15:30 ET on December 10. The older TNOTE terms say 15:25. So the daily Kalshi ladder has no window after the fix. *Verifier:* on Polymarket US the daily markets seem to stay open past 15:30, until the venue ends them.
- **The how-high and how-low markets do have one.** They count each day's published value and keep trading between fixes. The broker page says intraday values are not considered. Polymarket US's term sheet says any daily reporting date in the range can pay.
- **Polymarket US lists the same events.** Its gateway shows Friday contracts on the 2 and 10-year and monthly high and low contracts on the 2, 5, 10 and 30-year. 22 closed events with 166 markets were counted, the first ending 2026-11-06. The fee coefficient shown is 0.095 on open markets and 0.11 on a November one. *Verifier:* the documented API taker rate is 0.0695, so the shown figure is the conservative case.
- **The posting seems to come within 20 to 50 minutes of the snapshot.** The evidence is indirect. *Verifier:* the end times sit on ten-minute marks, which looks like the venue checking the source on a timer, so they bound the posting time from above. Polymarket US's daily markets carry end times between 15:50 and 16:10 ET on normal Fridays. On November 30 the monthly ones ended at 16:20.
- **Early closes move the clock.** On 2026-11-27 the daily markets ended at 15:30:03 ET, not 15:50 or later. That suggests a value posted by then from older quotes, but it could be a scheduled halt. *Verifier:* both venues already move the clock on terminal contracts. Kalshi's December 31 ladder closes at 14:00 ET, and Polymarket US set its November 27, December 24 and December 31 events to end at 14:00 ET. Kalshi's how-high market still lists 15:30 ET on December 31. Pyth's calendar has 14:00 ET closes on December 24 and December 31.
- **The crowd is thin.** The settled Kalshi daily event shows $7,543.74 of volume. The December how-high event shows $24,983.94. On Polymarket US the December 24 10-year strikes at 5.00% and 5.05% had no trade and one contract a side at 0.01 and 0.99, late in the evening before. One how-high strike had a best offer of 0.01 contract. *Verifier:* on the broker pages YES and NO asks near the money add to 112 to 117 cents, so those books are 12 to 17 cents wide.
- **The futures reference is good and the clock is real.** This run compared daily par changes with ZN=F changes on 46 day pairs, 2026-10-15 to 2026-12-23. The residual standard deviation was 1.48 bp at 15:00, 1.28 at 15:15, 1.07 at 15:25, 1.01 at 15:30, 1.27 at 15:45 and 1.60 at 16:00. The minimum sits at 15:30, as Treasury's text says. The largest miss at 15:30 was 3.2 bp. *Verifier:* those figures use the same clock on both days. Anchored on the prior 15:30, the same bars give 1.24 bp at 15:00, 1.19 at 15:15 and 1.05 at 15:30, and 1.58 at 14:00. Hourly closes alone give 1.37 at 15:00. The Yahoo feed ran about 10 minutes late when saved, so a live reader sees 15:30 at about 15:40. The daily change itself had a standard deviation of 4.75 bp in 2026.
- **Yields move after the fix.** From 15:30 to 16:55 ET the futures-implied yield moved with a standard deviation of 1.4 bp, and by 1 bp or more on 38% of 48 days. A chart read at 17:00 is not the settling number.
- **How-high is not a continuous touch.** Over 120 months of ^TNX, the highest intraday value beat the highest close by 2.5 bp on average. With six daily fixes left, touch was 1.65 to 1.79 times as frequent as ending above, over 252 months. A continuous path would give about 2, so these are discretely monitored contracts and should be priced that way. The theory paper's shift, 0.5826 standard deviations per monitoring step, points the same way.
- **Fifteen minutes is short for a yield.** Flat windows are common. In 1,729 ZN windows, 16% showed no price change and 65% moved less than about half a basis point. The live rule on precision was not read.
- **Auctions leave a small mark.** Staff Report 1188 finds yields rise before an auction and fall after, 0.7 to 1.2 bp in all over six hours, 1991 to 2024. For 2015 to 2024 the 10-year figure is 0.63 bp, significant only at 10%.
- **Trading now peaks near 16:00.** The Liberty Street post puts 3.5% of 2025 volume in the ten minutes around 16:00, and 20.4% on month-end days. The par yield is taken before that peak.

## Evidence quality

**Rating: mixed.** The contract terms are primary. The reference error was measured today, but on 46 days in one quarter and with an unofficial feed. No paper on yield event contracts was found. No Kalshi quote history was read, so nothing here shows that any book is wrong. Broker page prices are one-sided displays without a time stamp. The measurements used only Treasury yields and futures, plus two live quote reads, so no future test was spent.

## What Mandel adopts

After verification, five of twelve candidates remain, all rewritten.

- **kalshi-daily-par-yield-vs-zn-1500:** the direct question of this lane. The clock moved from 15:15 to 15:00 ET so hourly bars can reach settled history. Register first.
- **yield-touch-post-snapshot-window:** the value is fixed and not yet public while the market is open. The best mechanism here, limited by depth. Early-close days are a reported arm.
- **yield-touch-daily-fix-vs-intraday-high:** a settlement definition the crowd may misread. Only one daily fix counts.
- **kalshi-pmus-identical-par-yield-gap:** the same event on two US venues, one of them nearly empty. Counted in episodes and not snapshots.
- **kalshi-15m-yield-flat-window-tie:** read one line of the rules, then decide. The tie mass matters only if values are rounded, and Pyth shows five decimals.

## What Mandel holds loosely or rejects

- **yield-market-early-close-snapshot-clock:** dropped. Both venues already close terminal contracts at 14:00 ET, and there are about six such days a year.
- **yield-touch-vs-terminal-daily-fix-ratio:** dropped. Read as mids, the 5.09% pair gives 35 against 20 cents, a ratio of 1.75, in line with history.
- **kalshi-yield-ladder-lag-after-zn-shock:** dropped. T-975's design on another underlying, with books too wide for a mid. Reopen only if the 15:00 test passes.
- **kalshi-yield-event-ladder-width:** dropped. It is one more family for T-885.
- **yield-ladder-sunday-reopen-gap:** dropped. Only 1 of 10 weekends reopened 2 bp or more away.
- **auction-window-yield-drift-hourly-ladder:** dropped. Real in the paper, about half a basis point now, and two daily versions failed here.
- **pyth-on-the-run-switch-yield-jump:** dropped. The wording is clear, but the size is unknown and prices need a key.
- Buying the side the live yield favours in the last minutes of a 15-minute market. That is the late-favourite rule again.
- A weekly density from CME options. T-834 already holds it.
- Mortgage and SOFR ladders. T-804 and an earlier sweep cover them.
- The 10-year minus 2-year spread market against its two legs. The bounds are wide and the series is listed one event at a time.
- The month-end drift in the daily ladder. The sweep of 2026-12-19 covered it, and a 1 to 2 bp drift is inside one strike.
- A wide quote as proof of an edge. A 0.01 by 0.99 market is an empty book and not a mispriced one.

## Design implications

1. Match the clock first. Use 15:30 ET for par yields, the feed's own second for Pyth contracts, and an unknown earlier time on an early close.
2. Keep the two families in separate tests. The on-the-run yield can move when the note changes and the par yield need not.
3. Read above and at least in the rules. A title of 5.10% or above is a rule of above 5.09%.
4. Treat all tenors on one day as one cluster. Two hundred strikes on one day are still one bond move.
5. Start an archive of ZN=F 5-minute and one-minute bars now. The free history is 60 days and about a week.
6. Get the Kalshi history through the signed reader. Its allowed routes include /markets, /markets/trades and /markets/candlesticks, but not the historical market routes, so old events may be out of reach. Count settled events per series before any score.
7. Record displayed size on every quote. Volumes of a few thousand dollars an event cap any stake.
8. Poll the Treasury file each minute from 15:30 ET. The posting time decides whether a trade came before or after the news.

## Sources used

- https://assets.kalshi.com/contract_terms/USTA.pdf (full): Kalshi ECONSTAT terms served for the weekly UST series: first release governs, 'above' is strict, last trade one minute before the expected release.
- https://assets.kalshi.com/contract_terms/TNOTE.pdf (full): Kalshi TNOTE terms: Treasury 10-year par yield, last trade 3:25 PM ET, 1 bp strikes.
- https://assets.kalshi.com/contract_terms/10YRDIR.pdf (full): Kalshi how-high/how-low terms: generic constant-maturity tenor settles on Treasury's daily par yield, taken about 3:30 PM and posted later the same day.
- https://assets.kalshi.com/contract_terms/10YRYIELDPYTH15M.pdf (full): Kalshi 15-minute 10-year terms: Pyth on-the-run yield, values to 0.01% unless a finer precision is specified, stale values are no data, $25,000 position level.
- https://assets.kalshi.com/contract_terms/10YRRATEPYTH.pdf (full): Kalshi hourly and after-event 10-year terms: Pyth on-the-run yield, tracks the newly auctioned note once so designated.
- https://www.polymarketexchange.com/files/product-terms/TENYC.pdf (full): Polymarket US 10-year par yield terms: first published Treasury value; a date range pays if any daily value meets the condition.
- https://gateway.polymarket.us/v1/search?query=treasury%20yield (full): Polymarket US public gateway, read 2026-12-24 about 03:25-03:32Z: open 2, 5, 10 and 30-year events, strikes, quotes, fee coefficient 0.095; 22 closed treasury events with market end times.
- https://public.com/prediction-markets/10y-us-treasury-yield-on-dec-10-2026-3o59yei (full): Broker page for a settled Kalshi daily 10-year event: open and close at 20:30Z a day apart, 15 contracts, $7,543.74 volume.
- https://public.com/prediction-markets/how-high-will-the-10-year-us-treasury-yield-get-by-dec-31-2026-nbk5855 (full): Broker page for Kalshi's how-high December 10-year event: strikes, prices, $24,983.94 volume, 'intraday values are not considered', closes 20:30Z on December 31.
- https://public.com/prediction-markets/10y-us-treasury-yield-on-dec-31-2026-lgg6au6 (full): Broker page for Kalshi's December 31 10-year ladder: strikes, prices, $20,492.40 volume.
- https://home.treasury.gov/policy-issues/financing-the-government/interest-rate-statistics/treasury-yield-curve-methodology (full): Treasury par curve method: indicative bid-side quotes at or near 3:30 PM from the New York Fed, monotone convex since 2021-12-06.
- https://home.treasury.gov/resource-center/data-chart-center/interest-rates/daily-treasury-rates.csv/2026/all?type=daily_treasury_yield_curve&field_tdr_date_value=2026&page&_format=csv (full): Treasury daily par yields for 2026, keyless CSV.
- https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS10,DGS2,DGS5,DGS30 (full): FRED constant-maturity yields; equal to the Treasury 10-year par yield on all 244 shared 2026 days.
- https://query1.finance.yahoo.com/v8/finance/chart/ZN=F?interval=5m&range=60d (full): Yahoo ZN=F 5-minute bars, 2026-10-14 to 2026-12-23, keyless.
- https://query1.finance.yahoo.com/v8/finance/chart/%5ETNX?interval=1d&range=10y (full): Yahoo ^TNX daily high and close, ten years, keyless.
- https://history.pyth-lazer.dourolabs.app/history/v1/symbols?query=US10Y (full): Pyth symbol list: US10Y on-the-run yield (CUSIP 91282CRX1), hours 02:30-17:00 ET, early closes at 14:00, minimum 2 publishers; separate constant-maturity par index CMUS10Y.
- https://hermes.pyth.network/v2/updates/price/latest (not opened): Pyth latest-price route: answered 401 without a key, not retried.
- https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr1188.pdf (full): Fleming, Liu and Nguyen, Staff Report 1188 (revised October 2026): intraday price pressure around auctions. Abstract, introduction, data notes and Table 2 were read.
- https://libertystreeteconomics.newyorkfed.org/2026/09/treasury-trading-at-the-close/ (full): Dyer, Fleming and Shachar (2026-09-22): on-the-run volume share near 3 PM and 4 PM strikes, month-end concentration.
- https://www.treasurydirect.gov/TA_WS/securities/auctioned?format=json&type=Note&days=120 (full): TreasuryDirect auction records: 20 note auctions in 120 days, closing time, high yield, results time stamps.
- https://people.maths.ox.ac.uk/howison/papers/discbarrier.pdf (abstract): Howison and Steinberg on the Broadie-Glasserman-Kou shift for discretely sampled barriers, beta about 0.5826 (introduction read).
- https://econpapers.repec.org/RePEc:wly:jfutmk:v:27:y:2007:i:11:p:1021-1051 (abstract): Brandt, Kavajecz and Underwood (2007), price discovery in Treasury futures and cash.
- https://www.cftc.gov/filings/ptc/ptc11192655645.pdf (snippet): Kalshi 10-year yield perpetual filing; cftc.gov answered 403, search text only.
- https://www.cftc.gov/filings/orgrules/rules07312613569.pdf (snippet): ForecastEx 10YRY terms, H.15 at 3:15 PM CT; search text in this run.
- https://www.cmegroup.com/education/courses/understanding-micro-futures-contracts-at-cme-group/micro-rates-products/yield-futures-overview.html (snippet): CME yield futures: daily settlement at 3:00 PM ET to BrokerTec benchmarks; page answered 503, search text only.
- https://www.sifma.org/resources/news/press-releases/sifma-recommends-an-early-market-close-on-july-3-and-a-full-market-close-on-july-4-in-the-u-s-in-observance-of-the-independence-day-holiday-2025/ (snippet): SIFMA early-close recommendations at 2:00 PM.
- https://api.elections.kalshi.com/trade-api/v2/markets?series_ticker=KX10YRRATE15M (not opened): Kalshi public markets route: answered 429 on the first call, not retried.
