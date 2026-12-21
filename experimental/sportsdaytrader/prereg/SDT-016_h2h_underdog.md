# SDT-016 Head-to-head underdog: is an underdog that has held its own against this opponent underpriced?

Registered 2026-12-21, before any head-to-head record was built or joined to a price. The line comes from
the user through Mandel (Mandel's T-968 on tennis closing odds is unrun because its source refused the
download). Their example: a player who is 1-1 against the opponent, priced at 30%.

## Claim
In the NBA and NHL, an underdog priced at 0.35 or less whose team has won at least half of this season's
earlier meetings with the same opponent (at least 2 meetings) wins more often than its price says, by enough
to pay the fee: a simple history rate the price is supposed to have missed.

## Venue and data
Main-CLOB tape for the price; Gamma resolution for the payout; ESPN keyless scoreboards for every day from
2025-10-01 for the season's results. Population: every resolved NBA and NHL moneyline with `gameStartTime`
in [2026-03-01, 2026-12-20) (the SDT-009 and SDT-008 populations). A game is dropped and counted if it does
not match exactly one ESPN event or its tape walk is short.

## Definitions (all fixed here)
- T: the ESPN event start. Price q of a team: the last taker BUY print of its token in [T - 600 s, T)
  (SDT-012's rule). Underdog: a team with q <= 0.35 and q >= 0.03. No such print: the game is not used.
- Season: 2025-26 is 2025-10-01 to 2026-08-31; 2026-27 starts 2026-09-01.
- Earlier meetings: completed ESPN games between the same two teams, earlier in the same season, regular
  season or play-offs only (ESPN season type 2 or 3; pre-season games do not count as history, though a
  pre-season game can be a priced game).
- Classes for the underdog: H (2 or more earlier meetings, won at least half), L (2 or more, won under
  half), N (no earlier meeting). One earlier meeting: reported, in no judged or control cell.
- Return per share: payout - q - fee, fee = the book's own `feeSchedule.rate` x q x (1 - q).

## Family and statistic
Class H in NBA, in NHL, and pooled = 3 cells. Mean return in cents per share (and win rate minus mean price),
standard error clustered by game, one-sided Holm over the 3.

## Null
Mean return <= 0: the price already holds the head-to-head record along with everything else.

## Pass bar (per cell)
n >= 100 games, win rate at least 3 points over the mean price, mean return > 0 with Holm-adjusted p < 0.05,
positive in both date halves. Under the minimum n: INCONCLUSIVE. I expect the cells to be thin and will
report n before anything else.

## Controls, reported not judged
- Class L and class N, same statistic. If H, L and N all sit the same distance from the price, the
  head-to-head record is doing nothing and any gap is the ordinary underdog calibration.
- Class H restricted to play-off games (a series is where repeat meetings pile up).
- All underdogs at 0.35 or less, as the base rate.

## Not attempted here
Tennis. I hold no settled tennis moneylines with prices (only this session's live ticks), so the user's own
example cannot be tested from my data; building it needs a settled-match price source first.

## Prior
Mine: 0.03. Two to four meetings are a tiny sample next to what the price already uses, and SDT-012 found
the pre-game price as well calibrated as a major sportsbook's close.
