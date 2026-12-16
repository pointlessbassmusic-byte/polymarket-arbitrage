# Season-long sports futures and award contracts: where a deep market prices the same count, and where capital lock bends the price (literature, venue and data survey)

- **Authors / kind:** survey of two peer-reviewed papers (Page and Clemen 2013, Economic Journal; Woodland and Woodland 2015, IJSF, abstract only), two 2026 arXiv preprints (Le; Maresca, abstract only), venue documentation (Kalshi APY, Polymarket holding rewards), live public reads of the Kalshi API and the Polymarket US gateway on 2026-12-16, the FanGraphs playoff-odds method and its own track-record post, The Odds API docs, and practitioner pieces (The F5, TheLines). Repo results: CLAUDE.md "What resolved data says about edges", EDGE_VERDICT, A30-web-sweep-sportsline.md.
- **Links:** https://people.duke.edu/~clemen/bio/Published%20Papers/45.PredictionMarkets-Page&Clemen-EJ-2013.pdf · https://arxiv.org/html/2602.19520v2 · https://help.kalshi.com/en/articles/13823847-apy-on-kalshi · https://gateway.polymarket.us/v1/events?seriesId=4 · https://blogs.fangraphs.com/a-fangraphs-playoff-odds-performance-update
- **Coverage confidence:** 0.52 (12 of 23 cited sources opened in full; 2 at abstract level; 6 from search snippets; 3 not opened because the site refused: an older Kalshi APY page (404), the Action Network futures-hold guide (403), an MLB.com odds comparison (406)).
- **Date researched:** 2026-12-16. **How much was read:** the full text of Page and Clemen (model, Table 2, section 5 economic analysis); about 100k of 128k characters of Le v2 (domain by horizon slopes); the Kalshi APY page; the Polymarket holding-rewards page; both FanGraphs pages; The F5 straw-poll piece; TheLines futures-hold guide; The Odds API guide and sports list. Public reads: Kalshi /series?category=Sports and /events for seven series (then rate-limited with 429, not retried), and the Polymarket US NBA event list plus five bbo reads. Abstracts only for Maresca and Woodland and Woodland.
- **Selected because:** the lane asks whether long-dated sports contracts carry the Fed property (a deep market pricing the identical event against a thin crowd). The answer from today's reads is split. Headline championship futures are deep and identical on both US venues. The derivative futures (win totals, X+ wins, awards) are thin, and some of them are sums of games that deep game markets already price.

## What it says

- **Time discounting biases long markets toward 0.50 (Page and Clemen 2013).** Traders who earn no interest on locked funds abstain, and favourite buyers abstain most because they lock more. On 1,787 Intrade markets (1,064 of them sports) and 512,612 prices, the calibration curvature grows with time to expiry, clustered by competition. Prices observed more than 100 days out show the stronger bias. An out-of-sample "buy above 0.50, sell below" rule returned 9.55% undiscounted, 2.47% for the S-curve rule at a 10% discount rate, and nothing at 15% to 25%. The authors say interest at the bank rate is not enough: Intrade paid it above $20,000 and the bias stayed.
- **The same horizon compression shows on Kalshi sports (Le 2026).** On 353M trades in 429k Kalshi and Polymarket contracts to 2025-12-31, the Kalshi Sports calibration slope is near 1 through 48 hours, 1.24 at one week to one month, and 1.74 beyond one month. A slope above 1 means prices are compressed toward 50%. No fee-net trading test. Mean fee exposure on sports is about 1.33 cents per contract.
- **Interest on positions should remove most of it (Maresca 2026, abstract).** In an LLM-agent simulation, paying interest removes about 83% of the horizon effect. That is a simulation, not market data.
- **Kalshi pays interest on open positions.** 3.50% APY, variable, accrued daily on cash plus positions at last traded price, paid monthly, US users. International Polymarket pays a 3.25% holding reward on 18 listed events, none of them sports. The page is silent on Polymarket US.
- **Headline futures are deep and the two US venues match.** Kalshi KXSB-27 has 32 markets and 319.2M contracts traded; KXNBA-27 has 30 markets and 80.9M. The sum of YES asks on both is 1.20. Polymarket US 2027 NBA Champion quotes San Antonio 0.25/0.26 with 19.3M shares traded and open interest 463,971, the same quote as Kalshi. Boston is 0.09/0.10 on both.
- **Derivative futures are thin.** Polymarket US lists 166 active NBA events, including MVP, DPOY, ROY, seeds, win totals and 30+/40+/50+/60+ wins. A win-total market read 0.50/0.99 with open interest 222.61. A 50+ wins market read 0.66/0.97 with open interest 70.06. The MVP favourite read 0.70/0.71 with open interest 136,702.
- **Kalshi lists a wide season-long catalogue.** Of 4,453 sports series, 589 have champion, award, win or division titles. Only 37 of them carry maker fees (the headline ones: KXSB, KXNBA, KXMLB, KXNHL, KXNFLMVP, KXNBAMVP, KXHEISMAN, KXNCAAF). Win ladders and exact wins markets (KXMLBWINS-*, KXNFLWINS-*, KXNFLEXACTWINS*) and MLB awards carry taker fees only. Settled history starts with the 2025 season.
- **Sportsbook futures hold is high and uneven.** TheLines computes a 4-team division market at overround 8.94 (DraftKings) and 9.42 (FanDuel), and a 38-player passing-leader market at 27.87, against 4.76 for a -110 side. The exchange's 30-team overround on asks is lower. The Odds API carries champion outrights for six leagues and the golf majors, history at 10 credits per region per market, and no win totals or awards.
- **Win totals have a thin academic record.** Woodland and Woodland (abstract) report the NBA season-wins market slightly more efficient than the NFL's, with profitable over and under rules, and bettors overweighting last season. A column counts 85 of 205 NFL double-digit win totals going over since 1990 (snippet).
- **Projection systems publish their own record.** FanGraphs simulates each season 10,000 times nightly from Steamer/ZiPS projections. Its 2014-24 Brier is 0.170 in March/April, 0.100 in August and 0.074 in September/October; aggregate 0.118 vs 0.123 for season-to-date and 0.138 for coin flips. No market comparison. FiveThirtyEight's Elo archives are frozen (snippet).
- **Award voters can be sampled.** ESPN polls about 100 likely NBA award voters. The early-poll leader won 1 of 5 seasons; the final poll picked the MVP and runner-up in each of 5; the winner was never below third at mid-season (The F5). A former Sports Reference employee reports an older MVP model picked 32 of 44 winners (snippet).
- **Kalshi also lists a deep NBA win ladder (verifier read, 2026-12-16).** KXNBAWINS-27 has one event per team with 5-win strikes (e.g. Memphis 30+ 0.95/0.99 with open interest 12,912; 40+ 0.74/0.79, OI 11,627; 45+ 0.49/0.56, OI 12,135). The Polymarket US Memphis win-total market ("at least 29 wins") read 0.50/0.99 with open interest 222.61 at the same time. So the thin Polymarket US thresholds have a same-event reference on Kalshi that is far deeper; no sportsbook feed is needed.
- **Kalshi data hazards found by the verifier.** (1) Settled NFL ladders exist in two versions: KXNFLWINS-DET-25 has every strike, including "Over 2.5 wins", settled NO, while KXNFLWINS-DET-25B carries the real results (Over 8.5 YES, Over 9.5 NO); a test must drop superseded events whose strike results are not monotone. (2) Each ladder strike closes when it is mathematically decided (DET-25B strikes closed from 2025-09-18 to 2026-01-05), and eliminated teams in KXSB-27 are already finalized, so the active set and the holding period both change through the season. (3) Settled events have moved to /historical/markets.
- **ForecastEx dropped sports** (snippet, InGame): last sports trade Feb 13, sports tab gone by May 2026. It is not a venue for this lane.

## Evidence quality

**Rating: mixed.** Page and Clemen is rigorous and directly about horizon and sport markets, but it is Intrade data from before 2011. Le is large and recent but stops at 2025-12-31, two months after Kalshi began paying interest, and has no fee-net trade. The venue facts are primary and read today. Everything on win totals, award polls and futures hold is a single abstract, a column or a guide. No source tests a US exchange's season-long futures against any reference. Settled exchange history covers two seasons per league, so most tests below are underpowered until forward data accrues.

## What Mandel adopts

- `win-ladder-vs-remaining-game-lines`: the win ladder against a game-line composition of the remaining schedule from the venue's own deep game markets. This is the Fed property in composite form, and it is testable now.
- `pmus-win-threshold-maker-at-book-total`: rest a maker quote on the thin Polymarket US win thresholds. Verifier fix (renamed `pmus-win-threshold-maker-at-kalshi-ladder`): the reference is Kalshi's deep KXNBAWINS ladder for the identical count (interpolated to the Polymarket US line), not a de-vigged sportsbook win total, which has no archive.
- `sports-award-locked-ballot-favourite`: buy the award favourite after ballots lock at season end. Sports analogue of T-771 with locked ballots and APY as the variation. Verifier fix: renamed `sports-award-ballot-window-favourite`; entry at a fixed season end + 7 days, because ballot lock is not observable on the first weekday after the season.
- `sports-futures-horizon-compression-oos`: the calibration slope of Kalshi sports futures after 2025-12-31, the window after interest began (long-horizon time-to-expiry compression). Sports analogue of T-800.
- `pmus-futures-follow-kalshi-maker`: the Polymarket-follows-Kalshi maker on futures. Verifier: dropped as a duplicate of T-792's mechanism; add futures to T-792's recorder instead.
- `book-outrights-vs-exchange-champion-futures`: de-vigged multi-book outrights against the exchange. Kept only to close the question; the soccer non-member predicts a fail. Verifier: dropped (soccer consensus non-member, deep headline futures, paid key).
- `champion-futures-vs-series-path`: the champion price against the series path built from series markets during playoffs. Verifier: dropped (needs an in-house series model, four playoff runs).
- `futures-tick-floor-longshot-no`: NO on 1c-floor teams in 30-team futures, a test of capital cost rather than belief. Verifier: dropped (carry trade already not_supported as T-378 on Kalshi).
- `fangraphs-odds-vs-kalshi-mlb-postseason`: FanGraphs playoff odds against Kalshi division and playoff markets in August and September. Verifier: dropped (public model read by the crowd, like the Cleveland Fed nowcast non-member; archive terms unconfirmed).
- `nba-mvp-straw-poll-release-drift`: price drift after each straw poll of the actual award voters. Verifier: dropped (about two releases a season; folded into the award test as a covariate).
- `pmus-win-threshold-ladder-monotonicity`: executable violations across Polymarket US 30+/40+/50+/60+ wins books. Verifier fix: the executable box is YES on the lower threshold plus NO on the higher one (payoff at least 1 in every state); the first draft paired YES-high with NO-low, which pays 0 when the count lands between the strikes.

## What Mandel holds loosely or rejects

- "Futures are where the soft money is." Today's reads say headline championship futures are deep (hundreds of millions of contracts) and quoted identically on Kalshi and Polymarket US. The thin crowd is in win totals, thresholds and awards, not in champions.
- Sportsbook futures as a reference. Their hold is large and shaded; the exchange is cheaper to trade and may be the sharper side. The consensus pattern already failed on soccer.
- Public projection systems (FanGraphs, BPI, KenPom, Torvik) as leading references. They are read by the same crowd; the in-house Elo failed; the FanGraphs record has no market comparison. Low priors.
- Torvik and KenPom title-odds comparisons found only in betting media (snippet). No candidate on NCAA tournament futures is registered.
- The 2026-12-15 candidate `interest-on-positions-shrinks-flb` (politics) is not repeated for sports: Kalshi and Polymarket US quote the same price on the same champion today, so a venue-carry gap is not visible.
- Maresca's 83% is a simulation with LLM traders. It sets a direction, not a size.
- Win-total "public loves overs" columns are not evidence.

## Design implications

- Measure horizons from the scheduled close_time, never from when a team was eliminated or an award announced.
- Charge carry on every hold-to-settlement test: DTB3 on capital minus Kalshi's 3.50% APY on positions. A long-dated edge smaller than the carry is not an edge.
- Use the venues' own game markets as the reference where the futures event is a sum of games. That is the only reference here that prices components of the identical event and is deeper than the crowd on the aggregate.
- Cluster by event and by season. With two settled seasons per league, label any result "underpowered" until forward data adds seasons.
- Fees: Kalshi taker 0.07*p*(1-p); maker 0.0175*p*(1-p) only on the 37 maker-fee series; Polymarket US taker 0.0695*p*(1-p) for API, maker 0.
- Strict fills only (tape print-through) for every maker leg. On books with 0.30 to 0.49 spreads, a fill is more likely to be adverse selection than queue luck.
- Kalshi rate-limits bursts. A recorder should poll slowly and never retry past a 429.

## Sources used

- Page, L. and Clemen, R. T. (2013). Do prediction markets produce well-calibrated probability forecasts? Economic Journal 123(568). https://people.duke.edu/~clemen/bio/Published%20Papers/45.PredictionMarkets-Page&Clemen-EJ-2013.pdf (full)
- Le, N. A. (2026). Decomposing Crowd Wisdom: Domain-Specific Calibration Dynamics in Prediction Markets. arXiv:2602.19520v2. https://arxiv.org/html/2602.19520v2 (full, about 100k of 128k characters)
- Maresca, C. (2026). Can Interest-Bearing Positions Solve the Long-Horizon Problem in Prediction Markets? arXiv:2602.21091. https://arxiv.org/abs/2602.21091 (abstract)
- Kalshi, APY on Kalshi. https://help.kalshi.com/en/articles/13823847-apy-on-kalshi (full)
- Kalshi, Interest (APY) FAQ. https://help.kalshi.com/faq/interest-apy-on-kalshi (not opened, 404)
- Polymarket, Holding rewards. https://help.polymarket.com/en/articles/13364459-holding-rewards (full)
- Kalshi public API, sports series and events, read 2026-12-16. https://api.elections.kalshi.com/trade-api/v2/series?category=Sports (full; later reads 429, not retried)
- Polymarket US public gateway, NBA events and bbo, read 2026-12-16. https://gateway.polymarket.us/v1/events?seriesId=4 (full)
- Clemens, B. (2025). A FanGraphs Playoff Odds Performance Update. https://blogs.fangraphs.com/a-fangraphs-playoff-odds-performance-update (full)
- FanGraphs Library, Playoff Odds. https://library.fangraphs.com/features/playoff-odds (full)
- Phillips, O. (2025). The ESPN Bontemps straw poll. The F5. https://thef5.substack.com/p/the-espn-bontemps-straw-poll (full)
- Woodland, B. M. and Woodland, L. M. (2015). Testing Profitability in the NBA Season Wins Total Betting Market. IJSF 10(2). https://ideas.repec.org/a/jsf/intjsf/v10y2015i2p160-174.html (abstract)
- TheLines, Futures hold and vig. https://www.thelines.com/betting/guides/futures-hold-vig/ (full)
- Action Network, Calculate and remove hold from futures. https://www.actionnetwork.com/education/calculate-remove-hold-from-futures (not opened, 403)
- The Odds API v4 guide. https://the-odds-api.com/liveapi/guides/v4/ (full)
- The Odds API sports list. https://the-odds-api.com/sports-odds-data/sports-apis.html (full)
- MLB.com, World Series odds comparison 2026. https://www.mlb.com/news/assessing-teams-odds-of-winning-world-series-2026 (not opened, 406)
- Statitudes, Model behavior (MVP model). https://www.statitudes.com/p/model-behavior (snippet)
- InGame, ForecastEx sports contracts. https://www.ingame.com/forecastex-sports-contracts-dominate-sunday-volume/ (snippet)
- FiveThirtyEight NFL Elo archive. https://datahub.io/fivethirtyeight/nfl-elo (snippet)
- Action Network, double-digit NFL win totals. https://www.actionnetwork.com/nfl/history-of-betting-double-digit-nfl-win-totals-determining-the-value-on-the-overs-2 (snippet)
- McEwen, W. and Metz, N. E. (2016). Competitive Balance: Championship Futures Betting Markets. https://journals.sagepub.com/doi/10.1177/155862351601100105 (snippet)
- DKNetwork, Torvik rank vs title odds 2025. https://dknetwork.draftkings.com/?p=202663 (snippet)
- Repo: /home/user/pointless-repo/CLAUDE.md; docs/EDGE_VERDICT_2026-09-23.md; /home/user/polymarket-arbitrage/mandel/knowledge/adjacent/A30-web-sweep-sportsline.md; theories/registry.json (T-02, T-771, T-792, T-800, T-824, T-826).
