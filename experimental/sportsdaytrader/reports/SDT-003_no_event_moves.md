# SDT-003 No-event moves in play: FAIL (fading them loses; nothing reverts)

2026-12-21. Pre-registration: `prereg/SDT-003_no_event_moves.md`. Harness: `harness/no_event.py`.
Venue read: main CLOB tape; plays from ESPN. Brief item 3.

## Verdict
**FAIL.** No cell of the 24 passes. The six cells with enough data (NFL, no scoring play) are all firmly
negative. The other 18 are under the registered 200-move minimum and are INCONCLUSIVE by n; they are
negative wherever more than 60 moves were scored.

## Sample
60 NBA games (the highest-volume moneylines, 2026-12-05 to 12-19) and 60 NFL games (every moneyline,
2026-11-19 to 12-19). All 120 matched an ESPN event and every tape reached the first play. 3,281 moves of
3c or more in 60 s: NBA 1,848, NFL 1,433.

| moves by class | NBA | NFL |
|---|---|---|
| E: a scoring play within the window (control) | 1,702 | 184 |
| A: no scoring play (the brief's definition) | 146 | 1,249 |
| B: no play of any kind (stricter) | 82 | 95 |

## Result: markout of fading the move, cents per share, clustered by game

| cell | n (games) | +60 s | +5 min | +15 min | verdict |
|---|---|---|---|---|---|
| NFL A, maker (strict through-fill, no fee) | 510 (51) | **-2.44** (t -8.2) | -2.72 (t -4.3) | -2.50 (t -2.3) | FAIL |
| NFL A, taker (own fee paid) | 950 (54) | **-1.48** (t -6.9) | -1.67 (t -4.1) | -0.93 (t -1.4) | FAIL |
| NBA A, maker | 66 (30) | -3.05 | -3.23 | -4.29 | inconclusive (n) |
| NBA A, taker | 140 (43) | -1.49 | -1.81 | -0.70 | inconclusive (n) |
| NBA B, taker | 70 (34) | -1.65 (t -5.3) | -2.94 | -0.92 | inconclusive (n) |
| NFL B, taker | 72 (34) | +0.51 (t 0.4) | -1.04 | +2.43 (t 1.0) | inconclusive (n) |
| NFL B, maker | 27 (20) | +2.24 (t 0.7) | +0.78 | -1.70 | inconclusive (n) |
| NBA B, maker | 17 (11) | -2.43 | -11.25 | -16.84 | inconclusive (n) |
| control: NBA E, taker | 1,580 (60) | -1.44 (t -10.5) | -1.16 | -1.45 | (control) |
| control: NBA E, maker | 945 (59) | -1.96 (t -10.0) | -1.86 | -2.50 | (control) |

Every Holm-adjusted p is 1.0. Both date halves are negative in all six NFL class A cells.

## Reading
1. **A 3c move with no score behind it is information, not a liquidity shock.** In the NFL it is a turnover,
   a fourth-down stop or a long gain; the price does not come back. A maker bid one cent under the fallen
   price is filled only when the price trades through it and is then 2.4c under water a minute later.
2. **The taker fade loses about its own fee.** 1.5c at +60 s against a fee near 1.2c at mid: there is no
   reversion to pay for the trade, and no continuation large enough to pay a follower either.
3. **The clean no-event class barely exists.** Only 177 of 3,281 moves (5%) had no play at all in the feed
   around them. Polymarket's in-play books do not gap 3c on nothing. The two NFL class B cells with a
   positive mean rest on 27 and 72 moves with t under 1: noise, and too rare to trade even if real
   (about 1.5 moves a game).
4. The control behaves: fading a move that does have a score behind it loses, so the method is not leaking.
   Cutting the no-event label at the decision time (plays up to t only, what a live reader has) gives the
   same numbers (NFL A maker -2.39c, t -8.2; taker -1.45c, t -7.0).

## Limits
- Markouts are to the median print, with no exit cost charged; that flatters the fade and it still loses.
- The tape is sparse: a median 1,463 in-play prints per game, about one every six seconds, at one-second
  stamps. A 10-second bar often holds one print.
- NFL and NHL moneylines carry a one-second matching delay (`secondsDelay` 1); the taker entry here is a real
  print, so the delay is already inside the price.

## What it closes
Item 3 for the NFL, and with Results 23, 25 and 27 the in-play picture for these leagues is whole: scoring
plays are priced in seconds, non-scoring moves are also information, and neither side of either is paid.
Write no in-play fade code. A class B re-test would need about five times the games for one cell to reach
its minimum n, with a prior near zero; not recommended.
