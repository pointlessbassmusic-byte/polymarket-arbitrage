# Experimental predictive guide: pre-registration

Written 2026-12-15, before any of the scores below was computed. The commit that adds this file is the
time stamp. Nothing here is a Mandel verdict until Mandel takes it into the ledger at intake. The tests
read data already in the repo (mandel at commit 99bc661) and the public sportsbot repository; none places
an order or needs a key.

Rules for every test: the statistic, the split, the pass bar and the sample are fixed here. Scores are
written to `experimental/results/` by the scripts in `experimental/tests/`. A result is never edited after
it is written; a correction is a new file that names the old one.

Tests E1 to E4 run now on data on disk. Tests E5 to E7 are forward-only: written now, read on the dates
given, by whoever holds the data.

---

## E1. Seed test: does a theory's soil predict whether it flowers?

Structure tested: soil / seed / flower. A theory (seed) is born from sources and data families (soil).
If the substrate holds the answer, the soil a theory grows from should carry information about whether it
will be supported, before any test runs.

- Data: `mandel/theories/registry.json` at commit 99bc661.
- Population: theories with status `supported` or `not_supported` (decided). Blocked, inconclusive and
  parked theories are left out.
- Order: theory number (T-01, T-02, ...), which is registration order.
- Split: the first 60% of decided theories by number are the training set, the last 40% the test set.
- Features, all known when the theory was written: `kind` (one-hot); origin prefixes (the part before the
  colon in each `origin` entry, one-hot); has `parent`; has `web_sweep`; has `supersedes`;
  log10(`trial.min_n`) when numeric, else 0 with a missing flag; data tokens (`trial.data` split on commas
  and semicolons, lower-cased, stripped) that occur at least 5 times in the training set (one-hot).
- Model: logistic regression with an L2 penalty of 1.0 on every coefficient except the intercept, fitted by
  Newton steps on the training set only.
- Baseline: the training set's share of supported theories, as a constant.
- Statistic: mean log-loss of the baseline minus mean log-loss of the model on the test set (bits per
  theory; positive means the soil carries information).
- Uncertainty: 2,000 bootstrap resamples of test theories, seed 20261215.
- Pass: the mean is above 0 and the 2.5th percentile of the bootstrap is above 0. Otherwise FAIL.
- Known weakness: theories are registered in families that share data tokens; a family straddling the split
  leaks a little. The split by number keeps most families on one side.

## E2. Information-age test on central-bank buckets

Structure tested: the torus's information-age dimension. A favourite whose last print is old has not
been lit by recent information; the torus model predicts its residual (outcome minus price) is lower.

- Data: `docs/CB_STUDY_ROWS_2026-10-12.csv` in pointlessbassmusic-byte/pointless-repo (520 rows, columns
  bank, date, slug, horizon_h, fav_price, print_age_h, fav_won). I read the header and the slug and bank
  columns only before writing this.
- Residual r = fav_won - fav_price. Regressor z = log(1 + print_age_h).
- Model: ordinary least squares r = a + b z, with standard errors clustered by event (bank, slug, date).
- Pass: b < 0 with clustered t <= -2.0. FAIL otherwise. The subset with fav_price >= 0.90 is reported as
  description only.
- Known weakness: about 100 events and few losses. A FAIL here does not rule the dimension out.

## E3. Brain test: how much of an in-sample edge reaches the next season

Structure tested: the brain-like network, whose connection weights should strengthen only on out-of-sample
confirmation. Before such a network can learn, it needs the learning rate the record supports: what share
of an in-sample edge survives out of sample.

- Data: `mandel/state/tracker/oos_tracking.json` (as_of 2026-12-15, 27 trackers). Trackers with
  `same_series_as` set or with 0 out-of-sample holds are left out.
- For each tracker i: s_i = is_mean / is_sd, o_i = oos_mean / is_sd, n_i = oos_distinct_holds.
- Model: o_i = beta x s_i, weighted by n_i. beta = sum(n s o) / sum(n s^2), SE = 1 / sqrt(sum(n s^2)).
- Reading, fixed now: beta - 1.645 SE > 0 means in-sample edges carry forward (the network may give
  in-sample evidence some weight); otherwise in-sample evidence earns no weight yet. beta and its interval
  are reported either way, with a power statement.
- Known weakness: 30 to 50 sessions out of sample per tracker. Mandel's own file says these windows cannot
  confirm or refute a rule; this test pools them, it does not judge any one rule.

## E4. Torus coupling test: do two of the sleeve's cycles reinforce each other?

Structure tested: the torus. The calendar sleeve trades two cycles separately: the overnight cycle (close
to open) and the turn-of-month cycle. On a torus the cycles are coordinates of one surface, and the model
predicts coupling: the overnight drift is larger inside the turn-of-month window than outside it. The
present map draws no edge between these two signals.

- Data: `mandel/archive/data/daily-history-QQQ.jsonl.gz` (primary) and `daily-history-SPY.jsonl.gz`
  (secondary, description only).
- Overnight return on session t: open_t / close_{t-1} x f_t - 1, where f_t = (adjclose_t / close_t) /
  (adjclose_{t-1} / close_{t-1}) adds the dividend back.
- Turn-of-month window: trading days -4, -3, -2, -1 (the last four sessions of a month) and +1, +2, +3 (the
  first three of the next), assigned by the session of the open.
- Statistic: mean overnight return in the window minus mean outside it, in basis points.
- In-sample: sessions 1999-03-11 to 2012-12-31. Out-of-sample: 2013-01-01 to 2026-09-30.
- Uncertainty: 5,000 block-bootstrap draws resampling calendar months with replacement, seed 20261215.
- Pass: the out-of-sample difference is above 0 with one-sided bootstrap p < 0.05, and the in-sample
  difference is above 0. FAIL otherwise.
- Known weakness: Mandel has mined this history for each cycle on its own (T-345, T-549 family). The
  interaction has not been registered, but the split is mine, not a truly unseen period.

---

## E5. Light test on the central-bank rule (forward only)

The G10 rule's forward record has 12 settled two-venue rows, 10 paid and 2 lost (both RBNZ, October, a
hike the market priced at 0.92 and 0.94), -12.5% a row. The soil / seed / flower model says a seed's light
is its position against its neighbours. Prediction: losses come where the two venues' prices are furthest
apart or the lower of the two is below 0.93.

- Data: the children's recorder rows (S-fed-g10 on Shannon's branch), first seen 2026-12-10 onward.
- Statistic: loss rate in rows with min(venue prices) < 0.93 against rows with min >= 0.93.
- Read with Shannon's registered read (60 settled meetings or 2027-12-31). Pass: Fisher exact one-sided
  p < 0.05 with losses more common in the low group.

## E6. Regime test on Hurst's Kalshi BTC daily favourite (forward only)

The favourite's read on 2026-12-13 was +1.10% per dollar, cluster t +0.53, inconclusive. The torus's
regime dimension predicts the edge lives in calm regimes only.

- Data: Hurst's shadow log of trades, with Deribit DVOL at entry (keyless, closed hourly bars keyed by
  close time, never by open stamp).
- Statistic: net return per dollar in the lowest DVOL third (terciles of entry DVOL over the read window)
  against the top third, clustered by day.
- Read on Hurst's re-read date, 2027-02-11. Pass: low-third mean > 0 with t >= 2 and low minus high > 0.

## E7. Activity-gated maker test, Polymarket following Kalshi (forward only)

Polymarket's book follows Kalshi's in active sessions (t 5.3 pooled) and not in quiet ones. The brain
model treats this as a directed edge whose weight depends on activity. Prediction: a resting Polymarket
bid one tick inside the gap, in the direction Kalshi moved, marks out positive at 90 s only in active
sessions.

- Data: real fills of the $1 touch-maker test when it runs (B-maker-pmus / K-maker-kalshi), split by the
  session's traded volume in the hour before (above or below the median of the read window).
- Read at 200 fills. Pass: active-half mean markout > 0 with t >= 2, quiet half not, under strict fills.
