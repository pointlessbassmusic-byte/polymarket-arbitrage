# Overnight stock trading in the US: what the night session is, and where the overnight premium sits (web sweep, nightstocks)

- **Authors / kind:** venue, data and literature survey around T-549, T-920 and T-955 (overnight returns of QQQ, IWM, GLD and SLV, supported) and the paper arms T-559 and T-957. Lead sources: Boyarchenko, Larsen and Whelan, "The Disappearing Overnight Drift" (New York Fed, July 2026) and SR 917; Lou, Polk and Skouras, "The Day Destroys the Night, Night Extends the Day" (May 2026); Eaton, Shkilko and Werner, "Nocturnal Trading" (December 2025); Bondarenko and Muravyev (JFQA 2023). Venue facts: NYSE Arca RM-26-08, the Cboe EDGX overnight FAQ, a WilmerHale alert, and Alpaca's documentation.
- **Links:** https://libertystreeteconomics.newyorkfed.org/2026/07/the-disappearing-overnight-drift/ · https://personal.lse.ac.uk/POLK/research/LPS_ClientelePerspectiveOnEquityPremium_20260603.pdf · https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr917.pdf · https://www.aeaweb.org/conference/2026/program/paper/kRz7yE6Q · https://www.nyse.com/publicdocs/nyse/markets/nyse-arca/rule-interpretations/2026/Extended_Hours_Trading_(Arca_Equities)_(11.10.2026).pdf · https://www.cboe.com/document/tech-spec/content/technical-specifications/cboe-u.s.-equities-overnight-trading-faq/cboe-edgx-equities-overnight-trading-faq · https://docs.alpaca.markets/us/docs/nms-exchanges-235-overnight-dec-6-2026-faq · https://docs.alpaca.markets/us/docs/245-trading-for-trading-api
- **Coverage confidence:** 0.73 (27 of 37 cited sources opened in full text; the verifier added three. 2 at abstract level, 3 from search snippets, 5 not opened.)
- **Date researched:** 2026-12-25. **How much was read:** the Alpaca pages were read in full. The New York Fed post, the Cboe FAQ, the WilmerHale alert, the Nasdaq alert and the trade press were read through a page reader that returns extracts. The five long papers were opened in full text but read in part: introductions, cost and price-discovery sections, and the tables named below. The NYSE Arca memo was read through its trade-date section. The SEC staff memo, two Nasdaq articles, Axios and Alpha Architect refused this machine and were left alone.
- **Selected because:** much of the return Mandel has confirmed accrues between close and open, and Mandel has only ever measured that night as one block. Since 6 December 2026 the night has public quotes.

## What it says

### The sessions

- **Private venues, 20:00 to 04:00 ET, Sunday to Friday.** Blue Ocean, Bruce, IBKR Eos and MOON. In August 2026 overnight trading averaged 144.6 million shares and $7.4 billion a session, 0.9% of market share volume. Blue Ocean had 93.7 million shares, about 65%. Bruce had about 9%. The ten most traded securities were 43.4% of the night against 10.3% in the day. These are SEC staff numbers quoted by the trade press; the memo itself was not opened.
- **Exchanges, 21:00 to 04:00 ET, live since Sunday 6 December 2026.** Nasdaq, NYSE Arca, Cboe EDGX, MEMX and 24X. All pause at 20:00 to 21:00 ET Monday to Thursday. Alpaca calls this the maintenance pause. Only private venues trade then. About 20% of night volume falls in that hour, per Citadel Securities research quoted in the press.
- **First week.** About $40.6 billion traded, 0.83% of daytime turnover. Exchanges took about 31%. Institutions were 7%. Spreads matched the day on some venues and were hundreds of basis points wider on others. One analytics firm, one press report.
- **Orders.** Limit orders only. NYSE Arca rejects market, pegged and market-on-open orders overnight and has no opening auction at 21:00. Access is through a member broker.
- **Clearing.** NSCC has cleared 24 hours, five days a week since 29 June 2026. The trade-date roll is at 20:00. A trade at 21:00 on Monday is a Tuesday trade and settles on Wednesday.
- **Halts and bands.** The night has static price bands: 20% beyond the lower and higher of two reference prices, at least $3.00 for stocks at $1.00 or more, scaled for leveraged funds. Touching a band does not pause trading. A regulatory halt lasts the whole night.
- **Corporate-action nights.** Splits, symbol and CUSIP changes, mergers, spin-offs and large dividends (EDGX: at least 25% of the close) are halted all night and reopen at 08:00 ET. A share bought after 20:00 on the eve of the ex-date does not earn the dividend, because it is already an ex-date trade.
- **Holidays.** No session starts on the evening before a weekday holiday. NYSE Arca and EDGX reopen at 21:00 on the holiday itself. Early-close days differ by venue: Alpaca says the night runs in full on half-days, and EDGX says no session begins on an early-close day. Check each case.
- **Weekend.** Bruce ATS ran its first weekend session from Friday 11 December 2026, 20:00 ET to Monday 04:00 ET. Moomoo and Clear Street had clients in it. Alpaca did one proof-of-concept trade and expects client access in the first quarter of 2027. Another press report calls that session a test, with the offer from January.
- **Fees.** EDGX plans no separate night charge. Nasdaq applies its pre-market sub-dollar rates. No night fee table for shares above $1.00 was read. Alpaca passes on two equity regulatory fees and rounds the daily total up to a cent, which is material on one share.

### What Alpaca's present entitlement can and cannot serve

- **Can, on the free Basic plan, per its documentation:** SIP quotes, trades and bars since 2016 except the latest 15 minutes, at 200 calls a minute. Historical Blue Ocean quotes, trades and bars with feed=boats, 15 minutes delayed. SIP data for 21:00 to 04:00 from 6 December 2026, 15 minutes delayed.
- **Cannot:** real-time SIP or Blue Ocean quotes. Those need Algo Trader Plus, listed at $99 a month. No combined exchange and private-venue book exists. The SIP has no night quotes before 6 December 2026.
- **Trap:** feed=overnight is a derived, indicative feed. Its trades are adjusted to fit the spread. It serves latest values only. It must never score a test.
- **Unknown:** how far back feed=boats goes, which plan covers feed=bruce, and whether paper accounts accept overnight orders. The paper page lists pre-market and after-hours only. It also says order size is not checked against the quote, and queue position, fees and dividends are not simulated.
- Nothing was called on Alpaca in this run. All of the above is documentation, not a test of the account.

### Where the premium sits

- **The European open was the answer and may not be any more.** The hour 02:00 to 03:00 ET averaged about 3.7% a year in 1998-2020, over 60% of the future's 5.9%. In 2021-2025, 1,245 days, it averaged close to zero, also in the Nasdaq and Dow futures. The authors call it the disappearing overnight drift. They blame smaller closing imbalances: dispersion fell from 6.5% to 2.9%. Volatility and overnight volume share barely moved.
- **Costs already ate it.** In SR 917's Table IX (2004-2020) the 02:00-03:00 trade has a Sharpe ratio of 1.10 before spreads and -0.54 after. Holding 01:30-03:30 only after negative closing flow had 1.10 after spreads. The plain 16:15-to-08:30 hold fell from 4.62% to 0.38% a year at quoted futures costs.
- **A conflict in the literature.** Bondarenko and Muravyev's abstract says four hours around the European open hold nearly all of the average return and stay attractive after costs. Their sample ends around 2020.
- **The morning is the new suspect.** Lou, Polk and Skouras find that smoothed overnight returns forecast the market with a negative sign: t -5.4 and R2 16% on quarterly SPY returns. In futures the signal lives in 07:00-10:00 ET (t -4.46). The European window has t -0.78. They read it as an overnight clientele of households. This says where the forecast sits, not where the mean return sits.
- **Mandel's own hint.** T-659's record has an unconditional 02:00-03:00 ES mean, after costs, of about -0.2 bp on 377 nights from 2024. Its hour table was seen, so those nights are not blind for ES.
- **Price discovery is not a premium.** Eaton et al. put about 24% of macro ETF price discovery and 11% of index ETF price discovery in 20:00-04:00 in January to May 2024. Bogousslavsky answers that futures trade all night, so this may be the same news on a second screen.
- **Costs of the night itself.** In that sample quoted spreads averaged 7.56 bp at night, 3.42 in regular hours, 8.43 pre-market and 7.18 after hours. Net profits of night traders were near zero unless held for months. Night moves did not reverse within 90 days.
- **A live test that failed.** NightShares ran funds that held the night in futures from June 2022 and closed them fourteen months later. The New York Fed post notes that fund-specific costs may have mattered.

## Evidence quality

**Rating: mixed.** The venue rules are rigorous: an exchange memo, an exchange FAQ and the broker's own pages. The fading of the European hour is strong evidence, because the authors of the effect report it on five years of new data. The forecast by Lou, Polk and Skouras rests on 108 quarters (1997 to 2023; its trading test uses 96) and a seven-year half-life, which is few independent cycles. The night-market evidence is one data set, five months of 2024, one venue, before exchanges entered. First-week numbers come from one press report. No source found measures the post-2018 ETF night by clock at quotes. That gap is the first job here.

## What Mandel adopts

- **equity-night-five-leg-quote-split:** where QQQ and IWM earn the night. Five legs at quotes on about 2,248 nights that already passed T-920.
- **gld-slv-night-leg-split-quotes:** the same split for gold and silver. It avoids the contract rolls that left T-892 at 262 sessions. T-935 points against a large dark leg: gold from the close to the London PM price made only +1.65 bp (t 0.87).
- **night-prints-daily-bar-integrity-audit:** check that night prints have not entered Yahoo's daily open since 7 December 2026. Run this first. Yahoo's open already missed the first hourly bar by more than 5 bp on 8.4% of days before the change, so the test looks for the night print's signature, not for a perfect match.
- **boats-night-spread-size-census:** spread and touch size at five night marks before any night strategy.
- **exchange-entry-night-spread-diff-in-diff:** did five exchanges tighten the night. The maintenance pause hour is the control. Only standard-time nights are used: when US clocks change on 1 November, the Tokyo and Seoul opens move from 20:00 to 19:00 ET, straight out of the control hour.
- **boats-qqq-vs-nq-implied-gap-night:** thin retail venue against the deep future on the same index. Low prior.
- **smoothed-overnight-return-forecasts-premium-qqq-iwm:** smoothed overnight returns as a slow forecast of the premium.
- **weekend-ats-qqq-vs-sunday-futures-reopen:** the session has existed since 11 December 2026; the test waits for a readable quote feed and 52 weekends.

## What Mandel holds loosely or rejects

- Dropped by the verifier: the dark leg after a weak last hour. T-428 and T-664 already failed on this reversal, the authors say the window is flat, and a split of about 1,250 nights cannot see an effect of one or two basis points.
- Dropped by the verifier: a one-share GLD paper record in the night. Alpaca's paper fills do not check size and the documentation does not mention overnight paper orders. The quote census gives the cost without orders.
- Dropped by the verifier: day reversal of retail night moves. The primary source reports no reversal for 90 days.
- Any new 02:00-03:00 long. T-659 was inconclusive, the authors say the drift is gone, and the spread was larger than the hour's return even when it existed.
- "The night session lets us harvest the premium." If the return sits in the pre-market or at the open, buying at 21:00 and selling at 03:50 pays two night spreads for the empty part.
- Moving T-559 or T-957 out of the auctions. An auction pays no quoted spread. No alternative entry or exit should be tried until the leg split and the census are in.
- A before-and-after test of the premium around 6 December 2026. A year of nights cannot see it (below).
- Maker quoting in the night. Realized spreads were negative at five minutes in 2024 (-18.45 bp in the paper's text, -18.54 in its table), so resting orders lost to the flow.
- Spread figures for all stocks as a guide to index ETFs. They mix thin names with deep ones.
- Trade-press volume shares as exact. The SEC memo was not opened.
- Cooper, Cliff and Gulen (2008) as a source. Only a citation was seen. Haghani, Ragulin and Dewey were seen in a snippet.

## Design implications

- **Order of work.** First the night prints audit, because every overnight verdict depends on the open. Then the depth probe and spread census. Then the five-leg split, once, on marks fixed today.
- **What a year of nights cannot settle.** Two numbers from Mandel's own records set the scale. QQQ's nightly SD is about 82 bp (backed out of X-3aee7d3f's interval) and GLD's about 77 bp (from X-b9db2dd0's t). At 250 nights the standard error is about 5 bp. The means are 5.6 and 5.4 bp. The smallest mean a year can find with 80% power at one-sided 5% is about 13 bp for QQQ and 12 bp for GLD. Seeing the historical mean with that power needs about 1,340 QQQ nights or 1,270 GLD nights, over five years.
- So one year cannot settle: whether the premium is alive, whether it moved after exchanges entered, or whether QQQM or GLD pays at night. T-957's return read at 500 nights has power of about 0.47 if GLD keeps its past mean. T-559's QQQM slot at 250 nights and a one-sided 10% test has about 0.28 if it keeps QQQ's past net mean of 3.6 bp. A miss on either is weak evidence.
- One year can settle: fill rates, quoted cost, spread changes, data errors, and gross venue gaps.
- Use history for return questions. The SIP archive gives about 2,248 nights at quotes from 2018. The dark leg needs only its two ends, 19:55 and 04:15, both inside old SIP hours. No night quotes are needed to measure it.
- Print leg SDs and detectable means before leg means. The dark leg is calmer than the full night, so it has more power per night. How much more is not yet known.
- Add dividends to the leg that crosses 20:00 on the eve of the ex-date.
- Night bars now exist in vendor data. Any harness that takes the first bar of a UTC day or a trade date must filter to 09:30.
- The two ETF pairs and all legs are one family with the older overnight rows. Twelve windows would be easy to fish; the marks and the pass bars are fixed in the research file.
- Overnight halts mean a night position in a splitting or merging name cannot be sold until 08:00. Keep any night record to broad funds.

## Sources used

- Boyarchenko, Larsen, Whelan, New York Fed blog, 1 July 2026: the 02:00-03:00 drift is flat in 2021-2025. https://libertystreeteconomics.newyorkfed.org/2026/07/the-disappearing-overnight-drift/ (full)
- Boyarchenko, Larsen, Whelan, The Overnight Drift, SR 917 (introduction, trading strategies and Table IX read). https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr917.pdf (full)
- Lou, Polk, Skouras, May 2026: smoothed overnight returns forecast the equity premium (introduction, Section 5.5, Table XI read). https://personal.lse.ac.uk/POLK/research/LPS_ClientelePerspectiveOnEquityPremium_20260603.pdf (full)
- Bondarenko and Muravyev, JFQA 2023: four hours around the European open. https://ideas.repec.org/a/cup/jfinqa/v58y2023i3p939-967_1.html (abstract)
- Eaton, Shkilko, Werner, Nocturnal Trading, December 2025 version (introduction, spreads, price discovery, conclusion read). https://www.aeaweb.org/conference/2026/program/paper/kRz7yE6Q (full)
- Bogousslavsky, discussion of Nocturnal Trading, 2026. https://bogousslavsky.github.io/files/ITAM_2026_discussion.pdf (full)
- Wang and Liu, 2026: 24/7 equity perpetuals and stock reopenings (abstract, introduction and session clock read). https://arxiv.org/pdf/2611.41257 (full)
- Dubach, 2026: earnings price discovery outside regular hours (abstract, introduction and data section read). https://arxiv.org/pdf/2611.39750 (full)
- Alpaca 24/5 trading page: hours, orders, feeds, trade dates. https://docs.alpaca.markets/us/docs/245-trading-for-trading-api (full)
- Alpaca market-data plans. https://docs.alpaca.markets/us/docs/about-market-data-api (full)
- Alpaca FAQ on the 6 December 2026 exchange sessions. https://docs.alpaca.markets/us/docs/nms-exchanges-235-overnight-dec-6-2026-faq (full)
- Alpaca historical stock data: feed descriptions. https://docs.alpaca.markets/us/docs/historical-stock-data-1 (full)
- Alpaca historical bars reference: sip, iex, boats, bruce, otc feeds. https://docs.alpaca.markets/us/reference/stockbars (full)
- Alpaca paper trading rules and assumptions. https://docs.alpaca.markets/us/docs/paper-trading (full)
- Alpaca regulatory fees. https://docs.alpaca.markets/us/docs/regulatory-fees (full)
- NYSE Arca RM-26-08, 10 November 2026 (sessions, order types, trade dates read). https://www.nyse.com/publicdocs/nyse/markets/nyse-arca/rule-interpretations/2026/Extended_Hours_Trading_(Arca_Equities)_(11.10.2026).pdf (full)
- Cboe EDGX overnight trading FAQ, 3 December 2026. https://www.cboe.com/document/tech-spec/content/technical-specifications/cboe-u.s.-equities-overnight-trading-faq/cboe-edgx-equities-overnight-trading-faq (full)
- WilmerHale alert, 29 September 2026: clearing, halts, price bands, tape hours. https://www.wilmerhale.com/en/insights/client-alerts/20260929-23x5-trading-comes-to-us-exchanges-what-firms-should-know-before-launch (full)
- Traders Magazine, December 2026: launch, August volumes, spread multiples. https://www.tradersmagazine.com/featured_articles/23-5-trading-goes-live-as-exchanges-compete-for-overnight-liquidity/ (full)
- Finance Magnates, December 2026: venue shares, 24X history. https://financemagnates.com/institutional-forex/exchanges/five-us-exchanges-open-for-23-hour-trading-but-nights-draw-under-1-of-volume (full)
- Zawya, December 2026: first-week turnover. https://www.zawya.com/en/capital-markets/americas/round-the-clock-us-stock-trading-starts-slow-but-american-market-rumbles-across-asia-2983875 (full)
- NYSE data insights, 2025: what trades overnight and when. https://www.nyse.com/data-insights/night-moves-what-trades-and-when-in--the-overnight-market (full)
- SEC staff memo on overnight trading, September 2026. https://www.sec.gov/files/2026_TM_Overnight_Trading_Roundtable_Memo_090926.pdf (not opened)
- Haghani, Ragulin, Dewey, Night Moves, JOIM 2024. https://joim.com/article/night-moves-is-the-overnight-drift-the-grandmother-of-all-market-anomalies/ (snippet)
- NightShares NSPY and NIWM closing, 2023. https://www.wealthmanagement.com/etfs/night-effect-etfs-shut-down-overnight-stock-returns-elusive (snippet)
- Nocturnal Trading, March 2025 version (introduction and background read). https://haslam.utk.edu/wp-content/uploads/2024/11/Eaton-Paper.pdf (full)
- Alpaca announcement, 3 December 2026. https://alpaca.markets/blog/alpaca-enables-23-5-trading/ (full)
- Nasdaq price alert: night session uses pre-market rates for sub-dollar shares. https://www.nasdaqtrader.com/TraderNews.aspx?id=ETA2026-73 (full)
- Nasdaq article on overnight volatility (503). https://www.nasdaq.com/articles/just-how-volatile-are-us-stocks-overnight (not opened)
- Nasdaq article on 24-hour data (503). https://www.nasdaq.com/articles/looking-all-day-data-24-hour-trading (not opened)
- Alpha Architect summary (403). https://alphaarchitect.com/market-return-around-the-clock/ (not opened)
- Axios on the launch (403). https://axios.com/2026/12/04/overnight-trading-stocks-sec (not opened)
- Concretum note, 2026; paywalled after the introduction. https://concretumgroup.com/exploiting-the-overnight-risk-premium/ (abstract)
- Cites Cooper, Cliff and Gulen 2008; the 2008 paper itself was not found or opened. https://arxiv.org/html/2507.04481v1 (snippet)
- Markets Media, December 2026: first continuous weekend session on Bruce ATS. https://www.marketsmedia.com/bruce-markets-launches-first-continuous-weekend-u-s-equities-trading/ (full)
- Finance Magnates, December 2026: who could trade in the first weekend session. https://financemagnates.com/forex/brokers/us-stocks-trade-through-a-weekend-for-the-first-time-without-robinhood (full)
- Blue Ocean, 4 November 2025: Korean brokers, suspended since 16 August 2024, resumed. https://blueocean-tech.io/2025/11/04/blue-ocean-korea-trading-resumes/ (full)
- Mandel records: X-3aee7d3f, X-333347db, X-b9db2dd0, X-62c4a080, X-4110932d, X-774eeb53 (statistics read; power figures above are computed from them in this run).
