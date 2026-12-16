# Sportsbook lines as a reference for US event-contract sports markets: what could sharpen the Result 26 near miss (literature and venue survey)

- **Authors / kind:** survey of peer-reviewed papers (Simon 2024; Dare, Dennis and Paul 2015; Borghesi 2008; Levitt 2004), arXiv preprints (Kaunitz, Zhong and Kreiner 2017; Moshrefi 2026; Le 2026), one undergraduate thesis (Cotti 2026), venue documentation (Polymarket US, Kalshi, The Odds API, Pinnacle), and practitioner or vendor pieces (OddsPapi, Citizens via RotoWire, PFT). Repo results: EDGE_VERDICT Result 26, `sportsbot/signals/book_lines.py`, SHARPS_2026-10-05.
- **Links:** https://ideas.repec.org/a/inm/ormnsc/v70y2024i12p8583-8611.html · https://arxiv.org/abs/1710.02824 · https://docs.polymarket.us/fees.md · https://docs.polymarket.us/incentives/liquidity.md · https://the-odds-api.com/sports-odds-data/bookmaker-apis.html
- **Coverage confidence:** 0.46 (12 of 26 cited sources opened in full; 6 at abstract level; 5 from search snippets; 3 not opened because the site refused: the Kalshi fee schedule PDF (429), the NBA injury policy page (404), the Southampton EJOR paper (403)).
- **Date researched:** 2026-12-15. **How much was read:** the full text of Kaunitz et al. (methods and results), both Polymarket US fee and liquidity pages, The Odds API guide and bookmaker list, the Pinnacle API notice, the OddsPapi lag study, the PFT inactives piece, the Citizens vig numbers, and an audit of Kalshi's fee schedule. Abstracts only for Simon, Dare et al., Borghesi, Cotti, Moshrefi and Le.
- **Selected because:** Result 26 is the nearest miss in the reference-price search (DraftKings close vs Polymarket, pooled +4.2c per $1, t 1.7, NBA +0.1). The question is what would make the reference sharper, earlier or aimed at a thinner crowd.

## What it says

- **Books overreact, and late is not always better (Simon 2024).** On 3,681 MLB games with four books, open to close, line changes are negatively autocorrelated and lines overreact. At weekend day games the start-time line is worse than the line 90 minutes earlier. This argues against simply following a late line move.
- **Absences are mispriced at the open, not at the close (Dare et al. 2015).** NBA opening lines err when players are absent. No profitable strategy exists at the closing line. News is in the close.
- **The consensus line is a near-perfect forecaster; outliers are beatable (Kaunitz et al.).** On 479,440 soccer games from 32 books, the consensus probability fits outcomes with slope about 1. Betting when a book's best odds exceed 1/(p_cons - 0.05) gave 44.4% hits and +3.5% on 56,435 closing-odds bets. Books limited the authors' accounts within months. Exchanges do not limit, but Mandel's soccer test already found Polymarket matches the consensus.
- **Bookmakers take positions (Levitt 2004, snippet).** Books shade prices toward bettor biases instead of balancing. A recreational book's line is partly a risk position, not a pure forecast.
- **Origination and copy lag (vendor, soccer only).** On 28 fixtures, 1xBet followed a Pinnacle move in a median 6.3 to 12.5 minutes and Bet365 in 47 to 67, against random-time controls of 53 to 162 minutes. Steam is real in that sample but the sample is tiny and not US sports. An unverified site claims NFL steam converges in about 4 minutes.
- **Which sharp books are reachable.** The Pinnacle API has been closed to the public since 2025-07-23. The Odds API lists Circa Sports (a US sharp book) in its us region on paid plans only, and Pinnacle only in eu. BetCRIS and Bookmaker are not listed. Historical snapshots run every 5 minutes from September 2022; player props only from May 2023.
- **Scheduled news windows.** NFL inactive lists are binding and due at the 90-minute meeting; a club holding a game-day workout may wait until then to list a questionable player. NBA teams resubmit game-day status between 11 am and 1 pm, or 8-10 am for games at 5 pm or earlier (theScore, opened by the verifier; it does not say the times are local, and does not mention a 5 pm day-before deadline or date the league memo). NHL has no official starting goalie announcement (snippet). MLB lineups and starting goalies were not studied with timestamps in any source found.
- **Exchange vs book accuracy.** Cotti (285 NFL games) finds Kalshi slightly better than DraftKings, the gap mostly a quoting artefact. Citizens finds NFL straight-bet vig of 4.27% on Kalshi, 4.37% FanDuel, 4.47% DraftKings, season average. Moshrefi finds Kalshi sports moneylines calibrated mid-contract and distorted only in the last ten minutes.
- **Totals and weather (Borghesi 2008).** On 1984-2004 NFL games, heat, wind and rain cut scoring and totals underpriced it. Old and likely priced now.
- **Spreads and totals on exchanges.** Kalshi lists NFL/NBA/NHL and college football spreads and totals. In one opener moneyline and period-winner markets were 58.7% of Kalshi's volume (snippet). Polymarket US carries spreads and totals and limited player props (snippet).

**Venue fees, from the venues' own pages where they opened:**

- **Polymarket US:** taker fee Theta x C x p x (1 - p), Theta 0.11 below $10k 30-day taker volume, 0.10, 0.09, and 0.0695 from $250k; API traders 0.0695 with no minimum, and API taker trades get a 70% rebate on those fees through 2026-12-31 (verifier, same page), so any forward record that straddles the year end must charge the full 0.0695 throughout, as book_lines does. Makers pay nothing; maker rebate tiers pay nothing below $10M qualifying maker volume, then 0.0035, 0.0070, 0.0104 x C x p(1 - p). Combos carry a 0.03 maker fee and no rebate. The Liquidity Incentive Program pays resting size near the best price from per-second random snapshots (score = size x discount^ticks), with Day-of/Pre-game periods from 6 hours before start.
- **Kalshi:** the fee schedule PDF refused the request (429). A secondary audit of the schedule effective 2026-02-05 gives taker 0.07 x C x P x (1 - P) rounded up and a maker fee of 0.0175 x C x P x (1 - P) on 129 series, 106 of them sports, including NFL, NBA, NHL and college football game, spread and total markets. The repo uses a 0.5 multiplier on KXMLBGAME. Kalshi's own rounding page confirms fees round up to $0.000001 and a rounding rebate.
- **International Polymarket (read-only reference):** sports taker 0.05, makers never charged.

## Evidence quality

**Rating: mixed.** Two peer-reviewed papers bear directly (Simon, Dare et al.) and both say the close is efficient while openers and late moves misprice. Kaunitz et al. is rigorous on soccer but Mandel already measured its US-exchange analogue on soccer and found nothing. Everything about origination and copy lag in US sports is vendor or anecdotal. The venue fee pages are primary and rigorous. No source tests sportsbook lines against a US event-contract exchange in a way that controls for look-ahead.

## What Mandel adopts

- `booklines-pmus-maker-bid-toward-dk`: rest a post-only bid toward the DK line on Polymarket US, tape fills only. The taker missed by the fee and the ask; the maker pays neither.
- `booklines-dk-move-follow-pmus`: follow a DK line move between T-60 and T-15 that Polymarket US has not matched. Testable on the existing book_lines record. Simon's overreaction result is the reason to expect the fade instead.
- `booklines-college-thin-crowd-pmus`: the same rule on college football and basketball, where the crowd per game is thinnest. This is the Fed property.
- `kalshi-spread-total-vs-dk-line`: spreads and totals on Kalshi against the DK spread and total.
- `circa-vs-dk-reference-split`: does the sharp originator beat the recreational copy where they disagree?
- `nfl-inactives-window-pmus-gap`: the gap after the 90-minute inactives release.
- `nba-injury-report-window-gap`: the gap after scheduled injury report times.
- `mlb-weekend-day-late-move-fade-kalshi`: fade late moves in the slot where Simon found the start-time line worse.
- `nfl-totals-high-wind-under-kalshi`: Borghesi's weather bias on exchange totals markets.
- `pmus-liquidity-reward-touch-maker`: count the documented liquidity incentive in the touch-maker's net.

## What Mandel holds loosely or rejects

- Steam-chasing claims from betting sites (ROI figures, convergence times) are unverified and some admit post-hoc labelling. Not evidence.
- "Pinnacle is the sharpest" is reputation; no peer-reviewed US-sports source was opened. And Pinnacle's API is closed, so it is not an input Mandel can use without an application.
- Player props are listed on Polymarket US only in limited form; no prop candidate is registered because no exchange prop book depth was verified.
- Liquidity rewards: the repo already measured Kalshi's Liquidity Incentive Program (`docs/LIP_HIST_2026-10-03.md`, ledger FAIL): in Sports a 100-lot got 0.3% of the score against a break-even share of 0.36. The Polymarket US program must first clear that break-even arithmetic on its own books (verifier addition).
- Parlay overpricing (Moshrefi) is not re-proposed: the repo already pre-registered a combo house-side test.
- Weather totals rest on a 2008 paper with 1984-2004 data. Prior is low.
- Fade vs follow of line moves cannot both be the primary claim. Follow is primary; fade is reported, not eligible.

## Design implications

- Every candidate is forward only or carries the close look-ahead label. Result 26's close was stamped at kickoff; a test that uses a close cannot pass.
- Use the existing `book_lines` recorder and bar (>= 100 trades, one-sided t >= 1.65) for every Polymarket US taker variant, so the near miss is not re-tested with a moved goalpost.
- Score closing-line value (CLV) against the sharp close where possible, not PnL. 365 trades cannot separate +4c from zero at the needed t.
- Charge fees from the venue page's fee tiers: Polymarket US 0.0695 for API traders, 0.11 for a small retail account. The retail tier costs about another 1c per contract at p = 0.5 (0.0405 x 0.25), about 2c per $1 staked; Result 26's +4.2c per $1 was computed at Polymarket main's lower fees, so it is not the baseline for either US tier (verifier correction: the earlier text said a retail tier 'more than halves' the near miss, which the arithmetic does not show).
- A maker variant needs the Polymarket US tape, which needs keys. Until then it is paper with no fills, never an assumed fill.
- The liquidity incentive and maker rebates are subsidies. Report them apart from information edge, and assume they end.
- Spreads and totals markets need a strike mapping; fit its sd on earlier seasons only.

## Sources used

- Repo: `/home/user/pointless-repo/docs/EDGE_VERDICT_2026-09-23.md` Result 26 (full); `/home/user/pointless-repo/sportsbot/signals/book_lines.py` (full); `/home/user/pointless-repo/docs/SHARPS_2026-10-05.md` (full).
- Simon, J. (2024). Inefficient Forecasts at the Sportsbook. Management Science 70(12). https://ideas.repec.org/a/inm/ormnsc/v70y2024i12p8583-8611.html (abstract)
- Dare, Dennis and Paul (2015). Player absence and betting lines in the NBA. Finance Research Letters 13. https://econpapers.repec.org/RePEc:eee:finlet:v:13:y:2015:i:c:p:130-136 (abstract)
- Kaunitz, Zhong and Kreiner (2017). Beating the bookies with their own numbers. https://arxiv.org/abs/1710.02824 (full)
- Levitt (2004). Why are gambling markets organised so differently from financial markets? https://www.stat.berkeley.edu/users/aldous/157/Papers/Levitt_Gambling_2004.pdf (snippet)
- Borghesi (2008). Weather biases in the NFL totals market. https://ideas.repec.org/a/taf/apfiec/v18y2008i12p947-953.html (abstract)
- Cotti (2026). Prediction Markets vs. Sportsbooks: NFL forecast accuracy. https://scholarship.claremont.edu/cmc_theses/4214 (abstract)
- Moshrefi (2026). Prices, Probabilities, and Parlays. https://arxiv.org/abs/2607.14430 (abstract)
- Le (2026). Decomposing Crowd Wisdom. https://arxiv.org/abs/2602.19520 (abstract)
- Polymarket US fee schedule. https://docs.polymarket.us/fees.md (full)
- Polymarket US Liquidity Incentive Program. https://docs.polymarket.us/incentives/liquidity.md (full)
- Polymarket (international) fees. https://docs.polymarket.com/trading/fees.md (full)
- Kalshi fee rounding. https://docs.kalshi.com/getting_started/fee_rounding.md (full)
- Kalshi fee schedule PDF. https://kalshi.com/docs/kalshi-fee-schedule.pdf (not opened, 429)
- OddsShopper audit of Kalshi's fee schedule. https://www.oddsshopper.com/articles/prediction-markets/kalshi-fee-schedule-by-market (full)
- Pinnacle API notice. https://github.com/pinnacleapi/pinnacleapi-documentation (full)
- The Odds API v4 guide. https://the-odds-api.com/liveapi/guides/v4/ (full)
- The Odds API bookmaker list. https://the-odds-api.com/sports-odds-data/bookmaker-apis.html (full)
- OddsPapi soft book lag study. https://oddspapi.io/blog/soft-book-lag-pinnacle/ (full)
- PFT on NFL inactives and the 90-minute meeting. https://nbcsports.com/nfl/profootballtalk/rumor-mill/news/game-time-decision-loophole-helps-teams-avoid-having-to-downgrade-players-from-questionable (full)
- NBA injury report policy page. https://official.nba.com/nba-injury-report-2025-26/ (not opened, 404)
- theScore on NBA injury reporting rules. https://www.thescore.com/nba/news/3432280 (snippet)
- Citizens NFL pricing via RotoWire. https://www.rotowire.com/article/kalshi-tops-sportsbooks-nfl-week-4-pricing-134248 (full)
- DeFi Rate on Kalshi opener volume. https://defirate.com/news/patriots-seahawks-prediction-market-volume-jumps-from-5-8m-to-105-5m-in-24-hours/ (snippet)
- Sharpery steam analysis. https://sharpery.vercel.app/research/steam-moves-analysis (snippet, unverified)
- ABC11/ESPN on NHL starting goalies. https://abc11.com/post/nhl-betting-tips-odds-lines-picks-hurricanes-stars/15822493/ (snippet)
- Southampton EJOR paper on position-taking bookmakers. https://eprints.soton.ac.uk/421405/1/1_s2.0_S0377221718305575_main.pdf (not opened, 403)
