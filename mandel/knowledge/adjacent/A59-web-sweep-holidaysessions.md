# Holiday sessions: what US stocks, volatility and options do around exchange holidays and early closes (web sweep)

- **Authors / kind:** literature, venue and archive survey around T-349 (pre-holiday IWM, supported) and its paper arm T-567. Lead sources: Ko and Yang's replication of Ariel (1990), Jones and Shemesh, Terstegge, Cboe's VIX methodology, NYSE and Kalshi calendars.
- **Links:** https://cfr.ivo-welch.org/published/papers/ko2021pre.pdf · https://ideas.repec.org/a/bla/jfinan/v73y2018i2p861-900.html · https://fmai.memberclicks.net/assets/docs/Derivatives2025/Terstegge.pdf · https://cdn.cboe.com/resources/indices/Cboe_Volatility_Index_Mathematics_Methodology.pdf · https://help.kalshi.com/en/articles/19008076
- **Coverage confidence:** 0.37 (10 of 27 cited sources opened in full).
- **Date researched:** 2026-12-24. **How much was read:** 10 sources in full, 11 at abstract or section level, 4 as search snippets, 2 not opened. Mandel's recorded runs, the T-349 harness, `mandel/live/wide.py` and the archive index were read too. No new return was computed: only calendar counts and file coverage.
- **Selected because:** T-567 took its first position on 2026-12-23, and it rests on a result with p 0.0476 and a weak first half.

## What it says

- **The pre-holiday premium moved to small firms.** Ko and Yang (CRSP): the value-weighted pre-holiday mean was 0.37% in 1963-1982 and 0.14% in 1983-2019. The t-statistic for the difference fell from 7.03 to 1.92, and it is 1.19 from 1990. The equal-weighted mean was 0.49%, then 0.37%.
- **Other replications agree on decay.** Keef and Roush: strong in the S&P 500 to 1987, much smaller after. Robins and Smith: gone after 1978 in the market and large caps, unstable in small caps. Chong et al. report a reversal in 1991-1997 (snippet).
- **Mandel's record.** T-349: IWM +12.3 bps against other days, p 0.0476, halves +2.6 and +20.7. The first half is weak where the literature says the effect was fading, and the second half is the strong one. That is not a clean pattern.
- **Half of it is the turn of the month.** From the calendar alone, 109 of the 238 events fall inside T-59's window (last 4, first 3 sessions). To the end of 2026 the counts are: Independence Day 27 of 27, New Year 24 of 24, Labor Day 23 of 27, Thanksgiving 15 of 27, Memorial Day 14 of 26, Good Friday 8 of 26. King, Washington, Juneteenth and Christmas have none.
- **Which holidays.** Recorded IWM means: Good Friday +71.5 bps, Thanksgiving +42.7, Christmas +31.3, New Year -45.3. A test for equal means gives about 15.6 on 9 degrees of freedom, p about 0.08. The spread is not established.
- **The Santa window is not a third effect.** It is the last five sessions of December and the first two of January. T-59 covers six of those seven days. The day left over was the pre-Christmas session in 29 of 34 years since 1993. In 2026 it is 24 December, which is the T-567 trade. T-350 and T-440 already failed.
- **Early closes.** NYSE shuts at 13:00 on 27 November and 24 December 2026, then once in 2027 (26 November). There were 59 such sessions from 2000 and 20 from 2018. Russell Investments puts volume at about 45% of normal the day after Thanksgiving. No study of half-day auctions was found.
- **Variance over closures.** French and Roll: variance comes mostly in trading hours. T-511's record: a holiday gap of four or five days has 1.146 times the variance of one weeknight.
- **Options over closures.** Jones and Shemesh: option returns are lower over nontrading periods. Terstegge ties this to dealers who cannot hedge. Mandel's T-592 did not confirm it for weekends in the PUT index. The same run already reports the holiday closures: 125 intervals, mean residual +2.70 bps against -0.36 on weekdays, with no test attached.
- **The VIX clock.** Cboe counts calendar minutes for VIX and business minutes for VIX1D. A closure inside the 30-day window therefore holds VIX down until it has passed, and VIX rises after. The effect builds as the holiday enters the window, not on the last day before it. CXO finds +1.5% the day after, and VXX does not capture it.
- **What trades on Christmas Day.** Kalshi's index perps keep regular hours on 24 and 25 December, while its stock perps close at 13:00 on the 24th and stay shut on the 25th. The CFTC filing says no premium or funding is computed while the index is not. On Thanksgiving 2026 the US500 perp's hourly closing spread stayed at or under 3.4 bps from 13:00 to 19:00 ET.

## Evidence quality

**Rating: mixed.** The decay evidence is peer reviewed and consistent for large caps. The small-cap claim rests on equal-weighted indices that no small account can trade. Ariel, Lakonishok and Smidt, and French 1980 were not opened. The option papers were read as abstracts. The perp has eleven weeks of history and no literature.

## What Mandel adopts

Eight of the twelve candidates survived the check. Priors are the verifier's.

- `preholiday-size-gradient-french-1991`: the size sort on value weights since 1991. Prior 0.38. The only holiday test here on data nobody has read yet.
- `preholiday-iwm-net-of-month-position`: says whether T-349 is its own effect or T-59 seen again. Prior 0.10, because a pass needs about 12.6 bps after the controls.
- `iwm-overnight-paper-arm-holiday-nights`: a forward read of IWM nights. T-549 and T-920 support them on overlapping history. It can be scored from official prints with no orders. Prior 0.33.
- `kalshi-index-perp-while-cme-shut`: the new market. Kalshi's index perps trade while CME is shut. A placebo hour was added, since midpoint noise alone lowers the slope. Prior 0.12.
- `vix-holiday-calendar-clock`: a data correction for VIX gates after a closure, now measured against the same weekday. Prior 0.60.
- `btc-us-session-variance-on-nyse-holidays`: variance only, no direction. The first statistic favoured a pass by construction and was replaced. Prior 0.70.
- `early-close-iwm-closing-cost`: spread and close gap on 13:00 sessions. Prior 0.82.
- `preholiday-iwm-day-leg-vs-night-leg`: where the return sits. A description of seen data. Prior 0.12.

## What Mandel holds loosely or rejects

- `putwrite-index-holiday-closure-residual`: T-592 already recorded the number, and the proposed 3 bps bar sat just under it.
- `preholiday-iwm-minus-beta-spy`: T-349 records IWM +12.3 and SPY +7.4 bps, so the hedged figure is already under its bar.
- `vx-short-over-holiday-closure`: futures anticipate the move, and no order would follow a pass.
- `which-holiday-persistence-no-pruning`: no outcome changes what T-567 does.
- A Santa Claus arm. It would be double counting T-59 and T-567, and T-440 failed.
- Trading only the best holidays. Ten groups were looked at and the spread may be noise.
- The holiday straddle. T-526 (blocked) already covers it with quotes. It should log closures apart from weekends. DoltHub's SPY chains were Monday, Wednesday and Friday only in 2020-2023, so past holiday marks are thin.
- OptionMetrics' weekend put selling. It charges no costs, does not state which side of the quote it uses, and its Monday skew is -3.1.
- Buying bitcoin after US holidays. The figure is from a vendor page that refused us, and T-349's own secondary found no return difference on the holiday.
- The three-days-before rule from the futures paper. One significant day among many is a forking path. It is a named secondary only.

## Design implications

- **What a year cannot settle.** There are nine or ten events a year. With an event SD of 118.8 bps, 27 events (T-567's read) have a standard error of 23 bps. If the true net is 14 bps, the mean is positive about 73% of the time. If it is zero, it is positive half the time. Detecting 12.3 bps at t 1.65 needs about 254 events, or 27 years. There are too few events: no holiday arm can be decided in 2027.
- **What needs no new data:** the month-position test, the leg split, the early-close cost, the VIX clock and the BTC variance test. The French test needs one free file. The perp test has about 45 windows of its 120 already, since one-minute candles reach back to 7 October. The IWM night read needs about two years.
- **One day, one owner.** No session should be counted twice. In 2027 five of the nine pre-holiday sessions fall in the turn-of-month window: 25 March, 28 May, 2 July, 3 September and 24 November. Report the sleeve's return on those days once, not under two theories.
- **Two IWM arms need two books.** T-567 and an IWM night arm hold the same symbol. Use a separate paper account.
- **Data trap.** The archived 10-minute sessions carry 39 bars on 27 November 2026. The last bar is after-hours trade. On an early close use the 13:00 print.
- **Second trap.** Early rows of the VX archive have a settle of 0.0. Use the close there.
- **Capture now.** Save ES bars and the US500 perp candles across 24 to 28 December. It is the first Christmas for the product, with the reference market reported shut for a full weekday.
- **Next events for T-567:** entries 2026-12-30, 2027-01-14, 2027-02-11, 2027-03-24, 2027-05-27, 2027-06-16, 2027-07-01, 2027-09-02, 2027-11-23 and 2027-12-22. New Year's Day 2028 is a Saturday and is not observed, so 31 December 2027 is not an event.

## Sources used

- Ko and Yang, The Pre-Holiday Premium of Ariel (1990) Has Largely Become A Small-Firm Effect Out of Sample (Critical Finance Review 13). CRSP 1963-1982 and 1983-2019, 296 later pre-holidays (full): https://cfr.ivo-welch.org/published/papers/ko2021pre.pdf
- Interview on Robins and Smith: CRSP and French size quintiles 1926-2017, structural breaks; gone after 1978 for the market and large caps, unstable for small caps (full): https://knowledge.wpcarey.asu.edu/20190311-dont-bet-holiday-effect-boost-market-returns
- Keef and Roush 2005: S&P 500 1930-1999, strong pre-holiday effect to 1987, greatly reduced after (abstract): https://ideas.repec.org/a/taf/apfiec/v15y2005i2p107-119.html
- Chong, Hudson, Keasey and Littler 2005: reversal in 1991-1997, elimination in 1997-2003 (repository page refused, 403) (snippet): https://econbiz.de/Record/pre-holiday-effects-international-evidence-on-the-decline-and-reversal-of-a-stock-market-anomaly-chong-ryan/10005311529
- Kim and Park 1994: effect on NYSE, AMEX, NASDAQ, UK and Japan; no size effect in pre-holiday means (abstract): https://cambridge.org/core/journals/journal-of-financial-and-quantitative-analysis/article/holiday-effects-and-stock-returns-further-evidence/7D99DF3FE94C1636B773FAFA751937C5
- Holiday Effects in the US Equity Futures Markets: Russell 2000 and S&P 500 futures 1993-2020; stronger for small caps, only the third day before is significant (abstract): https://www.ubplj.org/index.php/jpm/article/view/1964
- French and Roll 1986: variance is far higher in trading hours; returns around exchange holidays point to private information (abstract): https://authors.library.caltech.edu/95112
- Jones and Shemesh 2018, Journal of Finance 73(2): option returns are lower over nontrading periods, mostly weekends, read as mispricing (abstract): https://ideas.repec.org/a/bla/jfinan/v73y2018i2p861-900.html
- Muravyev and Ni 2020: delta-hedged S&P 500 option returns about -1% overnight and +0.3% intraday (abstract): https://ideas.repec.org/a/eee/jfinec/v136y2020i1p219-238.html
- Terstegge 2025, Intermediary Option Pricing: abstract, introduction and data section read. Weekend option losses persist after 2006; E-mini runs Sunday 18:00 to Friday 17:00 with a 17:00-18:00 break (abstract): https://fmai.memberclicks.net/assets/docs/Derivatives2025/Terstegge.pdf
- OptionMetrics: 1-day SPX puts sold 2018-2025, weekend trades carry most of the return; no costs, holidays not addressed (full): https://optionmetrics.com/blog/selling-saturdays-weekend-risk-premia-in-1dte-put-write-strategies/
- Cboe volatility index mathematics: time to expiry in calendar minutes over a 365-day year (time section read) (abstract): https://cdn.cboe.com/resources/indices/Cboe_Volatility_Index_Mathematics_Methodology.pdf
- Cboe VIX1D methodology: business minutes, 252 x 405 a year (time and dissemination sections read) (abstract): https://cdn.cboe.com/resources/indices/governance/Volatility_Index_Methodology_Cboe_1-Day_Volatility_Index.pdf
- CXO Advisory: VIX rises 1.5% on average the day after holidays, VXX does not capture it (public part; study is behind a paywall) (abstract): https://www.cxoadvisory.com/volatility-effects/vix-behavior-around-holidays/
- Rhoads: spot VIX uses calendar days and faces a headwind into a long weekend (full): https://russellrhoads.substack.com/p/why-the-vix-future-premium-to-spot
- NYSE holidays and 13:00 early closes 2026-2028 (full): https://www.nyse.com/markets/hours-calendars
- Alpaca order types: cls cutoff 15:50, opg cutoff 09:28; early closes not covered on the page (full): https://docs.alpaca.markets/us/docs/orders-at-alpaca
- Russell Investments: US equity volume about 80% of normal the day before Thanksgiving, about 45% the day after (full): https://russellinvestments.com/content/ri/us/en/insights/russell-research/2026/11/holiday-trading-effect.html
- Ken French data library: Portfolios Formed on Size [Daily], free CSV (full): https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html
- Kalshi perps trading hours: index perps keep regular hours on 24, 25 and 31 December and 1 January; stock perps close (full): https://help.kalshi.com/en/articles/19008076
- Kalshi US500 perpetual filing at the CFTC: index not calculated outside regular hours or on holidays; no premium or funding then (relevant sections read) (abstract): https://www.cftc.gov/filings/ptc/ptc08182617972.pdf
- Live keyless reads 2026-12-24: markets, schedules, trades and hourly candles with bid and ask for KXUS500PERP and KXUS2000PERP (full): https://external-api.kalshi.com/trade-api/v2/margin/markets
- CME holiday hours (page answered 503). Third-party snippets: index futures close 13:15 ET on 24 December and do not trade on 25 December (snippet): https://www.cmegroup.com/trading-hours.html
- CoinGecko 2013-2026: BTC next-day return +0.77% after US federal holidays against +0.19% (page refused, 403) (snippet): https://www.coingecko.com/learn/best-days-to-buy-bitcoin
- Thesis citing Ariel: the excess accrues during the day before the holiday, not at the open or close (page is behind a bot check) (snippet): https://run.unl.pt/bitstreams/e4f74902-309f-431d-b4f7-17ea2d328e42/download
- Lakonishok and Smidt 1988, cited through Ko and Yang (not opened): Review of Financial Studies 1, 403-425
- French 1980 weekend effect, cited through Ko and Yang's reference list (not opened): Journal of Financial Economics 8, 55-69
