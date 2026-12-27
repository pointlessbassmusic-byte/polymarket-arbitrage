# Ideas program 6: markets big money avoids (started 2026-12-24, the user's request to keep looking)

What programs 1-5 taught: 202 tests, mostly on the most liquid funds in the world, and almost nothing survives there. This program
goes where competition is thin: assets that are too small, too odd or too hard to short for large funds, but that a small account
can trade. The cost is wider spreads, so spreads are measured from quotes and charged in every test.
Rules: program 5's rules apply (three-part bar: A t >= 2, B and C t >= 1 in the stated direction; every test names its fills; one
part is net; samples end 2026-11-30; Alpaca data not committed; paper research only, no orders). Changes:
12. Costs are each fund's own measured quoted spread, not a flat number. A round trip pays one full spread.
13. A long-short result that cannot be shorted by a small account is not tradeable, so part C is the long side alone, net.
14. BH q 0.10 within program 6, and jointly with programs 1-5.

## Status: closed 2026-12-27. 28 tests in 7 scored batches (batch 2 withdrawn before any data)
Closed-end funds and slow income funds are done: 1.2 passed its bar and then failed its own follow-up; 4.4 is a real but untradeable
one-week reversal. Nothing goes to a forward record. The code's "recommend" flag on 1.2 and 4.4 is not a recommendation.

Slow rules on long histories (batches 6 and 7): seven tests, none passed. Breakouts (t 1.6 to 1.8 on three asset sets) cut losses but add no proven return.
