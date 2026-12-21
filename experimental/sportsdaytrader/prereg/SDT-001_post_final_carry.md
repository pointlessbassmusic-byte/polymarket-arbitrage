# SDT-001 Post-final carry: buy the decided side between the final and resolution

Registered 2026-12-21, before any tape or outcome for this test was read. Schema probes only so far (two
resolved events, to learn that Gamma events carry `finishedTimestamp`, `score`, `ended`, and that a market's
`closedTime` trails it by roughly 20 minutes). Brief item 1.

## Claim
After Polymarket's own feed marks a game final and before the market resolves, the decided side can be bought
below 1.00 in size, and the discount exceeds the taker fee plus the loss tail (wrong-side, void or 50/50
resolution).

## Venue and costs
Tape read from the main CLOB (Data API v2, research read only). Costed twice: main CLOB at each market's own
Gamma `feeSchedule.rate` x p x (1-p), and Polymarket US at 0.0695 x p x (1-p). Polymarket US has no keyless
tape, so no US fill is simulated: the US column says only what the same price would cost there.

## Population
Every Gamma event with `closed=true` in series NBA, NFL, NHL, EPL, La Liga, Bundesliga, Serie A, Ligue 1 and
UCL whose `startTime` is in [2026-11-21, 2026-12-20) UTC, market type `moneyline`, with a `finishedTimestamp`,
a `score`, and `closedTime > finishedTimestamp`. A soccer game contributes its three binary markets
(home, draw, away); they share one game cluster.

## Definitions
- Decided side of a binary market: the outcome the final `score` implies (soccer: YES on the right one of
  home/draw/away, NO on the other two). It is read from the score, never from `outcomePrices`.
- Qualifying print: a taker BUY of the decided side's token (a print that proves an ask stood at that price
  for that size), price in [0.90, 0.999], timestamp in [finished + L, closedTime).
  L in {60 s, 180 s, 600 s}: three variants, a family of 3.
- Return per $1 staked on a print at p: (1 - p - fee(p)) / p if the market resolved to the decided side,
  (0.5 - p - fee) / p on a 50/50, (-p - fee) / p otherwise.
- Loss event: a market in the population whose resolution is not the decided side. Counted over every
  population market, traded after the final or not, plus (wider tail sample, same definition) every closed
  moneyline in the same series with `startTime` in [2026-09-01, 2026-12-20).

## Statistics
1. Share of games with at least one qualifying print, per L.
2. Size-weighted mean ask paid, gross discount (1 - p), fee, per L.
3. Capturable notional per game (sum of size x price over qualifying prints): median, p75, total. This is an
   upper bound: it assumes every ask a real taker lifted would have been ours.
4. Minutes from `finishedTimestamp` to `closedTime`: median, p90, max.
5. Loss events / markets, with the one-sided 95% upper bound u95 (Clopper-Pearson; 3/n when zero).
6. Net edge per $1, per L and venue: e = size-weighted mean of (1 - p - fee)/p over qualifying prints
   (winning case), minus u95 x (1 + e).

## Null
The ask is already at 0.999 or empty after the final (the weather analogue, Mandel T-906), or the discount is
smaller than fee plus the tail bound.

## Pass bar (all must hold at L = 60 s, Polymarket US fee)
- at least 300 games in the population and a loss-tail sample of at least 1,500 markets;
- net edge (statistic 6) > 0 using the wider tail sample's u95;
- median capturable notional per game with a qualifying print >= $100, and at least 25% of games have one;
- Holm over the 3 lags: L = 60 s is the primary, 180 s and 600 s are reported, not selected from.
FAIL if net edge <= 0 or the size condition fails. INCONCLUSIVE if n is short.
Even a PASS is a main-CLOB observation: the live venue is Polymarket US, whose post-final book is unrecorded;
a PASS goes to Mandel as a request for a US post-final book recorder, not as a trade.

## Controls and leak checks
- `finishedTimestamp` against ESPN's last play `wallclock` on a 30-game NBA subsample: report the median
  difference, so the anchor is known not to precede the real final.
- The decided side never reads the resolution; the entry window closes before `closedTime`.
- A tape walk that cannot reach `finishedTimestamp` drops the market and is counted.

## Prior
Mine: 0.10 that it passes (Mandel ranked it first). The discount exists in the first seconds; I expect the
ask at 0.999 by +60 s on liquid games and a tail bound near 0.2% that eats a 0.1-0.5c discount.
