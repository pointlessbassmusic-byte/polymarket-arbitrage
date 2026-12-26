# Resting orders on sports favourites before the start: who sells into them, and whether the small favourite bias survives being filled (web sweep 13, lane prematchrest)

- **Authors / kind:** papers, venue rules and Mandel's own archive. Lead papers: Whelan (Betfair makers and takers); Burgi, Deng and Whelan (Kalshi); Lahvicka (tennis bias by player rank); Ottaviani and Sorensen (timing of bets); Hanyu and co-authors (late odds moves); Moskowitz (open to close to result); a PLOS ONE study of tennis retirements. Venue rules: Polymarket US and Kalshi tennis. Integrity reports: ITIA and IBIA.
- **Links:** https://mpra.ub.uni-muenchen.de/126351/1/MPRA_paper_126351.pdf · https://mpra.ub.uni-muenchen.de/47905/1/MPRA_paper_47905.pdf · https://docs.polymarket.us/faqs/sports-faqs.md · https://kalshi-public-docs.s3.amazonaws.com/contract_terms/TENNISMATCHWINNER.pdf · https://arxiv.org/pdf/2509.14645
- **Coverage confidence:** 0.54 (13 of 24 cited sources opened in full; 6 at abstract level, 3 as snippets, 2 not opened).
- **Date researched:** 2026-12-26. **How much was read:** the Lahvicka paper and the venue rule pages were read whole. The two long Whelan papers were opened in full and read for data, returns and maker sections. The CFTC filings and tennis-data.co.uk refused and were left alone, as did one Southampton paper on odds trends. The PDF of the tennis exchange paper did not download, so only its abstract was used. No venue price service was called. Some counts were made on Mandel's stored racket archive, described below.
- **Selected because:** SDT-029 found that favourites in small racket events win a little more than their price, but less than the cost of buying them. SDT-030 now rests at the bid. Its result depends on who sells into that bid.

## What it says

- **One month of the test sits under an older void rule.** On Polymarket US, an ITF or UTR match scheduled before 2026-11-22 paid $0.50 on a walkover. From that date it pays the last fair market price. SDT-030's history arm covers 2026-10-23 to 11-21, all under the old rule. Its development month starts on the day of the change. The desk's history pull keeps only matches that settled at 0 or 1, so walkovers are missing.
- **The missing walkovers are about half the size of the edge.** Own count on the archive, ITF and UTR days before 2026-10-23: 900 favourite orders at T-30 with a spread up to 5c, of which 25 were voided. They paid 20.2c less than the bid on average. That is about -0.56c a share if every order filled. In the sealed month 116 of 1,272 archived ITF and UTR matches (9.1%) settled at $0.50, against 73 of 1,170 before it. The gap is mostly UTR: 38 of 197 before the month and 79 of 294 inside it, against 35 of 973 and 37 of 978 for ITF. No price or winner from the sealed month was read, only the void share. Only 4 of the 25 voided orders were reached by the price before the start.
- **The new rule removes most of this cost.** The last fair price is set before the news was known or could be reasonably anticipated. A person who sells a favourite on withdrawal news gains little, because the match then pays the old price. Kalshi's tennis terms use a last fair price too. In the archive's December days table tennis voids still settled at $0.50 (25 of 25).
- **Table tennis is already moving before its listed start.** Own count, archive days outside the sealed month: the typical one-minute move of the mid (root mean square) is 0.3c to 2.3c from T-15 to T-2 in the three largest leagues. In the last minute before the start it is 5.5c to 6.6c, near the in-play level. Either the start clock is wrong and early starts are common, or the minute stamp runs late. The verifier's recount finds all of the extra loss in that last minute: in the largest league the fall on fell-to orders is 2.9c with a stop at the start, 1.9c at T-1, 2.0c at T-2 and 2.0c at T-10. Stopping at T-10 loses more than half of the fills and gains nothing over T-2. In ITF and UTR tennis the last minute shows 2.2c.
- **What a bad fill costs.** Same count, orders placed at T-30. If only orders the price fell to are filled, the last pre-start mid is under the order price by 1.8c (ITF and UTR, 442 of 1,564 orders) and 1.3c (tour, 98 of 487). In the largest table tennis league it is 3.0c with a stop at the start and 1.9c with a stop at T-10. If every order fills, the gain is about 0.4c to 0.9c in most groups, which is half the spread.
- **So the two cases sit about 2c apart.** The published fill bounds of Result 15 say the same. The queue decides.
- **Makers do better than takers on exchanges, by a little.** On Betfair soccer before kick-off, takers returned -2.5% and makers +0.6% over 902,568 bets. The maker figure was close to zero and not significant by price group. The last price before kick-off was unbiased over 200,622 matches. On Kalshi, over all topics, makers who bought at 50c and over earned 2.6% before commission and 1.9% after. Takers there hold only about 50% to 53% of buys at 11c to 50c; the 56.5% share is for contracts of 10c or less. On Polymarket sports, buyers at 90c and over lost 0.23% (interval -0.29% to -0.17%) when every market counts the same.
- **The tennis bias sits with obscure players.** Lahvicka used 44,871 matches. The bias was close to zero in ordinary matches between ranked players and strong when both were outside the top 50. His coefficients add about 1.0c at a 70c favourite and 2.0c at 80c. Abinzano and co-authors report the same pattern on tennis exchanges, so bookmakers are not the main cause. Neither study covers ITF events. A search summary of an Aalto master's thesis says Betfair closing odds on about 7,555 men's matches from 2010 to 2013 passed its efficiency tests; the page refused us, so this is held loosely.
- **Late money: the papers disagree.** The question is whether late informed bets are finished when the match starts. Ottaviani and Sorensen show why small informed bettors wait in parimutuel pools. In Japanese racing, horses whose odds fell in the last five minutes returned more than others at the same final odds. In US team sports Moskowitz finds that moves from open to close are reversed by the result. On a book with firm prices there is less reason to wait. The repo's best MLB wallets traded a median 9.2 hours before the start.
- **Retirement is common in small events.** According to PubMed, one study of 584,806 men's and 267,380 women's lower-tier matches ([DOI](https://doi.org/10.1371/journal.pone.0304638)) finds a retirement in 3.44% of ITF men's and 2.73% of ITF women's matches. Recorded walkovers were 0.39% and 0.46%. The venue's void share is far higher. A change of opponent or a long postponement may explain part of the gap; we did not check. After the first serve both venues pay the official winner, so a hurt favourite costs the whole stake.
- **Fixing alerts cluster low.** ITIA received 22 match alerts in Q3 2026, 13 of them at men's 15K events. IBIA reported 3 table tennis alerts in Q2 2026, all outside ITTF events. If a favourite is going to lose on purpose, the likely early seller sells into a bid like ours.

## Evidence quality

**Rating: mixed.** The venue rules are primary documents and clear. The maker and taker figures come from large samples, but from soccer and from all Kalshi topics together. The tennis bias is well documented for the main tours at bookmakers and thin below them. Nothing we opened measures passive fills in tennis before a match. The archive counts are development figures from a sample of days, with orders at T-30 and not T-90.

## What Mandel adopts

- **rest-favourite-half-dollar-void-cost:** put the voided matches back and measure what they cost. First, because it corrects arm 1.
- **rest-order-stop-two-minutes-early-table-tennis:** end the order and the closing mid at T-2 minutes. The first draft said T-10; the recount shows T-2 keeps the gain and most of the fills.
- **last-mid-bias-by-pre-start-price-move:** is the closing mid fair on the matches that fill? A miss does not prove it is fair, so the interval is carried into the sum SDT-030 uses.
- **taker-side-share-into-tennis-favourite-bids:** who sells into the bid, from Kalshi's public taker side.
- **skip-rest-when-intl-mid-below-pmus-mid:** a skip rule from a second book. Needs paired prices first.
- **rest-window-hours-before-start-fill-loss:** is an early resting window safer than a late one? Two windows of equal length.
- **skip-favourite-with-recent-retirement:** a skip rule from recent physical trouble. Low prior.

## What Mandel holds loosely or rejects

- Dropped in review: the noise budget as a theory. It is arithmetic and is kept as a design note below.
- Dropped in review: skip one-cent spreads. Only 18 of 314 fell-to ITF and UTR orders in the archive had a wider spread, and they did worse (-2.1c against -1.5c), against the claim. The sample it needs is out of reach.
- Dropped in review: favourite bias in ITF and UTR against the main tour. At its own sample size a true 1c gap would pass about one time in four. SDT-030 prints the tours as shown rows.
- Dropped in review: team-sport favourites at the closing mid. It asked for 4,000 favourites from 3,441 NFL, NBA and NHL games, and the sources point against it.
- Rejected: a copy of SDT-030 on another tour or hour. It is running and has its own bars.
- Rejected: resting on tennis favourites in play. T-996 failed.
- Rejected: following or fading pre-start drift as a trade. SDT-015 failed in team sports and SDT-020 records table tennis.
- Rejected: a touch maker in tennis for the spread alone. Result 15 measured nothing there (-0.35c, -0.05c and +0.11c at its three deadlines, all spanning zero).
- Rejected: buying after withdrawal news. The last fair price rule pays the price from before the news.
- Held loosely: Lahvicka's 1c to 2c. They are bookmaker odds from 2002 to 2013 with a margin removed in a simple way.
- Held loosely: the jump in the last table tennis minute. A late minute stamp could cause part of it.
- Held loosely: late odds falls as informed money. That study is on pools, where nobody can fix a price.
- A table tennis pass stays suspect because of match-fixing risk. Tennis and table tennis stay on paper by the user's choice.

## Design implications

**1. Order of work.** Let SDT-030 read its history arm as registered. Then add the voids and give both figures. Do not edit the registered bars. The forward arm started after the rule change and takes void values as paid, so it does not have this gap.

**2. The two-part measure needs one check.** C on fills plus B on all matches is right only if B is the same on matches whose price fell. The slope test decides that. With about 900 fallen and 2,800 other matches, the group gap has an error of 1.65c. The slope uses every match and is stronger.

**3. How many fills.** One match result has 43c of noise.

| Edge a share | Results needed for t = 2 | For 80% power, one-sided 5% |
|---|---|---|
| 1.0c | 7,396 | 11,432 |
| 1.5c | 3,287 | 5,081 |
| 2.0c | 1,849 | 2,858 |
| 3.0c | 822 | 1,270 |

- The move to the closing mid has a spread of about 4c on fallen orders in tennis. 99 fills show a 1c effect and 396 show 0.5c, at 80% power.
- At 200 fills the C part has an error near 0.3c. The B part has 0.8c with 3,000 stored matches. The sum has about 0.85c. The settled return on 200 fills alone has 3.0c.
- So 200 fills are enough. The stored matches are the limit. With 0.85c of error the sum must reach about 1.7c to pass. A true edge of 1c would mostly end as not proven.
- To see 1.5c at 80% power the total error must be 0.6c. That takes about 6,700 stored matches and 200 fills, by our arithmetic.

**4. Stop time.** Use T-2 minutes in table tennis for order and closing mid. In tennis no stop helped in the archive: the fall on fell-to ITF and UTR orders was 1.5c at the start and 1.8c at T-2 (314 and 255 orders, a fill needing a spread of 1c to 5c, so fewer than in the first count). Polymarket US offers an expiry at a chosen time. Its Start of game expiry relies on the same listed start.

**5. Skip rules.** Use only what is known at placement: gap to a second book, spread, recent retirement. Test each as a gap between flagged and other orders. Never pick a rule from the orders that filled badly.

**6. One family.** The two spread and reference skip rules, the window test and the stop test use the same orders. They share one Holm correction if run on the same matches. (The spread rule has since been dropped.)

## Sources used

- Whelan (2025), Agreeing to Disagree: Betfair soccer 2022-24; 902,568 pre-kick-off match bets, takers -2.5%, makers +0.6%; last pre-match price unbiased on 200,622 matches: https://mpra.ub.uni-muenchen.de/126351/1/MPRA_paper_126351.pdf (full)
- Burgi, Deng and Whelan, Makers and Takers (Kalshi): makers buying at 50c and over earn 2.6% before and 1.9% after commission; takers buy 56.5% of 1c-10c contracts: https://mpra.ub.uni-muenchen.de/126350/1/MPRA_paper_126350.pdf (full)
- Lahvicka (2013): 44,871 tennis matches at Bet365 latest odds; bias concentrated in matches with both players outside the top 50, later rounds and high-profile events: https://mpra.ub.uni-muenchen.de/47905/1/MPRA_paper_47905.pdf (full)
- Abinzano, Muga and Santamaria (2016): same pattern on tennis betting exchanges, without bookmakers: https://academica-e.unavarra.es/handle/2454/18748 (abstract)
- Ottaviani and Sorensen, The Timing of Bets: small informed bettors wait until the last minute in parimutuel markets: https://www.economics.ku.dk/research/workingpapers/centerpapers/fru-wp/archive/2004_12.pdf (abstract)
- Hanyu, Ishii, Otani and Teramoto (2026): horses whose odds fall in the last five minutes return more than horses with the same final odds (parimutuel): https://arxiv.org/pdf/2509.14645 (abstract)
- Moskowitz, Asset Pricing and Sports Betting: open-to-close momentum moves are reversed by the result; too small to beat costs: https://conference.nber.org/conf_papers/f92072/f92072.pdf (abstract)
- Ramirez, Reade and Singleton (IJF 2023): pre-match Wikipedia views predict tennis bookmaker mispricing on over 10,000 singles matches: https://dspace.stir.ac.uk/retrieve/757c6612-a3eb-4776-bb85-efd91cc0ffaf/1-s2.0-S0169207022001091-main.pdf (abstract)
- Cardozo and Rivero-Wildemauwe: Polymarket favourite-longshot bias, absent in Sports: https://arxiv.org/pdf/2609.12878 (abstract)
- Linnainmaa (JF 2010): limit orders are price-contingent and suffer adverse selection, which alone creates bad measured returns: https://ideas.repec.org/a/bla/jfinan/v65y2010i4p1473-1506.html (snippet)
- Retirements in second- and third-tier tennis (PLOS ONE 2024, PMC11146734): retirement in 3.44% of ITF men's and 2.73% of ITF women's matches; walkovers 0.39% and 0.46%: https://doi.org/10.1371/journal.pone.0304638 (full)
- JSSM table: retired matches 1.61% ATP World Tour, 2.60% Challengers, 3.59% Futures: https://www.jssm.org/tablejssm-11-270.xml/table002.xml (full)
- Polymarket US: a walkover settles at the last fair market price, set before the news was known or reasonably anticipated; later trades stand: https://docs.polymarket.us/learn/markets/last-fair-market-price.md (full)
- Polymarket US sports FAQ: ITF and UTR matches scheduled before 2026-11-22 settle a walkover at $0.50, from that date at last fair market price; retirement after the first serve settles on the official winner: https://docs.polymarket.us/faqs/sports-faqs.md (full)
- Polymarket US: order expiry choices include Start of game; price-time priority; partial fills: https://docs.polymarket.us/learn/trading/basics/order-types.md (full)
- Polymarket US: good till date expiry at a chosen time; one instrument per market, so buying the underdog is selling the favourite: https://docs.polymarket.us/concepts/orders.md (full)
- Polymarket US price history: custom one-minute windows up to 24 hours; prices derive from best ask and one minus best bid: https://docs.polymarket.us/api-reference/price-history/get-price-history.md (full)
- Kalshi TENNISMATCHWINNER: no point played settles at the last fair price; retirement after one point settles on the recorded winner: https://kalshi-public-docs.s3.amazonaws.com/contract_terms/TENNISMATCHWINNER.pdf (full)
- Robinhood tennis market text: a walkover settles both sides at $0.50: https://robinhood.com/us/en/prediction-markets/tennis/events/atkinson-vs-rye-dec-08-2026/ (snippet)
- ITIA Q3 2026: 22 match alerts, 13 of them at M15 events: https://itia.tennis/news/itia-news/q3-2026-update/ (full)
- IBIA Q2 2026: 76 alerts, 9 tennis, 3 table tennis, the table tennis ones all outside ITTF events: https://ibia.bet/media/documents/IBIA_Q2_Report_2026_236x420mm_v4_2.pdf (full)
- Study of odds trends in 6,058 exchange markets (over-reaction); refused, not used: https://eprints.soton.ac.uk/421405/1/1_s2.0_S0377221718305575_main.pdf (not opened)
- tennis-data.co.uk notes on closing odds columns; refused: http://www.tennis-data.co.uk/notes.txt (not opened)
- Aalto master's thesis on Betfair tennis closing odds, about 7,555 men's matches 2010-2013, efficiency not rejected; the page refused, search summary only: https://epub.lib.aalto.fi/en/ethesis/id/13771 (snippet)
