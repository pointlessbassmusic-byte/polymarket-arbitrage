# P7: a cap on the prior's strength, estimated from the rules (registered 2026-12-23, before scoring)

Why. Mandel pointed out that posterior_edge barely moves: at d_is = 0.1, n0 is about 32,000, so 1,000 forward observations at
-0.1 leave the edge at +0.040. The cause is in the formula. n0 = 1 / (se |d_is|)^2 uses se, the standard error of the average
discount k over all rules. It leaves out how far a single rule sits from that average. The prior is too narrow.

The change. n0_het = 1 / (tau^2 + (se d_is)^2). tau is the between-rule spread of the edge, estimated and not chosen:
  tau^2 = max(0, sum_i n2_i [(d2_i - k d1_i)^2 - 1/n2_i] / sum_i n2_i), over rules with first-third t >= 2.
First third to second third only, the same estimation step as P3. k and se come from the same step. One k, se and tau for all
rules (P4 chose a single k). The floor of 30 is removed: the estimate replaces it. If tau^2 comes out 0, there is no cap: FAIL.
Counts are distinct holds: n / 21 for the ETF variance premiums and n / 30 for the two crypto ones (their daily entries overlap);
n for calendar rules. The selection of rules (t >= 2 on the first two thirds) uses the same counts.

Data. The P3 rule set (18 equity funds x 3 calendar rules, 4 bond month-end rules, 8 variance premiums), prices to 2026-09-30.
This final third was seen in P3 and P4. tau never uses it, but the test is not on fresh data, and that is stated with the result.

T1 (decides). As P3 T2: forward = the first quarter of the final third (at least 8 holds), target = d of the rest.
  Compare n0_het against today's n0 = max(30, 1/(se d)^2) with the same k and se. Weighted squared error, weights = holds in the
  target. ADOPT if the ratio < 1 and its 95th percentile < 1 when whole groups are resampled (2,000 draws). A group is one
  rule type on one asset class: equity overnight, equity turn of month, equity pre-holiday, bond month end, and each variance
  premium alone. Rules inside a group move together, so resampling single rules would overstate certainty; it is reported beside it.
  REJECT if the ratio >= 1. Otherwise FORWARD.
T2 (reported). The same with forward = the first half of the final third.
T3 (reported, a sanity check with a known answer). For d_is = 0.1 and forward means of -0.1, the count at which each formula
  crosses zero.
If T1 is not ADOPT, Mandel's own rule stands (the smaller of posterior_edge and the forward mean from 30 observations). It stands
as a ceiling on size in either case.

## Amendment A1 (2026-12-23, before scoring; only series lengths were looked at)
The variance-premium series in this rule set are already one entry per holding period (406 for SPY, 69 for BTC). The counts are
therefore distinct holds as they stand, and nothing is divided by 21 or 30.

## After scoring (2026-12-23; results/P7.json)
Verdict FORWARD: not adopted, today's formula stays.
- Estimated between-rule spread: tau = 0.0186 (30 rules). It would cap n0 at about 2,900 holds; at d_is = 0.1, n0 falls from
  32,090 to 2,639.
- T1: error ratio 0.953, 95th percentile 1.013 by groups (1.0004 by rules). Better on average, short of the bar.
- T2: ratio 1.061, 95th percentile 1.149: worse when half of the final third is used as forward data. No support there.
- T3: a rule with d_is = 0.1 that then earns -0.1 crosses zero after about 1,160 observations instead of 14,140.
- Mandel's rule (the smaller of posterior_edge and the forward mean from 30 observations) predicts worse than either formula
  (error 27% above today's in T1, 18% in T2). That is the price of a safety ceiling. It should be used as a limit on size, never as an
  estimate of the edge.
- Limits: eight groups; the final third was already seen in P3 and P4; no rule in the set collapsed the way T3 imagines, so the
  data cannot show how much a cap helps when a rule really dies.
