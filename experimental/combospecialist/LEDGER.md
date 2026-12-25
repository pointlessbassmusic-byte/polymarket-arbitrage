# combospecialist ledger

Append-only. A registration is written and committed before its data is read. A verdict is a new row; no row is
edited after its commit. Failed ideas are parked with the reason, not deleted.

Trial counter (every judged cell counts, pass or fail): **23 registered** (CS-001: 1, CS-002: 10, CS-003: 12).
Mandel's registry already holds a Kalshi combo family (T-822, T-826, T-827, T-940, T-941 and the two earlier combo
tests); CS-001 is one more trial in that family and is corrected as such in any report.

What was looked at before these registrations (declared): venue documents; the object schema of one live
Polymarket US 15-minute BTC event, two settled 15-minute events (BTC and ETH, window 2026-12-01 00:00Z, both Down),
three settled NBA events of 2026-11-30 (moneyline result and score of each) and the market list of one of them
(DEN-DET). No combo print, no leg quote and no result beyond those five objects was read.

---

## CS-001 · Kalshi executed combo prints against the product of their legs' asks

- registered: 2026-12-21, before any Kalshi trade, combo or leg object was read by this session.
- claim: on Kalshi cross-game sports combos traded before any leg's scheduled start, a taker who buys YES pays more
  than the product of the selected-side asks of the legs: median R > 1, where R = print price / product of leg asks.
- statistic: R per combo market (first taker-YES print of that market in the sample). Leg ask of the selected side:
  YES leg = `yes_ask`, NO leg = 1 - `yes_bid`. Primary: median R in cell A.
- null: median R <= 1.
- procedure: three snapshots of `GET /markets/trades?limit=1000`, at least 15 minutes apart, the first taken right
  after this registration is pushed (times set by the rate limit, not by anything seen). Keep prints whose ticker
  starts with KXMVE. Read each combo's market object (`mve_selected_legs`, sides) and each leg's market object in the
  same pull with `GET /markets?tickers=`. A combo is dropped if any leg is not open, lacks a two-sided quote, or was
  read more than 900 s after the print. Collections that allow missed legs (1MISS, 2MISS) are excluded. Scheduled
  start of a leg = `start_date` of the Kalshi milestone that lists the leg's event ticker. Cell A: every leg has a
  scheduled start later than the print and all legs are on distinct games. Cell B: same, but two or more legs share
  a game. Everything else (a leg in play, or no scheduled start found) is reported apart and not judged.
- sample: all KXMVE taker-YES prints in the three snapshots; minimum 100 combo markets in cell A.
- pass bar: n >= 100, median R >= 1.02, bootstrap (resampling combo markets, 2,000 draws) 95% lower bound > 1.00,
  and median R > 1 in at least two of the three snapshots taken alone. Fewer than 100: inconclusive.
- reported, not judged: cell B; median R by leg count; share of prints above the Frechet bound min(leg asks);
  taker-NO prints against the product of leg mids; the taker fee as a share of the price; read-lag distribution.
- family: 1 judged cell here; counts in Mandel's Kalshi combo family.
- limits known in advance: executed prints, not quotes (RFQ quotes are private); leg quotes are read up to 15
  minutes after the print, which is why in-play legs are excluded; one or two calendar days, so combos share legs
  and games and the bootstrap interval is too narrow; R says what buyers paid against independence, not whether
  either side profits. For same-game combos R mixes markup with correlation and is not judged.
- cost: about 30 to 40 keyless Kalshi calls at one a minute; Mandel is told before the pull.

## CS-002 · Polymarket US 15-minute crypto: joint frequency of same-window results across coins

- registered: 2026-12-21, before any window result beyond the two objects declared above was read.
- claim: (a) each pair of BTC, ETH, SOL, XRP, DOGE finishes a 15-minute window the same way between 77% and 85% of
  the time on the venue's own settlements (the fact Mandel supplied, to be verified); (b) the joint frequency of
  both-Up measured on the fit dates predicts the hold-out frequency within 2 percentage points for each pair, so
  the table can price a two-coin combo.
- statistic: per pair, share of windows with the same result; frequency of both Up, both Down, and each mixed
  result; for k = 3, 4, 5 coins the frequency of all Up and of all Down. Up = settlement price >= price to beat,
  the venue's rule, cross-checked against the market's resolved outcome.
- null for (b): |fit both-Up frequency - hold-out both-Up frequency| > 0.02.
- procedure: every 15-minute window that started from 2026-10-16 00:00Z to 2026-12-20 23:45Z, results from
  `gateway.polymarket.us/v1/events?slug=` (slugs `{coin}-updown-15m-YYYY-MM-DD-HHMMz`). A window counts for a pair
  when both coins have a resolved market. Fit: windows starting 2026-10-16 to 2026-11-25. Hold-out: 2026-11-26 to
  2026-12-20, read once, after the fit table is written to the report.
- leg quotes: for windows starting at minute 00 of every even UTC hour (12 a day), the venue's stored display
  prices (`/v1/price-history`, Yes price = best ask of Up, No price = ask of Down), first observation at or after
  the window's scheduled start and no later than 120 s after it.
- pass bar: (a) confirmed if at least 8 of the 10 pairs are inside 77% to 85% on the hold-out; (b) supported if at
  least 9 of 10 pairs are within 2 points. Each reported separately.
- reported, not judged: what a taker would earn buying a two-coin same-direction combo at the product of the two
  opening leg asks after the combo taker fee (API coefficient 0.0695 with the term added 2026-12-17, no rebate).
  This is a hypothetical price: no Polymarket US combo quote can be read without a key. A positive number there is
  the size of the correlation, not an edge, until a real quote is seen. Also the break-even combo price per cell.
- family: 10 pair cells.
- limits: results only say what a fair combo is worth; windows are not independent of their neighbours
  (volatility clusters), so intervals use day blocks.

## CS-003 · Polymarket US same-game pairs: joint frequency against the product of the legs

- registered: 2026-12-21, before any game beyond the three NBA objects declared above was read.
- claim: for at least one fixed pair of legs on the same NBA or NFL game, the frequency with which both legs win
  differs from the product of the two legs' own win frequencies by 3 percentage points or more.
- legs: favourite = the moneyline side with the higher pre-game ask. Main spread and main total = the listed
  full-game line whose pre-game price is nearest 0.50, found by bisection over the line ladder. Pairs:
  1 favourite wins and Over; 2 favourite wins and Under; 3 underdog wins and Over; 4 underdog wins and Under;
  5 favourite wins and underdog covers the main spread; 6 favourite covers the main spread and Over.
- statistic: per pair and league, D = joint frequency - product of the two marginal frequencies, with a
  game-level standard error clustered by date. Also the mean over games of 1{both win} - a1 x a2, where a is each
  leg's pre-game ask, and that number after the combo taker fee at price a1 x a2.
- pre-game price: the last `/v1/price-history` observation at or before the game's scheduled start
  (`gameStartTime`), at the finest fidelity served, not older than 60 minutes before the start. Games without such
  an observation on all three markets are dropped and counted.
- sample: NBA and NFL games with scheduled start 2026-10-20 to 2026-12-20 that resolved. Fit: starts through
  2026-11-25. Hold-out: 2026-11-26 to 2026-12-20, read once after the fit table is in the report. Results from the
  resolved markets themselves; the event's final score is used only as a cross-check.
- null: D = 0 for every pair.
- pass bar: a cell passes with |D| >= 0.03 and Holm-adjusted p < 0.05 over the 12 cells on the fit sample, and the
  same sign with |D| >= 0.02 on the hold-out. Minimum 60 games per league in each sample.
- family: 12 cells (6 pairs x 2 leagues).
- limits: no Polymarket US combo quote can be read without a key, so this prices a fair same-game pair and does
  not show what a maker quotes; pair 5 is negative by construction (the favourite must win by less than the
  spread) and is in the family as a known-answer control.

## CS-004 · Polymarket US same-game pairs where the legs share points (NBA)

- registered: 2026-12-21, after CS-003's verdict and before any first-half or team-total result or price was read.
  Declared: the same games' moneyline and full-game total results and pre-game asks were read in CS-003; the market
  list (types, lines, side names, no results) of one game, OKC-SA 2026-10-20, was looked at to write this.
- why: CS-003 found the winner and the total independent. Mandel asked (peer note 2026-12-21) for pairs where
  dependence is real. These legs share points by construction.
- claim: for each of five fixed pairs on the same NBA game, the frequency with which both legs win differs from the
  product of the legs' own frequencies by 3 percentage points or more, with the sign stated below.
- pairs: 1 first-half Over and game Over (expected positive); 2 first-half Under and game Over (negative);
  3 favourite wins and favourite's team total Over (positive); 4 favourite wins and underdog's team total Over
  (negative); 5 game Over and favourite's team total Under (negative).
- legs: favourite and main game total exactly as in CS-003. Main first-half total and each team's main team total =
  the listed line (`basketball_team_first_half_total`, `basketball_team_total_points`) whose pre-game price is
  nearest 0.50, by bisection. Pre-game price as in CS-003: last stored observation at or before the scheduled start,
  not older than 60 minutes.
- statistic, sample, split: as CS-003. NBA games starting 2026-10-20 to 2026-12-20; fit through 2026-11-25; hold-out
  from 2026-11-26, read once after the fit table is committed. D = joint frequency - product of marginal
  frequencies, standard error clustered by date. Also reported: joint frequency minus the product of the two asks,
  before and after the combo taker fee, which is what a buyer charged the leg product would gain or lose.
- pass bar: a cell passes with |D| >= 0.03 in the stated direction, Holm p < 0.05 over the five cells on the fit
  sample, and the same sign with |D| >= 0.02 on the hold-out; at least 60 games in each sample.
- family: 5 cells. Running count of registered cells: 28.
- limits: no combo quote is public, so a pass says what such a pair is worth against the leg product, not what a
  maker asks; team-total lines step by 5 points, so the "main" line can sit well away from 0.50; results come from
  the resolved markets (the event carries no half-time or per-team check beyond the final score, which checks the
  team totals and the game total but not the first half).

## CS-005 · A pricing rule for two-coin 15-minute crypto combos at any minute of the window

- registered: 2026-12-22, before any within-window price (minute 1 to 14) was read. Declared: the window results
  and the opening asks of these windows were read in CS-002, both samples. What is new here is the relation
  between the legs' prices inside the window and the joint result, which has not been looked at.
- why: the CS-002 table is a fair value at the open, when both legs are near 0.50. A quote seen in the app arrives
  at any minute, when the legs may be at 0.20 and 0.70. The user asked (2026-12-22) to be told as soon as anything
  is worth real money; that needs a rule that turns two live leg prices into a fair combo price.
- rule: fair value of "A Up and B Up" = bivariate normal probability that both latent variables are positive, with
  marginals set to the two legs' mid prices and correlation r_AB. r_AB is fixed from the fit dates only, as
  cos(pi x (1 - s_AB)) where s_AB is the pair's same-direction share in CS-002's fit sample. The other three
  direction mixes follow from the same joint. No other parameter.
- claim: on hold-out dates the rule is calibrated and beats both naive prices.
- data: BTC, ETH, SOL, XRP windows starting at minute 00 of even UTC hours (the CS-002 quote sample), leg prices
  from `/v1/price-history` at minutes 0, 5 and 10 after the scheduled start (first observation at or after that
  minute and within 60 s of it); mid = (Up ask + 1 - Down ask) / 2. Six pairs. Fit dates 2026-10-16 to 2026-11-25
  set r; hold-out 2026-11-26 to 2026-12-20 scores.
- statistic: on the hold-out, pooled over pairs and the three minutes, for the both-Up combo: (i) mean predicted
  minus realised frequency in each third of the predictions; (ii) Brier score of the rule, of the product of the
  two mids, and of the smaller of the two mids, with the difference tested by a t-test clustered by date.
- pass bar: every third within 3 percentage points, and the rule's Brier score lower than both naive prices with
  clustered t >= 2 against each. Reported: the same at each minute, and for the mixed combo (A Up and B Down).
- family: 1 judged claim (calibration and both Brier comparisons together). Running count of registered cells: 29.
- limits: mids, not executable prices, are the inputs, because the rule is a fair value and not a trade; a real
  quote still has to be read by a person before anything is scored as a trade. The hold-out dates were already
  used once for CS-002's frequencies, so this is a second use of those dates for a different question.

## CS-006 · Does the cross-coin same-direction share move with recent volatility?

- registered: 2026-12-22, before any conditional split was computed. Declared: the unconditional frequencies of
  these windows were read in CS-002 and CS-005, both samples.
- why: CS-005's rule uses one correlation per pair and ran 6.6 points high in its top third on the fit dates. If
  the correlation moves with something known at the open, a flat quote is rich or cheap in a predictable way.
- claim: pooled over the six pairs of BTC, ETH, SOL, XRP, the same-direction share is at least 4 percentage points
  higher in windows that open after high BTC volatility than after low.
- conditioner: V = mean of |ln(settlement price / price to beat)| for BTC over the four windows before the one
  scored, from the venue's own figures. Windows with fewer than four prior BTC windows in a row are dropped.
  Tercile cuts are taken from the fit dates and applied unchanged to the hold-out.
- statistic: same-direction share in the top tercile minus the bottom tercile, pooled over pairs, standard error
  clustered by day.
- pass bar: fit difference >= 0.04 with clustered t >= 3, and hold-out difference >= 0.03 with the same sign.
- reported, not judged: the share by tercile for each pair; the share by UTC hour block (13 to 21 against the
  rest); the both-Up frequency by tercile.
- family: 1 cell. Running count of registered cells: 30.

## CS-007 · NBA same-game pairs with a player's points (the most common leg in the Kalshi tape slice)

- registered: 2026-12-22, before any player market's price or result was read, with one exception declared: the
  market list of OKC-SA 2026-10-20 was printed to learn the shape, and it showed one result (one bench player's
  10+ points market resolved No).
- claim: for each fixed pair below, the frequency with which both legs win differs from the product of the legs'
  own frequencies by 3 percentage points or more.
- legs: on each team the "star" is the player with the highest listed points threshold in
  `basketball_player_points` (ties: the earlier player code alphabetically); the "second" is the player with the
  next highest. Each player's leg is "at least N points", N being that player's listed threshold whose pre-game
  mid is nearest 0.50. Favourite, game total and team totals as in CS-003 and CS-004. Pre-game price as in CS-003.
- pairs (expected sign): 1 favourite's star Yes + favourite wins (+); 2 favourite's star Yes + game Over (+);
  3 favourite's star Yes + favourite's second Yes (either sign); 4 favourite's star Yes + underdog's star Yes (+);
  5 favourite's star Yes + favourite's team total Over (+); 6 underdog's star Yes + underdog wins (+).
- sample and split: the CS-003 NBA games; fit through 2026-11-25, hold-out from 2026-11-26, read once after the fit
  table is committed. D and its date-clustered error as in CS-003.
- pass bar: |D| >= 0.03 in the stated direction (either direction for pair 3), Holm p < 0.05 over the six cells on
  the fit sample, and the same sign with |D| >= 0.02 on the hold-out; at least 60 games in each sample.
- reported: both-win frequency minus the product of the two asks, before and after the combo taker fee.
- family: 6 cells. Running count of registered cells: 36.
- limits: thresholds step by 5 points, so a "main" line can sit far from 0.50; a player who does not play settles
  under the market's own rule (legs not resolved at 0 or 1 are dropped and counted); no combo quote is public.

## CS-008 · Does the same-game pricing rule hold on unseen games?

- registered: 2026-12-22, before the rule was applied to any game. Declared: the frequencies of these legs on both
  samples were read in CS-003 and CS-004. What is new is pricing each game from its own leg prices.
- why: `harness/check_quote.py` prices a same-game pair from the two legs' prices and one correlation per shape. The
  user is about to read a pre-game quote against it. The rule has to be checked game by game first.
- rule: fair value = bivariate normal probability that both legs win, marginals = each leg's pre-game mid, one
  correlation per shape solved from the fit-sample frequencies (leg 1, leg 2, both) and nothing else.
- shapes: the five of CS-004 and CS-003's "favourite wins + underdog covers". NBA only.
- statistic, on the hold-out games (2026-11-26 to 2026-12-20), pooled over the six shapes: (i) mean predicted minus
  realised frequency in each third of the predictions; (ii) Brier score of the rule against the product of the two
  mids, difference tested with a t-test clustered by date.
- pass bar: every third within 4 percentage points, and Brier lower than the product with clustered t >= 2.
  Reported per shape: mean predicted against realised.
- family: 1 judged claim. Running count of registered cells: 37.
- limits: 158 hold-out games, so 948 game-shape observations that share games; the correlations are in-sample for
  the fit games and that table is shown only for comparison.

## CS-009 · Streak fade on two coins at once, expressed as a combo

- registered: 2026-12-22, before any streak was computed on this desk's data. Declared: window results and opening
  asks were read in CS-002 and CS-005; Mandel's T-965 and predictionspecialist's PS-014 measured the single-coin
  streak fade (54.75% on Coinbase candles; reversal-side opening ask 0.524 at streak 3 on this venue).
- why: the user asked (2026-12-22) how combos could raise return per unit of risk. One route is leverage on a
  signal the desk already has. The one crypto quote seen sat on the CS-005 fair value, so the question is whether
  that fair value understates the joint result when the signal fires on both coins.
- signal: on a coin, the last three or more settled 15-minute windows on this venue all finished the same way; the
  call is the opposite side for the next window. A double signal is two coins with the same call in the same window.
- statistic: over double signals in the CS-002 quote sample (windows starting at minute 00 of even UTC hours, where
  opening leg prices exist), y = both called sides win; pred = CS-005 rule on the two called sides' opening mids.
  Primary: mean(y - pred), standard error clustered by day.
- pass bar: fit dates mean >= +0.03 with clustered t >= 2, and hold-out mean >= +0.02. At least 100 double-signal
  observations on the fit dates, or the result is inconclusive.
- reported: the single-coin version (called side wins minus its opening mid and minus its opening ask); the combo's
  return per dollar if bought at the rule's price, under the app fee (0.11), the API fee (0.0695) and the API fee
  with the 70% rebate that ends 2026-12-31.
- family: 1 cell. Running count of registered cells: 38.
- limits: one window in eight has a stored opening price here, so the sample is small; pair observations in one
  window share coins; a pass would still need a real quote at or below the rule's price.

## CS-010 · NBA pairs of a game result with a half result (the shape of an observed quote)

- registered: 2026-12-22, before any half-winner market's price or result was read and before its object shape was
  looked at (the gateway was paused). Declared: an observed quote of this shape (Wizards to win + Wizards win the
  second half, 2.13x) was priced with an unmeasured model on 2026-12-22; this test measures it.
- claim: for each fixed pair, the both-win frequency differs from the product of the legs' frequencies by 3 points
  or more in the stated direction.
- legs: favourite and underdog by the pre-game moneyline as in CS-003. Half winners from the venue's
  `basketball_team_first_half_winner` and `basketball_team_second_half_winner` markets (three outcomes: each team
  and a tie; a tie loses for both teams). Pre-game price as in CS-003.
- pairs (expected sign): 1 favourite wins + favourite wins the second half (+); 2 underdog wins + underdog wins the
  second half (+); 3 favourite wins + favourite wins the first half (+); 4 underdog wins + underdog wins the first
  half (+); 5 favourite wins the first half + underdog wins the second half (either sign).
- sample, split, statistic, pass bar: as CS-004 (NBA, fit through 2026-11-25, hold-out from 2026-11-26 read once
  after the fit table is committed; |D| >= 0.03 with Holm p < 0.05 over five cells on fit; same sign and >= 0.02
  on hold-out; 60 games minimum per sample).
- reported: the sum of the three asks in each half-winner market (how wide those markets are); the both-win
  frequency against the copula rule with the latent correlation fixed at 0.707 (the model used on the observed
  quote: two independent halves) and against a correlation solved from the fit frequencies; what a buyer charged
  the price of the observed quote's shape would have made.
- family: 5 cells. Running count of registered cells: 43.
- pull: one worker, one call a second, in the same pass as CS-007's remaining games, per Mandel's limits for
  gateway.polymarket.us. Games where a half-winner market is not listed or has no pre-game price are dropped and
  counted.

## CS-011 · Inside the window, does one coin's price lag another's?

- registered: 2026-12-22, before the relation between one coin's mid and another coin's result was computed.
  Declared: these mids (minutes 0, 5, 10) and results were used in CS-005 for the joint result only.
- why: a combo was one way to express a view on two coins. A cheaper one is a single leg: if coin A has already
  moved and coin B's price has not caught up, buy B. This is the single-leg version of the cross-coin correlation.
- rule: at minute 5 or 10 of a window, for an ordered pair (A, B) with mid_A - mid_B >= 0.15, call B Up; with
  mid_A - mid_B <= -0.15, call B Down. Edge of an observation = result of the called side minus its mid.
- statistic: mean edge pooled over the twelve ordered pairs and both minutes, standard error clustered by day.
- pass bar: fit dates mean >= 0.04 with clustered t >= 3; hold-out mean >= 0.03. The 4 cents is the cost of taking
  a single leg: about 1 cent of half-spread plus up to 1.7 cents of API fee, with a margin.
- reported: the same with thresholds 0.10 and 0.25; by minute; with BTC as A only.
- family: 1 cell. Running count of registered cells: 44.
- limits: mids, not asks, so a pass is a candidate and not a result at executable prices; minute marks, so a lag
  shorter than a minute is invisible; one window in eight.

## CS-012 · Kalshi combo prints against the product of their legs' asks, by signed read on the user's machine

- registered: 2026-12-22, before any Kalshi object is read by the job. Declared: CS-001 read one tape slice
  (1,000 trades spanning 3.4 seconds, 171 combo prints on 137 combos) and those combos' objects, never a leg quote.
  CS-001 stays BLOCKED as recorded; this is the same claim by a new route, counted as a new cell.
- route: Mandel's read-only reader on the user's machine (`mandel/live/kalshi_read.py`, GET only, two calls a second
  at most, stops on a refusal). This session writes the job (`harness/kalshi_job_cs012.py`), never sees the key, and
  receives only the summary file. No keyless Kalshi call is made from the cloud.
- claim: on Kalshi combos bought before any leg's scheduled start, with every leg on a different game, a taker who
  buys YES pays more than the product of the selected-side asks of the legs: median R > 1, R = print price divided
  by the product of leg asks.
- procedure: 60 polls of `GET /markets/trades?limit=1000`, one a minute. After each poll, for combo tickers (prefix
  KXMVE) not seen before, read the combo's market object and then its legs' market objects with
  `GET /markets?tickers=`. One row per combo market: its first taker-YES print in the polls. Leg ask of the selected
  side: YES leg = yes ask, NO leg = 1 - yes bid. A combo is dropped (and counted by reason) if it allows missed legs,
  if any leg is not active or lacks a two-sided quote, or if any leg was read more than 120 seconds after the print.
  Scheduled start of a leg = start date of the Kalshi milestone that lists the leg's event ticker (one paged read of
  `GET /milestones` at the start). Game key of a leg = its event ticker after the first hyphen. Cell A: every leg
  has a scheduled start later than the print and all game keys differ. Cell B: every leg pre-start, two or more share
  a game key. Everything else (a leg in play, or no scheduled start found) is reported apart and not judged.
- pass bar: at least 100 combo markets in cell A; median R >= 1.02; bootstrap over combo markets (2,000 draws, fixed
  seed) 95% lower bound > 1.00; and median R > 1 in at least two of the three 20-minute thirds of the run taken
  alone. Fewer than 100: inconclusive.
- reported, not judged: cell B; median R by number of legs; share of prints above the smallest leg ask; taker-NO
  prints against one minus the product of leg bids; the taker fee (0.07 x p x (1 - p)) as a share of the price;
  read-lag distribution; share of combo markets showing a resting two-sided quote; drop reasons; which leg series
  are most common; cell A without scheduled starts, using each leg's expected expiration minus four hours, as a
  cross-check if the milestone read finds too few starts.
- family: 1 judged cell. Running count of registered cells: 45.
- limits known in advance: executed prints, not quotes; one hour of one day, so combos share legs and games and the
  bootstrap interval is too narrow; the tape is busy (1,000 trades covered 3.4 seconds in CS-001's slice), so one
  poll a minute samples the tape and does not cover it; R says what buyers paid against independence, not whether
  either side profits; for same-game combos R mixes markup with correlation.
- cost: 60 tape calls, at most 40 milestone pages and the object reads, capped in the code at 900 calls in all.

## CS-013 · Do four coins finish together more often than their pairwise correlations imply?

- registered: 2026-12-22, before any three-coin or four-coin joint frequency was computed. Declared: the pairwise
  same-direction shares of these windows were measured in CS-002 on both samples.
- why (a buy-side idea): the one crypto quote seen showed the maker pricing a pair on its pairwise correlation. A
  maker who builds a three-leg or four-leg price from pairwise correlations (a normal copula) underprices "all
  Up" or "all Down" if the coins move together in the tails more than that model allows. Then a buyer of the
  four-leg combo would be paid for it.
- statistic: over all 15-minute windows where BTC, ETH, SOL and XRP all resolved, y = 1 if all four finished the
  same way. Prediction = P(all Up) + P(all Down) under a four-variate normal with each coin's Up share and the six
  pairwise correlations taken from the fit dates (through 2026-11-25), by simulation with a fixed seed (4,000,000
  draws). Primary: mean(y) - prediction, standard error clustered by day.
- pass bar: fit dates excess >= 0.02 with clustered t >= 3, and hold-out excess >= 0.015 (prediction still from the
  fit dates).
- reported: the same for all Up and all Down apart; for each three-coin subset; the hold-out prediction rebuilt
  from hold-out pairwise correlations (which separates "correlations rose" from "more joint than pairwise"); what
  the excess is worth to a buyer of a fairly-pairwise-priced four-leg combo after the combo fee.
- family: 1 cell. Running count of registered cells: 46.
- limits: frequencies at the window open only (legs near 50%), not conditional on leg prices; no four-leg quote
  has been seen, so a pass says where to ask for a quote, not that a trade exists.

## CS-014 · 15-minute crypto with the 5-minute windows inside it (measurement for a new combo shape)

- registered: 2026-12-22, before any 5-minute market's result or price was read. Declared: the app lists
  "Up or Down 5m" markets next to the 15-minute ones (seen in a user screenshot, one price visible, no result).
- why: a 15-minute result is the sum of three 5-minute moves, so "first 5 minutes Up + the 15 minutes Up" is a
  strongly related pair on one coin. If the maker prices it nearer the leg product than the truth, it is a buyer's
  shape; if it prices it correctly, the pair is closed like the others. Either way a fair value is needed first.
- prediction fixed in advance (three equal independent moves): correlation of a 5-minute move with the 15-minute
  move = 1/sqrt(3) = 0.577, so both Up = 0.25 + asin(0.577)/(2 pi) = 0.348, the same for the first, middle and
  last 5 minutes.
- statistic: for BTC, ETH, SOL, XRP, over 15-minute windows whose three 5-minute windows all resolved:
  J_k = share of windows where 5-minute window k (k = 1, 2, 3) and the 15-minute window finish the same way.
  Primary cell: k = 1 pooled over the four coins; same-way share against the predicted 2 x 0.348 = 0.696.
- pass bar (for "the simple model is good enough to price with"): fit dates |J_1 - 0.696| <= 0.02 and hold-out
  |J_1 - 0.696| <= 0.03. Otherwise the measured value replaces the model and the gap is reported.
- reported: k = 2 and 3; by coin; the same across coins (BTC 5-minute window 1 with ETH 15-minute); whether the
  5-minute and 15-minute markets settle on the same price source and the same boundary prices (read from the
  market rules; if they differ, the first window's start price and the 15-minute start price can differ, and the
  pair is a suspect match until shown otherwise).
- sample and split: as CS-002 (fit through 2026-11-25, hold-out from 2026-11-26), or from the first date the
  5-minute series exists if later, recorded as an amendment before the hold-out is read.
- family: 1 cell. Running count of registered cells: 47.
- pull: results only (no price history), by the event listing for the series; one worker, one call a second,
  after the CS-007/CS-010 fit pull and before their hold-out pull.

## CS-015 · NBA favourite's top scorer, "at least N points" bought as a single leg

- registered: 2026-12-22, after the CS-007 fit table was read and before any hold-out player market was pulled.
  Declared: on the fit dates the favourite's star leg (as defined in CS-007: the line whose pre-game mid is nearest
  0.50) won 56.4% of 259 games against a mean mid of 0.507. That observation is the reason for this cell, so the fit
  number is not evidence; only the hold-out is.
- claim: buying that leg's Yes at its pre-game ask returns more than the single-leg taker fee on unseen games.
- statistic: on the CS-007 hold-out games, mean of (result - ask - fee), fee = 0.0695 x ask x (1 - ask), standard
  error clustered by date.
- pass bar: mean >= +0.02 per $1 of payout with clustered t >= 2, at least 100 games.
- reported: the same for the underdog's star and both second scorers; the win rate against the mid; the result by
  whether the chosen line is the player's lowest, a middle or highest listed line.
- family: 1 cell. Running count of registered cells: 48.
- limits: a leak to rule out before any use: the line is chosen by its mid at the scheduled start, and a player
  ruled out late may leave stale quotes; legs not resolved at 0 or 1 are dropped and counted.

## CS-016 · 5-minute crypto: do coins finish together as often as on 15 minutes?

- registered: 2026-12-22, before any cross-coin share of 5-minute results was computed. Declared: the 5-minute
  results were read for CS-014 (each coin against its own 15-minute window, and one coin's first 5 minutes against
  another's 15 minutes).
- why: the app offers combos of 5-minute markets. A fair value for a 5-minute pair needs its own correlation; a
  shorter window is noisier, so the 15-minute figure may overstate it.
- statistic: for each of the six pairs of BTC, ETH, SOL, XRP, the share of 5-minute windows in which both resolved
  the same way, fit dates (2026-10-22 to 2026-11-25) and hold-out (from 2026-11-26).
- claim and bar: the 5-minute share is lower than the 15-minute fit share (CS-002) by 2 points or more in at least
  five of six pairs on the fit dates, and in at least five of six on the hold-out against the 15-minute hold-out
  share.
- reported: the latent correlation per pair for pricing; the all-four-same share.
- family: 1 cell. Running count of registered cells: 49.

## CS-017 · Thin half-winner markets: what would the side that posts the prices earn per fill?

- registered: 2026-12-22, before any half-winner ask was compared with its own result. Declared: the CS-010 fit
  table was read (frequencies of half results, and that the three asks of a second-half winner market sum to a
  median of 1.13 and of a first-half market to 1.05), so a positive answer for the second half is expected; the
  open question is its size and whether it survives on the other sample.
- why (from the day's quotes): the maker builds combo prices from the leg prices shown, and the one clearly
  overpriced slip had a leg in one of these wide markets. Where a market is wide, the edge belongs to whoever
  posts the prices, on the single market itself, with no combo and no combo fee.
- statistic: for each outcome (team A, team B, tie) of each NBA half-winner market with a pre-game quote whose Yes
  ask is under 0.97 and whose Yes bid (1 - No ask) is over 0.03: seller's margin = Yes ask - result;
  buyer-at-bid margin = result - Yes bid. Pooled over outcomes, standard error clustered by game date.
- pass bar: second-half markets, mean seller's margin >= 0.03 with clustered t >= 2 on the fit dates and >= 0.02
  on the hold-out (re-used hold-out, see the amendment of 2026-12-22; the fresh sample applies).
- reported: first-half markets; by outcome (favourite, underdog, tie); the buyer-at-bid margin; the share of
  outcomes with a two-sided quote at all; quoted width (ask minus bid).
- family: 1 cell. Running count of registered cells: 50.
- limits, decisive: this measures the margin per fill at the posted price, not whether anyone trades there. No
  volume or fill data is used. A wide market with no takers earns nothing. A pass says "worth measuring the flow",
  not "worth posting orders".

## CS-018 · NBA second scorers, "at least N points" Yes as a single leg (fresh games only)

- registered: 2026-12-22, after the CS-015 tables of both samples were read. Declared: this cell was chosen because
  it was the best-looking of the four reported there. Result less ask less fee was +0.012 and +0.021 (favourite's and
  underdog's second scorer, fit) and +0.050 and +0.037 (hold-out); no t above 1.6. Neither sample is evidence here.
- claim: buying Yes on the second scorer's line (CS-007 definition, both teams pooled) at its pre-game ask returns
  more than the single taker fee.
- statistic: mean of (result - ask - fee), fee = 0.0695 x ask x (1 - ask), standard error clustered by date.
- sample: only NBA games starting 2026-12-22 23:00Z through 2027-01-20, read once on or after 2027-01-21.
- pass bar: mean >= +0.02 with clustered t >= 2, at least 200 legs. One read; no extension if it falls short.
- limits: legs not resolved at 0 or 1 (mostly players who did not play) are dropped and counted; a buyer could not
  have known to drop them, so their settlement value must be read before any use.
- family: 1 cell. Running count of registered cells: 51.

## CS-019 · Kalshi same-window 15-minute crypto combos against the measured correlation

- registered: 2026-12-25, after the CS-012 summary was read and before any price of a crypto combo was looked at
  apart from the others. Declared: that summary showed median R 1.12 (against the leg PRODUCT) for the 997 combos
  with no scheduled start found, a group that holds the crypto combos among others.
- why: on Polymarket US the maker prices this correlation correctly. Kalshi is a second pricer of the same thing.
- sample: CS-012's raw rows on the user's machine. Combos of 2 to 4 legs, all in KXBTC15M, KXETH15M, KXSOL15M,
  KXXRP15M, one coin each, all legs on the same window; first taker-YES print; same drop rules as CS-012.
- statistic: Q = print price / fair, fair = joint normal probability of the selected sides at the leg MIDS, with the
  CS-005 fit-date correlations, sign flipped where sides differ.
- pass bar, two-sided: at least 60 combos, and median Q <= 0.93 (buyer's side) or >= 1.07 (seller's side) with a
  bootstrap 95% interval wholly on that side of 1. The buyer's side must also clear the 0.07 x p x (1 - p) fee.
- reported: by number of legs, same-side and mixed-side combos apart, against the leg product.
- limits: legs are read up to 120 s after the print in a market that moves by the second; that noise widens Q but
  should not move its median. One evening. A pass must repeat on another evening before it means anything.

## CS-020 · What Kalshi combo buyers actually won

- registered: 2026-12-25, before any combo result was read.
- why: comparing a price with its legs needs a model or a well-timed quote. The settled result needs neither.
- sample: every combo market with a first taker-YES print in CS-012's raw rows, whose result is yes or no when read.
- statistic: G = sum(result) / sum(price + fee) - 1, one contract per combo, taker fee 0.07 x p x (1 - p).
  Primary cell: all combos with price 0.05 to 0.95. The seller's mirror: sum(price - result) / sum(price).
- pass bar: NONE from one evening. Combos share legs and games, so 4,000 of them are far fewer independent bets.
  This row can only say "worth a second evening" (|G| >= 0.10 and the same sign in all three 20-minute thirds) or
  "nothing".
- reported: by price band, by group (unrelated games, same game, crypto same window, in play), by number of legs.
- cost: about 110 calls (results of about 4,200 combos in batches of 40), capped at 250.
- family: CS-019 and CS-020, 2 cells. Running count of registered cells: 53.

---

## Verdicts (append only)

| date | id | verdict | numbers | commit |
|---|---|---|---|---|
| 2026-12-21 | CS-001 | BLOCKED by the source | Kalshi answered 429 on the fourth keyless call (calls at 62 s spacing: one trades page, two combo-object pages; the first leg-quote page was refused). No retry was made, as the desk rule requires. In hand: 171 combo prints on 137 combo markets and their leg lists; no leg quote, so R cannot be computed. The snapshot is described in VENUE_FACTS.md and judged for nothing. The registration stands unread and can be run when a call budget exists. | (this commit) |
| 2026-12-21 | CS-002 (a) | NOT CONFIRMED by the letter; confirmed on the coins that have data | Hold-out 2026-11-26 to 2026-12-20, 2,373 windows per pair for BTC, ETH, SOL, XRP: same-direction share 84.2% (btc-eth), 79.7% (eth-sol), 78.6% (sol-xrp), 78.4% (btc-sol), 78.1% (eth-xrp), 77.2% (btc-xrp); all six inside 77% to 85%. DOGE was listed only from 2026-12-14 17:15Z (596 windows): xrp-doge 77.01%, btc-doge 76.97%, sol-doge 76.85%, eth-doge 73.15%, one of four inside. Count 7 of 10 against a bar of 8; amended bar on the six pairs with a full sample met, 6 of 6. | (this commit) |
| 2026-12-21 | CS-002 (b) | NOT SUPPORTED by the letter; supported on the six pairs that have fit data | Both-Up frequency, fit against hold-out: btc-eth 0.403 / 0.413, btc-sol 0.384 / 0.383, btc-xrp 0.366 / 0.375, eth-sol 0.395 / 0.390, eth-xrp 0.378 / 0.380, sol-xrp 0.384 / 0.382. Largest gap 0.98 points; all six within 2. The four DOGE pairs have no fit data, so 6 of 10 against a bar of 9; amended bar 6 of 6 met. Reported, not judged: bought at the product of opening leg asks (about 0.26 to 0.29) with the combo taker fee (1.6c to 1.7c), a two-coin same-direction combo would have returned +7c to +14c a contract on the hold-out for the six full pairs (day-clustered t 2.3 to 5.9). That is a price nobody has quoted; it measures the correlation, not an edge. | (this commit) |
| 2026-12-21 | CS-003 | SUPPORTED by the letter, through the known-answer control only | NBA "favourite wins and underdog covers": both happen 18.7% of the time on the fit sample (262 games) against a product of 34.2%, D -0.155, Holm p < 0.001; hold-out (158 games) 17.1% against 34.3%, D -0.172. NFL the same shape (fit 71 games, D -0.143, Holm p < 0.001; hold-out D -0.184) but the hold-out has 58 games, under the 60 minimum, so it is not counted. No other cell passes: moneyline with total D is +0.025 fit and +0.001 hold-out in the NBA, -0.034 fit and +0.030 hold-out in the NFL; favourite covers with Over -0.002 and +0.002 (NBA), -0.043 and -0.003 (NFL). Cells 1 to 4 are one number with four signs, so the family holds 6 independent cells, not 12; Holm over 12 is the stricter count and is the one used. Bought at the product of the two pre-game asks with the combo taker fee, the NBA moneyline-and-total pairs return -6.1c to +1.7c a contract, none different from zero after correction. | (this commit) |

Trial counter after this row: 23 registered, 22 judged (CS-002: 10, CS-003: 12), 1 not run (CS-001, blocked). No cell
outside the control cell passed. Nothing here is selected from a search: every cell that was registered is reported.
| 2026-12-21 | CS-004 | SUPPORTED, all five cells, fit and hold-out | NBA, 262 fit and 158 hold-out games, none dropped; team-total results agree with the final score on 420 of 420. D = both-win frequency minus product of leg frequencies, fit / hold-out: first-half Over + game Over +0.140 / +0.132 (both win 36.3% / 34.8%, product 22%); first-half Under + game Over -0.140 / -0.132 (10.7% / 13.9% against 25% / 27%); favourite wins + its team total Over +0.103 / +0.100 (45.0% / 34.8% against 34.7% / 24.9%); favourite wins + underdog team total Over -0.072 / -0.095 (26.0% / 22.2% against 33.1% / 31.6%); game Over + favourite team total Under -0.151 / -0.145 (8.4% / 13.9% against 23.5% / 28.4%). Holm p < 0.0001 for every cell on the fit sample. Cells 1 and 2 are one number with two signs, so four independent cells. Reported, not judged: charged the product of the two asks plus the combo fee, a buyer of the three negative shapes loses 11c to 20c a contract on both samples (t -3.7 to -12.4); a buyer of first-half Over + game Over gains 8.7c / 7.3c (t 3.2 / 1.9) and of favourite + its team total 7.7c / -0.6c. No combo quote is public, so these are what an independent price would give away or take, not what any maker asks. | (this commit) |

Trial counter after this row: 28 registered, 27 judged, 1 not run (CS-001). Passes: the CS-003 control and the five
CS-004 cells, all of them dependence that follows from how the legs are built. No cell is a result at a quoted
combo price.
| 2026-12-22 | CS-005 | NOT SUPPORTED (fails one of three parts) | Hold-out 2026-11-26 to 2026-12-20, 5,241 pair-observations at minutes 0, 5 and 10. Calibration passes: predicted against realised both-Up by thirds 0.122 / 0.104, 0.373 / 0.384, 0.709 / 0.685, largest gap 2.3 points (bar 3). Beats the product of the mids: Brier 0.1687 against 0.1783, clustered t 2.3 (bar 2). Does not beat the smaller of the two mids by the bar: 0.1687 against 0.1715, t 1.7. Mean prices against a realised 0.391: rule 0.401, product 0.307, smaller leg 0.439. So the product is about 8 cents too low, the smaller leg about 5 cents too high, and the rule about 1 cent too high; the rule is usable as a fair value with a 3-point margin but is not shown to be better than "smaller leg minus 5 cents". On the fit dates (in sample for the correlation) the top third was 6.6 points too high, so the 3-point margin is not safe in every stretch. | (this commit) |

Trial counter after this row: 29 registered, 28 judged, 1 not run (CS-001).
| 2026-12-22 | CS-006 | NOT SUPPORTED | Same-direction share, six pairs pooled, high minus low prior-volatility tercile: fit +3.5 points (79.0% low, 82.5% high, day-clustered t 2.8) against a bar of 4 points and t 3; hold-out +1.4 points (78.7% low, 80.1% high, t 0.9) against a bar of 3. By UTC hour block the difference is +1.8 points on the fit dates (t 1.9). The effect has the expected sign and is too small to move a combo's fair value by more than about 2 cents, so one correlation per pair stays. | (this commit) |

Trial counter after this row: 36 registered, 29 judged, 7 not run (CS-001 blocked by Kalshi; CS-007's six cells
paused, see the amendment of 2026-12-22).
| 2026-12-22 | CS-008 | NOT SUPPORTED (fails the calibration part) | Hold-out, 158 NBA games x 6 shapes = 948 observations. Predicted against realised by thirds: 0.091 / 0.117, 0.218 / 0.203, 0.413 / 0.364; the top third is 4.9 points high against a bar of 4. The rule beats the product of the mids: Brier 0.1646 against 0.1759, date-clustered t 3.5. By shape, predicted / realised: first-half Over + game Over 0.393 / 0.348; first-half Under + game Over 0.110 / 0.139; favourite wins + its team total Over 0.430 / 0.348; favourite wins + underdog team total Over 0.256 / 0.222; game Over + favourite team total Under 0.100 / 0.139; favourite wins + underdog covers 0.154 / 0.171. Most of the miss is in the legs, not the correlation: favourites won 59.5% of hold-out games against a pre-game price near 66%. The rule is far better than the leg product and is good to about 5 to 8 cents on 158 games, so the quote checker's sports margin is raised from 4 to 7 cents. | (this commit) |

Trial counter after this row: 37 registered, 30 judged, 7 not run.
| 2026-12-22 | CS-009 | NOT SUPPORTED | Double streak-fade signals in the quote sample: fit dates 373 pair observations, both called sides won 50.9% against a rule price of 42.2%, +8.8 points (day-clustered t 2.2), which clears the fit bar; hold-out 217 observations, 34.1% against 40.4%, -6.3 points (t -1.2), which fails. The single-coin fade in the same sample: 57.2% on the fit dates (458 signals, mean opening ask 0.527), 43.1% on the hold-out (269 signals, ask 0.503). Bought at the rule's price the combo returned +9% to +16% per dollar on the fit dates and -24% to -28% on the hold-out, whatever the fee. The sign flipped; a combo multiplies whatever the signal does, in both directions. This sample is one window in eight, so it says little about the signal itself, which predictionspecialist measures on every window. | (this commit) |

Trial counter after this row: 38 registered, 31 judged, 7 not run.
| 2026-12-22 | CS-011 | NOT SUPPORTED | Fit dates: 3,996 observations where one coin's mid was 15 cents or more from another's at minute 5 or 10; following the leading coin on the lagging one returned -1.8 cents against the lagging coin's own mid (day-clustered t -1.7), against a bar of +4. Hold-out figure in reports/CS-011.txt (read once, for the record). No threshold, minute or leader gives a positive number on the fit dates. A coin that sits apart from the others inside the window is apart for its own reasons; if anything it does not catch up. No lag to trade at minute resolution. | (this commit) |

Trial counter after this row: 44 registered, 32 judged, 12 not run (CS-001 blocked; CS-007 and CS-010 waiting on the pull).
| 2026-12-22 | CS-013 | NOT SUPPORTED | All four of BTC, ETH, SOL, XRP finished the same way in 64.5% of 3,913 fit-date windows against 64.8% predicted from the six pairwise correlations (excess -0.2 points, t -0.3), and in 62.8% of 2,384 hold-out windows against 64.8% (excess -1.9 points; 62.6% when the prediction uses hold-out pairs, so the gap is the correlations easing and not a higher-order effect). The bar was +2 points. Three-coin subsets are an identity (for three yes/no results the all-same share is fixed by the three pairwise shares), so they carry no information. A buyer of a four-leg all-Up or all-Down combo at the pairwise price lost 2% to 12% per dollar depending on the fee tier. Useful by-product: a four-leg fair value at the open is about 0.31 (all Up) and 0.33 to 0.34 (all Down). | (this commit) |
| 2026-12-22 | exploration (not a registered test) | nothing consistent | `reports/EXPLORE_single_legs.txt`: what buying each single pre-game leg at its ask returned after the single-leg fee, 36 rows (18 leg types, two samples). No leg type has the same sign with |t| >= 2 in both samples. The nearest is NBA first-half Under (won 52.7% and 55.7% against asks of 0.509 and 0.504; 0.0% and +6.9% per dollar after fee, t 0.0 and 1.2). Counted as 36 trials. Not a finding; a candidate at most. | (this commit) |

Trial counter after these rows: 46 registered cells (33 judged, 13 not run) plus 36 exploratory rows; 82 trials in all.
| 2026-12-22 | CS-014 | SUPPORTED (the simple model is good enough to price with) | A coin's first 5-minute window and its 15-minute window finished the same way in 70.4% of 13,112 fit coin-windows and 69.7% of 9,536 hold-out coin-windows, against 69.6% from the model of three equal independent moves (gaps +0.8 and +0.1 points; bars 2 and 3). Both Up: 33.5% and 34.5% against 34.8%. Reported: the middle window 69.3% and 68.1%, the last window 67.1% and 67.1% (the last five minutes matter a little less than a third, about 2.5 points under the model in both samples). Across coins, one coin's first 5 minutes with another coin's 15 minutes: 64% to 68%, nearly as strong as the same coin. Contract terms read and identical (amendment above). Fair value at the open for "first 5 minutes Up + 15 minutes Up" with both legs at 50%: 0.35, a payout of 2.86x before fee; the legs multiplied give 0.25 (4.00x). No quote of this shape has been seen, so this is a fair value and not a trade. | (this commit) |

Trial counter after this row: 48 registered cells (34 judged, 14 not run) plus 36 exploratory and 24 scenario rows; 108 trials in all.
| 2026-12-22 | CS-016 | NOT SUPPORTED (the opposite sign) | Coins finish 5-minute windows together slightly MORE often than 15-minute windows, not less: the same-way share is higher by 0.4 to 1.6 points in all six pairs on the fit dates (9,842 five-minute windows) and by 0.6 to 1.5 points in all six on the hold-out (7,154). Zero of six pairs are lower by 2 points. Latent correlations for pricing a 5-minute pair, fit / hold-out: BTC-ETH 0.90 / 0.89, BTC-SOL 0.84 / 0.80, BTC-XRP 0.78 / 0.78, ETH-SOL 0.87 / 0.83, ETH-XRP 0.81 / 0.79, SOL-XRP 0.83 / 0.81. All four the same way: 67.0% and 64.8%. A 5-minute pair is worth the 15-minute pair's value plus about half a cent. Not checked: whether ties (settled as Up on equal prices) add to the 5-minute figure. | (this commit) |

Trial counter after this row: 49 registered cells (35 judged, 14 not run) plus 60 exploratory and scenario rows; 109 trials in all.
| 2026-12-22 | CS-010 | cells 1 to 4 PASS on the re-used hold-out, confirmation pending; cell 5 not supported | A game result and a half result of the same team go together. D fit / hold-out: favourite wins + wins 2nd half +0.091 / +0.115; underdog the same +0.095 / +0.114; favourite wins + wins 1st half +0.123 / +0.100; underdog the same +0.115 / +0.080 (254 and 252 fit games, 158 hold-out; every Holm p < 0.0001). First-half winner with the opposite second-half winner: -0.005 / +0.028, no link shown. This is a fair-value fact, not a trade: "both minus ask product" is a gain only if a maker sold at the leg product, and the one quote of this shape was far above it. | (this commit) |
| 2026-12-22 | CS-007 | cells 1, 2, 5 PASS by letter on the re-used hold-out, confirmation pending; cells 3, 4, 6 not supported | D fit / hold-out: favourite's star + favourite wins +0.045 / +0.021; + game Over +0.069 / +0.050; + favourite's team total Over +0.078 / +0.042. All three shrank by a quarter to a half, and on the hold-out alone none has Holm p < 0.05 (0.63, 0.19, 0.19). Star with second scorer +0.004 / -0.033; two stars +0.009 / +0.013; underdog's star + underdog wins +0.018 / +0.015. | (this commit) |
| 2026-12-22 | CS-015 | NOT SUPPORTED | Favourite's top scorer Yes at the ask: hold-out 157 games, won 52.9% against a mean ask of 0.517, -0.005 after fee (t -0.1); bar +0.02 with t 2. The fit figure was +0.030 (t 1.0). The 56.4% that prompted the test did not repeat. | (this commit) |
| 2026-12-22 | CS-017 | NOT SUPPORTED | Seller's margin at the ask in second-half winner markets: fit +0.052 (521 quotes, t 7.6), hold-out +0.014 (362 quotes, t 4.2) against a bar of +0.02. The markets tightened: mean width 0.116 on the fit dates, 0.046 on the hold-out; the median sum of three asks went from 1.13 to 1.06. The margin is about half the width by construction when prices are centred, so it shrank with the width. Fills were never measured. | (this commit) |

Trial counter after these rows: 51 registered cells (48 judged, 3 not run: CS-001 blocked, CS-012 with the user, CS-018 waiting for fresh games) plus 60 exploratory and scenario rows; 111 trials in all.
| 2026-12-25 | CS-012 | NOT SUPPORTED | Kalshi, 60 polls on the user's machine (run 2026-12-22, 685 calls, no refusal): 4,209 combo markets, 3,402 rows kept. Cell A (every leg a different game, all before the start), n 1,025: median print / product of leg asks 0.996 (bootstrap 95% 0.994 to 0.998), 0.995 / 0.995 / 0.998 by third. Buyers do not pay a markup over the leg asks; the bar was 1.02 or more. With the taker fee the median is 1.03 to 1.06 for combos above 1 cent. Below a tenth of a cent buyers paid about twice the product (97 of the stored rows). Not judged: same-game combos 1.086, in play 0.985, no start found 1.122. | (this commit) |

Trial counter after this row: 53 registered cells (49 judged, 4 not run: CS-001 blocked, CS-018 waiting for fresh games, CS-019 and CS-020 written for the user's machine) plus 60 exploratory and scenario rows; 113 trials in all.

## Amendments (append only)

- 2026-12-21, CS-002, written after the fit results were scored and before any hold-out window was read: Polymarket
  US had no resolved DOGE 15-minute market in the fit dates (0 of 3,909 window starts), so only 6 of the 10
  registered pairs exist. By the letter the bars "8 of 10" and "9 of 10" cannot be met and that is what the verdict
  row will say. The bars are also read on the pairs that exist: (a) at least 5 of 6 inside 77% to 85%; (b) 6 of 6
  within 2 points. The trial count stays at 10.
- 2026-12-21, CS-003, pull detail fixed before any result was scored: games are listed through the venue's series
  filter (`seriesId` 2 = nfl-2025, 4 = nba-2025) instead of the all-events listing, which was too slow. A game whose
  scheduled start falls on a date is taken on that date in UTC.
- 2026-12-21, CS-003, harness fix made on the fit sample before any hold-out game was pulled: the registered
  cross-check of results against the final score disagreed on 26 of 333 games, all NFL totals. Cause: the market
  filter for "full-game total" also matched NFL team-total markets. The filter now takes only the three exact
  full-game types; the NFL fit games were pulled again and the cross-check agrees on 333 of 333. The first, wrong
  table is kept as `reports/CS-003_fit_v1_nfl_total_bug.txt`. NBA rows did not change.
- 2026-12-22, source refusal on Polymarket US: `gateway.polymarket.us` answered 429 on a `/v1/markets/{slug}/book`
  read at about 03:31Z, while four CS-007 pull workers and a live-quote script were running together. All reads of
  that host were stopped at once and none was retried. CS-007 has 36 of 262 fit games pulled and nothing scored; it
  resumes no sooner than an hour later, with one worker. `reports/LIVE_SHEET.md` from that run holds no prices.

## Observed quotes (not registered tests; a person read them off the app, nothing was bought)

| date | combo | legs shown | payout shown | all-in cost per $1 of payout | fair value by the CS-005 rule | reading |
|---|---|---|---|---|---|---|
| 2026-12-22 | Polymarket US app, BTC Up + ETH Up, same 15-minute window, in progress | BTC Up 39%, ETH Up 42% | 2.83x ($10 pays $28.30) | 0.353. The docs say a cash request includes the combo taker fee; at the app's first tier that is a quote of about 0.325 plus 0.028 of fee | 0.329 if the shown prices are mids, 0.319 if they are asks one cent above mid. Legs multiplied: 0.164. Smaller leg: 0.39 | The quote sits on fair value, twice the leg product. The maker prices the correlation. The buyer pays fair value plus the fee: about 2.5 to 3.5 cents per $1 of payout, 7% to 10% of the stake. No trade. |
| 2026-12-22 | same app, a two-pick combo, legs not visible on the screen | not shown | 3.15x ($5 pays $15.75) | 0.317 | cannot be scored without the legs; it is what the rule gives for two legs near 0.37 to 0.39 plus the fee | not scored |
| 2026-12-22 | Polymarket US app, NBA IND at LAL, in play at the end of the first quarter (LAL ahead 32-20): Lakers -5.5 first-half spread + Lakers -2.5 second-half spread | 81%, 51% | 2.44x ($10 pays $24.35); 2.43x on the $5 screen | 0.410 to 0.412; net of the tier-1 combo fee (0.029) the maker's price is about 0.381 | No measured value: this shape (one team's first-half and second-half spreads, in play) is not in CS-003 or CS-004. Legs multiplied: 0.413 as shown, about 0.40 if the shown prices are asks. With independent legs fair is 0.40 to 0.41; each 0.1 of correlation moves it about 1.3 cents | The maker's own price (0.381) is below the leg product, so the maker is pricing the two halves as slightly negatively related or shading for a fast-moving in-play quote. All-in, the buyer pays about the leg product. No edge visible; not scored as a trade because the desk has no joint frequency for this shape and the legs were in play. |
| 2026-12-22 | Polymarket US app, NBA TOR at WAS, pre-game (starts 2026-12-22 22:00Z): Wizards to win + Wizards win the second half (three-way market including OT) | 49%, 54% (the second-half market showed TOR 61%, Tie 14%, WAS 54%, summing to 129%, so 54% is a wide ask) | 2.13x ($10 pays $21.26) | 0.469; net of the tier-1 combo fee (0.030) the maker's price is about 0.440 | No measured value for this shape. A simple model (game margin = first half + second half, halves independent, so the latent correlation is 0.71) gives 0.35 to 0.37 with the second-half leg at a realistic 0.45 to 0.50, and 0.40 even if the second-half leg really were 0.54. Legs multiplied: 0.265 | The buyer pays 0.47 for something worth about 0.36 to 0.40: 7 to 11 cents over, 15% to 23% of the stake. No trade for a buyer under any reading of the legs. This is the first slip where the maker's price is clearly above the estimate; it is the seller who is paid. The model is not a registered test. |
| 2026-12-22 | Polymarket US web, NBA TOR at WAS, pre-game: Wizards to win + game Over 223.5 (probe 6 of reports/QUOTE_PROBES.md: two legs CS-003 found unrelated) | 52%, 45% (Over's other side showed 56%, so the Over mid is 0.445) | 3.90x ($1.00 pays $3.90) | 0.256; net of the tier-1 combo fee (0.025) the maker's price is about 0.231 | Legs multiplied at the asks shown: 0.234. At mids: about 0.227 (Wizards mid taken as 0.51) | The maker's price net of fee sits on the product of the leg asks: no markup of its own on an uncorrelated pair. The buyer's whole cost over fair value is about 3 cents per $1 of payout (11% of the stake), nearly all of it the fee. No trade. For the selling ideas this says there is no maker margin to share on uncorrelated shapes; any margin is in the correlated ones. |
| 2026-12-22 | Polymarket US web, 15-minute crypto, window in play: BTC Up + ETH Up + SOL Up + XRP Up (probe 4 of reports/QUOTE_PROBES.md) | 78%, 71%, 72%, 75% (SOL's other side showed 29%) | 1.56x ($1.00 pays $1.56) | 0.641; net of the tier-1 combo fee (0.030) the maker's price is about 0.611 | Four-variate normal with the fit-date pairwise correlations: 0.584 with the legs at the asks shown, 0.577 at mids, 0.565 if every mid is 1.5 cents under its ask. Legs multiplied: 0.299. Smallest leg: 0.71 | The maker's price net of fee is about 3 cents above the model (0.611 against 0.58), where the two-leg quote sat on it; the buyer pays 0.641 for about 0.58, 6 cents over, 9% to 10% of the stake. No trade. The 3-cent gap equals this desk's error margin for crypto and the four-leg model was checked at the open only (CS-013), not in play, so "four legs are marked up more than two" is a hint from one slip and not a finding. |
| 2026-12-22 | Polymarket US web, NBA TOR at WAS, pre-game: Wizards +1.5 first-half spread + Wizards -1.5 full-game spread | 57%, 50% (the full-game spread's other side showed 51%) | 2.39x ($1.00 pays $2.39) | 0.418; net of the tier-1 combo fee (0.029) the maker's price is about 0.389 | No measured value for this shape. Model (game margin = two independent halves, latent correlation 0.71): 0.399 at the asks shown, 0.391 at mids; 0.37 to 0.42 for correlations from 0.6 to 0.8. Legs multiplied: 0.285 | The maker's price net of fee sits on the model value. The buyer's cost is the fee, about 3 cents per $1 of payout (7% of the stake). No trade. Same game and same family of shape as the "win + win second half" slip, which looked overpriced: the difference is that this slip's legs are liquid spread markets with tight prices, and that one's second leg was a wide three-way market. |
| 2026-12-22 | Polymarket US web, NBA TOR at WAS, pre-game: game Over 219.5 + first-half Under 107.5 (probe 5 of reports/QUOTE_PROBES.md; a measured shape, CS-004 pair 2) | 55%, 47% (the game Over's other side showed 46%) | 5.72x ($1.00 pays $5.72) | 0.175; net of the tier-1 combo fee (0.019) the maker's price is about 0.156 | Rule from the fit dates (latent correlation -0.77): 0.119 at the asks shown, 0.111 at mids. On the hold-out the same shape with legs near 50% came in at 0.139 against 0.110 predicted, so a fair range of about 0.11 to 0.15. Legs multiplied: 0.259 | The maker does price the negative correlation: 0.156 against a leg product of 0.259. Its price net of fee is at the top of, or 1 to 4 cents above, the fair range; the buyer pays 0.175 for 0.11 to 0.15, 3 to 6 cents over (15% to 35% of the stake). No trade for a buyer. The gap is inside this desk's 7-cent sports margin in cents, but large against a 16-cent price: low-priced correlated shapes are where the maker's margin is biggest in proportion. |
| 2026-12-22 | Polymarket US web, ITF women's tennis, two different matches, both in play: Desai to win (third set starting) + Jakupovic to win (first set) | 21%, 92% (other sides showed 80% and 9%, so mids 0.205 and 0.915) | 4.84x ($1.00 pays $4.84) | 0.207; net of the tier-1 combo fee (0.021) the maker's price is about 0.185 | Two different matches, taken as unrelated: legs multiplied 0.193 at the asks shown, 0.188 at mids | The maker's price net of fee is at or a little under the product of the leg mids: no markup on an unrelated cross-match pair, as on the unrelated NBA pair. The buyer's cost is the fee, about 2 cents per $1 of payout (9% to 10% of the stake). No trade. In play, so the legs move point by point and a screenshot is stale within seconds. |
| 2026-12-22 | Polymarket US web, the same two ITF matches a moment later, the opposite sides: Milovanova to win + Patil to win, both in play | 80%, 9% (other sides showed 21% and 92%, so mids 0.795 and 0.085) | 15.50x ($1.00 pays $15.50) | 0.0645; net of the tier-1 combo fee (0.0085) the maker's price is about 0.0560 | Two different matches, taken as unrelated: legs multiplied 0.072 at the asks shown, 0.0676 at mids | The first slip whose all-in cost (0.0645) is under the product of the displayed mids (0.0676), by 0.3 cents per $1 of payout, about 5% of the stake. Treated as a suspect reading and not as an edge, for three stated reasons: (1) the leg percentages are whole cents, and the longshot's true price could be anywhere from 8 to 9 cents, which alone moves the product by 6% either way; the maker's price implies about 7.0% for the longshot; (2) both matches were in play and the score in the second match had moved a point in the longshot's disfavour between the two screenshots; (3) one slip. No trade. Follow-up probe set: the four exhaustive combos of two pre-match two-way markets, read together. |
| 2026-12-22 | Polymarket US web, four-corner check (probe 9) on two pre-match ITF men's tennis matches starting together, Tuna v Di Vita and Gschiel v Ugel; leg prices unchanged across the four screenshots | Tuna 21%, Di Vita 80%, Gschiel 92%, Ugel 9% | Tuna+Gschiel 4.92x; Di Vita+Gschiel 1.33x; Tuna+Ugel 38.74x; Di Vita+Ugel 10.52x | 0.2033, 0.7519, 0.0258, 0.0951: a certain $1 costs 1.076 | Net of the tier-1 combo fee the four maker prices are about 0.182, 0.721, 0.022, 0.083, summing to 1.008; products of leg mids are 0.188, 0.727, 0.017, 0.068 (sum 1.000) | No model in this reading: buying all four corners loses 7.1% of the outlay, and of the 7.6 cents over $1 about 6.7 are the app fee and under 1 is the maker. The maker's four prices sum to about 1.01, so it is close to fair as a set, but it tilts: about 1% to 3% under the leg product on the two corners that contain the 92% favourite and 23% to 27% over it on the two that contain the 9% underdog (its prices imply about 10.5% for that player and about 90% for the favourite). Nothing to buy. Two partial sets on the same evening (Afanasjevs with Tuna or Di Vita: 0.157 + 0.592 = 0.749 against a single at 0.70 plus fee) read the same way. |
| 2026-12-22 | Polymarket US web, table tennis, two different matches in play: Miklukha to win + Kocvara to win | 77%, 96% (other sides 31% and 6%, so mids about 0.73 and 0.95) | 1.37x | 0.730; net of the tier-1 combo fee (0.031) about 0.699 | Taken as unrelated: legs multiplied 0.739 at the asks, 0.694 at mids | On fair value. No trade. Recorded late. |
| 2026-12-22 | Polymarket US web, ITF tennis, pre-match: Afanasjevs + Tuna; Afanasjevs + Di Vita (half of a four-corner set, not completed) | 70%, 21%; 70%, 80% | 6.37x; 1.69x | 0.157; 0.592 (net about 0.139; 0.562) | Legs multiplied at mids 0.142; 0.553 | On fair value. No trade. Recorded late. |

One quote is one quote. It is the first evidence on the question this desk could not answer from public data, and it
says the simple hope (makers price crypto combos near the leg product) is wrong on this venue.
- 2026-12-22, correction to the observed-quote row for TOR at WAS: the game's scheduled start is 2026-12-23 00:00Z
  (7:00 PM ET), not 22:00Z as written there. Nothing else in the row depends on it.
- 2026-12-22, 04:43Z: reads of gateway.polymarket.us resumed with one worker at one call a second, per Mandel's
  limits. CS-007's remaining games and CS-010 are pulled in one pass per game (`harness/cs010_pull.py`).
- 2026-12-22, correction to the observed-quote row for "Wizards +1.5 first-half spread + Wizards -1.5 full-game
  spread": the model values were mistyped. Computed: 0.408 at the asks shown and 0.400 at mids for a latent
  correlation of 0.71; 0.38 to 0.43 for correlations from 0.6 to 0.8. So the maker's price net of fee (0.389) is
  about 1 cent under the model, and the buyer's all-in cost (0.418) is about 2 cents over it, 4% of the stake.
  The reading is unchanged: on fair value within the error, no trade.
- 2026-12-22, scenario (not a test, no verdict): `reports/SELL_SCENARIO.txt`, what a seller of four same-game
  shapes would have made on the 158 hold-out games at this desk's fair value plus 0, 2, 4 and 7 cents, unhedged
  and hedged with one leg bought at its ask. Readings: (1) on the two negatively related shapes a seller needs
  about 4 cents over the rule just to break even, which is where the one observed quote of that shape sat, so
  the maker's margin there is not shown to be profit; (2) on the two positively related shapes a seller at the
  rule's price made 3 to 7 cents (t 0.9 and 1.9), which is the same leg bias CS-008 found and not a separate
  result; (3) hedging with a leg cut the swing from 0.48 to 0.29 on first-half Over + game Over but cost about
  8 cents, because the hedge leg pays its own spread and fee and, in this sample, lost. 24 rows, counted as trials.
- 2026-12-22, CS-014 before its hold-out is read: the 5-minute series' first complete 15-minute window is
  2026-10-22 16:30Z, so the fit sample runs from there through 2026-11-25 (13,112 coin-windows). Contract terms
  read for a 5-minute and a 15-minute BTC market of the same start: same source (CF Benchmarks BRTI), same rule
  for the boundary price (average of 60 prices in the last minute before the time), Up on greater-or-equal. The
  first 5-minute window and the 15-minute window therefore share their start price. Fit table committed at 64cccbd.
- 2026-12-22, hold-out reuse (raised by Mandel, accepted). The 158 NBA hold-out games (2026-11-26 to 2026-12-20)
  have already been read by CS-003, CS-004, CS-008, the single-leg exploration and the seller scenario. CS-007,
  CS-010 and CS-015 read new markets (player points, half winners) but on the same games, whose known features
  (favourites won 59.5% against about 66% priced; Overs ran low) bear on every favourite-side leg. Written before
  those three hold-outs are scored: (1) their hold-out results will be labelled "re-used hold-out, sixth read of
  these games" and are not enough on their own to call a cell supported for trading; (2) a fresh confirmation
  sample is named now: NBA games starting 2026-12-21 through 2027-01-20, pulled and read once on or after
  2027-01-21, same statistics and bars as each registration's hold-out; (3) a cell counts as confirmed only if it
  passes on both.
- 2026-12-22, wording on the observed quote "Wizards to win + Wizards win the second half" (raised by Mandel,
  accepted): the statement that it was overpriced rests on one quote, the CS-010 fit sample only (hold-out unread
  at the time of writing) and an assumed price for the second leg, whose market's three asks summed to 129%. It
  is a hint and not a finding until the hold-out and the fresh sample are read.
- 2026-12-22, CS-012 status: approved by Mandel at 05:47Z (commit ac25823); the run line is with the user. Its
  summary will appear on branch kalshi/status. The venue's documented limit for Polymarket US is 25 requests a
  second per source address (per Mandel; not read by this session); this desk keeps one worker at one call a second.
- 2026-12-22, correction: the number of app quotes with both legs visible is sixteen, not thirteen as stated in the
  report, a code comment, a commit message and a message to Mandel. The report also said no quote was below fair
  value after the fee; Milovanova + Patil was (see its row). `harness/maker_rule.py` compares all of them with the
  rule: ratios from 0.78 to 1.31. It is a description made after seeing the quotes, not a test.
- 2026-12-22, clarification on the seller scenario: the "about 8 cents" cost of the hedge is mostly the hedge leg
  losing in that sample (first-half Overs won 44.3% against asks of 50.7%). Its spread and fee are about 2 cents.
- 2026-12-25, 07:00:25Z: gateway.polymarket.us answered 429 on a /book read (about nine calls in 25 seconds, from two
  scripts run back to back, so the one-call-a-second pace was not enforced between them). Stopped, no retry, no
  further call that day, Mandel told. Both refusals so far were on /book; later scripts read best bid and ask from
  /v1/events instead. One price was read first: BTC 15-minute, 07:00Z window, 0.49 bid, 0.50 ask.
