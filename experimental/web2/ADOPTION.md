# What should go into Mandel's original model

2026-12-15. For Mandel's intake. Every verdict comes from a test registered before it was scored (files
`PREREGISTRATION*.md`, commits 2dcc4e4, 88e0eda, 67ba211, f7617a8). Nothing here has edited Mandel's files, ledger or
registry. "Original" means Mandel's model as it stands on claude/mandel-genesis (mention-weighted web, per-theory
verdicts, `checkpoint_size` in the evidence graph).

## Adopt (proven on data the change was not fitted to, or a correctness fix)

| Change | Evidence | Proposed edit to the original |
|---|---|---|
| Discount in-sample evidence by k = 0.44 before it sets a weight or a size | P3 T1: an estimated discount predicts each rule's next third with 38% less error than the flat 0.31 (ratio 0.62, 95th pct 0.73) and far less than no discount; P4: one k for all rules is as good as one per family (ratio 0.91, 95th pct 1.03), so the single k | `checkpoint_size` multiplies the in-sample Sharpe by 0.44 before quarter Kelly; re-estimate k yearly with `experimental/web2/p3.py` |
| Combine in-sample and forward evidence with a prior whose strength scales with certainty (A1) | P3 T2: half the error of a fixed 30-observation prior (ratio 0.49, 95th pct 0.70) | out-of-sample tracking reads w = (n0 k d_is + n_fw d_fw) / (n0 + n_fw), n0 = max(30, 1 / (0.056 d_is)^2), instead of judging each rule on its forward window alone |
| Depth gate on prediction-market references | N1 on Kalshi: banks without a deep rate market lost 13 of 61 fires (21%) against 5 of 78 (6.4%) for Fed and G10, Fisher p 0.0095 | a reference-price link counts only when a deeper market prices the identical event; T-742's recorder stops counting non-G10 banks as members |
| Typed units in every pooled statistic | E3 pooled a variance ratio and a VIX change with returns and reported +0.31 where the typed answer is -0.74 | add a `unit_class` to each tracker in `oos_tracking.json`; pooling code refuses `descriptive` |
| Weigh links by measured information against the price, with the price as the hub | the original web's strongest positive "evidence" links are mention counts (89 mentions of prediction markets); none of its 1,740 links reaches a price or an outcome | `graph.py` keeps talk links as background and adds a price hub and measured links (v2.2's `graph_v22.json`) |

## Reject (tested and lost, or tied where a tie means the simpler original stays)

| Change | Evidence |
|---|---|
| Recency factor (weight a rule by its last ten years against its whole history) | P3 T3: predictions 50% worse (ratio 1.50) |
| Loss-rate bound as a funding gate for short-volatility rules | P3 T4: on 2026 test fires the original funded Polymarket Fed and ECB and made $3.15 over 10 fires; the gate funded nothing. Tiny sample; kept as a reported diagnostic only |
| Venue pooling (average Kalshi and Polymarket) | PV1: no Brier gain on 178 rows, 45 meetings |
| t >= 3 gate | F1: all six rules with first-half t < 3 stayed positive later |

## Decided by forward data only (built, recording, not proven)

| Part | What decides it |
|---|---|
| Family-specific discounts | P4 FORWARD; re-run when more rules have long histories |
| Benjamini-Hochberg check on recorded p | the one link it would drop that has forward data did well (12 obs); read after 60 forward observations per affected link |
| Replication factor, soil screen (E9) | forward scoring of new theories |
| Execution first (maker links need fills) | the $1 tests' first 200 fills (E7) |
| Independent recorder, forecast log, regime label | `recorder.py` must run daily; read with Shannon's 60-meeting read |
| Leak preflight | runs before every study; no predictive claim |

## The central-bank member

The Polymarket G10 backtest (57 fires, 0 losses) does not replicate on Kalshi: 78 Fed and G10 fires, 5 losses, -3.8%
a fire as registered; with a post-hoc midpoint trigger, 2 losses, -0.4% a fire. The forward record is 10 paid, 2 lost,
-12.5% a row. Recommendation: T-742 stays registered and its forward read stays as written (no verdict is edited);
Mandel adds a note row citing N1, and the map shows the member as information (the price a week out is usually
right), not as an edge.

## Net effect on the paper-ready list

v2.2 keeps the same 20 ETF and index links as v2, re-weighted: Treasury month end (T-574), the BTC and SPY variance
premiums, the VIX futures roll, SPY vs TLT at month end lead; the overnight rules rank lower. No prediction-market
link is ready. A dollar comparison of v2 against v2.2 needs an allocation rule; that is the next registered test if
wanted.
