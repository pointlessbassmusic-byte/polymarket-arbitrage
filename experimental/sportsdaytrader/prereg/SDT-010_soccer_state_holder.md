# SDT-010 Soccer between goals: buy the outcome that wins if nothing else happens, late in the second half

Registered 2026-12-21, before any price at a match-clock checkpoint was read. My item 8 in
`reports/OVERLOOKED.md`. With no further goal, the side in front (or the draw) drifts to 1 on the clock. The
question is whether the book prices that drift fully, or whether the "state holder" is cheap late on.

## Claim
In the second half, the outcome that wins if the score stays as it is (the team leading by exactly one goal,
or the draw when level) is underpriced: bought at the ask and held to resolution it earns more than price
plus fee.

## Venue and data
Main-CLOB tapes already cached for SDT-008 and SDT-009 (three books per match: home, draw, away), read there
only for prints at 0.90 or more. ESPN keyless summaries for the clock: `keyEvents` with `wallclock` for
"Start 2nd Half" and for goals. Population: EPL, La Liga, Bundesliga, Serie A, Ligue 1 and Champions League
matches with `gameStartTime` in [2026-03-01, 2026-12-20). A match is dropped and counted if it does not match
exactly one ESPN event (team words, start within 10 min), has no "Start 2nd Half" stamp, lacks any of the
three books, or if the goals rebuilt from ESPN do not sum to the final score in Gamma.

## Definitions (all fixed here)
- Checkpoint T(M) = second-half start wallclock + (M - 45) minutes, for M in {60, 70, 80, 85}.
- Score at a time: ESPN goals (period 1 or 2, not shootout) stamped at or before it. An own goal is credited
  to the other team; the final-score check above catches a wrong attribution.
- State at T: "lead1" if one team leads by exactly one, "tied" if level. Other states are not judged.
- State holder: the leader's Yes token for lead1; the draw book's Yes token for tied.
- Entry: the first taker BUY print of the state holder's token in [T, T + 180 s), at price q in [0.05, 0.97],
  provided no goal is stamped in [T - 120 s, print time]. No such print: no entry. One entry per match per
  checkpoint.
- Return per share: payout - q - fee (the book's own `feeSchedule.rate` x q x (1 - q)). No exit.

## Family and statistic
2 states x 4 checkpoints = 8 cells. Mean return in cents per share, standard error clustered by match,
one-sided Holm over the 8.

## Null
Mean return <= 0.

## Pass bar (per cell)
n >= 200 matches, mean > 0, Holm-adjusted p < 0.05, same sign in both date halves. Under the minimum n:
INCONCLUSIVE. A pass is a candidate for a forward record on Polymarket US books, nothing more.

## Also reported, not judged
- Win rate against mean price per cell; the same return at the Polymarket US coefficients 0.0695 and 0.11.
- Maker version: first taker SELL print of the state holder's token in the same window, long at that price,
  no fee.
- Leading by two or more, same rule.
- Entry print sizes.

## Controls and leak checks
- Opposite side: the same rule on the trailing team's Yes token (lead1) and on the home team's Yes token
  (tied). If these also pay, the method leaks.
- ESPN lists only goals that stood, so the state is the true state; a goal later overturned by VAR can sit
  inside the window and distort the price paid. That adds noise against the claim, not for it.
- The checkpoint uses the second-half start stamp, so stoppage time in the first half does not shift it. The
  match can end before T + 180 s only for M = 85 with almost no stoppage time; such prints are still before
  the final whistle because a goal-free 90th minute is 45 minutes after the restart.
- Payout from the resolution only; five losses spot-checked against the final score.

## What I had already seen
SDT-006 scored 5 to 30 second markouts around goals in 220 of these matches. SDT-008 and SDT-009 read these
tapes for first prints at 0.90 or more only. No price at a clock checkpoint and no hold-to-resolution return
by score state has been computed.

## Prior
Mine: 0.04 that any cell passes. SDT-008 and SDT-009 found late leaders fairly priced from both sides, and
this is the same market one step earlier. A draw at 80 minutes is the cell I would least expect to be fair,
because the draw book is the least traded of the three.
