# When one coin stands far from the others inside a 15-minute window: why the 20-cent gap bet has paid and the plain lean has not (web sweep, coingap lane)

- **Authors / kind:** survey of papers on returns against peers, cross-impact and prediction-market pricing, plus venue documents. Lead papers: Baule, Schlie and Zhou (reversal by horizon); Kurihara and Matsumoto (Bitcoin to altcoins by the minute); Benzaquen et al. (cross-impact); Ottaviani and Sorensen (underreaction in binary markets); Da, Liu and Schaumburg (reversal with and without news).
- **Links:** http://www.fernuni-hagen.de/igas/docs/cesa_wp_14.pdf · https://t2r2.star.titech.ac.jp/rrws/file/CTT100941776/ATD100000413/ · https://arxiv.org/pdf/1609.02395 · https://www.economics.ku.dk/research/publications/wp/dp_2009/0914.pdf · https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr513.pdf
- **Coverage confidence:** 0.42 (11 of 25 cited sources opened in full, one of them in the check; 10 at abstract level, 4 from search results). Three of the full ones are venue documents.
- **Date researched:** 2026-12-28. **How much was read:** the seven full papers were downloaded as text, and the abstract, results and sections used here were read, not cover to cover. Web pages were read through a page-reading tool. No market price, candle or venue data was downloaded, so no future test is spent.
- **Selected because:** a live rule bets on a coin that stands 20c or more from the others at minutes 2 to 4. It has paid so far. The same lean without the gap has not, and the same rule failed on five-minute markets abroad (T-1072).

## What it says

- **What is known here.** On two seen months, strict fills of the gap rule made +1.16c a contract over nine coins (t 1.63). BTC alone made +5.4c (t 1.7) and SOL +2.9c (t 1.2). SOL was +9.3c in November and -4.8c in December. The lean with no gap lost 1.9c (t -3.4). None of the gap figures reaches t 2 on strict fills.
- **A figure to use with care.** The note's lean at the mid, +2.4c in November and +3.5c in December, belongs to minutes 10 to 12 and a 25c gap, for smaller coins. The rule that runs looks at minutes 2 to 4. No mid figure for those minutes is on file.
- **What theory says.** On a random walk only a coin's own distance from its strike and the time left matter. The peers should carry no weight. So any weight the price gives them must be earned by a real tendency to come back together.
- **There are signs of such a tendency.** In T-969 a trailing side with three of four peers behind it won 2.61 points more than its fair chance (t 5.5, averaged by window). That missed the test's own 3-point bar, and pooled over all states it was 24.1% against 23.5%. So the group may pull a little, and some peer shading may be right. The live bet needs the price to pull too far, not just to pull.
- **Returns against peers usually reverse.** In US stocks mid-quote reversal is strongest near 15 minutes, at an autocorrelation of -2.70%. Studies reviewed there find the same for returns against the market from 1 to 30 minutes. Over a month, the reversal against industry peers is stronger than the plain one, and the part tied to news does not reverse. This is evidence against the live bet unless the gap comes from news.
- **Coins may differ.** One paper finds a seesaw: inside the day large coins predict the others with a minus sign. Another is reported to find a plus sign for up to ten minutes. The two do not agree. Large coins answer Bitcoin within the same minute; only thin ones lag. A thesis known from a search result says Bitcoin often lags.
- **How dealers link prices.** Trades in one stock move others. This cross-impact explains about 60 to 90% of the covariance between stocks but only 25 to 35% of a stock's own variance. A dealer in many linked assets sets each quote with the whole stock in mind. No source opened measures this for event contracts.
- **Binary markets can underreact.** With capped stakes and differing beliefs, the price moves too little on news. That predicts underpriced favourites in general, not only in gaps.
- **But the crypto favourite looks fair.** A study of both venues puts the crypto slope in the last hour at 0.99 on Kalshi and 1.06 on Polymarket, where 1 is perfect. Its authors mark that time bin as unreliable, and it is not split out for 15-minute contracts. So a favourite effect is a weak answer, not a closed one. It is not ruled out inside one coin and minute, hence the same-price twins.
- **Informed flow is a weak answer too.** In broad Kalshi markets, crypto included, YES settles 50.0% after heavy YES flow and 50.2% after heavy NO flow.
- **Pushes at settlement are not the reason.** They are clear on five-minute contracts and largely absent on fifteen-minute ones. They may help explain why the five-minute test differs.
- **The live rule is mostly other coins.** It runs on nine coins, about 110 bets a day; BTC and SOL are about 12 of them. A test on BTC, ETH and SOL judges those coins, not the whole arm.
- **The gap has two causes.** A coin can leave the group. Or the group can leave and the coin is left behind. The rule bets the same way in both. If coins catch up, the second kind should lose.
- **The fills are not kind.** Abroad, strict fills of this rule lost 4.62c while every accepted order made 1.29c. A bid fills when the price falls to it. Luck in the choice of the rule is the likelier flattery: it was one of dozens of versions, chosen after both months had been seen.

**Ranking of the four answers, our judgement.** Luck and choice first. Too much pull toward the peers second, and still open. News that goes on third. Kind fills last, since fills hurt.

## Evidence quality

**Rating: mixed.** Reversal against peers and cross-impact are well repeated in stocks. The step to coins rests on papers that disagree about the sign. The step to 15-minute contracts is ours; no paper on it was found. The live record is short and its rule was chosen on the data that supports it. Settlement stand-in: (open+high+low+close)/4 of the Coinbase minute that ends at the boundary. It agreed with a settlement index in 97.07% of BTC windows.

## What Mandel adopts

Seven of the eleven ideas were kept after an adversarial check, all with changes.

- **kxcoin15m-gap20-lean-unread-2026-jan-oct:** the one test that can tell luck from edge. Same venue, same rule, unread months to 2026-10-27, BTC, ETH and SOL only. It must also beat its same-price twins.
- **coin-gap-day-blocks-and-count-to-settle:** the count, and a hold on size until it is reached.
- **kxcoin15m-own-vs-common-move-price-weight:** the mechanism. Does the price underweight the own part?
- **coin-plain-lean-no-gap-forward-skip:** a forward test that can only end in a skip.
- **intl-updown5-late-gap-lean:** the T-1072 test at the point of the window where Kalshi's mid figure was measured. The public file infers outcomes from the last bid, so blanks are filled from Coinbase.
- **coin-gap-left-behind-skip:** the skip rule. The live rule may be betting on two different events.
- **coin-own-part-minute3-reverts-coinbase:** direction only, on candles. A repeat on unread years of the T-969 finding that the odd coin comes back.

Dropped in the check: the twins and the filled-against-all comparison as tests of their own (both are now printed inside the first test), the minute-by-minute quote spillover (it selects its own noise), and the volume split (too weak to settle its claim).

## What Mandel holds loosely or rejects

- Held loosely: every win rate of the gap bets. They cost 61c to 64c, so 66% won is about 2 to 5c of edge on a few hundred bets.
- Held loosely: BTC and SOL as the good coins. That was seen after the read, and SOL changed sign between the months.
- Held loosely: T-1072 as a refutation. Its clock, its settlement (one price, no average) and its pushes at the close all differ.
- Rejected: a new gap, minute or coin picked from the seen months. That is how the present rule was made.
- Rejected: paying the ask on a gap. The registered version at minutes 10 to 12 made +0.29c after the fee (t 0.35).
- Rejected: the Coin Race market as the hedge. PS-032 found nothing.
- Rejected: any larger size after a pass. A rule for live orders may only skip, cancel or shrink.
- Not proposed: a second-venue check of the gap. T-1114 and T-1115 already wait on paired books.

## Design implications

**1. Unread months first.** The host's signed reader was served Kalshi windows back to January 2026 for PS-039. That job read the first minute only, and only after runs. The gap rule leaves runs out. So minutes 2 to 4 of January to 2026-10-27 are unread for this question. One pull serves three of the tests.

**2. One pull, one family.** The tests that read those months share one Holm correction. The rule itself is judged first. The skip is judged only after it.

**3. How the split works.** z is the log move since the start value over the volatility for the time left. The common part is the mean z of the peers. The own part is the coin's z less that. Nothing is fitted.

**4. Clocks.** Coinbase stamps a minute by its start and Kalshi by its end. Minute 3 is the Coinbase candle stamped B+120 and the Kalshi candle stamped B+180. Mixing them up gives a minute of the future.

**5. Settlement value.** For price tests use Kalshi's recorded result. For candle tests use the four-price mean of the boundary minute, and say so. A minute close is not the settlement.

**6. What the live record can settle (computed here from the note's figures).** The error is 0.71c in 51 days for nine coins. At 1,500 bets, about 14 days, it is 1.37c. A true edge of 1.16c would then pass one time in five, and 2.26c one time in two. Four times in five needs 12,900 bets (119 days) for 1.16c or 3,400 bets (31 days) for 2.26c. BTC and SOL alone need about 73 days for 4c and 290 days for 2c. These counts assume the day-block error equals the window error; if it is 1.2 times as large they grow by 1.44.

**7. Days, not windows.** Report the number of days beside every count. Fourteen days are fourteen blocks, whatever the number of windows.

**8. Until then.** Hold gap bets at their plain size with no multiplier. This shrinks risk and costs little if the edge is real.

## Sources used

- Baule, Schlie and Zhou 2025: US stocks 2017 to 2021, mid-quote returns. Reversal is strongest at about 15 minutes (autocorrelation -2.70%) and fades either side. Their review says returns measured against the market reverse from 1 to 30 minutes. http://www.fernuni-hagen.de/igas/docs/cesa_wp_14.pdf (full)
- Kurihara and Matsumoto 2026 (Asia-Pacific Financial Markets): one-minute Binance data. Large and mid coins react to Bitcoin in the same minute; only small, thinly traded coins lag by a minute or more. https://t2r2.star.titech.ac.jp/rrws/file/CTT100941776/ATD100000413/ (full)
- Ottaviani and Sorensen: a binary market with capped stakes and differing beliefs underreacts to news, which gives a favourite-longshot bias and later momentum (theory). https://www.economics.ku.dk/research/publications/wp/dp_2009/0914.pdf (full)
- Bartlett and O'Hara: Kalshi trades. In broad markets, crypto included, one-sided flow does not tell the outcome: YES settles 50.0% after YES flow and 50.2% after NO flow. https://conference.nber.org/conf_papers/f243677.pdf (full)
- Dai, Jia and Yu 2026: pushes of the spot price at settlement show up on five-minute contracts and are largely absent on fifteen-minute ones. https://skbi.smu.edu.sg/sites/skbi.smu.edu.sg/files/Research/Settlement%20Manipulation%20in%20Prediction%20Markets.pdf (full)
- Benzaquen et al. 2016: trades in one stock move others. Impact explains about 60 to 90% of the covariance between stocks but only 25 to 35% of a stock's own variance, and the link weakens as a power law in time. https://arxiv.org/pdf/1609.02395 (full)
- Da, Liu and Schaumburg 2011: monthly stock returns against industry peers reverse; the part tied to cash flow news does not. Alpha 0.33% a month plain, 1.34% for the non-news part, against estimated trading costs of 0.80%. https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr513.pdf (full)
- Kalshi help: a 15-minute market compares the average of the minute before the close with the average of the minute before the open, on a CF Benchmarks index. https://help.kalshi.com/en/articles/13823838 (full)
- Kalshi candles: one-minute open, high, low and close of the best bid and ask, stamped by the END of the minute; older markets are on a historical route. https://docs.kalshi.com/api-reference/market/get-market-candlesticks (full)
- Coinbase candles: stamped by the START of the minute, volume included, no row for a minute without trades, 300 rows a request. https://docs.cdp.coinbase.com/exchange/reference/exchangerestapi_getproductcandles (full)
- Blitz et al. 2013: monthly reversal of own-part returns is twice the plain one after risk and survives costs. https://www.efmaefm.org/0EFMSYMPOSIUM/2012/papers/017_update.pdf (abstract)
- Heston, Korajczyk and Sadka 2010: half-hour returns measured against other stocks reverse for under an hour because of short liquidity gaps and bid-ask bounce. https://arxiv.org/pdf/1005.3535 (abstract)
- Cont, Cucuringu and Zhang 2023: other stocks' order flow adds nothing at the same moment once deep book flow is used, but lagged flow of others helps forecast returns and fades fast. https://arxiv.org/pdf/2112.13213 (abstract)
- Bergault et al. 2021: optimal quotes for a dealer in many correlated assets; the skew is linear in inventory and depends on stock held in the other assets. https://arxiv.org/pdf/1810.04383 (abstract)
- Calibration of Kalshi and Polymarket prices by topic. Crypto slope in the last hour is 0.99 on Kalshi and 1.06 on Polymarket, where 1 is perfect; the paper marks that bin unreliable because of timestamp noise. https://arxiv.org/pdf/2602.19520 (abstract; tables read in the check)
- Chordia and Subrahmanyam: order imbalance moves a stock with its own news held apart, and the pressure later reverses. https://www.cis.upenn.edu/~mkearns/finread/stock-misbalance.pdf (abstract)
- Andrade, Chang and Seasholes 2008: uninformed trades in one stock move correlated stocks through dealers who limit risk, and the move reverses (Taiwan). https://ideas.repec.org/a/eee/jfinec/v88y2008i2p406-423.html (abstract)
- Seesaw effect 2023: inside the day, large coins predict other coins NEGATIVELY, and small coins rarely predict large ones. https://ideas.repec.org/a/eee/empfin/v74y2023ics0927539823000956.html (abstract)
- Saef et al. 2021: jumps in many coins cluster around shared shocks. https://arxiv.org/pdf/2110.09429 (abstract)
- Young 2026: on 15-minute BTC contracts no set of features beat the mid; quotes answer big spot moves in a median 347 ms. https://arxiv.org/pdf/2607.26245 (abstract)
- Guo, Sang, Tu and Wang 2024: other coins' past minutes predict a coin for up to ten minutes. The page refused us, so this comes from a search summary only. https://research-information.bris.ac.uk/en/publications/cross-cryptocurrency-return-predictability/ (snippet)
- Cespa and Foucault 2014: dealers read other assets' prices to set their own, which links liquidity across assets. Search summary only; the full text was refused. https://ideas.repec.org/p/hal/journl/hal-00998274.html (snippet)
- Hameed and Mian 2015: returns against industry peers reverse, stronger in stressed markets. Search summary only. https://ideas.repec.org/a/cup/jfinqa/v50y2015i1-2p89-117_00.html (snippet)
- Southampton thesis 2025: on tick data Bitcoin often lags other coins rather than leads. Search summary only; the file was refused. https://eprints.soton.ac.uk/504578/ (snippet)
- Refused and left alone: the NBER pages, the Southampton thesis file, the City University file and the Bristol page. A Springer page on coin jumps answered with a server error. The data card of the five-minute recording was opened in the check: CC0, outcomes inferred from the last second's bid. https://huggingface.co/datasets/kachoio/polymarket-5-minute-crypto-up-down-markets (full).
- Repos: T-965, T-966, T-969, T-1034, T-1036, T-1054, T-1056, T-1058, T-1072, T-1092, T-1130 and T-1135 in the registry; PS-032 and PS-039 in the desk's status files; the coin breakaway note and its registration.
