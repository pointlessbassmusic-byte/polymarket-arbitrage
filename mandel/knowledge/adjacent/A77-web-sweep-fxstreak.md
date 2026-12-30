# Fifteen-minute currency moves after a run: where the reversal comes from, when in the day it lives, and whether any of it survives a real spread (web sweep, fxstreak lane)

- **Authors / kind:** survey of papers on short currency moves, plus venue, data and broker pages. Lead papers: Neely and Weller (half-hour rules); Chaboud and co-authors (firm quotes at the Fed); Krohn, Mueller and Whelan (fixes); Evans (the London fix); Safari and Schmidhuber (trends from minutes to decades).
- **Links:** https://fraser.stlouisfed.org/files/docs/publications/frbsl_wp/1999-016.pdf · https://www.federalreserve.gov/pubs/ifdp/2007/905/ifdp905.pdf · https://www.bankofcanada.ca/wp-content/uploads/2021/10/swp2021-48.pdf · https://mpra.ub.uni-muenchen.de/81583/1/MPRA_paper_81583.pdf · https://arxiv.org/pdf/2501.16772
- **Coverage confidence:** 0.61 (22 of 36 cited sources opened in full; 6 at abstract level, 5 from search results, 3 not opened). Eight of the full ones are papers. The rest are venue, data and broker pages, so the count flatters the reading.
- **Date researched:** 2026-12-30. **How much was read:** the eight papers were downloaded as text. Their abstracts and the sections used here were read, not cover to cover. Web pages were read through a page-reading tool. A few weekly price files were opened to check format and clock. Sixty days of 15-minute bars were used for the size of a move. No turn share was computed on market data, so no future test is spent.
- **Selected because:** T-1163 found that the reversal side won 52.5 percent against a 49.9c mid, and still lost at the ask. Nobody knows yet why it turns.

## What it says

- **A correction to the brief.** T-1163 pooled the Australian dollar, Canadian dollar, yen and peso. The euro and pound were read earlier, in PS-027, and are not in it. The gain is mostly yen (+5.4c) and Australian dollar (+2.9c). The Canadian dollar and peso are near zero.
- **The contract compares two single prints.** A reseller's page shows the rule text. The close price of the pair on Pyth at the end is set against Pyth at the start. Yen is rounded to 3 decimals, the euro to 5. No average is named. Coin contracts use a 60-second mean, so the coin work on averages does not carry over. Kalshi's own page on these markets refused us, so this is second hand.
- **A tie is unclear.** The text says "at least", then defines "above" as strictly greater.
- **What a print is.** An oracle price at Pyth is a median of what its publishers send. That should keep print noise low, but no source measures it at quarter hours.
- **Print noise can fake a reversal.** One print ends a window and starts the next. A simulation here gives 50.7 percent turns after a run when the noise is 0.15 of a window's sd, and 52.5 percent when it is 0.30. An average window moves 2.5 bp, so the noise would have to be near 1 bp. That is large for a median.
- **Noise alone does not explain the price.** T-1163 took its price after one minute. By then a bad print has mostly gone and the price should show it. The mid was still 49.9c. So either the shock lasts more than a minute, or the crowd misses it.
- **T-1163's own rows lean against noise.** Noise in the print makes turns after every window, not only after long runs: 52.4 percent after one or two in the same simulation at 0.30. The stored rows show 50.6 percent there (se near 0.8, late weeks only). Runs of three gave +3.9c and runs of four or more +1.1c, so longer was not better.
- **Firm quotes barely bounce.** On EBS dollar-euro in 2005, midpoints show negative autocorrelation for 10 to 15 seconds. At 30 and 60 seconds there is little.
- **Old indicative quotes bounced a lot.** Half-hour returns in 1996 had a first-order autocorrelation of -0.17 over all hours and -0.12 in business hours. The authors could not explain it by quote error. Rules trained at zero cost broke even at 1 bp one way or less. Rules trained with a cost broke even near 2 to 3 bp, about what a large institution paid then, and the authors call it too small for non-dealers.
- **Newer futures data agree on the scale.** From 2010 to 2023 futures reverted up to about 30 minutes, beyond the tick-size effect. That holds for weak moves. Strong moves at these scales tended to go on (the cubic term is positive, t 4.6), which is against fading big runs. From a few hours on they trended. The short-scale values differ by asset class and time zone. The explained share is tiny: an R-squared of about half a basis point.
- **Runs.** A tick study of yen and euro finds that deal prices tend to continue a run while quotes do not, and that longer runs are followed by larger reversals.
- **The fixes.** The dollar gains about 2.5 bp into the Tokyo, ECB and London fixes and gives it back after, 1999 to 2019. That is a drift over hours in one direction, not a reversal of any 15-minute move. The same paper also finds that one sd of dealer order imbalance before a fix is followed by 2.5 to 3.5 bp back, but that needs dealer order flow, which is not public. Around the London fix on ordinary days the give-back is about 1 bp in the first minute, then flat. After the Tokyo fix Ito and Yamada find no reversal. T-665 found no reliable drift on our own bars.
- **Who is paid.** Dealers supply far less when they are constrained. The likely story is a small fee for holding the other side. It should be larger in thin hours, which is also when trading costs most.
- **What pushes back.** Stop-loss orders extend moves for hours. News stays in the price.

## What it costs

- **Size of the move.** From October to December 2026 the average absolute 15-minute move was 2.57 bp in the euro, 2.52 in yen and 3.47 in the Australian dollar (computed here).
- **Micro euro future.** One tick is 1.25 dollars on 12,500 euros, or 0.94 bp. With 0.48 dollars of exchange fees a round trip costs at least 1.3 bp, before the broker.
- **The gain is a tenth of that.** At a 52.45 percent turn share and equal moves both ways, the gross gain is about 0.13 bp, or 17 cents a contract. The cost is 1.73 dollars. The break-even turn share is about 75 percent.
- **Yen and Australian dollar micros are worse.** The cost is about 2.3 bp each. The break-even turn share is about 95 percent for yen and 83 percent for the Australian dollar.
- **Retail spot.** A US dealer lists 1.4 for these three pairs. Read as pips that is 1.3 bp in the euro, 0.9 in yen and 2.2 in the Australian dollar. The break-even turn share is 76, 67 and 81 percent.
- **The binary is the cheapest of the three.** It pays on direction alone. T-1163's average ask was 51.1c and the fee near 50c is 1.75c. So a buyer needs about 52.9 percent and got 52.45.

## Evidence quality

**Rating: mixed.** The papers are good and mostly peer reviewed. They agree that short currency moves give a little back and that the gain is below cost. They do not cover 15-minute runs after 2023, these contracts or this price feed. T-1163 is one read of 71 days with t 2.85, and yen carries it. The print-noise story is ours and untested. The CME tick values and the exchange fee come from search results only. The break-even figures assume that moves with and against the run are the same size.

## What Mandel adopts

- **fx15-mid-run-turn-share-fourteen-years:** does the effect exist on fourteen years of quote midpoints. Run this first.
- **fx15-turn-share-second-feed-one-minute-late:** does it live once the outcome comes from a second feed, one minute later. T-1051 passed this on bitcoin.
- **kx-fx15-strike-print-noise-turn-excess:** compare the contract's own prints with outside midpoints, on all windows. Uses rows the server already has.
- **kx-fx15-reversal-gap-closes-by-minute-three:** server job. Early closing points to noise or a short shock; slow closing points to a crowd error.
- **fx15-turns-more-in-wide-spread-hours:** hours are ranked by last year's spread, never by their turn share. Judged one minute late.
- **fx15-big-runs-turn-more-than-small:** the coin result carried to currencies. Low prior. It also prints the give-back of the largest tenth beside the cost of a micro future.
- **fx15-own-part-turns-dollar-part-stays:** flow in one pair against news about the dollar.

Dropped by the verifier: the 1c-book split at the ask (too few rows to pass), the release window and the London fix window (error larger than any plausible effect), and the micro future fade (the arithmetic above already answers it).

## What Mandel holds loosely or rejects

- Held loosely: T-1163's 2.56c until the first two spot tests are read. Yen as the best pair was seen after the fact, and T-1170 already tests it.
- Held loosely: the settlement rule, until Kalshi's own text is read by someone who can open it.
- Rejected: fading runs with micro futures or retail spot. The gain is about a tenth of the cost.
- Rejected: picking the best hour from a table. With 3,413 entries an hour block has an error near 2c.
- Rejected: a trade on the fix drift. After the full quoted spread the paper's own version loses.
- Rejected: Dukascopy files. Its terms forbid robots and building a database.
- Not proposed: a resting bid on these markets again. T-1163 already shows -0.7c on strict fills.
- Not proposed: yields (T-1164), or yen at the ask (T-1170).

## Design implications

**1. Order.** Midpoints first, then the second feed. If both fail, T-1163 is a print or a chance result and the server jobs only confirm it.

**2. Three causes, three marks.** Print noise vanishes on a second feed. A short liquidity shock survives the second feed and shrinks after a minute. A crowd error shows as a price gap that closes slowly.

**3. Clocks.** FXCM stamps a minute by its open, in UTC: each open equals the last close and the last Friday bar is 21:59. HistData is in EST all year and does not say whether it stamps the open or the close. Kalshi candles are stamped by their end.

**4. Bid bars are not midpoints.** HistData minute bars are bids. A widening spread moves them. Leave out the hour around 17:00 New York.

**5. One family.** The spot tests share the same files. Judge them with Holm. The first candidate is the gate.

**6. Hold-out.** Freeze the code on 2012 to 2018. Fetch 2019 to 2026 only after that. The second-feed test reads 2021 to 2025 once.

**7. Power.** One pair gives about 6,000 runs of three or more a year on a random walk. Five pairs over fourteen years settle half a point. The stored Kalshi rows cannot settle less than about 2.5c on results, but can settle 1c on a two-minute price move.

**8. Live rules.** Any rule that comes out of this may only skip, cancel or shrink an order.

**9. Terms.** FXCM offers its files for personal use under a EULA that we could not open. The user should read it before a bulk pull. HistData gives no licence. Keep both private.

## Sources used

- Krohn, Mueller and Whelan (Journal of Finance 2024; 2021 working paper read): about 2.5 bp of dollar rise into the Tokyo, ECB and London fixes and the same back after, 1999-2019, in spot, forwards and CME futures; larger when volatility is high; negative after the full quoted spread. https://www.bankofcanada.ca/wp-content/uploads/2021/10/swp2021-48.pdf (full)
- Chaboud and co-authors, Federal Reserve: firm EBS dollar-euro midpoints in 2005 show negative autocorrelation for 10 to 15 seconds only; little at 30 and 60 seconds; average spread 1.04 bp. https://www.federalreserve.gov/pubs/ifdp/2007/905/ifdp905.pdf (full)
- Neely and Weller (JIMF 2003): half-hour returns from indicative quotes have first-order autocorrelation of -0.17 over all hours and -0.12 in business hours; best zero-cost rules break even near 1 bp one way. https://fraser.stlouisfed.org/files/docs/publications/frbsl_wp/1999-016.pdf (full)
- Evans 2017: on ordinary days about 1 bp of reversal in the first minute after the London 4 pm fix, then flat; larger reversals on month-end days, 2004-2013. https://mpra.ub.uni-muenchen.de/81583/1/MPRA_paper_81583.pdf (full)
- Breedon and Ranaldo, 2008 draft of the JMCB 2013 paper: currencies fall in their own working hours; after costs only EUR/USD paid. https://swlb1.aeaweb.org/conference/2009/retrieve.php?pdfid=301 (full)
- Safari and Schmidhuber 2025: futures 2010-2023 revert on scales up to about 30 minutes and trend from a few hours; part of the short reversal is the tick size; values differ by asset class and time zone. https://arxiv.org/pdf/2501.16772 (full)
- Ito and Yamada: no return reversal found after the Tokyo fix, unlike London; prices drift up into it on average. https://business.columbia.edu/sites/default/files-efs/imce-uploads/Research/Research_Papers/WP_352.Ito-Yamada.Tokyo_Fixing_Puzzles.pdf (full)
- Osler 2002: stop-loss orders extend moves for hours, take-profit orders lean against them for a shorter time. https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr150.pdf (full)
- Chaboud and co-authors: one-minute EBS returns 2006-2007; summary table and abstract read. https://www.federalreserve.gov/pubs/ifdp/2009/980/ifdp980.pdf (abstract)
- Rentzler, Tandon and Yu 2006: five of seven CME currency futures reversed after large price changes, 1988-2003; fairly efficient after GLOBEX, patterns again after 1999. https://ideas.repec.org/a/wly/jfutmk/v26y2006i11p1089-1130.html (abstract)
- Hashimoto and co-authors 2012: deal prices tend to continue a run, quotes do not; a longer run is followed by a larger reversal. https://econpapers.repec.org/RePEc:taf:quantf:v:12:y:2012:i:6:p:893-905 (abstract)
- Huang and co-authors: dealers' liquidity supply is at least 80 percent less elastic when they are constrained. https://ideas.repec.org/p/bis/biswps/1073.html (abstract)
- Romeu 2003: a 10 million dollar purchase moves the dealer's price about 1 bp; inventory shading is small. https://imf.org/external/pubs/ft/wp/2003/wp03115.pdf (abstract)
- Portnaya 2026: sign and size channels of autocorrelation; daily currencies look like a random walk. https://arxiv.org/pdf/2606.29591 (abstract)
- Nagel 2012: reversal profits as pay for liquidity, rising with the VIX, in stocks. https://www.nber.org/papers/w17653.pdf (snippet)
- A reseller's page for the USD/JPY 15-minute contract, with the rule text: Pyth close at the end against Pyth at the start, 3 decimals, no averaging named. https://public.com/prediction-markets/usdjpy-15-minutes-26dec231215-6u7ljkg (full)
- The same for EUR/USD: Pyth close, 5 decimals, no averaging named. https://public.com/prediction-markets/eurusd-15-minutes-26dec231315-kd6t8qt (full)
- Kalshi help page on currency perps: priced from Pyth feeds such as FX.EUR/USD. It does not cover the 15-minute contracts. https://help.kalshi.com/en/articles/19008075-currencies (full)
- Kalshi's own help page on 15-minute markets (429). https://kalshi.com/pro/help/fifteen-minute-markets (not opened)
- Kalshi rulebook filing for a currency contract (403); a search result says a EUR/USD threshold contract names Pyth as source. https://www.cftc.gov/filings/ptc/ptc07162610487.pdf (snippet)
- Pyth: the aggregate is a median of publishers' inputs; confidence from the interquartile range; stale inputs dropped. https://docs.pyth.network/price-feeds/core/how-pyth-works/oracle-program (full)
- Pyth history API: 1-minute bars exist but need a key; stamp meaning not stated. https://docs.pyth.network/price-feeds/pro/api/history (full)
- FXCM data card: weekly one-minute candles with bid and ask, UTC, free for personal use under its EULA. https://github.com/fxcm/MarketData (full)
- HistData file spec: one-minute bars are bid quotes, EST with no daylight saving; tick files carry bid and ask to the millisecond. https://www.histdata.com/f-a-q/data-files-detailed-specification/ (full)
- HistData FAQ: free, no warranty, use at your own will and risk; no licence stated. https://www.histdata.com/f-a-q/ (full)
- HistData USDJPY page: files for 2000 to November 2026; FTP and automatic updates are paid. https://www.histdata.com/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/USDJPY (full)
- CME micro currency page, search result only (another CME page answered 503): tick values M6E 1.25, M6A 1.00, M6B 0.625, MJY 1.25 dollars. https://www.cmegroup.com/markets/microsuite/fx.html (snippet)
- Broker schedule, search result only (403): exchange fee 0.24 dollars a side on micro currency futures. https://tradestation.com/pricing/exchange-execution-and-clearing-fees/ (snippet)
- IBKR pass-through fee page (403). https://www.interactivebrokers.com/en/accounts/fees/CME.php?ib_entity=llc (not opened)
- OANDA US spread-only pricing: EUR/USD 1.4, USD/JPY 1.4, AUD/USD 1.4, GBP/USD 2.0; units not stated, read as pips. https://oanda.com/us-en/trading/our-pricing (full)
- LSEG tick study 2024-2026: liquidity at the hourly benchmark windows; the numbers by hour are in charts and were not read. https://www.lseg.com/en/insights/ftse-russell/is-london-end-of-day-still-key-for-apac-fx-traders (full)
- Dukascopy terms: own non-commercial use, no robots, no building a database. https://www.dukascopy.com/swiss/english/legal-pages/terms-of-use/ (full)
- Kraken trade bars, free archive to 2026-09-30; gaps are not filled; no licence on the page. https://support.kraken.com/articles/360047124832-downloadable-historical-ohlcvt-open-high-low-close-volume-trades-data (full)
- A copy of HistData bars in UTC; its card says the licence is unclear. https://huggingface.co/datasets/elthariel/histdata_fx_1m (full)
- FXCM EULA (403). https://www.fxcm.com/uk/forms/eula/ (not opened)
- Pyth's keyless chart endpoint was to end on 2026-08-26. https://dev-forum.pyth.network/t/deprecation-notice-pyth-benchmarks-v1-shims-tradingview-endpoints-sunset-august-26-2026/823 (snippet)
- Yahoo 15-minute bars, 60 days, five pairs: size of the average move only. https://query1.finance.yahoo.com/v8/finance/chart/EURUSD=X?interval=15m&range=60d (data)
- Repos: T-1163, T-1164, T-1170, T-665, T-575, T-726, T-967, T-1041, T-1051, T-1054, T-1057, T-1130, T-1140, T-1165, T-1182 in the registry; the streakbooks, fiveminute and openhead sweeps.
