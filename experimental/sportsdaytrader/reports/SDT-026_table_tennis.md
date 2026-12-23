# SDT-026 result, table-tennis arm: FAIL (kill bar met). The tennis arm is still recording.

Run 2026-12-23 at 03:04 UTC with `python3 harness/rt_verdict.py`, a script committed at 87 entries. First 100 entries,
49 matches, 2026-12-22 21:42 to 2026-12-23 02:59 UTC. Every price was a current order book read together with the
current score.

| return per dollar, clustered by match | mean | t | first 50 | second 50 |
|---|---|---|---|---|
| own exits, fee 0.0695 (the registered read, seq 50) | -0.072 | -0.69 | -0.175 | +0.032 |
| own exits, fee 0.11 | -0.108 | -1.09 | | |
| held to settlement, fee 0.0695 | -0.044 | -0.22 | -0.284 | +0.196 |
| pessimistic bound (n 51, 38 matches) | -0.372 | -3.14 | | |

Holm p is 1.0 for both. The bars were: pass needs mean > 0 with t >= 2 in both halves and on the bound; kill at mean
<= 0 after 100 entries. The mean is below zero with either exit, so the arm is killed.

## Reading
- The loss is not itself significant. What is shown is that no profit appears once price and score are both current,
  where the older book showed +0.22 a dollar on stale quotes over 238 trades.
- The bound counts only entries whose price was the same or better half a minute later. In 49 of 100 the price had
  already moved up. Those that stayed available did badly, which is what buying into informed quotes looks like. It
  is a lower bound: an order sent within a second would probably have filled at the displayed price.
- With SDT-018 (FAIL) and Mandel's T-992 (no underdog cell positive), three tests now find nothing in this rule.

## Limits
Five and a half hours, 82 of 100 entries in one league. The same players recur. Network and venue order delay are
not modelled. The engine sees a match about every 30 s, so it exits later than a continuous feed would.

## What follows
The table-tennis arm keeps recording for the tick data, without a further reading. No live money on this rule.
