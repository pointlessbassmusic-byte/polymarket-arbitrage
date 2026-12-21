# SDT-003 No-event moves in play: fade a 3c move that has no play behind it

Registered 2026-12-21, before any tape or play-by-play for this test was read. Brief item 3. The complement
of Results 23, 25 and 27, which scored scoring plays only.

## Claim
An in-play move of 3c or more in a moneyline with no play in the feed behind it is a liquidity shock that
reverts, so fading it earns a positive markout at +1, +5 or +15 minutes, as a maker (no fee) or a taker.

## Venue and data
Main-CLOB tape (Data API v2, cursor walked back; no end-time filter is used) for resolved moneylines, ESPN
summary play lists with `wallclock` stamps. Taker fee: each market's own Gamma `feeSchedule.rate` x p x (1-p).
- NBA: the 60 highest-volume resolved moneylines with `startTime` in [2026-12-05, 2026-12-20).
- NFL: every resolved moneyline with `startTime` in [2026-11-19, 2026-12-20).
A game whose tape walk cannot reach its first play, or that does not match one ESPN event on both team names
and start time within 3 h, is dropped and counted.

## Definitions (all fixed here)
- Price: home-side price of each print (an away-token print at q is 1 - q). 10-second bars, bar price = median
  print in the bar; a bar with no print carries the last bar forward.
- In play: from the first ESPN play wallclock to the last.
- Move at bar end t: |P(t) - P(t - 60 s)| >= 0.03, with P(t - 60 s) in [0.10, 0.90], and at least 3 prints in
  (t - 60 s, t]. After a move fires, no new move for 120 s. Every move is scored; none is dropped for what
  the price did next.
- Class A (the brief's): no scoring play stamped in [t - 90 s, t + 15 s].
- Class B (stricter, mine): no play of any kind stamped in [t - 45 s, t + 15 s].
- Control class E: moves that do have a scoring play in [t - 90 s, t + 15 s].
- Fade side: the side whose price fell.
- Taker fade: the first taker BUY print of the fade side's token in [t + 5 s, t + 65 s], at price q, paying the
  fee. No such print: no trade.
- Maker fade: a bid on the fade side at b = (fade-side price at t) - 0.01, resting from t + 5 s for 60 s.
  Filled only by a strict through-print (a print in fade-side terms strictly below b) in that window, at b,
  no fee, no rebate credited. No through-print: no trade.
- Markout at horizon h in {60 s, 300 s, 900 s} from the fill: median fade-side print in [h - 30 s, h + 30 s]
  after the fill, minus the price paid (and fee for the taker). Fewer than 2 prints there: that horizon is
  missing for that move. No exit cost is charged, which flatters both styles.
- Also reported, not judged: settlement minus price paid.

## Family and statistic
2 sports x 2 classes (A, B) x 2 styles x 3 horizons = 24 cells. Per cell: mean markout in cents per share,
standard error clustered by game, t, and a Holm-adjusted one-sided p over the 24.

## Null
Mean markout <= 0: the move is information, or the reversion is smaller than fee and adverse selection.

## Pass bar (per cell)
n >= 200 moves in >= 40 games, mean > 0, Holm-adjusted p < 0.05, and the same sign in both date halves
(games split at the median start time). A cell under the minimum n is INCONCLUSIVE, never a pass.
The test FAILS overall if no cell passes; cells that pass go to Mandel as candidates for a paper arm.

## Controls and leak checks
- Class E scored identically: if fading event moves also "pays", the method is leaking.
- The move is detected from prints at or before t; entry starts at t + 5 s; the markout window starts after
  the fill. The no-event label uses plays stamped up to t + 15 s, which a live reader would not have at
  t + 5 s: class labels are therefore partly hindsight, and a pass must be re-tested with the label cut at t.
- A very good result is a leak until found: check bar stamping and that the fill print is not inside its own
  markout window.

## Prior
Mine: 0.08 that any maker cell passes, 0.02 for a taker cell. In the NBA a 100-second window with no basket
is rare, so class A there will be small; NFL class A is mostly turnovers and fourth downs, which are
information. Class B is the honest version of the question.
