# Who sells into the weak close: leveraged funds, dealer inventory and volatility control

- **Authors / kind:** survey for the weakcloseflow lane. Papers by Boyarchenko-Larsen-Whelan, Baltussen-Da-Lammers-Martens, Barbon et al., Tuzun, Zhao, Goel, Bogousslavsky-Muravyev and Baltussen-Terstegge-Whelan; exchange documents; fund and vendor data files; practitioner and bank commentary.
- **Links:** https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr917.pdf · https://libertystreeteconomics.newyorkfed.org/2026/07/the-disappearing-overnight-drift/ · https://academicweb.nd.edu/~zda/intramom.pdf · https://arxiv.org/pdf/2608.03703 · https://accounts.profunds.com/etfdata/ByFund/TQQQ-historical_nav.csv
- **Coverage confidence:** 0.79 (23 of 29 outside sources had their full text opened; the rest are abstracts or search excerpts).
- **Date researched:** 2026-12-22. **How much was read:** full texts were opened for the sources marked so, but long papers were read in part: abstract, introduction and the sections on flows, reversal and sample. Tables were not re-checked. Pagonidis (2013) was not opened; his results come from Kinlay's post. The NBER page for Nagel, the Emory thesis page and the S&P index mathematics document returned 403 and were left alone.
- **Selected because:** the weak-close rule on SPY, QQQ and IWM (T-559, T-959, T-963, daytrader DT-20a) is the desk's best frequent trade, yet nobody has named the payer. Its deflated Sharpe is 0.09 after more than 1,100 trials, so a mechanism is worth more than another variant.

## What it says

- **The best published match is dealer inventory risk.** Boyarchenko, Larsen and Whelan show that selling in the last hour of S&P 500 futures (15:15 to 16:15 ET) is followed by gains overnight. Sell-offs reverse strongly and rallies much less. The gain is larger when VIX is high. A one standard deviation fall in signed volume (6.55%) raises the 02:00-03:00 return by 1.15 bp. Order imbalances from before 14:15 have no significant effect.
- **That channel has faded.** The same authors wrote on 2026-07-01 that the 02:00-03:00 window averaged about zero in 2021-25. The standard deviation of the closing imbalance fell from 6.5% to 2.9%. VIX and the overnight share of volume barely moved. They predict the drift returns only if imbalances widen again.
- **The desk's rule outlived it, which is a puzzle.** DT-20a earned +16.7 bp net on 2022 and later (n 379, t 2.12). DT-4a earned +9.94 bp by 09:31 since 2018 and the regular session earned +0.60 bp. Either the weak close catches the rare large imbalances, or the payer is someone else, or the result is luck.
- **Leveraged ETFs must sell on down days, in a size anyone can compute.** The order is assets x (L squared minus L) x the index return. Long and inverse funds trade the same way. Cheng and Madhavan, cited by Baltussen et al., put it at 16.8% of market-on-close volume on a 1% day in February 2009. Tuzun found 2-3% of last-hour volume for large stocks and up to 18% for small stocks.
- **Their price effect on U.S. indices looks small.** Lenkey's 2024 survey finds the published links statistically significant but economically insignificant. Fund creations offset part of the need. Zhao finds large reversals in Korean single-stock products in 2026 and no reversal in U.S. index complexes. Goel finds a mark elsewhere: a one standard deviation negative LETF shock widens at-the-money SPX put spreads by about 0.30 points.
- **The files show very different doses by ETF.** Our count from ProShares files alone: leverage capital over 20-day ETF dollar volume on weak closes in 2022-26 had a median of 8.67 for QQQ, 1.30 for SPY and 0.76 for IWM. On the latest QQQ weak close in the archive, QQQ-linked capital was about $252bn after the L squared minus L weight. This compares with ETF volume only, not with futures or stocks. ProShares alone understates two of the three: Direxion's files for 2026-12-21 add about $39bn on the S&P 500 (ProShares $49.8bn) and $7.9bn on the Russell 2000 (ProShares $3.0bn).
- **Dose and the day's return are almost one variable.** Inside weak closes their rank correlation is 0.86 to 0.97. A plain test of LETF demand is therefore a test of the size of the fall. The verifier's regression with fall, volatility, fund and year controls gives a variance inflation of only 2 to 3; what remains is mostly the growth of QQQ funds.
- **A sign flip breaks the tie.** About one weak close in eight (495 of 4,099 fund-days since 2006-07) falls on a day that is not down. LETFs then buy at the close. If those days rebound too, LETF selling is not the payer. Counted as non-overlapping trades, there are 341 on 264 dates, so the difference from down days carries a standard error of about 10 bp.
- **Dealer gamma pushes both ways.** Baltussen et al. find last-half-hour momentum when dealers are short gamma, with equity futures reverting within two days. Adams et al. find that 0DTE trading dampens index volatility. The desk's own DT-8 found no last-half-hour momentum in 2022-26.
- **Volatility control is the loudest story with the least data.** Bank estimates quoted by Resonanz put volatility-target assets at $300bn to $500bn. Saxo quotes an estimate of about $61bn of possible selling around the 2026-11-05 fall, a model figure and not trades. The rules lag, so some selling lands after the signal day.
- **The auction feed is public in real time and hard to get as history.** NYSE Arca, where SPY and IWM are listed, starts imbalance messages at 15:00 ET with a freeze at 15:59. NYSE starts at 15:50. Nasdaq starts early data at 15:50 every ten seconds and full data at 15:55. NYSE's site shows three months of history for its 1,000 largest auctions. Longer history is a paid product.
- **Auction prices do overshoot, a little.** Auctions grew from 3.1% of volume in 2010 to 7.5% in 2018. Deviations revert fully overnight. The market-wide deviation averages 0.93 bp, far below the +16.7 bp the rule earns.
- **Internal bar strength has practitioner evidence only.** Kinlay reports Pagonidis's claims: stronger on Mondays, on volatile days and only on high-volume days for U.S. index ETFs. Kinlay also shows SPY's version losing in 2015 and early 2016. Pandey and Joshi (arXiv 2306.12434, opened) test country ETFs for 2009-2019; IVV scored a Sharpe of only 0.20 there. The desk found no effect in international funds.

## Evidence quality

**Rating: mixed.** The inventory channel is refereed and well measured, but its own authors report that it broke down after publication. The LETF channel is mechanical in size and contested in effect. The volatility-control channel rests on bank estimates passed on by commentators. The close-location signal has no refereed paper that we found. No source tests any flow proxy against the weak-close rebound itself.

## What Mandel adopts

Five of twelve proposals survived the verifier, all rewritten.

- `weak-close-nondown-day-letf-sign-flip`: On SPY, QQQ and IWM from 2006-07 to 2026-12, weak-close entries on days with a return at or above zero, when leveraged funds buy or do nothing, earn a net return above each fund's drift over the same holding length. If they do, leveraged-ETF selling is not necessary for the rebound. Prior 0.20.
- `weak-close-letf-demand-residual-dose`: Among weak-close entries in SPY, QQQ and IWM from 2006-07 to 2026-12, the net return rises with implied leveraged-ETF selling per dollar of 20-day volume, beyond what the size of the fall explains in each fund and each year. Prior 0.07.
- `weak-close-last-hour-signed-volume-vix`: On SPY, QQQ and IWM weak-close days from 2016-01 to 2026-12, the 15:50-to-next-open return is higher when SPY's 14:50-15:50 signed volume share is in its lowest trailing tercile than otherwise, after controlling for the return over the same hour. Prior 0.10.
- `weak-close-rebound-window-clock`: After weak closes in SPY, QQQ and IWM from 2016-01 to 2026-12, the close-to-next-open return exceeds the following open-to-close return by more than it does after other closes. Prior 0.35.
- `weak-close-high-volume-by-1530`: From 2016-01 to 2026-12, base-rule entries on SPY, QQQ and IWM whose volume through 15:30 exceeds 1.2 times the prior 20 sessions' mean to the same time earn more than other entries, beyond what the day's absolute return and trailing volatility explain. Prior 0.10.

## What Mandel holds loosely or rejects

- **"Leveraged ETFs cause the rebound":** held at low odds. The last half hour is flat on signal days, U.S. index complexes show no reversal in Zhao, and the dose cannot be told from the fall. The sign test comes first because it can kill the idea cheaply.
- **A last-half-hour trade on any of these flows:** rejected. DT-8a and DT-8b lost 2.8 and 3.8 bp net. T-427, T-657 and T-699 failed too.
- **Short volume and DIX as the flow proxy:** already failed (T-639, T-673, T-674).
- **Splits by a volatility proxy:** T-570 passed and was then shown to be a volatility split. Every candidate here must beat that control.
- **Pagonidis's Monday and volume filters:** loosely held. They were found by looking at many cuts on data to 2013.
- **QQQ against IWM as a dose test:** dropped. Direxion holds most Russell 2000 leverage, and against stock volume Tuzun finds the largest flow share in small stocks, the reverse of the ETF-volume ordering.
- **Volatility-control overhang, weekday, low gamma and third Friday splits:** dropped. They leave 92, 186, 157 and 89 entries or dates in the group of interest, with standard errors of roughly 14 to 21 bp against bars of 10 to 25 bp.
- **Closing-auction imbalance and auction share:** dropped. The average auction deviation is 0.93 bp and it reverts fully overnight, so the first needs thousands of nights and the second has nothing left to earn.
- **Broker flow figures:** used to describe scale, never as inputs.

## Design implications

- **Power is the binding limit.** DT-20a's figures imply a standard deviation of about 153 bp per trade. Splitting its 379 trades in half gives a standard error of about 16 bp on the difference. Only a gap above 31 bp would reach t = 2. Use the full history from 2006, or the overnight leg, whose standard deviation was 95 bp.
- **Order of work.** Run the sign test and the clock first. They say who pays. Run a dose test only if the sign test does not reject LETFs.
- **Count the trials.** Daytrader stands at 1,179. The largest t expected from that many independent noise trials is about 3.8. The five claims kept, with their secondary cuts, raise the count. A pass at t = 2 is a reason for a forward shadow like T-963 and no more.
- **Do not alter the forward shadows.** T-959 and T-963 stay as registered. A flow filter, if it passes, gets its own shadow.
- **Archive now.** The 15 ProShares files and DIX.csv are keyless today. Use only assets dated the day before the signal. Direxion's current file needs forward capture.
- **A null is useful.** If no flow proxy moves the rebound, the likeliest reading is a mild equity premium for buying falls, sized as such.
- **No return was read here.** The counts and correlations above used signal days and fund assets only. No conditioned rebound was computed.

## Sources used

- Boyarchenko-Larsen-Whelan, The Overnight Drift (NY Fed SR 917, rev. 2022): last-hour order imbalance, dealer inventory, overnight reversal; abstract, introduction, sections III.E-F and IV read. Full text opened. https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr917.pdf
- NY Fed post, 2026-07-01: drift about zero 2021-25; dispersion of closing imbalance fell from 6.5% to 2.9%. Full text opened. https://libertystreeteconomics.newyorkfed.org/2026/07/the-disappearing-overnight-drift/
- Baltussen-Da-Lammers-Martens, Hedging demand and market intraday momentum (JFE 2021); LETF and reversal sections read. Full text opened. https://academicweb.nd.edu/~zda/intramom.pdf
- Zhao, Preying on Leveraged ETFs (Aug 2026 working paper); introduction and loop-gain sections read. Full text opened. https://arxiv.org/pdf/2608.03703
- Barbon-Beckmeyer-Buraschi-Moerke, LETFs and option imbalances at the end of day (2021); abstract, introduction, data and main result paragraphs read. Full text opened. https://www.alexandria.unisg.ch/server/api/core/bitstreams/5a99db31-0d37-4f86-9502-8cb0f3bff4fe/content
- Tuzun, FEDS 2013-48: LETF flows as a share of last-hour volume and price impact. Full text opened. https://www.federalreserve.gov/pubs/feds/2013/201348/201348pap.pdf
- Lenkey 2024 survey of LETF market impact. Abstract. https://www.aimspress.com/article/id/676a38d5ba35de0ad141c3c3
- Ivanov-Lenkey 2018: capital flows offset LETF rebalancing. Snippet. https://ideas.repec.org/a/eee/finmar/v41y2018icp36-56.html
- Goel 2026 (Finance Research Letters): LETF pressure and SPX put spreads, 2017-01 to 2025-03. Full text opened. https://eprints.gla.ac.uk/390465/1/390465.pdf
- Bogousslavsky-Muravyev, Who Trades at the Close (Dec 2020 draft); abstract, introduction and auction-deviation results read. Full text opened. https://aeaweb.org/conference/2021/preliminary/paper/H9T4hef7
- Baltussen-Da-Soebhag, End-of-Day Reversal (Sept 2026 draft); abstract and introduction read. Full text opened. https://academicweb.nd.edu/~zda/EOD.pdf
- NYSE auction timelines and imbalance fields for NYSE, American, Arca, Texas. Full text opened. https://www.nyse.com/trade/auctions
- Nasdaq Closing Cross FAQ: 15:50 and 15:55 dissemination. Full text opened. https://www.nasdaqtrader.com/content/productsservices/Trading/ClosingCrossfaq.pdf
- NYSE lookup page: trailing three months of closing imbalance history for the 1,000 largest auctions. Full text opened. https://nyse.com/data-insights/nyse-introduces-closing-auction-imbalance-analysis-tool
- Databento imbalance schema example for SPY on Arca and QQQ on Nasdaq (paid vendor, price not opened). Full text opened. https://databento.com/docs/examples/equities/auction-imbalance.md
- Jegadeesh-Wu, Closing auctions: Nasdaq versus NYSE (JFE 2022). Snippet. https://econpapers.repec.org/RePEc:eee:jfinec:v:143:y:2022:i:3:p:1120-1139
- Kinlay 2019 post reporting Pagonidis 2013: volume, volatility and Monday effects, SPY decay 2015-16. Full text opened. https://jonathankinlay.com/?p=2199
- ProShares per-fund history: date, NAV, shares outstanding, assets, from inception; 15 funds fetched. Full text opened. https://accounts.profunds.com/etfdata/ByFund/TQQQ-historical_nav.csv
- SqueezeMetrics daily DIX and GEX, 2011-05-02 to 2026-12-21. Full text opened. https://squeezemetrics.com/monitor/static/DIX.csv
- ECB FSR box, May 2020: stylised risk-parity unwinding. Full text opened. https://www.ecb.europa.eu/press/financial-stability-publications/fsr/focus/2020/html/ecb.fsrbox202005_02~f6616db9be.en.html
- Resonanz Capital commentary, 2026-11-02: bank estimates of vol-target assets and exposure. Full text opened. https://resonanzcapital.com/insights/volatility-targeting-can-synchronise-the-selling?hsLang=de
- Saxo marketing note, Nov 2026: flow estimates for the 2026-11-05 sell-off. Full text opened. https://www.home.saxo/en-gb/content/articles/equities/who-moves-markets---inside-the-mechanics-of-a-sell-off-11112026
- S&P Risk Control 2.0 methodology: decay factors 94% and 97%, higher volatility used. Snippet. https://spglobal.com/spdji/zh/documents/methodologies/methodology-sp-risk-control-2-indices.pdf
- Quantpedia summary with abstract of Adams et al., 0DTEs and S&P 500 volatility. Abstract. https://quantpedia.com/do-sp500-0dtes-options-increase-market-volatility/
- Cboe 2023 note on SPX 0DTE market-maker gamma. Full text opened. https://www.cboe.com/insights/posts/volatility-insights-evaluating-the-market-impact-of-spx-0-dte-options
- Baltussen-Terstegge-Whelan, The Derivative Payoff Bias (Sept 2024 draft); abstract and introduction start read. Full text opened. https://www.aeaweb.org/conference/2025/program/paper/N7rsBN2N
- Nagel, Evaporating Liquidity (page returned 403). Snippet. https://www.nber.org/papers/w17653
- Alpaca historical auctions endpoint: price, size, time per auction, SIP feed only. Full text opened. https://docs.alpaca.markets/reference/stockauctions-1
- Pandey-Joshi 2023, internal bar strength on country ETFs, 2009-2019. Full text opened. https://arxiv.org/html/2306.12434v1
- Repo: daytrader reports R-e88a7545ce, R-cef8b1e0a1, R-311f21ce6d, R-ff2e1f5998 and REPORT-2026-12-21 on origin/claude/daytrader. Full text opened. file:mandel/state/children/daytrader/reports.jsonl
- Repo: mandel/theories/registry.json (T-216, T-332, T-353, T-427, T-438, T-549, T-558, T-559, T-570, T-588, T-631, T-632, T-639, T-656, T-657, T-658, T-673, T-674, T-679, T-698, T-699, T-959, T-963) and knowledge/adjacent/A46-web-sweep-rebalanceflow.md.
