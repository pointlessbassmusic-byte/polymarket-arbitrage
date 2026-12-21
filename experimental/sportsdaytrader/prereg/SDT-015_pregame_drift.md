# SDT-015 Pre-game drift: does a move made the day before continue, or reverse, into the start?

Registered 2026-12-21, before any pre-game print older than 15 minutes before the start was read. A daily
window idea: a price that moved between a day out and six hours out either keeps going into the close
(late money follows early money) or comes back (early movers overshoot).

## Claim
Two-sided on purpose, both directions registered: (momentum) buying the side that rose between T - 24 h and
T - 6 h, five hours before the start, beats the closing price; or (fade) buying the side that fell does.

## Venue and data
Main-CLOB tape (Data API v2), walked back to 27 hours before the listed start. Population: every resolved
NBA, NFL and NHL moneyline with `gameStartTime` in [2026-09-01, 2026-12-20). Soccer is left out: three thin
books a match. A market is dropped and counted if its tape walk is short.

## Definitions (all fixed here)
- T: Gamma `gameStartTime`. Series: price of the book's first token; a print of the second token at p
  counts as 1 - p.
- P24: median series price of prints in [T - 26 h, T - 22 h). P6: median in [T - 7 h, T - 5 h). Each needs
  at least 3 prints; P24 must lie in [0.10, 0.90].
- Drift d = P6 - P24. Momentum token: the first token if d >= threshold, the second if d <= -threshold.
  Fade token: the other one.
- Entry: the first taker BUY print of the chosen token in [T - 5 h, T - 4 h), at q, fee = own rate x q x
  (1 - q). No such print: no trade.
- Closing-line value: median price of the chosen token's side in [T - 15 min, T) (at least 3 prints), minus
  q, minus the fee. No exit cost is charged.
- Hold return: payout - q - fee.

## Family and statistic
2 directions x 2 thresholds (2c, 4c), three sports pooled = 4 cells. Mean closing-line value in cents per
share, standard error clustered by game, one-sided Holm over the 4.

## Null
Mean closing-line value <= 0 in both directions: the price six hours out already holds what the earlier
move knew.

## Pass bar (per cell)
n >= 200 trades in >= 150 games, mean > 0, Holm-adjusted p < 0.05, same sign in both date halves, and a
hold return that is not negative. Under the minimum n: INCONCLUSIVE.

## Also reported, not judged
- Per sport; gross value before the fee; how often a 2c or 4c drift occurs; entry print sizes.
- Regression slope of (close - P6) on (P6 - P24) over all games with both medians, clustered by game.

## Leak checks
- Drift uses prints before T - 5 h; entry is at or after T - 5 h; the close window is the last 15 minutes.
- A wrong `gameStartTime` (OVERLOOKED item 9) would put in-play prints in the close window; games whose
  close-window median differs from the last pre-window median by more than 15c are listed.

## What I had already seen
SDT-012 read the last 10 minutes before the start for these games. Nothing earlier has been read.

## Prior
Mine: 0.05 for either direction. The fee is about 1.2c at even money, and SDT-012's opening-line result
(buying against the move from open to close lost 4.5c held to the end) hints that if anything pays it is
momentum, but that used the close itself as the signal.
