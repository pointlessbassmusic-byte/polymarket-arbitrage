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

## Part 2: the ten overlooked items (v2.1)

Pre-registered in `PREREGISTRATION_P2.md` (commit 88e0eda). Built by `build_v21.py` into `graph_v21.json`, with
v2 and v2.1 weights side by side. `compare.py` writes the old-against-new view (`results/P2_compare.json`).

| Item | Outcome | Evidence |
|---|---|---|
| 1 False discoveries | Kept, changed | The pre-registered estimator was invalid (it multiplied by the share of rejected theories with p < 0.05, about 18%; those were rejected by stricter bars, so that share isn't the rate at which chance results pass). Benjamini-Hochberg at q = 0.10 kept: 19 of 20 supported theories with a recorded p survive. The t >= 3 gate is dropped: on past data all six rules with first-half t < 3 stayed positive in the second half. First forward evidence goes against the check: the one link it removed that has data (T-320) did +0.54 on 12 observations, noise-sized. |
| 2 Families | Kept | Carry-over from first to second half: calendar 0.98 [0.63, 1.33], variance premium 0.54 [0.28, 0.80]. Predicting each rule's second half from the other rules in its family halves the error of the flat 0.31 (weighted squared error 0.0031 to 0.0015). |
| 3 Redundant capture | Kept | `recorder.py`: keyless, independent of the Linode box, append-only `forward/recorder.jsonl`. First rows logged for the 12-15 to 12-18 meetings (one correction row for a first-run bug). |
| 4 Typed measurements | Kept | `units.py` refuses the pool E3 made; re-run through it, E3 reproduces the correction. |
| 5 Loss rate | Kept | The Polymarket G10 backtest (57 wins, 0 losses) scored d 0.85 the old way; the loss-rate bound (2.6%) does not clear breakeven (2.2%) at a 0.978 entry, so it is unproven. Forward since: 2 losses in 12. Kalshi: 5 losses in 78, bound 12.2% against breakeven 2.7%. |
| 6 Forecast log | Kept | Every recorder row carries our probability (Kalshi win rate by regime: 0.942 telegraphed, 0.875 converging), the price, the time; settlement rows follow. |
| 7 Venue pooling | Dropped | PV1: pooled Brier 0.00535 against Kalshi 0.00538 and Polymarket 0.00578 on 178 rows, 45 meetings; difference inside noise. |
| 8 Execution first | Kept as a rule | Changes no current verdict; both maker links were already not ready. |
| 9 Leak checks | Kept | `preflight.py`: every check passes; a caveat found on E2 (53% of its rows priced above 0.97). |
| 10 Regime label | Kept as a label | Converging meetings lost 2 of 19, telegraphed 3 of 59; Fisher p 0.35, so a description. |

## N1 to N3: the central-bank rule on Kalshi

- **N1 FAIL.** 78 fires, 5 losses, -3.8% a fire (Fed 27 fires, 1 loss; other G10 51, 4 losses).
- Three of the five losses were the registered rule firing on empty books (an ask of 0.97 to 0.99 with no real bid,
  a week out). A labelled post-hoc check (`results/N1_sensitivity_mid.json`) fires on the bid-ask midpoint instead:
  75 fires, 2 losses (Fed September 2024, RBNZ October 2026), -0.4% a fire. Even the cleanest version breaks
  even at best after Kalshi's fee.
- **N2 (0.80 to 0.90 band) FAIL**: 13 fires, 1 loss, +8.9% mean, lower bound -8.8%. Too few to say.
- **Depth contrast PASS** (scored once the download finished; same rules): non-G10 banks lost 13 of 61 fires (21%, -18.2% a
  fire) against 5 of 78 (6.4%) for Fed and G10; Fisher one-sided p 0.0095. Where no deep rate market leads the bucket, the
  rule loses far more often. Thin books also make more empty-book fires, which is part of the same depth effect. This
  supports point 4's depth gate as a filter. It does not make the G10 version profitable.
- What this means: the reference-price member does not replicate on a second venue. With the forward record's two
  losses, the evidence now leans against it as a trade at these prices. It stays on the map as information
  (the price is usually right a week out), not as an edge.
