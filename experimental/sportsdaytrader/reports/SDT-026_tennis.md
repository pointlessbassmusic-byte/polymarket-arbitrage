# SDT-026 result, tennis arm: FAIL (kill bar met)

Run 2026-12-24 at about 15:55 UTC with `python3 harness/rt_verdict.py`, unchanged since the table-tennis reading. First
100 entries, 82 matches, 2026-12-23 01:50 to 2026-12-24 14:35 UTC. Every price was a current order book read together
with the current score.

| return per dollar, clustered by match | mean | t | first half | second half |
|---|---|---|---|---|
| own exits, fee 0.0695 (the registered read, seq 50) | -0.168 | -2.15 | -0.181 | -0.155 |
| own exits, fee 0.11 | -0.191 | -2.52 | | |
| held to settlement, fee 0.0695 (n 99, one market unsettled) | -0.192 | -1.71 | -0.329 | -0.058 |
| pessimistic bound (n 64, 53 matches) | -0.319 | -2.94 | | |

Holm p is 1.0 for both. The bars were: pass needs mean > 0 with
t >= 2 in both halves and on the bound; kill at mean <= 0 after 100 entries. The mean is below zero with either exit
and in both halves, so the arm is killed.

## Reading
- No profit appears once price and score are both current. This was the prior (0.05).
- The registered tests are one-sided for a profit, so the t of -2.15 is described, not tested: it is more than the
  fee alone and points to buying what better-informed traders are selling.
- In 36 of 100 entries the price had moved up by the next copy. The 64 that stayed available did worse.
- SDT-007 (FAIL), SDT-017 (FAIL) and this arm agree: fading price moves that outrun the score model has no edge.
  The older books' paper profit came from quotes up to 30 s old.

## Limits
A day and a half, almost all ITF matches. Some matches carry two entries, on either player. Network and venue order
delay are not modelled; both would make the result worse. A match is seen about every 30 s.

## What follows
The tennis arm keeps recording for the tick data, without a further reading. No live money on this rule. The
serve-and-break model (SDT-027) is a separate test and is read once at 150 settled bets.
