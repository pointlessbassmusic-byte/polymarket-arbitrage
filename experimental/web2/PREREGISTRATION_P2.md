# Web v2, part 2: the ten overlooked items, pre-registration

Written 2026-12-15 before any of the scores below was computed and before any Kalshi candle was scored
(the download for N1-N3 is in progress; nothing from it has been read). The commit adding this file is the
time stamp. Each item is tested on past data where data exists, compared old (v2 as of 51aeab1) against
new, and set up to record forward. An item whose test shows it does not help is dropped from v2 with the
reason written down.

## Item 1. False discoveries (FD1)

- Data: `mandel/state/experiments.jsonl`, the first recorded p or t (keys p, p_value, p_one_sided,
  p_two_sided, t, nw_t) for each decided theory; a t becomes a two-sided normal p.
- Estimates: Storey's pi0 = min(1, 2 x share of p > 0.5); expected false supports = pi0 x alpha x n
  decided, with alpha = the share of not-supported theories whose p < 0.05 (the bars' realised leniency);
  Benjamini-Hochberg at q = 0.10 over all 145: how many supported survive.
- v2 change: a link is paper-ready only if its in-sample t >= 3 (t = d_is x sqrt(n_is)) or, for a theory,
  it survives BH at q = 0.10.
- Past-data check: within F1's split halves (below), the share of rules whose second half is positive,
  for first-half t >= 3 against t < 3. Description.

## Item 2. Families (F1)

- Rules rebuilt from `mandel/archive/data` with dividends added back:
  - calendar: overnight QQQ, overnight IWM (2 bp a night), pre-holiday IWM, IEF month end, turn of month
    SPY (as in R1);
  - variance premium: daily entry value (IV_t / 100)^2 x 1e4 - (252 / 21) x the sum of the next 21 squared
    daily log returns x 1e4 for VIX/SPY, GVZ/GLD, OVX/USO, VXTLT/TLT; DVOL/BTC with 30 daily returns and
    365 / 30. Entries every 21st observation (non-overlapping).
- Split each rule's history at its midpoint date. s = d of the first half, o = d of the second half,
  n = second-half observations. Family carry-over beta_f = sum(n s o) / sum(n s^2), SE = 1 / sqrt(sum(n s^2)).
- v2 change: k for a family's links = clip(beta_f, 0, 1) when SE_f < 0.5, else 0.31. Verdicts are read per
  family: a family is paper-ready when its pooled second-half d is > 0 with t >= 2.

## Item 4. Typed measurements (TY1)

- Every tracker gets a unit class: `return` (bp or % per observation), `variance_pnl` (implied minus
  realised variance, a short-variance P&L proxy), `futures_pnl` (VIX forward minus spot), `descriptive`.
  Pooling code raises an error when asked to pool classes it is not told are comparable. E3 re-run through
  it must equal the correction file.

## Item 5. Short-volatility loss rate (LR1)

- Populations: Polymarket G10 + Fed first fires >= 0.90 within 168 h (CB_STUDY_ROWS, the largest horizon
  whose fav_price >= 0.90 per event); Kalshi N1 Fed + G10 fires; the forward record (12 rows, 2 lost).
- Score: Jeffreys Beta(0.5, 0.5) posterior on the loss rate q; one-sided 95% upper bound q95. Breakeven
  q* = 1 - mean cost. PASS when q95 < q*.
- Sizing: Kelly fraction at q95, f = ((1 - q95) b - q95) / b with b = (1 - c) / c, then a quarter of it,
  capped so one total loss costs at most 2% of the sleeve.
- Old score: mean / sd (d). New: q95 against q*.

## Item 7. Venue pooling (PV1)

- Rows of CB_STUDY_ROWS (Polymarket favourite price at horizon h) matched to the same bank's Kalshi meeting
  (decision date within 1 day). Kalshi favourite = highest mid ((bid + ask) / 2) bucket on the last hourly
  bar ending at or before D - h. Kept only when both favourite prices are above 0.5 and both venues' favourite
  outcomes agree on whether the favourite won (disagreements counted and reported).
- Pooled p = logistic(mean of the two logits). Brier for Polymarket, Kalshi, pooled.
- Pass: pooled Brier below both, and the event-clustered bootstrap 95% interval of (pooled - better single
  venue) entirely below 0. Otherwise the item is dropped.

## Item 10. Regime label (RG1)

- For each N1 Fed + G10 fire: `telegraphed` if the highest bucket ask on the first usable bar of the window
  (about D - 168 h) is >= 0.80, else `converging`. Known at fire time.
- Loss rate and mean r by regime; Fisher one-sided (converging loses more). Description unless p < 0.05.

## Items 3, 6, 8, 9 (no scored test)

- 3 Redundant capture: a keyless recorder (`recorder.py`) for central-bank buckets on Kalshi and Polymarket,
  writing every fire with the regime label and our forecast. Past-data check: would it have fired on the
  four meetings missed on 2026-12-08 / 12-09 (labelled reconstruction, never part of a forward read).
- 6 Forecast log: every recorder row carries our probability (posterior mean of 1 - q from LR1, by regime),
  the price, the time and later the outcome. Past-data check: Brier of that forecast against the price on
  N1 fires (in-sample, labelled).
- 8 Execution first: a maker link is never paper-ready without a measured fill rate and queue-adjusted
  markout. Old reading (front of queue) against new (queue counted) from the existing records.
- 9 Leak checks: `preflight.py` runs candle-stamp, anchor, staleness, rail and trades-end-filter checks; it
  is run on E2, E4, N1 and R1 and its output saved.
