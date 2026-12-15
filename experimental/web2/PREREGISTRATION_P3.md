# Web v2.1 against the original: head-to-head tests (P3)

Written 2026-12-15 before any score below was computed. The commit adding this file is the time stamp. Each test
pits the original rule (Mandel's model as v2 kept it) against the v2.1 change on data the change was not fitted to.
Outcome per part: ADOPT (new wins, bar met), REJECT (new loses or ties), or FORWARD (cannot be decided on past data).
Mandel takes the list at intake; nothing here edits Mandel's files.

## Instances (fixed now)

Histories from `mandel/archive/data`, dividends added back with adjclose, up to 2026-09-30, each split into
thirds by date (S1, S2, S3).

- Calendar family:
  - overnight (close to next open, less 2 bp) on SPY QQQ IWM IJR IVV IWD IWF EFA VNQ XLB XLE XLF XLI XLK XLP XLU XLV XLY;
  - turn of month (close-to-close on days -4..+3) on the same 18;
  - pre-holiday (close-to-close on the last session before a weekday holiday) on the same 18;
  - month end (close-to-close on the month's last session) on IEF TLT AGG MBB.
- Variance-premium family (non-overlapping entries, as F1): VIX/SPY, VXN/QQQ, RVX/IWM, GVZ/GLD, OVX/USO, VXTLT/TLT,
  DVOL/BTC-USD, DVOL/ETH-USD (crypto: 30 daily returns, 365 / 30).

Selection, as our registry selects: an instance enters a test only if its in-sample t (in the rule's direction,
positive) is >= 2. d = mean / sd per observation; n = observations.

## T1. Discount: flat 0.31 (original) against the family carry-over (v2.1)

- Estimate k_f on the past: instances selected on S1 (t >= 2), beta = sum(n2 s1 s2) / sum(n2 s1^2) with s = d of S1,
  S2; k_f = clip(beta, 0, 1).
- Predict: instances selected on S1+S2; predicted d3 = k x d(S1+S2) with k = 0.31 (original), k_f (v2.1), 1 (no
  discount, reference).
- Score: n3-weighted mean squared error against the realised d(S3), pooled over both families.
- Uncertainty: 2,000 bootstrap resamples of instances, seed 20261215, ratio MSE(v2.1) / MSE(original).
- ADOPT if the ratio < 1 and its 95th percentile < 1. REJECT if the ratio >= 1. Otherwise FORWARD.

## T2. Prior strength: registered n0 = 30 (original v2) against A1

- In-sample S1+S2; forward = the first quarter of S3's observations (at least 8); target = d of the rest of S3.
- w_reg = (30 k d_is + m d_fw) / (30 + m); w_A1 = (n0 k d_is + m d_fw) / (n0 + m), n0 = max(30, 1 / (se_f |d_is|)^2),
  k and se_f from T1's estimation step.
- Score and bar as T1 (ratio MSE(A1) / MSE(registered)).

## T3. Recency factor

- f = clip(d(last 40% of S1+S2) / d(S1+S2), 0, 1). Prediction k_f d_is f (v2.1) against k_f d_is (no recency).
- Score and bar as T1.

## T4. Funding short-volatility rules: d score (original) against loss-rate bound (v2.1), per $100

- Fires: Kalshi N1 fires (all banks, `results/fires.csv`) and Polymarket first fires >= 0.90 within 168 h
  (CB_STUDY_ROWS, cost = price + 1 cent).
- Training: fires dated before 2026-01-01; test: fires dated 2026-01-01 or later. Per bank and venue.
- Original rule funds a bank-venue when training n >= 5 and mean r > 0. v2.1 funds it when training n >= 5 and the
  Jeffreys 95% upper bound of the loss rate is below 1 - mean cost.
- Score: net dollars per $100 staked on every test fire of the funded bank-venues, and the total over the test.
- ADOPT if v2.1's total is at least the original's. Sample is small; stated with the result.

## Parts with no past-data test

Depth gate (point 4): already passed (N1 depth contrast, p 0.0095) -> ADOPT. Typed units (item 4): a correctness
fix -> ADOPT. Venue pooling (item 7): failed -> REJECT. Recorder, forecast log, regime label, leak preflight:
infrastructure, judged forward. BH check (item 1) and execution-first (item 8): no past test with power -> FORWARD.
