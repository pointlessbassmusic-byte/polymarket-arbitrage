# Esports match markets on Kalshi and Polymarket US: what they settle on, and whether a sharper public reference exists (web sweep 10, lane esports)

- **Authors / kind:** venue contract terms and live public reads (Kalshi, Polymarket US), one 2026 working paper on League of Legends against Polymarket (Guan and Tung), one CS:GO betting paper (Dagaev and Stoyan), one CS:GO map-choice paper (Petri et al.), vendor and integrity-body pages.
- **Links:** https://assets.kalshi.com/contract_terms/ESPORTSWIN.pdf · https://assets.kalshi.com/contract_terms/ESPORTSMAPS.pdf · https://arxiv.org/pdf/2609.08060 · https://wp.hse.ru/data/2019/06/26/1490722922/216EC2019.pdf · https://ibia.bet/media/documents/IBIA_Q2_Report_2026_236x420mm_v4_2.pdf · https://liquipedia.net/api-terms-of-use
- **Coverage confidence:** 0.40 (12 of 30 sources opened in full, 8 in part or as abstract, 10 as search snippet or not opened).
- **Date researched:** 2026-12-23. **How much was read:** Kalshi's match and total-maps terms in full, the settlement clauses of its spread terms, every closed Polymarket US esports event, and the market section of Guan and Tung. Web pages were read through a summarising reader. Kalshi answered 429 on the second page of settled markets and was left alone. Esports Insider, SBC News and rg.org refused (403), Leaguepedia refused (402), the international Polymarket listing refused (406), and Cape Town's thesis server was down (503).
- **Selected because:** no lane has covered esports. Kalshi charges makers nothing there, and the crowd on a lower-tier match may be thin next to a larger book pricing the same match.

## What it says

- **What is listed.** Kalshi has 150 esports series. Match winner, map winner, map spread and total maps exist for CS2, LoL, Dota 2 and Valorant. LoL also has first blood, first dragon, first baron and kill counts. Polymarket US lists match winners for the same four titles, plus some tournament winners.
- **How far ahead.** On Polymarket US the median closed listing was created before its start by 20 h (CS2), 22 h (Dota 2), 45 h (Valorant) and 72 h (LoL). Kalshi's 30 open CS2 match markets opened a median 55 h before the listed occurrence time, which is hours after the scheduled start. Verifier read: in the 500 latest settled CS2 matches the market opened a median 19 h before the scheduled start (Dota 2: 17 h), and 71% opened under 24 h before (Dota 2: 81%). The original start is written in Kalshi's `rules_primary` text.
- **Books today, 23 December, off season.** Kalshi had 15 CS2 matches and 21 Dota 2 matches open, and no LoL or Valorant. Median spread was 3c for CS2 and 4c for Dota 2. Median bid size was 17.5 and 36.5 contracts. The 46 CS2 map markets had a median spread of 26.5c. Polymarket US had 17 open esports books with a median spread of 4c and about 10,000 shares quoted at the bid.
- **Fees.** All 150 Kalshi esports series have fee type quadratic. NBA, NHL, MLB and tennis match series charge makers as well. So a resting order on Kalshi esports pays no maker fee. Takers pay the usual rate.
- **What Kalshi settles on.** The organiser's official result comes first, then the official statistics provider, the broadcast, Liquipedia, HLTV and other named sites. A forfeit before play pays the last fair price, chosen by the exchange. A forfeit after play starts follows the official result. A match that has not started within 48 hours of schedule pays the fair price. A roster substitution does not change the team. The spread terms were amended on 14 August 2026 so that the delay clause counts from the start of play.
- **What Polymarket US settles on.** Current text: a tie pays $0.50, a match that never begins pays the last fair market price, and a move of more than two weeks pays the last fair market price. The window has changed four times (verifier read of every CS2 and Dota 2 listing): no stated window until 20 July 2026, two weeks to 12 October, two days to 20 November, 48 hours to 15 December, two weeks again from 16 December. The rule text must be stored per market.
- **Voids are common in CS2.** Polymarket US non-binary settlements, ties included: CS2 754 of 7,604 (9.9%), Dota 2 127 of 1,758 (7.2%), LoL 35 of 1,872 (1.9%), Valorant 17 of 1,108 (1.5%). The CS2 monthly share moves a lot: 15% in November and 3% in December to date. Kalshi marks the same cases `scalar`: 19 of its last 500 settled CS2 matches (3.8%) and 30 of 500 in Dota 2 (6.0%), none of 51 in LoL (verifier read).
- **The two venues mostly agree on the fair price.** Verifier join on team names and start: 614 recent matches settled on both. 22 paid a fair price on both, with a gap of 3c or more in 8 and 5c or more in 3. Two paid a fair price on Kalshi and a result on Polymarket US. No binary result disagreed.
- **The fair price is not the last trade.** In 60 random non-binary CS2 settlements, 39 had at least 50 shares traded. The payment was 5c or more away from the last trade in 21 of the 39, and 10c or more in 14. Ten of the 60 show a finished score on the event page, some of them for a later match. The payment rule is not published beyond the words "last fair market price".
- **Postponed matches.** 100 match listings had a start 3 to 14 days after the date in their slug. 65 of them paid a fair price rather than a result; 9 more paid $0.50.
- **Sample.** Polymarket US has 7,608 closed CS2 events, 1,844 LoL, 1,599 Dota 2 and 1,109 Valorant since April 2026. In random samples of 40 per title the median traded 3,800 to 9,200 shares, play included. The gateway gives outcomes but no pre-start quotes for past matches. Kalshi candlesticks do. Its settled listing opened for the verifier: 500 CS2 matches cover 5 to 22 December and 500 Dota 2 matches cover 11 November to 22 December. Paging further met 429.
- **Models lose to the price again.** Guan and Tung score a LoL per-map model against Polymarket's last pre-start price. The market is ahead by 0.013 RPS on 907 maps (t 3.2), and by 0.062 on 47 Worlds maps. The gap is near zero in the Chinese and Korean leagues. A first-pick term did not change the verdict.
- **Biases have no fixed sign.** Dagaev and Stoyan find underdogs underpriced on a CS:GO parimutuel site, out of sample too. A 2024 paper finds both signs across titles (snippet only).
- **Public ratings.** Riot reports 65% accuracy for its Global Power Rankings. Valve's own check of its CS2 standings shows a slope that overstates favourites. Neither quotes a score against odds.
- **Sharp odds.** One vendor reports a Pinnacle closing Brier of 0.1986 on the 121 series that three books all priced (0.1934 on the 186 Pinnacle priced), and offers replayed odds on a free key. Its method is proportional de-vig on the last active price before the start, a median 4.4 minutes ahead. No keyless source of closing odds was found.
- **Who gets the data first.** GRID takes CS2, Valorant and LoL data from the game servers. It has supplied Polymarket since June 2026 and sells a plan to prediction exchanges. It gives no latency figure on the pages opened. A search snippet puts deliberate stream delays at 5 to 10 minutes. A public viewer is therefore far behind any official data feed.
- **Integrity.** IBIA counted 16 esports cases among 76 suspicious betting alerts in Q2 2026. ESIC suspended a CS2 team and five players in April 2026 over suspected match-fixing (snippet).

## Evidence quality

**Rating: mixed.** The rules, fees and settlement counts are primary and were read today. The void counts mix ties, relistings and real voids, and the slug date is a rough proxy for the first schedule. The one paper that scores a model against a prediction market is a preprint, and one author traded these markets. The bias papers use old CS:GO sites. The latency, volume and Pinnacle figures come from vendors or the press. Nothing found shows a net edge on a US venue.

## What Mandel adopts

Decisions are the verifier's.

- `esports-calibration-by-scheduled-start`: the baseline. Run before any price rule.
- `esports-unplayed-match-fair-price-pull`: where does a fair price land? Phase 1 can run on Kalshi history now.
- `esports-pinnacle-replay-vs-us-ask-t15`: sharp line at T-15. Waits for a key and a terms check.
- `esports-price-run-maker-toxicity`: a quote-pulling filter, graded on settlement.
- `esports-fair-price-payout-gap`: how often a locked cross-venue pair is not locked, and what that costs.
- `esports-void-share-forward`: void share by title, counted forward on both venues.
- `esports-thin-book-vs-deep-book`: does the deeper book lead? Low prior: T-409 failed on the general form.
- `kalshi-esports-bo3-spread-total-identity`: exact identity between spreads and totals, after three fees. Low prior.

## What Mandel holds loosely or rejects

- Held loosely: that the international book is the deeper one. It traded $6.8M in a day on five LoL Worlds matches in October (EDGE_VERDICT, Result 15 addendum 2), but no like-for-like Kalshi figure was read. A press snippet puts Kalshi's June esports contract volume at $231.8M, so depth must be measured match by match. A tracker quoted by Gambling.com (snippet) puts $143M on two stages of one CS2 Major on Kalshi, so on CS2 the US book may be the deep one.
- Held loosely: that the fair price returns to the pre-start price. Only the distance from the last trade was measured.
- Held loosely: June volumes. December books are small and mostly lower tier.
- Rejected: an in-house Elo, Valve standings or Riot rankings as a trading model. Use them as controls.
- Rejected: buying favourites or underdogs by price alone. The published signs disagree.
- Rejected: in-play taking. Official data feeds and stream delays put a public reader last.
- Rejected: a separate esports follow-maker theory. T-792 already registers the same maker; add esports to its match list.
- Rejected: the zero-fee touch maker. CS2 and LoL touch fills already lost at settlement (Result 15 addendum 2), and one cent needs about 9,000 matches to see.
- Rejected: the price of map 2 after map 1. The map books are 26.5c wide and the only source is one refused industry page.
- Rejected: a map veto trade. No permitted stamped source exists and it needs an in-house rating.
- Rejected: following suspected fixing. It is a reason to pull quotes.
- Rejected: Liquipedia as an input. Its API terms forbid betting, prediction, research and analysis.
- Rejected: stand-in news as a separate trade for now. No permitted, time-stamped lineup source was found.

## Design implications

- Add the four esports titles to the keyless pre-match recorder. Store quotes, period, score, first-seen start and rules text. Without this most candidates cannot be tested on Polymarket US.
- Run calibration on Kalshi history first, from the scheduled start. Use slow, resumable reads.
- Keep fair-price settlements in every return at the value paid. Dropping them hides cost in CS2.
- Grade makers on settlement as well as on the close. The two disagreed on CS2 and LoL before.
- Treat a cross-venue pair as unhedged against postponement: 48 hours on one venue, two weeks on the other for listings from 16 December.
- A best-of-three has three fees in its identity. Expect gaps to sit inside costs.
- Cluster by tournament-day. Use a volume floor as the lower-tier filter, fixed in advance.

## Sources used

- https://assets.kalshi.com/contract_terms/ESPORTSWIN.pdf (full): Kalshi terms for map and match winner: source agencies, forfeits, 48 h postponement, last fair price.
- https://assets.kalshi.com/contract_terms/ESPORTSMAPS.pdf (full): Kalshi terms for total maps: completed maps only, forfeits before play pay last fair price.
- https://assets.kalshi.com/contract_terms/ESPORTSPREAD.pdf (snippet): Kalshi terms for map spreads; forfeit, disqualification and postponement clauses read, rest skimmed.
- https://api.elections.kalshi.com/trade-api/v2/series?category=Sports (full): Live keyless reads 2026-12-23: 150 esports series, all fee_type quadratic (no maker fee); open CS2, Dota 2 and CS2 map books. Settled listing answered 429 and was not retried.
- https://gateway.polymarket.us/v1/events?seriesId=32&closed=true (full): Live keyless reads 2026-12-23: every closed CS2, LoL, Dota 2 and Valorant event, settlement values, rules text, open books.
- https://grid.gg/polymarket-partners-with-grid/ (full): GRID supplies official CS2, VALORANT and LoL data to Polymarket from June 2026; no latency figure.
- https://arxiv.org/pdf/2609.08060 (abstract): Guan and Tung 2026: LoL per-map model loses to Polymarket's last pre-start price by 0.013 RPS on 907 maps (t 3.2). Abstract, introduction, model section, 5.5 and conclusion read, not the whole paper.
- https://wp.hse.ru/data/2019/06/26/1490722922/216EC2019.pdf (abstract): Dagaev and Stoyan: reverse favourite-longshot bias, 2,371 + 704 CS:GO matches on a parimutuel site. Abstract, data and strategy sections read.
- https://content.iospress.com/articles/journal-of-intelligent-and-fuzzy-systems/ifs232932 (snippet): 2024 paper: both signs of favourite-longshot bias occur, differing by title and tournament.
- https://arxiv.org/abs/2106.08888 (abstract): Petri et al. 2021: CS:GO map picks and bans are suboptimal; 3,595 matches, 8,753 maps.
- https://oddspapi.io/blog/esports-results-api/ (full): Vendor post: free key, replayed closing odds; Pinnacle close Brier 0.1986 on 121 series.
- https://ibia.bet/media/documents/IBIA_Q2_Report_2026_236x420mm_v4_2.pdf (full): IBIA Q2 2026: 16 of 76 suspicious betting alerts were esports.
- https://www.gambling.com/news/esports/esports-prediction-market-volume-passes-10-billion-dollars-in-2026 (snippet, verifier): Ollie Ring's tracker: $10.28B esports contracts across three venues, January to November 2026.
- https://api.elections.kalshi.com/trade-api/v2/markets?series_ticker=KXCS2GAME&status=settled (full, verifier): latest 1,000 settled CS2 markets; the Dota 2 page was read the same way.
- https://esportsinsider.com/2026/07/kalshi-esports-prediction-markets-june-2026 (snippet): June 2026 Kalshi esports volume $231.8M, 59% of contracts CS2 (page refused, 403).
- https://sbcnews.co.uk/features/2020/12/18/match-momentum-esports-really-exist/ (snippet): Bayes Esports: winning map 1 predicts map 2 at p=0.05 after controls.
- https://sbcnews.co.uk/features/2021/07/27/how-latency-stream-delay-work-esports/ (snippet): PandaScore CEO: deliberate stream delays of roughly 5 to 10 minutes (page refused, 403).
- https://github.com/ValveSoftware/counter-strike_regional_standings (full): Valve standings code and data; README reports expected vs observed win rate rho 0.98 and a slope that overstates favourites.
- https://liquipedia.net/api-terms-of-use (full): Liquipedia API terms: no betting, prediction, research or analysis use; no scraping.
- https://win.gg/esic-suspends-nomercy-after-suspected-match-fixing/ (snippet): ESIC suspended CS2 team NOMERCY and five players in April 2026.
- https://arxiv.org/abs/2612.08019 (abstract): Polymarket tennis: models rank worse than the market, no taker strategy gross positive.
- https://arxiv.org/abs/2602.19520 (abstract): Calibration depends on domain, horizon and trade size.
- https://www.cftc.gov/filings/orgrules/rules08142617265.pdf (snippet): Kalshi filing of 2026-08-14 moving delay provisions to the start of play; cover letter and trading-prohibition list read.
- https://lolesports.com/en-US/news/dev-diary-unveiling-the-global-power-rankings (full): Riot's ranking method, 80/20 blend, 65% accuracy.
- https://win.gg/grid-polymarket-esports-data-livestreams/ (full): titles covered, no latency figure.
- https://grid.gg/open-access/ (full): plans for rights holders, sportsbooks, prediction exchanges and media.
- https://docs.opendota.com/ (snippet): free Dota 2 match and draft data; limits not shown.
- https://eprints.whiterose.ac.uk/152931 (snippet): Hodge et al., live Dota 2 win prediction. Download failed.
- https://open.uct.ac.za/items/26d92119-6b96-4af2-8408-232cb8f62200 (snippet): Cape Town thesis, 62.7% accuracy on 11,271 matches. Not opened.
- https://rg.org/news/esports/kalshi-esports-volume-1-73-billion-12-months (not opened, 403).
- https://lol.fandom.com/wiki/Help:Leaguepedia_API (not opened, 402).
- https://www.pandascore.co/terms-of-use (not opened, 404).
