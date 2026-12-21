# SDT-008 In-play near-certainty: buy the side that first trades at 0.90 or more in play and hold to resolution

Registered 2026-12-21, before any in-play tape was read for this test. My own item 7 in
`reports/OVERLOOKED.md`. The desk tested favourites pre-game only; SDT-001 tested the carry after the final.
This is the stretch between: the leader late in the game.

## Claim
A moneyline side that trades at 0.90 or more in play is underpriced (favourite-longshot bias), so buying it
at the ask and holding to resolution earns more than the price and the taker fee.

## Venue and data
Main-CLOB tape (Data API v2, newest-first cursor walked back to the start time). Population: every resolved
moneyline in Gamma for NBA, NFL, NHL and six soccer competitions (EPL, La Liga, Bundesliga, Serie A, Ligue 1,
Champions League) with `gameStartTime` in [2026-09-01, 2026-12-20), the SDT-001 tail population. Payout per
token from Gamma `outcomePrices` (a 50/50 resolution pays 0.5). Fee: each market's own `feeSchedule.rate`
x q x (1 - q). A market is dropped and counted if its payout or `finishedTimestamp` is unreadable, if its
tape walk does not reach the start time, or if `finishedTimestamp` is not later than start + 45 min.

## Definitions (all fixed here)
- In play: prints stamped in [gameStartTime + 30 min, finishedTimestamp - 120 s). The first 30 minutes are
  skipped because start times can be wrong (OVERLOOKED item 9). The last 120 s are skipped because the venue's
  final stamp trails the real final by a median 24.5 s (SDT-001), and a buy after the whistle is SDT-001's
  trade, not this one.
- Tokens: both outcome tokens of every moneyline market (for soccer, Yes and No of each of the three books).
- Bands: B1 [0.90, 0.95), B2 [0.95, 0.97), B3 [0.97, 0.99), B4 [0.99, 0.995].
- Entry: for each token and band, the first taker BUY print of that token in play with price q in the band.
  One entry per token per band. The rule uses only the price and the clock, so a live reader could apply it.
- Return per share: payout - q - fee(q). No exit is made.
- Groups: NBA, NFL, NHL, soccer (pooled), and all sports pooled.

## Family and statistic
5 groups x 4 bands = 20 cells. Per cell: mean return in cents per share, standard error clustered by game
(all tokens and books of one game are one cluster), t, one-sided Holm-adjusted p over the 20.

## Null
Mean return <= 0: the price is fair or rich once the fee is paid.

## Pass bar (per cell)
n >= 150 entries in >= 100 games, mean > 0, Holm-adjusted p < 0.05, and the same sign in both date halves
(games split at the median start time). A cell under the minimum n is INCONCLUSIVE, never a pass. The test
FAILS overall if no cell passes. A pass is only a candidate: the tape is the main CLOB, which a US person
cannot trade, so it would need its own forward record on Polymarket US books before anything else.

## Also reported, not judged
- Loss rate per cell against the rate the entry price implies (1 - mean q), with a Clopper-Pearson 95% upper
  bound on the loss rate.
- The same return at the Polymarket US fee coefficients 0.0695 and 0.11.
- Entry print size (median and total dollars) per cell, as a rough capacity figure.
- Entries split by minutes before the final stamp (over 30, 10 to 30, under 10). This uses hindsight and is
  description only.

## Controls and leak checks
- Mirror control: the first taker SELL print of a token at 0.90+ in the same bands, scored as a short held to
  resolution (q - payout - fee). If both the buy and the mirror "pay", the method is leaking.
- No print stamped at or after finishedTimestamp - 120 s can be an entry; the harness asserts it.
- The payout is read from the resolution, never from the tape.
- A very good result against a liquid book is a leak until the leak is found: check that losing games are in
  the population (a market with an unreadable score is not dropped, only one with no payout) and that the
  token-to-payout mapping is right by spot-checking five losses by hand against the score.

## What I had already seen
SDT-001 read these markets' post-final prints and resolutions. SDT-003 and SDT-006 read in-play tapes for a
subset (120 NBA/NFL games, NHL and soccer goals) and scored short-horizon markouts only. No band calibration
or hold-to-resolution return from an in-play entry has been computed or looked at.

## Prior
Mine: 0.03 that any cell passes. At 0.97 the most a share can earn is 3c and one loss costs 97c, so a
standard deviation near 17c per share leaves a standard error of about 0.5c at n 1,000; only an edge well
over 1c per share is detectable. The likelier outcome is a calibration table that says the band is fair to
slightly rich, which still tells the desk whether a late leader is worth holding or selling.
