# The quiet minute before the quarter hour: how much of a late fair price comes from the clock, from our volatility and from scatter (web sweep, quietminute lane)

- **Authors / kind:** Hansen, Kim and Kimbrough; Kim and Hansen; Andersen, Thyrsgaard and Todorov; Zhang, Mykland and Ait-Sahalia; Hasbrouck and Saar; Dai, Jia and Yu; Burgi, Deng and Whelan; venue pages; and arithmetic made in this lane. Mostly papers, some peer reviewed, read in free versions.
- **Links:** https://arxiv.org/pdf/2109.12142 · https://arxiv.org/pdf/2607.09426 · https://repec.econ.au.dk/repec/creates/rp/18/rp18_05.pdf · https://www.stat.cmu.edu/tr/tr786/tr786.pdf · http://www.aeaweb.org/conference/2018/preliminary/paper/BR7Td2ez · https://arxiv.org/pdf/2606.31675 · https://www.karlwhelan.com/Papers/Kalshi.pdf · https://www.botforkalshi.com/blog/kalshi-15-minute-bitcoin-markets.md · https://defirate.com/odds/15-minute-bitcoin/ · https://docs.kalshi.com/websockets/cfbenchmarks-value.md · https://docs.polymarket.us/fees.md · https://pages.stern.nyu.edu/jhasbrou/Research/LowLatencyTradingJFM.pdf
- **Coverage confidence:** 0.64 (14 of 22 cited sources opened in full; 7 at abstract level or in part, 1 not opened. For long papers "in full" means the whole text was fetched and the parts used here were read.)
- **Date researched:** 2027-01-01. **How much was read:** the venue pages and two data pages complete, the papers in the parts named under Sources. No market test was run. Bands for 2023 and 2024 were not looked at.
- **Selected because:** T-1215 and T-1216 failed in a useful way. Our late chance is far too timid, and the minute before the mark is quiet.

## What it says

**The loud side is known, the quiet side is not.** Hansen, Kim and Kimbrough find a large burst of volatility in the first minute of the hour, medium ones after :15, :30 and :45, and smaller ones every five minutes. They say the patterns grew over the years. Kim and Hansen find 26% more trades and 26% larger moves in the first ten seconds of quarter-hour minutes than in the same seconds of other minutes, on six Binance contracts from 2021 to 2024. Neither reports the minute before the mark as a result. The 0.72 of T-1216 looks like our own finding.

**Why would it be quiet?** Three stories.
- Scheduled algorithms wait for the mark. Stock studies find activity spikes at round-time marks, and blame loops with round start times. This story predicts fewer trades before the mark.
- Makers stand back. Before scheduled news, first-level depth falls by more than 70% in one study of German bond futures (Hautsch, Noe and Zhang, 2017 version). That predicts larger steps per trade, not a quiet price. It fits poorly.
- Funding. Hansen and co-authors link the strongest hours to funding times. But Kim and Hansen's quarter-hour order-flow result is unchanged without the three funding marks. Funding cannot be the main cause at :15, :30 and :45.

No source opened tests these against each other before the mark.

**One smaller spread cannot explain the bands.** (Computed here.) Suppose the true variance is 0.72 of the formula's in every window. Then sides stated at 90 to 95% would lose 0.60 times as often as stated, 95 to 99% 0.44 times and 99 to 99.8% 0.25 times. T-1215 measured 0.38, 0.60 and 1.04. The far band rules the single factor out. A scale mixture comes close: a usual variance of about 0.33 of the formula's, a mean of about 0.59, and a wide volatility scatter give 0.43, 0.53 and 1.05. So two things are true at once. The typical minute is much quieter than the hourly figure, and a few are wilder. The fit uses seen bands, so it explains and does not confirm.

**The volatility clock is only part of it.** With 30 seconds left, 70% of the remaining variance sits in the first ten of those seconds. Weighting T-1216's ten-second slices that way gives about 0.67, not 0.33. The rest must come from scatter, from a volatility estimate that lags, or from microstructure noise. T-1215 points to the lag: with the last five minutes as the estimate the first band moved from 0.38 to 0.72, while the far band rose to 2.68.

**Our volatility may start too high.** Squared fine returns have a positive bias from microstructure noise, chiefly bid-ask bounce. The bias grows with the number of samples. Coin order fits: the first band's ratio was 0.60 in BTC, 0.34 in ETH and SOL, and 0.26 in XRP. Against it, T-1181's chance at the open had a slope of 0.93, so over a full window the spread was not too wide. One price step in June 2026 was about 1.2 basis points in SOL, 0.8 in XRP, 0.05 in ETH and 0.001 in BTC. So bounce can matter in SOL and XRP and hardly at all in BTC and ETH. A signature plot settles it. (Steps read by the verifier from stored prices.)

**The pattern may move.** In the S&P 500 the intraday shape changes with the level of volatility. A factor fitted in one regime can fail in another. This is why the forward test reports by volatility third.

**Does a market price ignore it?** Nothing opened says so, and three things say no.
- A vendor table has 2,132 Kalshi bitcoin windows with one minute left. The leader was bought at 88.9c on average and won 90.0%. That is half a cent after the unrounded fee, which the author calls noise.
- A tracker finds Kalshi favourites at 90 to 100% in line with their price with one minute left (2,361 windows, average price 99c).
- In T-976 the price had a Brier score of 0.054 against 0.105 for our chance.

**T-976 looks like a disagreement trap.** Its entries paid 28c on average, so it mostly bought the trailing side. A chance that is too timid about the leader does exactly that. It trades where it is wrong, a winner's curse. But the quiet minute is at most part of it. T-976's chance adds 1 basis point of feed error to its spread, in variance. For bitcoin that is about as large as the whole movement left at 30 seconds (1.1 basis points) and much larger at 20 (0.6) and 10 (0.2). Shrinking the movement part changes little late in the minute. (Checked by the verifier.)

**What the fee leaves.** The taker fee (0.07 on Kalshi) is 0.63c at 0.90, 0.46c at 0.93, 0.33c at 0.95 and 0.20c at 0.97. A buyer breaks even at loss rates of 9.4%, 6.5%, 4.7% and 2.8%. If prices really used the hourly chance, the mixture above would leave 5.1c at 0.90 and 1.3c at 0.97. Such a gift on a liquid market should be treated as proof that prices do not use it. The international venue agrees: with averaging in place, sides priced 0.90 or more with 60 seconds left lost 2.0% of the time in ordinary cycles.

## Evidence quality

**Rating: mixed.** The bursts after the mark rest on two careful papers and many coins. The quiet before it rests on one in-house test on one exchange. The split into causes is arithmetic on bands already seen. The price evidence is a vendor blog, an unaudited tracker whose totals do not agree, and one in-house test. All three lean the same way: the market already knows.

## What Mandel adopts

- `late-chance-frozen-curve-btc-2023-2024`: runs now, first. Two frozen numbers, unseen bitcoin years, chances capped at 0.1% and 99.9%.
- `late-chance-placebo-marks-clock-share`: runs now, second. Tells the clock from a fault in the formula. Shifts of 3, 7 and 12 minutes.
- `pmus15-late-error-variance-against-formula`: runs now on stored settlements. Uses every window instead of a few bands.
- `quiet-minute-ladder-five-minute-hour-new-york-close`: runs now. Five-minute marks, quarter hours, full hours; 17:00 New York is reported only.
- `quiet-minute-trade-count-or-step-size`: runs on public files for 2024. Fewer trades or smaller steps.
- `late-sigma-five-second-noise-by-coin`: runs now, low priority. Is our five-second volatility too high in SOL and XRP?
- `kx15-old-late-entries-vanish-under-frozen-curve`: server read, low priority. The verifier expects it to fail, which would put the blame on the feed and on selection.
- `kx15-rest-skip-seconds-after-inner-marks`: parked until whole-window trades are confirmed on the server.
- `late-chance-frozen-curve-forward-2027`: read once, on or after 2027-04-16. The gate before any live use.

**Dropped by the verifier.** `kx15-late-favourite-90-97-frozen-curve-net` and `kx15-late-trailing-rest-cancel-frozen-curve` score the same stored trades as T-1217, from its two sides. They are too small to settle a 1c effect. The curve flag becomes a reported split inside T-1217's one read.

**Design check by the verifier, on the fitted years only.** Fitted by log loss with the cap, the curve has a usual variance of 0.39 and a mean of 0.60 of the formula's. It beats the hourly chance in all four coins. For bitcoin its own 0.90 to 0.99 windows lost 1.25 times as often as stated, so the pooled curve is too bold there. Without a cap, the gain rests heavily on a few windows that looked certain and lost.

## What Mandel holds loosely or rejects

- Rejected: multiplying the spread by one number. The far band would then be stated far too safe.
- Rejected: using 2025 and 2026 bands as support for the curve. They are the fit.
- Rejected: a new margin or lag for T-976. All its lags lost.
- Rejected: reading the 0.38 as an edge. It compares our formula with coins, not with a price.
- Held loosely: that makers standing back cause the quiet. Thin books make larger steps.
- Held loosely: that the order of coins shows noise. Four coins are four points.
- Dropped: a pause in the ten seconds after the open. Bids in T-1049's design already wait ten seconds.
- Dropped: funding hours as a test of their own. Three marks a day are reported inside the ladder test.
- Dropped: a copy of option work on intraday variance from same-day options. It needs a strike grid that these contracts lack.

## Design implications

- Measure time left in business time: expected movement, not seconds. This is time deformation in its simplest form.
- Keep two numbers, a usual level and a scatter. Freeze both before any price is read.
- Order of work: freeze the curve, then the bitcoin test on 2023 and 2024, then shifted marks, then the noise test. The server read comes after the first two, in the same pass as T-1217.
- Until the curve has passed, no late rule may use the hourly chance to call the trailing side cheap.
- The live rule may skip, cancel or shrink. Today it touches no live order, because the live bids are gone two minutes into the window.
- A passed formula is still not a trade. The price has beaten us there once.

## Sources used

- Opened in full: Hansen, Kim and Kimbrough 2021 version (section 5.3, 5.4 and conclusion read); Kim and Hansen 2026 (sections 3 and 4, Table A.2 read); Andersen, Thyrsgaard and Todorov 2018 version (abstract, introduction and results read); Hasbrouck and Saar 2013 (section on clock-time periodicity read); Zhang, Mykland and Ait-Sahalia, technical report version (bias section read); conference paper on high-frequency liquidity around news (depth section read); Dai, Jia and Yu 2026 (Tables 6 and 12 read); Burgi, Deng and Whelan 2026 (maker and taker section read); Kalshi index feed page; Polymarket US fee page; vendor blog on Kalshi 15-minute bitcoin; DeFi Rate tracker; a blog on 23,909 international bitcoin windows (https://viktoriatsybko.substack.com/p/does-polymarket-know-which-way-btc), calibrated within about a cent in the middle, silent on 0.90 and above; a blog on averaging windows (https://casatrick.substack.com/p/polymarket-twap-half-fixed), no data.
- Abstract level or in part: Broussard and Nikiforov 2014 (https://ideas.repec.org/a/eee/intfin/v30y2014icp196-204.html); Muravyev and Picard 2022 (https://econpapers.repec.org/RePEc:bla:finmgt:v:51:y:2022:i:4:p:1201-1229); Boudt, Croux and Laurent 2011 (https://ideas.repec.org/a/eee/empfin/v18y2011i2p353-367.html); Todorov and Zhang on same-day options (https://www.kellogg.northwestern.edu/faculty/todorov/htm/papers/odp.pdf); a sports study of Kalshi calibration in the last ten minutes (https://arxiv.org/abs/2607.14430); a study of Kalshi and Polymarket calibration, where coins on Kalshi in the last hour have slope 0.99 (https://arxiv.org/html/2602.19520v1); a one-second study of coin order books (https://arxiv.org/abs/2602.00776).
- Not opened: Binance one-second file for 2026-12-30 (header only, it exists).
- In-house: T-1214, T-1215, T-1216, T-1217, T-1181, T-1187, T-976, T-1049, T-1055, PS-004b.
