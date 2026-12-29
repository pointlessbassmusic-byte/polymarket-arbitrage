# The late move before a 15-minute window opens: a strike that is an average, a head start anyone can see, and how fast short binaries price it (web sweep, openhead lane)

- **Authors / kind:** survey of papers on averaged settlement and fixing windows, plus venue documents and arithmetic done here. Lead papers: Cowles and Working 1960 (averages of a random series); Kuttner (fed funds futures and the monthly average); Evans (the 4 pm currency fix); Dai, Jia and Yu (settlement of 5-minute contracts); Broadie, Glasserman and Kou (barriers checked at intervals).
- **Links:** https://cowles.yale.edu/sites/default/files/2022-08/cowles-p159.pdf · https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr99.pdf · https://mpra.ub.uni-muenchen.de/81583/1/MPRA_paper_81583.pdf · https://skbi.smu.edu.sg/sites/skbi.smu.edu.sg/files/Research/Settlement%20Manipulation%20in%20Prediction%20Markets.pdf · https://docs.polymarket.us/faqs/crypto-faqs.md
- **Coverage confidence:** 0.38 (12 of 32 cited sources opened in full; 11 at abstract level, 5 from search results or file headers, 4 refused).
- **Date researched:** 2026-12-29. **How much was read:** the full papers were downloaded as text and the abstract and the sections used here were read, not cover to cover. Venue pages were read as text. No turn rate, contract price or result was computed from market data, so no future test is spent. Figures marked "computed here" come from a simulated random walk.
- **Selected because:** T-1165 found that a model picks which runs turn, and its whole gain was the last minute before the open. That points at the strike, which is an average.

## What it says

- **The contract.** Kalshi and Polymarket US compare two 60-second averages. One ends at the open and one at the close. A tie settles Up on Polymarket US. It is an Asian-style digital: a digital on an average, with an average as its strike.
- **The head start.** At the open the strike is about 30 seconds old. Spot has moved since. On a random walk that gap has an sd of 4.42 one-second sds. The chance of Up then differs from 50% by 4.8 points on average in a 15-minute window, 8.5 in a 5-minute window and 2.4 in an hourly one (computed here). This agrees with the two earlier sweeps.
- **The exact chance at the open.** It is the normal of gap over sigma times the root of 860.5 seconds. That is 841 seconds to the first settling value plus 19.5 for the averaging. For 5 minutes the figure is 260.5.
- **The common shortcut is almost right at the open.** Spot against strike with the full 900 seconds is wrong by 0.10 points on average and 0.5 at most. At 5 minutes it is 0.55 on average. So question one has a dull answer. The error that matters is leaving the gap out, not the clock.
- **The shortcut fails at the end.** With 60 seconds left it is 3.3 points off on average, with 30 seconds 4.3 (computed here). In 23% of windows it is more than 5 points off at 30 seconds. The exact sd there is 1.62 one-second sds, and the shortcut uses 5.48.
- **One candle shows most of it.** The last one-minute close-to-close move explains 74% of the gap, at half its size. The close less the four-price mean explains 90%. So anyone with a chart can see the head start.
- **It could explain T-1165 by itself.** On a random walk with no reversal at all, when the last minute's move toward one side is in its top third, that side goes on to win 55.6% of the time (computed here). T-1165's model reached 57.6% in its top third, against 54.0% for all runs. In bitcoin alone the model did not beat run size.
- **The effect is old.** In 1960 Cowles had to revise a 1937 finding of momentum. Working had shown him that monthly averages of a random series look like a trend. Part of the finding was the averaging.
- **A big market has the same shape.** Fed funds futures settle on a monthly average. Kuttner shows that the days already past must be undone before the price can be read. Late in the month a one basis point error becomes 15 or 30. No source opened shows that prices there ignored the fixed days.
- **Moves into a fixing often come back.** Evans finds that currency moves before the month-end 4 pm fix are followed by opposite ones. The coefficients run from -0.07 to -0.61. Three pairs are not significant at any horizon. Coins may do the same at the quarter hour. If so, a large head start is worth less than the formula says.
- **Averages have a price.** In Taiwan the stock market was most efficient when settlement used one price. An average deters pushing but costs quality.
- **The rule abroad changed in August.** The international venue's changelog says that from 2026-08-07 both the strike and the settlement are averages. A trade blog says only the close changed. The changelog is preferred. Before that date the strike was a single Chainlink price, so the pre-open move was worth nothing. The stored books of March to May are therefore a clean placebo, and the August date is a settlement-rule switch. Part of the placebo has been seen: in T-1094's stored fit the opening price moved 0.56c per unit of five-minute volatility in the last minute, about 1% of what a move after the open is worth.
- **Prices react fast in general.** Quotes on the international 15-minute book answer a large Binance move after a median 347 ms. A model with 43 features did not beat that book. No source splits this by time since the open.
- **The window opens early.** Polymarket US says a window trades from about 90 seconds before its start. With 10 seconds to go the gap already moves the fair chance by an sd of 4.5 points (computed here). Whether the pre-open book is awake is unknown.
- **A related trap.** One-Touch contracts there settle on a rolling 60-second mean without the top and bottom fifth. On a random walk about 20.5% of chart touches are not followed by a trimmed-mean touch within five minutes, and 12.2% not within fifteen (12,070 walks, computed here).
- **What a buyer would need.** Near 50c the Kalshi taker fee is 1.75c, and half of a 1c spread adds 0.5c. An average head start of 4.8c would have to be about 47% missing from the price. A two-sd one, 11.8c, would have to be 19% missing.

## Evidence quality

**Rating: mixed.** The arithmetic is exact for a random walk, and the settlement rules are primary. The theorem behind the head start is from 1960 and peer reviewed. The fixing papers cover currencies and futures, not coins. No paper was found that tests how a short binary prices the fixed part of an average. The claim that options are dear near an averaged expiry comes at second hand from a blog with no data. The best guess is that the crowd knows the strike.

## What Mandel adopts

- **updown15-exact-head-start-calibration-one-second:** check the formula itself first, on one-second prices.
- **updown15-run-reversal-net-of-exact-head-start:** what is left of the run effect when the visible part is taken out. Runs on stored candles today.
- **kxcoin15m-mid-weight-head-start-vs-first-minute-move:** the server job. An equal-weight test on Kalshi's stored first-minute prices. It uses no results, so it does not repeat T-1166.
- **intl-updown5-single-price-strike-pre-open-move-placebo:** the same test where the answer should be zero.
- **intl-updown5-price-response-by-second-after-open:** is more of a move still missing five seconds after the open than 65 seconds after it? Comparing the two cancels a clock error.
- **updown15-large-head-start-worth-less:** does spot come back after a large last-minute move? The null is zero whatever the volatility estimate.
- **pmus15-final-30s-exact-average-vs-shortcut-brier:** check the final-minute formula on real settlements before T-976 is read.
- **streak-bid-skip-head-start-against-shadow:** the live rule. It only flags. A pass allows a skip or a smaller order, nothing else.
- **pmus15-pre-open-book-ignores-fixed-part-of-strike:** held until a recorder shows that a pre-open book exists.
- **btc-one-touch-spot-touch-before-trimmed-mean:** a new market with the same trap. A chart touch is not a trimmed-mean touch.

## What Mandel holds loosely or rejects

- Dropped at review: intl-updown-average-switch-open-price-dispersion. Half of it repeats the placebo and the rest needs first-minute prices nobody has checked.
- Held loosely: any reading of T-1165 as a forecast. Until the head start is subtracted it may be mostly arithmetic.
- Held loosely: the random-walk figures. Real coins have jumps and their volatility rises at the quarter hour. The first test exists to check this.
- Held loosely: the blog claim that averaged options are overpriced near expiry.
- Rejected: a new trade on the shortcut's error at the open. It is a tenth of a cent.
- Rejected: buying the head start at the ask before T-982 and T-1166 are read. Both already ask if it pays.
- Rejected: any bigger bet after a pass. A live rule may only skip, cancel or shrink.
- Not proposed: the same test on CME bitcoin futures in their settlement hour. The rate is a mean of partition medians and the idea carries over, but the tick data is paid.
- Not proposed: runs, clock marks, other coins or book size at the open. Earlier lanes hold them.

## Design implications

**1. Order.** Run the calibration test and the final-30-seconds test first. If either fails, the clock or the basis is wrong and the price tests must wait.

**2. Subtract, do not sort.** Give each window its own exact chance and look at what is left. Sorting by the last minute mixes arithmetic with forecasting.

**3. Compare weights, not results.** One result has an sd of about 50 points. An equal-weight test needs only prices and spot, so a few thousand windows settle it.

**4. Clocks.** Coinbase and Binance stamp a candle by its open time. Kalshi stamps by the end. A one-second Binance candle stamped s closes at s+1, so the values of [T-60, T) are the closes stamped T-61 to T-2. The minute before the open B is the Coinbase candle stamped B-60. The first minute after it is stamped B at Coinbase and B+60 at Kalshi.

**5. Settlement value, by test.** Binance tests use the mean of Binance's 60 one-second values in [T-60, T). Coinbase tests use (open+high+low+close)/4 of the boundary minute, which agreed with the index in 97.07% of BTC windows in earlier work. The final-30-seconds test uses the venue's own settlement. The weight tests use none.

**6. Which 60 values.** Polymarket US counts from T-60 up to but not including T. Kalshi's feed page counts the closing value in and the first one out. T-979's settlements fit the first version. One value in 60 is small, but use the version that settles. The 860.5 seconds assume spot read with the last strike value; read one second later, at the open itself, it is 859.5.

**7. The candle's gap needs a factor.** When the settlement is a true 60-value average, multiply close less four-price mean by 1.063 and add 2 seconds of variance for the part it cannot see. When the settlement is itself the four-price mean, use no factor and 860.5 seconds: with the factor a random walk shows a slope of 0.93 instead of 1. Both are computed here, never fitted on market data.

**8. A stale quote works both ways.** It hides moves after the open but not the head start, which is fixed at the open. So a slow Kalshi stamp cannot create a pass in the weight test. It can hide a shortfall: ten stale seconds lift the ratio from 1 to 1.2. T-981 found no lag on 134 minutes, but it did not cover the busiest ones.

**9. The live rule.** Log the head start beside every streak order from now on. Change nothing until the count is reached.

## Sources used

- Cowles 1960, Econometrica: averaging a random series inside each unit makes neighbouring changes positively correlated; credits Working's note in the same issue. https://cowles.yale.edu/sites/default/files/2022-08/cowles-p159.pdf (full)
- Working 1960, Econometrica: the proof that averages of a random chain have correlated first differences. https://www.econometricsociety.org/publications/econometrica/1960/10/01/note-correlation-first-differences-averages-random-chain (snippet)
- Kuttner: fed funds futures settle on a monthly average, so the part already fixed must be undone before a price can be read; late in the month small errors are scaled up. https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr99.pdf (full)
- Evans 2017 (Journal of Banking and Finance): price changes before and after the end-of-month 4 pm currency fix are negatively related, coefficients -0.07 to -0.61 over 1, 5 and 15 minutes. https://mpra.ub.uni-muenchen.de/81583/1/MPRA_paper_81583.pdf (full)
- Dai, Jia and Yu 2026, Appendix D: the point-settled contracts used the Chainlink print at open and close; Binance agreed on the side in 84.8% of 5-minute and 91.3% of 15-minute markets. https://skbi.smu.edu.sg/sites/skbi.smu.edu.sg/files/Research/Settlement%20Manipulation%20in%20Prediction%20Markets.pdf (full)
- Young 2026: 43 features do not beat the international 15-minute book; quotes answer large Binance moves after a median 347 ms. https://arxiv.org/pdf/2607.26245 (abstract)
- Quarter-hour effect paper: bursts of volume and volatility at quarter-hour marks, serial dependence in returns and flow there. https://arxiv.org/pdf/2607.09426 (abstract)
- Broadie, Glasserman and Kou 1997: a barrier that is checked only at intervals is worth the same as one moved away by 0.5826 x volatility x root of the interval. http://www.columbia.edu/~sk75/mfBGK.pdf (abstract)
- Shoshi and SenGupta: usual Asian-option methods are weak at very short maturities; asymptotics with a jump term. https://arxiv.org/pdf/2302.05421 (abstract)
- Turnbull and Wakeman 1991 (JFQA): fast pricing of European average options. https://ideas.repec.org/a/cup/jfinqa/v26y1991i03p377-389_00.html (abstract)
- Lin and Chen 2019 (Journal of Futures Markets): four Taiwan settlement changes; the underlying was most efficient under a single price, not an average. https://ideas.repec.org/a/wly/jfutmk/v39y2019i2p164-185.html (abstract)
- Polymarket US: both ends are the mean of 60 one-second index values in [T-60 s, T); tie settles Up; windows open for trading about 90 s before they start; One-Touch uses a rolling 60-second 20% trimmed mean. https://docs.polymarket.us/faqs/crypto-faqs.md (full)
- Kalshi help: a 15-minute market compares the average of the minute before the close with that of the minute before the open. https://help.kalshi.com/en/articles/13823838-crypto-markets (full)
- Kalshi index feed: running average of the final minute before each quarter hour, with a count of values so far. https://docs.kalshi.com/websockets/cfbenchmarks-value.md (full)
- International venue changelog: from 2026-08-07 both the price to beat and the settlement come from a time-weighted average (30 s for 5-minute, 60 s for 15-minute); 5-minute markets went to 60 s on 2026-08-14. https://docs.polymarket.com/changelog.md (full)
- Turn-of-the-candle paper 2023: Bitcoin returns are higher in minutes 0, 15, 30 and 45, about 0.58 basis points a minute, from 2020 on; a reason to keep an intercept (added at review). https://www.ncbi.nlm.nih.gov/pmc/articles/PMC10015199/ (abstract)
- Practitioner post with the same arithmetic: once inside an averaging window of length T with g left, the remaining variance is that of g cubed over 3 T squared; repeats another post's claim that Deribit options are dear in their last minutes, no data shown. https://bitsbytesandbets.substack.com/p/back-to-the-futures (full)
- CME CF reference rate rules: equal-weighted mean of the volume-weighted medians of equal time partitions. https://docs.cfbenchmarks.com/CME%20CF%20Reference%20Rates%20Methodology.pdf (full)
- CME bitcoin contracts settle to the reference rate, built over a one-hour window. https://www.cmegroup.com/content/dam/cmegroup/markets/cryptocurrencies/files/discover-cryptocurrency-futures-and-options-brochure.pdf (snippet)
- Kalshi bitcoin high and low contracts: a minute average that ignores the top and bottom 20% of values. https://cftc.gov/filings/orgrules/rules1112248606.pdf (snippet)
- Kalshi sports trades: calibration is good in mid-life and departs sharply in the last ten minutes. https://arxiv.org/abs/2607.14430 (abstract)
- Binance one-second candles; the file answers and is about 2.4 MB a day for BTC (header read only). https://data.binance.vision/data/spot/daily/klines/BTCUSDT/1s/BTCUSDT-1s-2026-04-15.zip (snippet)
- International 5-minute books, second by second, 2026-03-24 to 05-18, CC0; read from the stored copy. https://huggingface.co/datasets/kachoio/polymarket-5-minute-crypto-up-down-markets (snippet)
- CF Options Settlement Rates: 30-minute time-weighted average, 07:30:01 to 08:00:00 UTC, sampled every 200 ms for the main coins and every second for others. https://docs.cfbenchmarks.com/CF%20Options%20Settlement%20Rates%20Methodology.pdf (full)
- Onur and Reiffen 2018 (US CFTC economists): settlement rules and the incentive to push the closing price in corn futures. https://www.cftc.gov/sites/default/files/2019-05/onur_reiffen_Manuscript_ada.pdf (abstract)
- Agarwalla, Jacob and Varma 2014: an average over the last half hour did not stop suspected pushing of Indian stock futures. https://iima.ac.in/sites/default/files/rnpfiles/20001189472014-02-01.pdf (abstract)
- Kyle 2007: on cash settlement; a time-weighted average is the practical choice for an automated market. https://w4.stern.nyu.edu/finance/docs/pdfs/Seminars/081m-kyle.pdf (abstract)
- Trade blog: claims the opening price stayed a snapshot; contradicted by the venue's changelog. https://casatrick.substack.com/p/polymarket-twap-half-fixed (full)
- Hamilton on daily fed funds futures (refused). https://www.nber.org/papers/w13569.pdf (not opened)
- news page on the rule change (refused). https://cryptoslate.com/polymarket-reforms-bitcoin-contracts-and-binance-trading-spikes-immediately-drop/ (not opened)
- average price options against market volatility (refused). https://acfr.aut.ac.nz/__data/assets/pdf_file/0009/513891/paper2021DerivativesMarkets.pdf (not opened)
- Coinbase derivatives settlement page (refused). https://help.coinbase.com/en/coinbase/derivatives/global-derivatives-settlement (not opened)
- Repos: T-965, T-969, T-976, T-977, T-979, T-981, T-982, T-983, T-1044, T-1051, T-1054, T-1057, T-1058, T-1090, T-1092, T-1094, T-1130, T-1165 and T-1166 in the registry; the samepayoff, fiveminute, cancelrules, streakbooks and coingap notes; the archive index.
