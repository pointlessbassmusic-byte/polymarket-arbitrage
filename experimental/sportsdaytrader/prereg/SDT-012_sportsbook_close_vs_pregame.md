# SDT-012 Sportsbook line against the pre-game price: buy what the book says is cheap, hold to resolution

Registered 2026-12-21, before any pre-game print or sportsbook line was read for this test. Only the presence
of the field was checked: ESPN's keyless game summary carries a `pickcenter` block with DraftKings opening
and closing moneylines for NBA, NFL, NHL and soccer.

## Claim
Just before the start, when the de-vigged DraftKings closing probability of an outcome is at least 2c above
what it costs on Polymarket (ask plus fee), buying it and holding to resolution earns a positive return: the
sportsbook close is the sharper price and Polymarket's gap to it is mispricing, not information.

## Venue and data
Main-CLOB tape (Data API v2), walked back to 15 minutes before the start. ESPN summary `pickcenter[0]`
moneyline `close` odds (home, away, and draw for soccer). Population: SDT-008's, every resolved moneyline for
NBA, NFL, NHL and the six soccer competitions with `gameStartTime` in [2026-09-01, 2026-12-20). A game is
dropped and counted if it does not match exactly one ESPN event, has no closing moneyline for every outcome,
or its tape walk is short. Soccer needs all three books.

## Definitions (all fixed here)
- T: the ESPN event start time.
- Book probability: American odds to implied probability, then divided by the sum over the game's outcomes
  (two-way, or three-way for soccer).
- Outcomes: for NBA, NFL and NHL the two team tokens of the one book; for soccer the Yes token of the home,
  draw and away books.
- Polymarket price q: the last taker BUY print of the outcome's token in [T - 600 s, T), with q in
  [0.03, 0.97]. No such print: no entry for that outcome.
- Edge: book probability - q - fee, fee = the book's own `feeSchedule.rate` x q x (1 - q).
- Trade: buy at q when edge >= threshold. Return per share: payout - q - fee. No exit.

## Family and statistic
4 groups (NBA, NHL, soccer, all sports pooled including NFL) x 2 thresholds (2c, 4c) = 8 cells. Mean return
in cents per share, standard error clustered by game, one-sided Holm over the 8.

## Null
Mean return <= 0: Polymarket's pre-game price is at least as good as the sportsbook close.

## Pass bar (per cell)
n >= 200 entries in >= 150 games, mean > 0, Holm-adjusted p < 0.05, same sign in both date halves. Under
the minimum n: INCONCLUSIVE. A pass is a candidate only (see the caveat below).

## Also reported, not judged
- Calibration of both prices on all entries: Brier score and log loss of q and of the book probability.
- Mean edge at entry against mean realised return (how much of the gap is kept).
- Reverse control: outcomes with edge <= -2c bought anyway. The claim predicts they lose.
- The same rule against the DraftKings opening line, as description.
- Entry print sizes; return at the Polymarket US fee coefficients.

## Caveats written before the run
- The closing line is the book's price at the start; the Polymarket print is up to 10 minutes earlier. Late
  team news can move the close after the print, which leaks a few minutes of hindsight into the edge. A pass
  therefore counts only as a reason to record live lines forward (ESPN's scoreboard shows current odds for
  upcoming games, keyless) against Polymarket US books; it is not a strategy by itself.
- Proportional de-vigging overstates longshots slightly, so the >= 4c cells at low q deserve suspicion.
- A very good result against a liquid market is a leak until the leak is found: check outcome-to-team
  mapping on ten games by hand, and that T is the real start.

## Prior
Mine: 0.15 that any cell passes. Sportsbook closes are the usual benchmark for sharpness, and Polymarket
pre-game books are liquid in the NBA but thin in soccer draws; the fee (about 1.2c at 0.5) eats a 2c gap.
