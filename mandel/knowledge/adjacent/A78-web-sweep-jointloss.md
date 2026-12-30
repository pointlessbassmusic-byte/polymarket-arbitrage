# Many small bets that lose together: how alike simultaneous 15-minute coin bets are, how large a window should be, and which bad nights are luck (web sweep, jointloss lane)

- **Authors / kind:** survey of papers on correlated bets, credit losses and short-term reversal. Lead papers: Medo, Yeung and Zhang (effective size of a correlated portfolio); Frey and McNeil (joint defaults); Kitron and Wengrowicz (15-minute coin reversal); Da, Liu and Schaumburg (which part of a move reverts); MacLean, Thorp and Ziemba (Kelly).
- **Links:** https://arxiv.org/pdf/0805.3397 · https://www.wu.ac.at/fileadmin/wu/d/i/statmath/Publications/Publications_Frey/Journal_Papers/frey-mcneil-JoR.pdf · https://arxiv.org/pdf/2608.21888 · https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr513.pdf · https://www.stat.berkeley.edu/~aldous/157/Papers/Good_Bad_Kelly.pdf
- **Coverage confidence:** 0.27 (6 of 22 cited sources opened in full; 14 at abstract level, 2 from search results).
- **Date researched:** 2026-12-30. **How much was read:** the six counted as full were opened as whole texts and the parts used here were read, not cover to cover. Most of the abstract-level papers were also downloaded, but only the abstract or first pages were read. One library page answered 404 and one 202, and both were left alone.
- **Selected because:** the live coin bots gave back most of a week's gain in one night, with many coins bet in the same windows. The owner then set a dollar cap on one window across two venues.

## What it says

- **The coins are nearly one bet.** T-1036 measured a pair correlation of 0.56 between same-side streak results on Kalshi (0.52 to 0.60, 55 days). Nine such bets are worth 1.6 independent bets. For BTC, ETH and SOL alone it is 0.66, so three bets are worth 1.3.
- **The formula is old and simple.** Medo, Yeung and Zhang: M equal bets with correlation C have an effective size of M/(1+(M-1)C). With many bets this tends to 1/C. At 0.56 no number of coins gets past 1.8 effective bets.
- **Guessing the correlation too low is the costly mistake.** In the same paper, assuming too little correlation cuts growth sharply and can shrink wealth. Assuming too much costs little.
- **Half Kelly on each coin is not half Kelly.** Our arithmetic, small edge, price 50c: with five same-side coins at 0.59, half Kelly on each keeps only 54% of the best growth. With seven coins at 0.56 growth turns negative. A quarter on each keeps about 97 to 99%. MacLean et al. give the rule behind it: growth falls to zero at twice Kelly.
- **The edge is the weak input.** MacLean et al. cite errors in the mean as about 20 times as costly as errors in covariances at low risk aversion. Baker and McHale say to shrink the bet when the win chance is estimated. Medo, Pis'mak and Zhang say Kelly may not apply at all when the chance is inferred from past results.
- **Joint defaults are the right model.** Frey and McNeil show that a beta-binomial and its rivals, fitted to the same two moments, differ only around the 99th percentile. So one correlation should be enough for the chance that a whole window loses. At a loss share of 46% and a correlation of 0.59 that chance is about 26% for five coins. Independent bets would say 2%.
- **What reverts may be the coin's own part.** Kitron and Wengrowicz remove one common factor from 183 pairs and keep 81% of the reversal score. In stocks, Da et al. find that the across-industry part has momentum and only a residual part reverts. Blitz et al. earn twice the risk-adjusted return from residual reversal. All the stock work is monthly.
- **Our own evidence is split on that.** T-965 faded one window in which all five coins agreed and won 53.57%, against 54.75% after any run of three. T-1140 found the own part of a move under-weighted by the price in mid-window. That is a different moment, and it leans towards the own part carrying on.
- **How often coins run together.** Counted on Coinbase minutes for 354 days of 2026, no result read (recounted by the verifier within 7%; 2025 looks the same, with 108 bets a day): 49 windows a day have at least one run, with about 107 to 109 bets a day on five coins. In 7,509 windows at most one coin runs on a side. In 3,294 four or five run the same way. Those 3,294 windows hold 39% of all bets.
- **What a day should look like.** Our arithmetic with even-money stakes, 107 bets a day and a correlation of 0.59: the daily spread is about 15 stakes, against 10 if bets were independent. If 55% of bets win and nothing is paid in costs, about one day in four still loses. At 51% it is 44%. At 55%, the worst of seven ordinary days loses about 10 stakes.
- **Busy nights look bad even when nothing is wrong.** Found by the verifier on made-up walks of five linked coins with no link in time. A loss keeps the run alive, so the coin bets again. A win ends the run. Bets in a half-day and its result therefore go together at about minus 0.7. Plain reshuffling breaks that tie: 18% of the busiest fifth of healthy half-days fell below its 5% line for blocks that busy. The overall spread was still right (ratio 1.00 and 0.99, error about 0.03 on 719 days).
- **Bad windows do not seem to follow each other.** T-1034 found an autocorrelation of 0.001 over the next hour (minus 0.019 to plus 0.021). It was filed as inconclusive only because it had 2,450 pairs and not 2,500. It says nothing about drifts that last a whole night.
- **An alarm must count windows.** With this grouping the design effect is about 2.1. A 5% test that counts bets would call a healthy rule broken about 13% of the time. Lindon's paper makes the same point for tests that are read at every look: the sample size is the number of clusters, and the error must be cluster-robust.
- **A window cap is mostly smaller betting.** Our arithmetic: a cap of two stakes per window keeps 72% of stakes and 67% of the spread. The ratio of gain to spread rises by only about 7.5%. The cap is still right, since it bounds the worst window. It does not make the rule better.
- **Crashes bind coins tighter.** Mallela and Leonelli find that joint daily crashes link thirteen coins far more than joint rallies do. Whether this holds at 15 minutes is open.

## Evidence quality

**Rating: mixed.** The formulas for correlated bets, joint defaults and Kelly are solid algebra. The measured correlation is strong and our own. The claim that the own part reverts rests on one preprint for coins and on monthly stock data. No paper was found on sizing groups of 15-minute contracts. Every figure marked as our arithmetic assumes equal turn rates and one correlation, and is a design aid, not a result. The correlation of 0.59 is that of all 15-minute window directions of five coins on Coinbase in 2026, read here once as a design input.

## What Mandel adopts

- **coin-own-part-run-turns-fifteen-minute:** does the coin's leftover move turn after three of a kind. Judged on 2025, with a start value that shares no minute with the run.
- **night-loss-spread-vs-reshuffled-windows:** are bad nights wider than a healthy rule would give. This is the direct answer to luck or broken. The yardstick is a made-up healthy walk, since plain reshuffling is unfair to busy nights.
- **run-turn-share-alone-vs-shared-coin-count:** one coin alone against four or five together, net of the head start.
- **all-coins-lose-share-beta-binomial-holdout:** does the pair correlation alone give the chance that a whole window loses.
- **window-cap-gain-over-plain-shrink:** does a window cap do more than shrink the bets.
- **broken-rule-alarm-bets-vs-windows:** how often an alarm that counts bets is wrong.
- **streak-loss-link-by-common-run-size:** are the coins more alike after a large shared run.

Dropped by the verifier:

- half-kelly-per-coin-overbets-full-window: algebra. With five coins the answer is fixed once the correlation is above or below 0.52, and T-1036 already measured it. The numbers above stay as a design note.
- filled-streak-bids-lose-together-more-than-placed: the sign is forced, the fills are known only afterwards, and 89% of bids filled.
- same-coin-two-venues-one-bet-settlement-match: already answered. The samepayoff file found both venues settle on the same mean of the same index, with 24 of 24 bitcoin windows equal.

## What Mandel holds loosely or rejects

- Held loosely: that lone runs turn more. Over 2025 and 2026 the contrast has an error near 0.7 points, so a small gap will not be seen.
- Held loosely: any turn found in the own part until it survives boundary prices averaged over three minutes. A noisy shared price fakes a turn. In the coin-pattern study averaging took a 5-minute reversal from 54.4% to 51.3%.
- Rejected: betting more in windows with many coins because more bets look safer. They are fewer bets than they look.
- Rejected: raising size after a loss, or to win a night back. No test here can lead to it.
- Rejected: calling a busy losing night broken because it is below reshuffled nights with as many bets. That test is unfair to a healthy rule.
- Rejected: judging the rule on the night that raised the question. It was picked because it was bad.
- Rejected: a skip rule for windows with US data releases. Activity does burst there (Watorek et al.), but one year holds too few such windows with a run to judge it.
- Not repeated: the average pair correlation (T-1036), next-hour dependence (T-1034), rising stops (T-1033), the 60-second mark tests (T-1028, T-1031, T-1032) and gap rules (T-1139 to T-1143).

## Design implications

**1. Order of work.** Seven tests run now on stored Coinbase minutes with no venue call. Start with the night test and the own-part test. The cap, joint loss and alarm tests share one table of windows and can be one harness. The stored quarter-hour minutes also cover all five coins in 2025. For ETH, SOL, XRP and DOGE no turn share was ever computed on that year: T-983 stopped at its first check. So 2025 is the clean year for every split here.

**2. One family.** The own-part test, the coin-count test and the common-run test ask related questions of the same rows. Judge them with one Holm correction.

**3. Direction is not money.** All seven use spot direction. Kalshi's price already holds part of the turn. No profit is claimed anywhere here.

**4. A table for the live report, for information only.** No bot reads it. It prints for the last night, the last seven days and since the start:

| Column | What it shows |
|---|---|
| Bets | filled bets |
| Windows | separate 15-minute windows, both venues joined |
| Coins per window | share of windows with 1, 2 to 3, and 4 or more same-side coins |
| Effective bets | bets divided by (1 + correlation x bet-weighted average of the other bets in the window), correlation fixed at 0.56 |
| Result in stakes | sum of results over the average stake |
| Expected spread | one standard deviation in stakes, clustered by window |
| Luck line | share of made-up healthy nights that did worse, runs rebuilt from the made-up prices; never reshuffled nights matched on the number of bets |
| Worst window | largest loss in one window, as a share of the cap |

The luck line needs the night test first. Until then it is marked provisional. A line under 1% is a reason to check fills, data and code. It is not a verdict on the rule.

**5. Window size rule, for the owner to decide.** Set one total for the window and split it over the coins and venues in it. The total may equal today's cap or be lower, never higher. Each order may only keep its size, shrink or be skipped. Size never goes up after a loss. Count the same coin on two venues as one position: both settle on the same number.

**6. Cost of being patient.** A clustered alarm would catch a dead rule (54.3% falling to 50%) only about 37% of the time after 500 bets. It needs about 1,800 bets for 80%. A short bad spell cannot settle the question either way.

## Sources used

- Kitron and Wengrowicz 2026: 15-minute sign reversal in 183 Binance pairs; 81% of it is left after one common coin factor is taken out. https://arxiv.org/pdf/2608.21888 (full)
- Da, Liu and Schaumburg 2011: monthly stock reversal split into parts; the across-industry part has momentum, the residual reverts. https://www.newyorkfed.org/medialibrary/media/research/staff_reports/sr513.pdf (full)
- Blitz, Huij, Lansdorp and Verbeek: residual reversal earns twice the risk-adjusted return of plain reversal. https://www.efmaefm.org/0EFMSYMPOSIUM/2012/papers/017_update.pdf (abstract)
- Hameed and Mian 2015: reversal inside industries, stronger with order imbalance; search result only. https://ideas.repec.org/a/cup/jfinqa/v50y2015i1-2p89-117_00.html (snippet)
- Andrade, Chang and Seasholes 2008: an imbalance in one stock pushes correlated stocks; search result only. https://econpapers.repec.org/RePEc:eee:jfinec:v:88:y:2008:i:2:p:406-423 (snippet)
- Heston, Korajczyk and Sadka: intraday stock reversal comes from imbalances lasting under an hour and bid-ask bounce. https://arxiv.org/pdf/1005.3535 (abstract)
- Medo, Yeung and Zhang: effective size M/(1+(M-1)C) for mean-variance and Kelly portfolios; underrating the correlation hurts far more than overrating it. https://arxiv.org/pdf/0805.3397 (full)
- Polakow and Gebbie: separate bets are not independent bets; 41 stocks give a breadth of about 3. https://arxiv.org/pdf/physics/0601166 (full)
- Frey and McNeil: beta, probit-normal and logit-normal mixtures with the same two moments differ only near the 99th percentile. https://www.wu.ac.at/fileadmin/wu/d/i/statmath/Publications/Publications_Frey/Journal_Papers/frey-mcneil-JoR.pdf (full)
- Pinera-Esquivel: moment, likelihood and Bayesian estimates of default correlation in the one-factor model. https://arxiv.org/pdf/2401.11346 (abstract)
- Mallela and Leonelli: thirteen coins, daily; joint crashes are linked far more tightly than joint rallies. https://arxiv.org/pdf/2606.16840 (abstract)
- Baker and McHale 2013: shrink the Kelly bet when the win chance is estimated. https://ideas.repec.org/a/inm/ordeca/v10y2013i3p189-199.html (abstract)
- MacLean, Thorp and Ziemba: growth falls to zero at twice Kelly; errors in means matter most. https://www.stat.berkeley.edu/~aldous/157/Papers/Good_Bad_Kelly.pdf (full)
- Busseti, Ryu and Boyd: Kelly with a bound on drawdown risk. https://arxiv.org/pdf/1603.06183 (abstract)
- Uhrin et al.: tests on three sports; an adaptive fractional Kelly does well across settings. https://arxiv.org/pdf/2107.08827 (abstract)
- Whitrow 2007: algorithms for many simultaneous bets. https://ideas.repec.org/a/bla/jorssc/v56y2007i5p607-623.html (abstract)
- Tepelyan and Lam: simultaneous binary Kelly bets; the fast method is for independent bets. https://arxiv.org/pdf/2604.24723 (abstract)
- Long: independent simultaneous bets keep nearly their single Kelly size when the edge is small. https://arxiv.org/pdf/2603.26620 (abstract)
- Medo, Pis'mak and Zhang: when the win chance is inferred from past results the Kelly strategy may be inapplicable. https://arxiv.org/pdf/0803.1364 (abstract)
- Lindon 2026: confidence sequences that stay valid at every look with clustered outcomes; the cluster count is the sample size. https://arxiv.org/pdf/2610.25613 (abstract)
- Bailey and Lopez de Prado: stop-outs, drawdown and serial correlation; skilled managers are often stopped out by luck. https://ideas.repec.org/a/rsk/journ4/2435335.html (abstract)
- Watorek et al.: coin activity bursts every 15 minutes and at US data releases. https://arxiv.org/pdf/2306.17095 (abstract)
- Repos: T-28, T-844, T-965, T-967, T-978, T-983, T-1028, T-1031 to T-1036, T-1046, T-1054, T-1056, T-1130, T-1135, T-1139 to T-1143, T-1165, T-1182 and T-1187 in the registry; the T-1036 job's stored output; the livejudge, coingap, streakbooks, samepayoff and openhead notes; the coin-pattern study of 2026-12-28; the archive's Coinbase one-minute bundles and its boundary-minute bundle for 2025 and 2026.
