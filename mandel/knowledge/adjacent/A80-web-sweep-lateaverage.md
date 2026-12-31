# The last minute of a contract that settles on an average: what is already fixed, how long the price takes to show it, and what a small resting or skipping rule may do with it (web sweep, lateaverage lane)

- **Authors / kind:** Venue rules (Polymarket US, Kalshi, CME, ICE); Dai, Jia and Yu; Evans, O'Neill, Rime and Saakvitne; Burgi, Deng and Whelan; Kim and Hansen; and simulations made in this lane. Mostly rule pages and working papers.
- **Links:** https://docs.polymarket.us/faqs/crypto-faqs.md · https://docs.polymarket.us/faqs/metals-faqs.md · https://docs.polymarket.us/faqs/oil-gas-faqs.md · https://docs.polymarket.us/fees.md · https://docs.kalshi.com/websockets/cfbenchmarks-value.md · https://docs.kalshi.com/getting_started/fixed_point_migration.md · https://help.kalshi.com/en/articles/13823838-crypto-markets.md · https://kalshi-public-docs.s3.amazonaws.com/contract_terms/CRYPTO.pdf · https://kalshi-public-docs.s3.amazonaws.com/contract_terms/COMMODITYSETTLE.pdf · https://arxiv.org/pdf/2606.31675 · https://www.fca.org.uk/publication/occasional-papers/occasional-paper-46.pdf · https://www.karlwhelan.com/Papers/Kalshi.pdf · https://arxiv.org/pdf/2607.09426 · https://www.ice.com/publicdocs/futures_us/Settlement_Window.pdf
- **Coverage confidence:** 0.64 (17 of 26 cited sources opened in full; 6 at abstract level, 2 as search snippets, 1 not opened. For the long papers "in full" means the whole text was fetched and the parts used here were read.)
- **Date researched:** 2026-12-31. **How much was read:** the rule pages complete, the papers in the parts named under Sources. No market test was run and no stored result was read. All simulated numbers are marked.
- **Selected because:** T-1187 showed that the exact last-minute formula beats spot against strike. T-976 showed that trading on a public copy of it loses 3.3c. This lane asks why both are true and what is left.

## What it says

**The rule.** Coin contracts on Polymarket US settle on the mean of 60 one-second index values, the last of them just before the close. A tie goes to Up. Trading runs to the settlement instant. Kalshi's coin contracts use a mean over the same length. In both, the 15-minute markets compare two such means.

**How far off is the shortcut?** (Simulated here, random walk.) The shortcut is spot against strike with the full time left. The mean gap to the exact chance is 3.3 points with 60 seconds left, 4.3 at 30, 4.5 at 20 and 4.6 at 5. It is concentrated: at 30 seconds only 26% of windows differ by more than 3 points, at 10 seconds 16%. In units of the coin's own volatility the gap does not depend on the coin. Volatility matters through the feed instead.

**The feed is the catch.** Earlier desk work put the drift between two public feeds over 15 minutes at about 1 basis point. The median one-second move in the stored files is 0.69 basis points for BTC, 0.86 for ETH and about 0.98 for SOL and XRP. With 30 seconds left the mean can still move by 1.6 one-second moves, with 20 seconds by 0.9 and with 10 seconds by 0.3. So for BTC the feed noise is close to all the risk that remains at 30 seconds and well above it at 20. The later one looks, the better the formula and the worse the public feed. In simulation at 20 seconds a public-feed reader of BTC has a Brier score of 0.0134, against 0.0069 for a reader of the index and 0.0237 for the shortcut. This may be part of why T-1187 passed and T-976 failed. T-976's chance already allowed for that noise, and a buyer who acts only where he differs from a better price loses anyway. It has not been tested. T-976's trade file also lacks some of the busiest minutes: 446 of 14,432 reads did not fit its page limit.

**How large could the prize be?** (Simulated here, with a 0.07 fee, half a cent of spread and T-976's 3c trigger.) Suppose the price is a mix of the exact chance and the shortcut, the price mix. With 30 seconds left a public-feed reader of BTC loses 1.7c a trade if the price is exact, about breaks even if a quarter of the price is shortcut and earns 5.0c if half is. A reader of the index earns 5.7c at a quarter. T-976 measured a loss of 3.3c (standard error 1.5), which fits a price that is already exact.

**Do prices of partly fixed averages lag?** Kalshi's index feed sends the running final-minute mean about once a second to anyone with a key. No source opened measures whether prices lag it. T-976's lag rows (0, 2 and 5 seconds all lost about the same) speak against a slow price.

**What the paper on settlement pushes adds.** Dai, Jia and Yu follow the international book, read here as a price reference only. After it moved to an average, order flow in the last 10 seconds fell from 30% above baseline to 13%, and a push in the last 10 seconds moves a one-minute mean only a sixth as much. In ordinary cycles the side priced 0.90 or more with 60 seconds left lost 2.0% of the time. The London 4 pm currency fix tells the same story: after the window grew from one minute to five, reversals became generally insignificant and outlier trades had half the effect.

**Other US-legal contracts with a settlement window.**
- Coins on Kalshi and Polymarket US: 60 seconds. Coin ladders too.
- CME hourly event contracts: a volume-weighted price over the final 30 seconds or the final minute, depending on the exchange (footnote in Dai and co-authors; a search snippet of the CME rule says 30 seconds).
- Futures behind other contracts: oil and gas 14:28 to 14:30 New York, gold and silver one minute, stock index futures 30 seconds, CME bitcoin one minute.
- Kalshi commodity contracts name their own price type, so each rule must be read. Its oil rule file (https://kalshi-public-docs.s3.amazonaws.com/contract_terms/WTIOIL.pdf) names the ICE front-month settle and a last trading time of 2:30 PM New York, so that contract trades through its window. Newer markets may use other terms.
- Not in the class: Polymarket US gold, silver, oil, gas and stock indices. They are point-settled on one value.
- Nadex uses trimmed means of late trades. Its site refused this lane, so nothing is proposed there.

**What fees leave at 0.90 to 0.99.** The taker fee is 0.63c at 0.90, 0.33c at 0.95 and 0.07c at 0.99. A buyer at the ask breaks even at a loss rate of 9.4%, 4.7% and 0.9%. The fee is small. The loss rate decides, and near the close it is about jumps. Fat tails do not make a stated 97% wrong by themselves. With the same variance a fat-tailed curve crosses the normal one near a 3% loss chance, and the loss rate is about twice the stated one only between 0.2% and 1% (computed here for Student t curves).

**The near-miss.** On Kalshi's hourly ladders, buyers of near-sure favourites at 0.95 to 0.99 lost 5.5c a contract with one minute left and 2.6c with two (PS-004b). At one minute 7.5% of them lost against a break-even of 2.0%. The other side, the late longshot, was never priced. One close carried 980c, about a fifth of the loss. All 15 cells of that test were negative, but this one was picked afterwards.

## Evidence quality

**Rating: mixed.** The rules are first-hand and the arithmetic is exact for a random walk. The link between T-1187 and T-976 is an argument, not a result. The papers cover settlement pushes and whole-market maker returns, not the seconds in question. Two facts lean against any trade here: T-976 itself, and the Kalshi-wide record that people who buy at 10c or less lose even when they rest.

## What Mandel adopts

- `pmus15-public-feed-chance-vs-index-chance-brier`: runs now. Scores the Binance-only chance against the index-based one on the same 1,998 windows. If the gap is there, no late test may use a public feed again.
- `exact-late-chance-tail-calibration-one-second`: runs now on public files. Checks whether 99% means 99%, where the jump argument predicts a miss; the 95 to 99% band is a reading.
- `averaging-minute-volatility-vs-trailing-hour`: runs now on public files. Checks the scale that every late formula uses.
- `kxcoin15m-final-minute-late-longshot-resting-side`: the server job. Stored trades only, no request, comparison and fee fixed in advance.
- `kxcoin15m-last-minute-price-weight-on-fixed-average`: same server job. Measures whether, and after how many seconds, the price shows the fixed part of the average. The break-even mix from simulation, about one quarter shortcut at 30 seconds, is printed beside it.
- `kx-hourly-ladder-late-longshot-ask-holdout`: the near-miss on unread dates, other side, one judged cell, at least 1,200 closes.
- `wti-two-minute-settlement-vwap-half-fixed`: parked. Futures trades by the second are paid.

## What Mandel holds loosely or rejects

- Dropped on review: a ceiling test on made-up prices (its answer follows from the simulation), an averaging-minute cancel (the streak bids are gone two minutes into the window, and T-953 measures the rest), and CME hourly contracts (rule page not open to us, no data).
- Rejected: rerunning T-976 with a smaller margin or another lag. All its lags lost.
- Rejected: buying favourites at 0.95 to 0.99 late (PS-004 and PS-005).
- Rejected: pushing the price in the last seconds. It is manipulation, whatever it would earn.
- Held loosely: that feed noise explains T-976. A better-informed other side would look the same.
- Held loosely: the 1 basis point. It was measured between two exchanges, not between Binance and the index.
- Held loosely: a blog's repeat of the claim that options before a Deribit expiry are too dear. It shows no data.

## Design implications

- For averaged coin markets, use the exact formula with the venue's own index. With under 30 seconds left, a public feed is not good enough for BTC.
- Fair value close to the end needs a jump term before anyone buys or sells a late longshot.
- Order of work: the public-feed test on stored files first, then the two tests on public one-second files, then one server job that answers both Kalshi questions in a single read. The hourly ladder holdout comes last.
- A server pass on the resting side is a bound for the front of the queue. It earns a paper record, not money.
- Any new market type gets one question first: is it point-settled, or does it have a settlement window?

## Sources used

- Opened in full: Polymarket US coin, metals and oil and gas FAQ pages, and fee page; Kalshi index feed, price structure and coin help pages; Kalshi coin and commodity contract terms; ICE settlement window sheet; Kalshi oil contract terms; CME client wiki settlement time table (https://cmegroupclientsite.atlassian.net/wiki/spaces/EPICSANDBOX/pages/457085528/Daily+Settlement+Time+Details); Dai, Jia and Yu 2026 (sections 3 and 6.5.2 and notes read); FCA Occasional Paper 46 (results read); Burgi, Deng and Whelan 2026 (abstract and maker section read); Kim and Hansen 2026 (abstract and section 3 read); a blog on averaging near expiry (https://bitsbytesandbets.substack.com/p/back-to-the-futures).
- Abstract level: Kim, Park and Park on short Asian options (https://arxiv.org/pdf/1911.12944v2.pdf); Jacques 1996 (https://www.casact.org/library/astin/vol26no2/165.pdf); Fung and Yung 2009 (https://ideas.repec.org/a/wly/jfutmk/v29y2009i5p430-450.html); Bartlett and O'Hara 2026 (https://law.stanford.edu/publications/adverse-selection-in-prediction-markets-evidence-from-kalshi/); Young 2026 (https://arxiv.org/pdf/2607.26245); Ge, Kang, Tang and Yang (https://aeaweb.org/conference/2023/program/paper/FRQksbtk).
- Search snippet only: CME rulebook chapter 23A; a paper on heavy tails in bitcoin returns (https://arxiv.org/abs/2402.11930v2).
- Not opened: Binance one-second file (https://data.binance.vision/, only the header requested, the file exists). Also refused and left alone, not counted: Nadex, one university working paper page, one code repository, the Hong Kong exchange fund page.
- In-house: T-1187, T-976, T-977, T-953, T-1181, T-1183, T-1043, T-1055, T-879, T-751, T-760, PS-004, PS-004b, PS-005.
