# Why paper trading flatters: turning a simulated fill into an honest forecast of a real one (literature survey)

- **Authors / kind:** survey of microstructure papers, one method paper on mixing few real with many simulated results, vendor rules for paper trading, and the desks' own committed reports. Lead papers: Lo, MacKinlay and Zhang; Albers and co-authors; DeLise; Badithela and co-authors; Bogousslavsky and Muravyev; Schwarz and co-authors.
- **Links:** https://arxiv.org/html/2502.18625v2 · https://arxiv.org/html/2510.04354v1 · https://arxiv.org/html/2407.16527v1 · https://web.mit.edu/Alo/www/Papers/limit10.html · http://www.aeaweb.org/conference/2021/preliminary/paper/H9T4hef7 · https://docs.alpaca.markets/us/docs/paper-trading
- **Coverage confidence:** 0.71 (17 of 24 cited sources opened in full; 3 at abstract level, 2 as search snippets, 2 not opened).
- **Date researched:** 2026-12-31. **How much was read:** "full" means the whole text was open and the parts used here were read, some of them through a reading tool that summarises. It does not mean every page was read. Two peer-reviewed papers that matter most here (Lo and co-authors, Schwarz and co-authors) were read only as abstracts.
- **Selected because:** the sports desk's real resting orders lose while its simulator gains on the same rule. The owner has moved some tests to small real money. Mandel needs a rule for what a paper number is worth.

## What it says

- **The paper-to-real gap is now measured at home.** The desk's report of 2026-12-30 grades 326 real fills in 118 games on Polymarket US. They lose 0.46c a fill to the close, interval -0.75 to -0.19. The paper book shows +0.45c on a book of 769 bets. The gap is 0.91c. Books in the big winter sports are often about one cent wide, some narrower.
- **Those two numbers do not come from the same venue.** The simulator watches the international book. The real orders rest on Polymarket US. Part of the gap could be the venue. Nobody has split it yet.
- **Few of the paper fills are real.** Of 4,389 orders the paper rule would have filled, 6.7% filled. Where the tape cleared the queue, 74 of 75 filled. Where it did not, 206 of 4,314 filled, and that is most of the real fills.
- **The strict queue rule errs the other way.** It allows only 200 contracts where about 710 were filled, a ratio of 3.56. The likely reason is that orders ahead are cancelled. A simulator needs a cancel credit, not only a queue.
- **What paper sees after a fill.** One minute later the paper book shows about +0.4 to +0.6c in every sport, which is the half spread and nothing else. Real fills show between -0.3 and 0.0c in five of six sports. Cricket is the exception at +0.64c on 26 fills.
- **Real orders elsewhere say the same.** Albers and co-authors sent 232,897 real minimum-size orders in a Bitcoin perpetual. With a long queue on their side, a front order was marked at -0.058 bp one second after its fill and a back order at -0.775 bp.
- **Hypothetical fills are poor stand-ins.** Lo, MacKinlay and Zhang (abstract) call fills built from prices or from trades "very poor proxies" for actual ones. DeLise finds the price falls about 0.45 tick after a filled bid. His reference run was itself a trading platform's simulator, not real money.
- **Delay and refusals.** The December 2026 paper on 12 Nasdaq stocks finds that added delay generally raises the cost of toxic fills. It uses simulated orders. At home, sports orders are almost never refused as post-only (3 of 18,005 rejected for any reason). In the T-967 file 50 of 264 rows were refusals, and the Kalshi coin report of 2026-12-30 counts 621.
- **Few real plus many simulated.** Prediction-powered inference adds the simulator's mean and corrects it with the paired real results. SureSim saved 20 to 25% of real robot trials. With a correlation near zero it saved nothing. It fixes a biased simulator, but only where the paired trials look like the rest.
- **Stock orders differ.** Alpaca paper fills at the quoted price. It leaves out queue place, delay and price improvement. It does not run auctions, so the calendar sleeve's closing orders fill near 15:44 and its opening orders a few minutes after 9:30.
- **What that costs, from the paper journal.** I compared 82 fills with the official prints. At the close the mean cost is -1.8 bp with a standard error of 3.2, and the mean absolute gap is 16.9 bp. At the open it is +3.2 bp, standard error 2.6, absolute gap 11.7. That is noise so far, not a proven bias.
- **Real closing orders get the auction price.** Bogousslavsky and Muravyev put the mean gap between auction price and closing midquote at 1.68 bp for QQQ and 1.83 bp for SPY.
- **Small real stock orders can do better than paper.** Schwarz and co-authors (abstract) sent the same small orders to six accounts. The mean round trip cost 0.07% to 0.46%. The broker mattered. Payment for order flow did not explain it.
- **From backtest to live in general.** A summary of 215 bank strategies gives a median fall of 72% in the Sharpe ratio. Falck and co-authors find 43% for published stock factors. A summary of the 888 Quantopian strategies says the backtest Sharpe ratio explained under 2.5% of later results.

## Evidence quality

**Rating: mixed.** That real fills are worse than simulated ones is well supported, with real orders in stocks and in one coin contract. The size on a sports book rests on one desk and eight days. No peer-reviewed study was found that runs one rule on paper and with real money side by side. Broker pages on the subject carry no measured gap. The method for mixing real and simulated results is proved, but its use on trades is untested. The desk's real orders are one to a few dollars each, so nothing here speaks about larger size.

## What Mandel adopts

- **touch-gap-same-order-fill-selection-split:** the main read of the server job. Same orders, same venue, same close. The paper-to-real gap is split into a fill-rule part and a venue part.
- **spy-1544-fill-vs-official-close-equivalence:** runs now on stored files. Is the early paper fill noise or bias, also on weak-close days?
- **fill-correction-transport-coin-and-month:** runs now on stored files, for BTC, ETH, SOL and XRP. Does a fill correction carry over to later weeks, and to another coin? The other three coins have too few usable books.
- **paper-markdown-one-spread-rule:** the paper markdown. Take one quoted spread off the paper mean, expect about one fifteenth of the fills, and only then ask for money. Registered so it can fail.
- **touch-queue-cancel-credit-one-number:** one cancel credit for orders ahead that leave, fitted before 2026-12-28, judged on the days after.
- **pmus15-twin-window-paper-vs-live-fills:** paper and live bids in the same coin windows, counting whole contracts on both sides. Sealed until T-1069 is read.
- **post-only-reject-hidden-losers:** does the price keep falling after a refusal? The gap at the moment of refusal is arithmetic and proves nothing.

## What Mandel holds loosely or rejects

- **Sixty fills as a theory.** It is arithmetic. At 2.6c of noise a fill, about 63 fills find a gap of 0.91c four times in five. Coins at about 17c need over 2,000 for a gap of 1c. Use it to plan, not as a finding.
- **Paper as a helper for real fills.** Prediction-powered inference needs paired and unpaired games that look alike. Here a game is paired only when a real order filled.
- **A two-minute cancel rule in sports.** Early fills lose too (-0.39c), so it cannot rescue the arm.
- **Price improvement on one-share stock orders.** No test sends such orders, and the stake is under a cent.
- **A flat percentage cut.** Taking 50% off a paper gain keeps its sign. The home result changed sign. The deduction must be in cents.
- **One correction for all markets.** The sports paper rule fills far too often. The print-counted coin rule fills about 70% of orders where live bids filled 87%, though not in the same windows, and the live count includes partial fills. The errors may run in opposite directions.
- **"Rejects explain it."** Not in sports. There are too few.
- **Partial fills and own size.** At one to three contracts they are too small to matter in the reports. They are printed by the server job, not tested.
- **Stale book copies.** The freshquotes sweep already owns that question. It is not repeated here.
- **The profit of the live coin bots as proof.** T-967 failed its registered read. The 60-second marks are still negative on most groups in the last report.
- **Wait times as now reported.** They are the time the bot first saw the fill. The bot looks every two minutes. Only the venue's stamp can carry a cancel rule.
- **Marketing pages on paper against live.** They describe the differences and measure none.

## Design implications

- **One server job, one split.** Orders before 2026-12-28 00:00 UTC fit. Orders from then until 2026-12-31 00:00 UTC are judged. It opens a copy, read-only, and prints totals by group. Its two reads (same-order split and cancel credit) form one Holm family. The sports arm's last live cycle was 2026-12-30 06:15 UTC, so the judged part ends there.
- **What was already seen.** The daily totals through 2026-12-30 were read for this survey. The marks of paper-credited orders that did not fill were not, because no report prints them.
- **Paper code.** The paper client fills an order on arrival if it would cross. A live post-only order would be refused. A simulator of a post-only rule should drop it.
- **Same venue first.** Compare paper and real only on the same venue, game and close. Otherwise print both parts.
- **Which claims paper can still settle.** It can kill an arm: if the front-of-queue result is not above one spread, stop. It cannot fund one.
- **Auction rules.** Judge the calendar sleeve's return at official prints. Use the paper fills only to show that orders are sent and filled.
- **Live rules.** Nothing here may add an order or raise a size. Each rule may only skip, cancel or shrink.

## Sources used

- [full] Albers, Cucuringu, Howison and Shestopaloff, The Market Maker's Dilemma: 232,897 real minimum-size maker orders on Binance's Bitcoin perpetual, 127,051 filled; mean mark one second after the fill is -0.058 bp at the front and -0.775 bp at the back of a long queue. Offshore venue, used as evidence only: https://arxiv.org/html/2502.18625v2
- [full] Badithela and others, SureSim: 60 paired real and simulated trials plus many simulations; 20 to 25% fewer real trials when the simulator correlates with reality, no gain at a correlation of -0.05: https://arxiv.org/html/2510.04354v1
- [full] Angelopoulos, Duchi and Zrnic, PPI++: the tuned estimator and its variance; the best weight falls to zero when the predictions carry no information: https://arxiv.org/html/2311.01453v2
- [full] DeLise, The Negative Drift of a Limit Order Fill: Treasury futures; filled bids are followed by a fall of about 0.45 tick; three backtest fill rules give fill rates of 85%, 30% and 65% against 60% in the reference run, which was itself a trading platform's simulator: https://arxiv.org/html/2407.16527v1
- [full] Market-making simulation with adverse fills added: a strategy that did reasonably well when all fills were harmless did much worse; about 83% of simulated crude oil fills were adverse: https://arxiv.org/html/2409.12721v2
- [full] Cheung and others, December 2026, fill timing and adverse selection as competing risks, 12 Nasdaq stocks, simulated orders last in the queue; added delay generally raises the cost of toxic fills: https://arxiv.org/pdf/2612.12087
- [full] Arroyo, Cartea, Moreno-Pino and Zohren, survival analysis of fill times; compares tracked real orders with hypothetical one-share orders placed last in the queue: https://arxiv.org/pdf/2306.05479
- [full] Bogousslavsky and Muravyev, Who Trades at the Close, 2020 version: mean gap between closing auction price and closing midquote 8.12 bp for all stocks, 2.66 bp for large ones, 1.68 bp for QQQ and 1.83 bp for SPY: http://www.aeaweb.org/conference/2021/preliminary/paper/H9T4hef7
- [full] Huang, Jorion, Lee and Schwarz, FEDS 2024-080: 150,000 actual small retail trades of about 100 dollars; the gap between dearest and cheapest wholesaler is 42% to 151% of a broker's average cost: https://federalreserve.gov/econres/feds/files/2024080pap.pdf
- [full] Falck, Rej and Thesmar, Why and how systematic strategies decay: Sharpe ratio falls 43% out of sample on average in their set: https://arxiv.org/pdf/2105.01380
- [full] Alpaca paper trading rules: matched to the quoted best price, no queue position, no price improvement, no size check, a random partial fill 10% of the time: https://docs.alpaca.markets/us/docs/paper-trading
- [full] Alpaca order rules: opening orders until 9:28, closing orders until 3:50 pm, fractional orders cannot join auctions: https://docs.alpaca.markets/us/docs/orders-at-alpaca
- [full] Alpaca marketing guide on paper against live: describes the differences, gives no measured fill gap: https://alpaca.markets/learn/paper-trading-vs-live-trading-a-data-backed-guide-on-when-to-start-trading-real-money
- [full] Alpaca staff reply: paper does not differentiate opening and closing auction orders: https://forum.alpaca.markets/t/opening-and-closing-market-prices-in-paper-trading/11664
- [full] hftbacktest manual: the most cautious queue model lets only trades move an order forward; advises adjusting the backtest to live results: https://hftbacktest.readthedocs.io/en/py-v2.4.2/order_fill.html
- [full] Article on Suhonen, Lennkh and Perez: 215 bank strategies, median fall in Sharpe ratio of 72% from backtest to live, 18 of 215 better live. The paper itself was not opened: https://mathinvestor.org/2017/08/backtest-overfitting-in-smart-beta-investments/
- [full] Summary of Wiecki, Campbell, Lent and Stauth: backtest Sharpe ratio explains under 2.5% of later results. The paper itself was not opened: https://quantpedia.com/quantopians-academic-paper-about-in-vs-out-of-sample-performance-of-trading-alg/
- [abstract] Lo, MacKinlay and Zhang, Journal of Financial Economics 2002: hypothetical limit-order fills built from prices or trades are very poor proxies for actual fills: https://web.mit.edu/Alo/www/Papers/limit10.html
- [abstract] Schwarz and others, Journal of Finance 2025: same small stock orders sent to six accounts; mean round-trip cost 0.07% to 0.46%: https://ideas.repec.org/a/bla/jfinan/v80y2025i5p2507-2541.html
- [abstract] Linnainmaa, Journal of Finance 2010: much of individual investors' poor result after a trade comes mechanically from limit orders being filled when wrong: https://ideas.repec.org/a/bla/jfinan/v65y2010i4p1473-1506.html
- [snippet] Moallemi and Yuan on the value of queue position: can be of the same order as the spread. The server answered 503: https://drupalgsb-test.paas.cc.columbia.edu/sites/default/files-efs/pubfiles/25461/queue-value-2016.pdf
- [snippet] Frazzini, Israel and Moskowitz, Trading Costs: costs in one large manager's live orders were far below model estimates: https://papers.ssrn.com/abstract=3229719
- [not opened] Summary of Suhonen, Lennkh and Perez: refused with 403: https://alphaarchitect.com/beware-of-backtest-overfitting/
- [not opened] Polymarket US matching rules: behind an access code; the search snippet says price then time priority: https://apidocs.polymarketexchange.com/api-reference/fix-api/fix-order-entry-and-matching
- [repo] Sports desk: MAKER_TEST.md, EDGE_VERDICT Results 15, 18, 19, 24 and 29, the paper client's fill rule, and the telemetry branch's daily reports of 2026-12-24 to 2026-12-30.
- [repo] Mandel: Brier's committed reports, the live execution test page, the paper journal, the tracker, the registry and the earlier sweeps named in the lane.
