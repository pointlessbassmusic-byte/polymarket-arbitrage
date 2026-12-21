# What the desk has overlooked (sportsdaytrader's own list)

2026-12-21. Ordered by how much each changes what the desk should do next, not by how likely it is to pay.
Priors are mine and are for "survives real costs on a US-legal venue".

## Venue facts the tests so far did not use

1. **The fee table in the brief is stale.** Gamma today shows `feeSchedule.rate` 0.05 and `rebateRate` 0.15 on
   NBA and NFL moneylines (every market since 2026-12-10), not 0.03. Any costed result that hard-coded 0.03
   for those two leagues understates the taker fee by 0.5c at mid. Read the rate per market, as
   `harness/common.fee_rate` does.
2. **Polymarket US trades on a 0.01 tick; the main CLOB on 0.001.** Seen on the US books today: five-figure
   share counts at each one-cent level. So on the live venue the spread is one tick almost always, the queue
   is long, and the main CLOB shows a ten-times finer price for the same game. Two untested questions follow:
   (a) does the main CLOB's mid inside the US one-cent spread predict which US touch gets hit next? A
   keyless forward recorder of both books answers it, and it is a reference-price question, the only class
   that has paid here. If yes, the touch-maker joins the US bid only when the main mid sits near the US
   ask. Proposal for Kelly's arm, not a new executor. Prior 0.15. (b) where does the US post-final bid sit
   on a 0.01 grid (0.99)? One evening of public book reads.
3. **Polymarket US lists moneylines only** (one book per game, three per soccer match). The main CLOB lists
   about 500 markets per NBA game (spreads, totals, quarters, props, exact margin). Every idea on those
   has no US-legal Polymarket venue; Kalshi is the US venue for spreads and totals. Do not spend research
   on main-CLOB side markets unless the target venue is named first.
4. **Matching delay.** NFL, NHL and soccer moneylines carry `secondsDelay` 1 on the main CLOB; the NBA
   carries 0. A marketable order waits a second there. In-play taker studies that enter "at the first print
   after stamp + L" already include it, but any future book-based fill simulation must add it.
5. **`clearBookOnStart` is true on every sports moneyline.** All resting orders are cancelled at the start.
   Untested: the first minutes after the clear. Who re-quotes first, how wide is the book, and what does a
   resting quote placed in that window mark out at? It is the one moment the queue is empty for everyone,
   which is exactly the touch-maker's problem (Result 15 addendum 3). Prior 0.10; main-CLOB tape can score
   it now, the US version needs the keyed tape.
6. **The venue publishes its own game state.** Gamma events carry `live`, `score`, `period`, `ended` and
   `finishedTimestamp` for every sport it lists, keyless. Its final stamp trails ESPN's last play by a
   median 24.5 s. That is a free cross-sport state feed for forward recorders (tennis game scores, soccer
   goals) and the right anchor for anything "after the final".

7a. **Polymarket US facts read on 2026-12-21, added during SDT-007.**
   - `feeCoefficient` reads 0.11 on every market checked (NHL, EPL, CBB, ITF, UTR, CS2, KHL); the desk's
     constant is 0.0695. Kelly is confirming against a real fill.
   - The gateway publishes live tennis state to the point, keyless: `eventState.score` (for example
     `3-6, 1-1:15-30`) and `tennisState.servingTeamId`.
   - That feed can glitch: one tick read `0-0:0-0` in the middle of a set at 4-4 and corrected itself 15 s
     later. Anything reading it should ignore a score that goes backwards.
   - Some ITF women's matches play the deciding set as a match tiebreak (seen as `3-6, 6-4, 0-0:8-3`).
   - Zombie events: a few matches stay listed as live with a game state last updated a day earlier.
   - `/v1/markets/{slug}/book` carries `sharesTraded`, `lastTradeQty` and `lastTradeSetTime`: a partial trade
     counter on a venue with no public tape.
   - Quotes flicker: 10 of 14 paper signals were gone within 3 seconds.

## Tests nobody has run

7. **Late-game near-certainty.** SDT-001 shows the last asks are lifted in the seconds around the final. The
   live version of "carry" is the favourite at 0.97 or more in the last minutes. The desk tested favourites
   pre-game only. One registered calibration pass on the tape is cheap (thousands of games): buy at a
   taker-BUY print of 0.97+ in the last N minutes before the venue's final stamp, hold to resolution, count
   the comebacks. Price-only rules start from a negative base rate, so prior 0.05, but the tail is measurable
   directly here, which it was not for SDT-001.
8. **In-play soccer between goals.** With no goal, the draw and the leader drift on a clock. A Poisson
   fair value needs only score and minute (both keyless, with stamps). Is the book's drift between goals
   the model's drift, and does a resting quote earn the time decay net of goal jumps? It is the soccer twin
   of item 7 and its data exists today. Prior 0.05.
9. **Kickoff-time errors.** `gameStartTime` is the anchor for every pre-game measure, and the sports repo
   found Kalshi MLB starts up to 3.5 h late. Nobody has measured how often Polymarket's `gameStartTime`
   differs from ESPN's start, or whether "pre-game" samples contain in-play prints because of it. A hygiene
   check, not a trade; it protects every T-minus study.
10. **Hold versus exit, as a measured rule.** Every arm that closes a position before resolution pays a
    spread and often a fee to do it. With a 0.085% resolution tail and a 16-minute median wait, the default
    for a position that is winning at the final is to hold. Whether the same holds for exits in play (sell at
    the bid against holding to the end) has not been costed from the desk's own fills.
11. **Capital turnover as the day trader's unit.** Tests are judged per trade. A same-day book is limited
    by how many times a dollar can be used in a day: resolution takes 16 minutes at the median, 27 at the
    90th percentile and up to 5.6 hours. Any candidate that passes should report edge per dollar-day, not
    only per fill.
12. **Sparse tapes.** A $4.9M NBA moneyline printed 7,129 trades in total, and the median game in SDT-003 had
    one in-play print every six seconds, stamped to the second. Markouts "to the median print 60-180 s later"
    rest on a handful of prints, and sub-5-second lags are inside the stamp's error. Book snapshots, not
    prints, should mark any future short-horizon study; that needs a recorder.

## Checked and not worth a test

- **A post-final maker bid.** The top-tick bid already takes 99.8% of the post-final selling; one tick lower
  earns $41 a month across nine leagues (SDT-001 report).
- **Pre-game cross-line arbitrage on the main CLOB.** See SDT-005.
- **Tennis outright overround and series-versus-games products** (brief 5c): the later games are not listed
  until the earlier ones finish, so the "product" is a model price, not a package. It is a model test in
  disguise, and models lose to this market (Results 2, 5, 8, 9).

## Not looked at, and why

- Combos and RFQ on the main CLOB (`comboStatus`, `rfqEnabled` fields exist): the quote side is not keyless.
- Liquidity and holding rewards fields on main-CLOB markets: not a US venue; Kalshi's version failed
  (ledger 2026-10-03). Whether Polymarket US runs a maker programme is a documentation read for Mandel.
- Table-tennis fast leagues: rule 9.
