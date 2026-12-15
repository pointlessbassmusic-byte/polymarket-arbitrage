# Predictive web v2

2026-12-15. Research and paper only. Mandel's web (`mandel/graph.py`, `mandel/viz/`) is unchanged; v2 reads
it and writes only here. Rules were pre-registered in `PREREGISTRATION.md` (commit 2dcc4e4) before any new
price was fetched.

## Run it

```
python3 experimental/web2/recency.py          # R1 (writes results/R1.json once)
python3 experimental/web2/kalshi_cb.py fetch  # keyless Kalshi reads, paced to the shared rate budget
python3 experimental/web2/kalshi_cb.py score  # N1-N3 (writes results/N1_N3.json and fires.csv once)
python3 experimental/web2/build_v2.py         # graph_v2.json
python3 experimental/web2/build_page.py       # web-v2.html
```

## What v2 does (points 1 to 7)

| Point | In v2 |
|---|---|
| 1 Measured weight | Link weight is d (mean net result per observation / sd) against the price paid. Mention and co-occurrence links: 1,574 of the old web's 1,740, kept as background at weight 0. |
| 2 Price hubs | Every link ends at "prediction-market price" or "ETF / index price" (benchmark: zero excess return). |
| 3 Out-of-sample discount | In-sample d x 0.31, then forward data moves it: w0 = (n0 k d_is + n_fw d_fw) / (n0 + n_fw). |
| 4 Depth gate | A prediction-market link with no deeper market pricing the identical event is capped at 0. |
| 5 Recency | f_rec = d over 2016-2026 / d over the whole history (R1), else an age fade. |
| 6 Replication | x1 replicated, x0.5 untested, x0.25 failed. |
| 7 Soil screen | E1's triage third is shown on theory links and never moves a weight. |

A link is paper-ready when its weight is above 0, its registered test passed (or the theory is supported),
it has no FAIL on its trade, and its forward t, if any, is above -2.

## Findings so far

- 36 measured links. Under amendment A1, 20 are paper-ready, all ETF or index links. The strongest are
  Treasury month end (T-574: 10-year, IEF, TLT), SPY versus TLT at month end (T-345), the VIX futures roll
  in contango (T-534) and the variance premiums (GLD, USO, TLT, BTC, SPY).
- No prediction-market link is ready. The central-bank rule is the only one above zero, barely: +0.007
  under A1, below zero under the registered rule. Its two forward losses nearly cancel its backtest.
- **R1, recency.** Overnight QQQ and IWM, pre-holiday IWM and turn of month are as strong or stronger over
  2016-2026 as over their full histories. IEF month end has faded to 72%, and its weight carries that.
- **E3 correction.** This morning's E3 pooled two trackers that are not tradeable returns (T-515, a variance
  ratio; T-53, the VIX index). Without them the carry-over estimate is -0.74, 95% interval -2.03 to +0.56,
  on 18 trackers. Our forward windows are too short to measure it. v2 keeps 0.31 as a judgement, not as a
  measurement. The original E3 file is unchanged; the correction is
  `experimental/results/E3_correction_2026-12-15.json`.
- **Amendment A1 (post hoc, for Mandel's approval).** The registered rule counts any in-sample history as 30
  forward observations, so 52 noisy nights pushed overnight QQQ below zero despite 27 years. A1 sets the
  prior strength from the carry-over's uncertainty: n0 = max(30, 1 / (0.66 x |d_is|)^2). Both weights are
  kept in `graph_v2.json`.
- **N1 to N3**, the new central-bank links on Kalshi history: see `results/N1_N3.json` once scored.

## Limits

- Several prediction-market d values are derived from a reported t and n, or from a mean with an assumed sd.
  They are marked `approx` in `pm_links.json` with the derivation.
- d per observation is not comparable across frequencies (a monthly rule has a larger d than a nightly one
  of the same annual Sharpe). The paper-ready test uses only the sign, so this affects ranking, not
  readiness.
- "Ready" for a variance-premium link means the measure is supported and positive. Trading it needs options;
  the paper sleeves already hold the ones Alpaca can trade (T-560, T-568).
