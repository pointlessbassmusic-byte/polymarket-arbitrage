# SDT-019 result: FAIL (no game-to-game momentum or reversal found)

Run 2026-12-22 on 12,612 finished matches from the venue's event list (30 days, seven leagues).
`python3 harness/tt_momentum.py`.

| test | n | share won by the previous game's winner | 95% interval | p | Holm |
|---|---|---|---|---|---|
| T1: game 3 at one game all | 5,756 | 0.4894 | 0.4765 to 0.5023 | 0.108 | 0.108 |
| T2: game 5 at two games all | 3,945 | 0.4842 | 0.4686 to 0.4998 | 0.047 | 0.093 |

By league the sign is mixed: T1 is below 0.5 in Setka Ukraine men (0.484, n 3,346) and Moldova, level in
Setka Czech, above in Czech Liga Pro (0.517). T2 is at 0.502 in Setka Ukraine men (n 2,256) and below in the
other three large leagues, lowest in Czech Liga Pro (0.442, n 541, p 0.008 uncorrected).

## Reading
Neither bar is met. Momentum is ruled out at any useful size: the upper ends of both intervals are at or
barely above 0.50. The point estimates lean one to one-and-a-half points toward reversal (the player who
just lost a game wins the next slightly more often), which is the direction SDT-018's fade assumes, but it
does not clear Holm and the leagues disagree.

For SDT-018 this means the constant-skill model is not visibly wrong about games, in either direction. It
does not say the market misprices anything: that still needs the forward record.

## Limits
Game results only, no prices. The same players recur, so the intervals are somewhat too narrow. Any fixed
matches are in the sample.
