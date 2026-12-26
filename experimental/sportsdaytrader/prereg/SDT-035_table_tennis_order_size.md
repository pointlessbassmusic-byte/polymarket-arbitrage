# SDT-035 Table tennis before the start: does lopsided order size beat the price?

Registered 2026-12-26, before any match starting after epoch 1798321638 had a result.

## Where it comes from (development, not evidence)
`harness/explore_imbalance.py` on the SDT-020 recorder's last pre-match book, 22 to 26 December, 1,749 usable matches with a result.
The side with far more size waiting to buy won more often than the middle price said. At 200 or more shares and 10 times the other
side: +3.1c before 25 December (n 339), +4.9c after (n 297), together +3.9c (t 2.1). Buying that side at the ask, after the fee:
+1.6c (t 0.9). 9 nested variants were looked at and then 9 splits; this is the best of the nine, so expect less. The gap sat mostly on
the second-named player (+6.3c against +1.4c), which has no reason behind it. Several hundred price rules came before it.
With at least 1 share on the smaller side, the rule below: 299 matches, lean +3.9c (t 1.4), net +1.4c (t 0.5), about 65 a day.
SDT-020 to SDT-025 use the same recorder for other claims; their rules are untouched.

## Claim
A large waiting order marks a side worth more than its ask plus the fee.

## Rule (family of 1)
- The recorder's last quote before the match is first seen live (rules 2 of SDT-020), at most 20 minutes before the last pre-match
  reading, spread above 0 and at most 5c, both sizes known.
- Larger best-price size at least 200 shares and at least 10 times the smaller; the smaller at least 1 share.
- Buy 1 share of the larger-bid side at its ask (for the second player, 1 minus the bid). Hold. Fee 0.0695 p (1-p).
- Void or fractional results are left out and counted.

## Read
Matches starting after epoch 1798321638. Only the count is shown until then.
- At 400 bets, one early stop: lean against the middle price <= 0 is a FAIL.
- At 1,000 bets, final. Pass: mean net > 0 with t >= 2 and both date halves positive. Kill: mean net <= 0. Otherwise INCONCLUSIVE.
Shown, not judged: 5 or more shares on the smaller side; first and second player; favourite and underdog; each league.

## Known weaknesses
The thin side often holds only a few shares, so a pass would still be a small-size edge. A waiting order can be cancelled before a
buyer arrives, and it can be there to mislead. The recorder may see a match go live up to a minute late, so a few last quotes could
already hold a point or two. Noise is about 47c a bet: 1,000 bets give a standard error near 1.5c, so a true edge of 1.6c would
often read INCONCLUSIVE. Rule 9: a big order before a table-tennis match can also mean someone knows the result.

## Prior
0.06.
