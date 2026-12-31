# SDT-039 Table tennis in play: a longshot's second and later surges

Registered 2026-12-31, before any forward bet of this kind was recorded or looked for.

## Where it comes from (development, not evidence)
`harness/explore_surge_when.py`, every table-tennis month read so far, 15 rows. SDT-034 bets once a match, on the first surge. When the longshot fell
back to its pre-match price and surged again, buying the opponent again made +5.69c a share after the fee (n 179, t 1.97); by data set +5.9, -2.6,
+14.4, -3.6 and +12.5c. The first surge on the same data made +4.16c (n 790, t 2.82). Best of 15 rows it is not significant, and no unread
table-tennis month is left, so only a forward record can judge it. The timing and speed rows were uneven across months and are not used.

## Rule (family of 1)
- Longshot, target price and book checks exactly as SDT-034 arm 2 (ask 0.05 to under 0.20 two minutes before the start; target 1.5 times that ask).
- The first surge is not bet here; SDT-034 has it. After any surge the rule re-arms when the longshot's bid is back at or under its pre-match ask.
- Once re-armed, the bid reaching the target is a new signal. One minute later, and no more than three, buy 10 shares of the opponent at the ask
  if 10 are shown and the ask is 0.05 to 0.95. Hold to the end. Every later surge in the match counts, one bet each.
- Fee 0.0695 p (1-p). Voids at what they paid. Matches that start after this registration. Code: `harness/surge2_paper.py`.

## Statistic and bars
Mean profit a share after the fee, t clustered by match.
- Early stop at 100 settled bets: mean <= 0 is FAIL.
- Final at 200: PASS if mean > 0 with t >= 2 and both date halves positive; FAIL if mean <= 0; otherwise INCONCLUSIVE.
SDT-034's rule, count and bars do not change, and its bets are never pooled with these.

## Known weaknesses
Development used minute rows; the forward book sees prices every few seconds, so it can re-arm on shorter dips. Expect one or two bets a day, so the
final read is months away. At about 40c of noise a bet, 200 bets give a standard error near 3c. Bets in one match, and with SDT-034's
bet on it, win and lose together. A strong favourite that falls behind twice is where a fixed match would show.

## Prior
0.07.
