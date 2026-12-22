# SDT-027 Tennis in play: do serve points, break points, price drift and the next server add to the price?

Registered 2026-12-22, before any recorded match was joined to a result for this test. User direction of the same
evening, relayed by Mandel: serve success, breaks, time left, slow starters against players who lock in, ranking,
earlier results, price movement from the start. Mandel's T-993 takes what is known before the match plus the price
path; this test takes what needs the live score. Paper only.

## What the feed gives (checked without results)
159 recorded matches (90 ITF, 69 UTR), 15 s score ticks from 2026-12-21 07:27 UTC. The point score and the server are given, so
points are rebuilt: 15,519 of 15,586 in-game steps are one point, and 228 of 2,922 game ends have a gap.
Usable: points won on serve, break points saved and converted, who serves next, games played. Not in the feed, so
dropped: first and second serves, aces, double faults, serve speed, rally data, medical time-outs. Tiebreak points
are left out of the serve counts. Ranking, head to head and slow starts are in T-993.

## What I had seen
Results of the SDT-007 bets in many of these matches, and the forward exit test leaning to holding to the end.
No feature here had been compared with any result.

## Model: one, five numbers, no intercept
log-odds of winning = slope x log-odds of the mid + four features, each changing sign when the sides are swapped:
- serve: difference in share of own service points won, each shrunk by 20 points toward 0.58, times the share of the
  match left (1 - games played / 22, at least 0.1), times 10
- clutch: (break points won by us - by them, on either serve) / (break points played + 6)
- drift: log-odds of the mid now minus at the first live quote
- next: +1 if our side serves next, else -1, times the share of the match gone
Read at the first tick after each completed game from the fourth on. Matches first seen after two games are out.
Ridge 5 (slope pulled to 1, the rest to 0), each match weight 1. No other form, feature or ridge will be tried.

## Development, then forward
Fit once on matches recorded up to registration, prices from the venue's minute history (first quote stamped at or
after the tick). The left-out-tenth gain is reported whatever it says. The coefficients are then frozen in
`harness/serve_model.json` and pushed; only matches that start after that push count.

Forward rule: current books of the SDT-026 engine, paired with the score after a completed game (within 90 s, same
games score). Buy the first time a side's fair value beats its ask plus the fee (0.0695 p (1-p)) by 3c; ask 0.08 to
0.92, spread at most 3c, one share or more on offer. One bet a match, equal stakes, held to settlement.

## Statistics and bars
Return per dollar per match. Secondary: log-loss of the price minus that of the model, averaged within a match.
- Pass: 150 settled bets, mean > 0 with t >= 2, positive in both date halves, and log-loss gain > 0.
- Kill: mean <= 0 at 150 bets. Read once, at 150; counts and totals may be reported before, without a verdict.

## Known weaknesses
Two days of development data, small events only. The market makers see every point sooner and the price already
holds the score. A 3c edge on a noisy fair value picks the model's own errors.

## Prior
0.04.
