# SDT-033 Esoccer three-way sets: does a full set ever cost less than it must pay, in real size?

Registered 2026-12-26, before the forward recorder ran. User direction: find new strategies to paper trade.

## Where it comes from (development, not evidence)
Screen of 11,045 events outside tennis and table tennis, 2026-12-08 to 12-21, 194 variants: buying at the ask loses in
every group (esoccer, soccer leagues, US majors and college, esports, darts, ebasketball, others); nothing positive in
both weeks survives as a taker rule. In the minute history 617 of 2,280 esoccer matches showed all three "no" sides
under their joint $2 payout for five minutes or more before the start. The history carries no sizes. One look at ten live
sets: best prices held 0.01 to 0.3 shares in most books, and one share of each outcome cost 1.09 for a payout of 1
(all yes) and 2.06 to 2.15 for 2 (all no). No gap in any of the ten.

## Claim
Now and then the three books of one match drift apart far enough that a full set of 10 shares can be bought below its
payout, fees included.

## Record (`harness/set_paper.py`)
Every esoccer three-way match on Polymarket US from two hours before to the scheduled start, all three books about
once a minute, cost walked through the displayed levels for 1, 10 and 50 shares, fee 0.0695 p (1-p) per share. First gap per
match, side and size is a paper trade. The three reads are up to 30 s apart (venue cache), so a gap can be false.

## Bars, judged at 10 shares, both sides together, read once at 500 matches
- Pass: gaps in at least 1% of matches, and at least half of them still there on the next look.
- Kill: no gap at 10 shares in 500 matches, or fewer than 0.2% of matches.
- Otherwise INCONCLUSIVE.

## Prior
0.03.
