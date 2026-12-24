# Judging and sizing a live test while it runs (web sweep, livejudge lane)

- **Authors / kind:** survey of market microstructure, sequential statistics and stop-rule papers, plus the live desk's own records. Lead papers: Waudby-Smith and co-authors (confidence sequences); Bartlett and O'Hara (Kalshi makers); Miller and Sanjurjo (streaks); Shin, Ramdas and Rinaldo (bias under adaptive choice); Grossman and Zhou (drawdown floors).
- **Links:** https://arxiv.org/pdf/2103.06476 · https://conference.nber.org/conf_papers/f243677.pdf · https://arxiv.org/pdf/1902.01265 · https://arxiv.org/pdf/1905.11397 · https://ideas.repec.org/a/bla/mathfi/v3y1993i3p241-276.html
- **Coverage confidence:** 0.81 (22 of 27 cited sources opened in full; 4 at abstract level, 1 from a search result). Four of the full ones are files in our own repositories.
- **Date researched:** 2026-12-24. **How much was read:** papers were downloaded as full text, but only the abstract and the sections used here were read. Web pages were read through a page-reading tool. The full texts of Kaminski and Lo and of the surrogate index paper were refused and left alone. Glosten and Milgrom, Kyle, and Huang and Stoll were not opened; they are known here only through Bartlett and O'Hara. No statistic was computed on stored market data. No markout of the T-967 arm was computed.
- **Selected because:** the live coin test shows a profit and a negative markout at the same time, a rule that sizes bets from past wins has been merged (the export read here still ran the older code, with no order sized by it), and the loss stop moves further away as the gain grows.

## What it says

- **The two headline numbers do not cover the same bets.** The profit of about 47 dollars counts from the fresh start of 2026-12-23. The markout of -1.97c counts all 958 fills ever, on every market the bot has traded. Over those same 958 fills the profit was 24.93 dollars. The registered arm made 40.13 on 83 fills and the other arms lost 15.20 together. So the profit is mostly 83 larger bets, and the markout is mostly many small bets in other arms.
- **A gap that size can be luck.** On the same fills, 24.93 dollars over 834 contracts is about +3.0c a contract, against -2.0c of markout. If the registered arm's 83 bets are taken as about 6 contracts each, the 958 fills carry the weight of roughly 220 equal bets. A coin flip has a spread of 50c, so the error on the gap is about 3.4c before counting that coins move together. This is rough arithmetic, not a test. The live bet size changed during the run, so the real figure needs the full fill table.
- **Markout is the quieter witness.** The export's per-fill standard error (0.50c on 958 fills) implies an effective spread near 15c a fill, against about 50c for settlement. To find a 2c edge at t 2 with 80% power takes about 480 fills by markout and about 5,000 by settlement. At 1c it is about 1,900 and 20,000. The checker adds that this flatters settlement: 15c already counts coins moving together and 50c does not. The coin study's own error (1.8 points at 95% on 9,213 bets) is about three times the independent variance, so settlement may need nearer 15,000 fills for a 2c edge.
- **Settlement is the honest target.** Markout is only as good as the mid. If the mid is still moving after 60 seconds, the short mark is biased. Conrad and Wahal show maker gains in stocks shrinking as the mark moves out. Over 2010 to 2015 the risk-adjusted gain is zero or negative by 15 to 20 seconds. The short mark is a surrogate outcome, and it needs proof that nothing passes it by.
- **We found no published short-mark study of Kalshi makers.** Bartlett and O'Hara hold makers to settlement: +0.82c a contract on broad markets, +1.91c on single names, before fees. They say their hourly candles are too coarse for short marks. Buergi, Deng and Whelan report an average return after fees of -11.99% for makers and -31.46% for takers. Bartlett and O'Hara explain the opposite signs by weighting: a percent average gives cheap contracts far more pull than cents per contract does. Weights matter for us too.
- **Settlement pushing is a five-minute problem.** Dai, Jia and Yu find sharp distortion at settlement on five-minute contracts and much less at fifteen minutes. That is on Polymarket.
- **Looking often breaks a fixed test.** Johari and co-authors say false alarms can rise fivefold. In a synthetic check today, looking at every fill from 20 to 150 gave a false t of 2.0 in 14.6% of runs, against 2.7% for one look.
- **A confidence sequence fixes that and costs data.** It holds at every look at once. Spotify's pages put the cost at 2 to 3 times the fixed sample for always-valid tests, and 1 to 5 percent for a planned group-sequential test. In today's check the sequence needed 3.04 standard errors at 150 fills. Its power there was 54% where the fixed test had 80%.
- **Size chosen from past wins is fair but noisy.** The multiplier is set before the bet, so it adds no profit to fair bets. It does add spread. Per-contract and per-bet means then answer different questions.
- **Bias from adaptive allocation goes both ways.** Nie and co-authors prove that adaptively collected samples have means that are too low. Shin and co-authors add that choosing the best-looking arm, or stopping on a good run, makes them too high. A list of winning coins has the second problem.
- **Streak selection bias is real.** Miller and Sanjurjo prove that the share of wins right after wins, averaged over short runs, is below the true rate. For three fair flips it is 5/12. The old hot-hand result reversed once this was fixed. Our 9,213-bet study pooled the bets, so this bias should not explain its answer.
- **A stop does not make money from fair bets.** By optional stopping, the mean result is the edge times the contracts placed. A trailing stop places fewer contracts. It saves money when the edge is negative and costs money when it is positive. Leung and Zhang report that Glynn and Iglehart found it best never to use one when drift is positive.
- **What a rising floor does protect is the gain itself.** Grossman and Zhou hold risk in proportion to the distance above a floor set at a share of the peak. Nielsen describes the price: lost opportunity, and a dead zone near the floor.
- **The distance to the stop has grown for two reasons.** The registration halts T-967 for good at 50 dollars of total realised loss. The operator's fresh start left out about 22 dollars already lost, so the floor sits about 72 below the true start. The gain since then adds about 47, so the sleeve could lose about 97 from its present point.

## Evidence quality

**Rating: mixed.** The statistics are proved. The stop theory is proved for smooth price models, not for binary bets. The Kalshi evidence is two careful papers without short marks. The live facts are one run of about two days. The synthetic checks use independent coin flips and normal noise. They size the designs and prove nothing about our edge.

## What Mandel adopts

- **mark60-unbiased-for-settlement-streak-bids:** the main question. Does the 60-second mark miss 2c or more of settlement? Public data.
- **live-profit-markout-gap-same-fill-reconciliation:** compare profit and markout on the same fills. Needs the full fill export.
- **win-rate-sized-fills-four-line-score:** the scoring rule for fills sized from past wins, and a replay of the exact live rule.
- **maker-mark-horizon-least-error-at-150-windows:** which mark to register next time.
- **t967-sealed-confidence-sequence-twin:** an anytime-valid read beside the registered one, sealed until 150 fills.
- **small-arm-harm-eprocess-before-dollar-stop:** an e-process style flag for the small arms, which can only stop.
- **ratcheted-floor-vs-fixed-stop-stored-windows:** the trailing stop simulation at three edges.
- **streak-bid-window-results-serial-dependence:** whether bad runs predict more bad runs, the only way a stop adds expected value.
- **same-window-coins-effective-bets:** how many bets nine coins really are.

## Checker's corrections (2026-12-24)

- **Dropped:** coin-win-table-permutation-null (arithmetic, not a hypothesis; its shuffled band is now a control in the four-line score) and shrunk-kelly-lower-bound-tighten-only (no bankroll defined, so half Kelly has no size; an arm sized to zero can never earn its way back).
- **The main question needs more data than first planned.** With the coin study's clustered error, 9,000 rows give an error near 0.9c, and a true zero would pass the 2c bound only about 40% of the time. About 16,000 rows are needed for 80%.
- **Marks taken from candle closes may be about 30 seconds off** (ledger notes on T-947). The mark must come from the trade tape, or T-981's clock check must run first.
- **T-947 leans against the main claim.** Its maker markout falls about 0.4c a minute between 5 and 15 minutes after the fill.
- **T-998 did not reject its stop.** Selling at half price cost 0.81c a share (t -1.9), short of its bar. T-990 did find that no exit beat holding.

## What Mandel holds loosely or rejects

- That 47 dollars of profit refutes the negative markout, or that the markout refutes the profit. They are different samples.
- That the negative markout is a verdict on T-967. It covers all arms and markets. The registered arm is read once, at 150 fills.
- Raising a size on a coin's win rate. The evidence does not support it, and a win rate without the price paid says nothing.
- Switching T-967 to settlement profit because it looks better. That is choosing the statistic after seeing the data.
- A trailing stop as a source of profit. It is a choice about risk.
- Published gains from stops in index futures as a guide here. They rest on persistence we have not measured.
- Any new fresh start. Each one adds a full loss allowance.

## Design implications

**1. The reading rule when profit and markout disagree.** Use the same fills and weights first. Then trust markout for the sign if candidate 1 passes, and settlement only with thousands of fills. If candidate 1 fails, report both and call the test undecided.

**2. The sealed twin.** Sum the 60-second markout by window. After t windows, with mean m and SD s, the band is m plus or minus s times sqrt(2(t r^2 + 1) / (t^2 r^2) x log(sqrt(t r^2 + 1) / alpha)), Theorem 2.2 of arXiv 2103.06476. Fix r before starting. Write the result to a sealed file. Open it with the 150-fill read. It can add doubt. It cannot make a fail into a pass.

**3. The floor.** If the operator wants to keep part of a gain, the floor should be 50 below the start plus half the best gain. In the synthetic check, starting 47 ahead with 1,000 more bets of six contracts, the mean changes were:

| Edge a contract | Fixed stop | Half of the peak kept | Peak less 50 |
|---|---|---|---|
| -1c | -44.8 | -34.0 | -14.5 |
| 0 | -0.8 | -0.4 | -0.4 |
| +1c | +56.0 | +47.9 | +22.9 |

Changes are in dollars. The tighter floor saves most when the edge is bad and costs most when it is good. The checker reran this and got the same figures within simulation error. It also found that keeping half the peak makes an end below the restart more likely, not less (45% against 37% at zero edge), because that floor still sits below the restart. It trims the worst losses; it does not lock in a gain. The size of the gain so far does not tell us which edge is true. Setting it is the operator's choice, and it may only be raised.

**4. Four lines for sized fills.** Every bet counted once; base size; actual size; the added part alone. A pass needs the first two. The third never passes anything by itself. The fourth can only argue for removing the multiplier. Always divide sums by sums. Amendment 1 of T-967 fixed one size an order, and the stake has already moved from 1.19 to 3.00 dollars during the run, so report results by stake as well.

**5. One request to the live desk.** Export every fill with arm, window, base size, multiplier, price, 60-second mid and result. Without it the second candidate cannot run in full. Correction by the checker: the telemetry branch's history, read across all its exports, still names 406 filled orders of the crypto sleeve (41 of them T-967's), so a first pass on the other arms can start from those with marks from the public tape. That is a partial sample, thinner in busy hours.

## Sources used

- https://arxiv.org/pdf/2103.06476 : Waudby-Smith, Arbour, Sinha, Kennedy, Ramdas: asymptotic confidence sequences; Theorem 2.2 gives the closed form, Section 2.4 the martingale version. Read: full.
- https://arxiv.org/pdf/1810.08240 : Howard, Ramdas, McAuliffe, Sekhon: time-uniform confidence sequences. Read: full.
- https://arxiv.org/pdf/2010.09686 : Waudby-Smith and Ramdas: bounded means by betting, no variance assumption. Read: full.
- https://arxiv.org/pdf/1512.04922 : Johari, Pekelis, Walsh: always valid inference; watching a fixed test can raise false alarms fivefold. Read: full.
- https://confidence.spotify.com/bootcamp/sample-size-calculation-iii/sequential-testing : Spotify: always-valid tests need about 2 to 3 times the fixed sample, group-sequential 1 to 5 percent more. Read: full.
- https://engineering.atspotify.com/2023/3/choosing-sequential-testing-framework-comparisons-and-discussions : Spotify: power of group-sequential against always-valid tests. Read: full.
- https://conference.nber.org/conf_papers/f243677.pdf : Bartlett and O'Hara: Kalshi makers held to settlement, +0.82c a contract on broad markets and +1.91c on single names before fees; short-horizon split not possible on hourly candles. Read: full.
- https://www.ifo.de/DocDL/cesifo1_wp12122.pdf : Buergi, Deng, Whelan: average contract return on Kalshi -11.99% for makers and -31.46% for takers. Read: full.
- https://conference.nber.org/conf_papers/f90128/f90128.pdf : Conrad and Wahal: realized spread by horizon; the maker's gain falls as the mark moves out. Read: full.
- https://skbi.smu.edu.sg/sites/skbi.smu.edu.sg/files/Research/Settlement%20Manipulation%20in%20Prediction%20Markets.pdf : Dai, Jia, Yu: settlement distortion sharp on five-minute contracts, much weaker at fifteen minutes (Polymarket). Read: full.
- https://www.nber.org/papers/26463 : Athey, Chetty, Imbens, Kang: surrogate index; 35% smaller standard errors in their job-training case. Read: snippet.
- https://arxiv.org/pdf/1708.01977 : Nie, Tian, Taylor, Zou: adaptively collected samples have downward biased means. Read: full.
- https://arxiv.org/pdf/1905.11397 : Shin, Ramdas, Rinaldo: optimistic sampling biases down; optimistic stopping and choosing bias up. Read: full.
- https://arxiv.org/pdf/1911.02768 : Hadad, Hirshberg, Zhan, Wager, Athey: confidence intervals under adaptive allocation. Read: full.
- https://arxiv.org/pdf/1902.01265 : Miller and Sanjurjo: streak selection bias. Read: full.
- https://ideas.repec.org/a/eee/finmar/v18y2014icp234-254.html : Kaminski and Lo: when stop-loss rules add or subtract value. Read: abstract.
- https://ideas.repec.org/a/bla/mathfi/v3y1993i3p241-276.html : Grossman and Zhou: exposure proportional to wealth above a fraction of its peak. Read: abstract.
- https://typeset.io/pdf/on-portfolio-optimization-under-drawdown-constraints-36ds75vqlb.pdf : Cvitanic and Karatzas: simpler proof and several assets. Read: full.
- https://arxiv.org/pdf/1311.2550 : Nielsen: Kelly growth with a stop; the cost of a stop is lost opportunity. Read: full.
- https://arxiv.org/pdf/1701.03960 : Leung and Zhang: trailing stops; reports that Glynn and Iglehart found no trailing stop optimal when drift is positive. Read: full.
- https://web.stanford.edu/~glynn/papers/1995/GI95a.html : Glynn and Iglehart: gain under a trailing stop. Read: abstract.
- https://ideas.repec.org/a/inm/ordeca/v10y2013i3p189-199.html : Baker and McHale: shrink the Kelly bet when the edge is estimated. Read: abstract.
- https://docs.kalshi.com/api-reference/market/get-market-candlesticks : Kalshi: one-minute candles with bid and ask, 5,000 periods a request. Read: full.
- repo:pointless-repo/docs/COIN_WIN_RATE_SIZING_2026-12-23.md (origin/main) : the rule and the 9,213-bet study. Read: full.
- repo:pointless-repo/telemetry/2026-12-24/sleeve_crypto15.txt (origin/telemetry) : live export: profit by arm and markout over all fills. Read: full.
- repo:pointless-repo/docs/FRESH_START_2026-12-23.md (origin/main) : how the loss limits were restarted. Read: full.
- repo:mandel/state/ledger.jsonl T-967 rows, amendments 1 to 4 : the registered read and its limits. Read: full.
