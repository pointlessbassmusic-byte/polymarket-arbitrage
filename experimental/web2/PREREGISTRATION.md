# Web v2 and new-link tests: pre-registration

Written 2026-12-15 before any price below was fetched or scored. The commit adding this file is the time
stamp. Mandel's graph (`mandel/graph.py`, `mandel/viz/`) is not changed; v2 lives in `experimental/web2/`.

## Part 1. How v2 weighs a link (points 1 to 7)

A link joins an input to the price it must beat. Every weight is in one unit: d, the mean net result per
observation divided by its standard deviation, measured against the price paid (for an ETF rule the price
is a martingale, so the benchmark is zero excess return). Mention counts and co-occurrence stay in v2 as a
faint background layer with predictive weight 0.

1. Measured weight only. A link with no measurement against the price has weight 0.
2. Hubs. Every predictive link ends at a price hub: "prediction-market price" or "ETF / index price".
3. Out-of-sample discount. w0 = (n0 x k x d_is + n_fw x d_fw) / (n0 + n_fw), k = 0.31 (E3), n0 = 30.
   With no in-sample figure, w0 = d_fw x n_fw / (n_fw + 30).
4. Depth gate. A prediction-market link whose reference is not a deeper market pricing the identical event
   has its weight capped at 0.
5. Recency. f_rec = clip(d_recent / d_full, 0, 1) where R1 below measures it; otherwise 1 if the latest
   supporting data is within 3 years, else 0.5 ^ (years since / 5).
6. Replication. f_rep = 1 if the link replicated at a second scale or venue, 0.5 if untested, 0.25 if it
   failed replication.
7. Soil screen. Each theory node carries E1's triage score as a label marked "triage only"; it never changes
   a weight until E9 passes.

Weight w = w0 x f_rec x f_rep (after the depth gate).
A link is **paper-ready** when w > 0, its registered test passed (or the theory is `supported`), and its
forward record, if any, has t > -2. Every other link is drawn but marked as not ready.

## Part 2. New links tested before they may join v2

All are backtests on keyless Kalshi history (`api.elections.kalshi.com`, `/historical/markets` and per-ticker
candlesticks). They overlap Polymarket's sample in events, so they replicate the venue, not the events.
Any link they add enters v2 with the in-sample discount of point 3.

Common rule, fixed now:
- Universe: every finalized market in Kalshi's central-bank decision series (list in `kalshi_series.json`,
  saved with this file). Markets are grouped by event (one meeting). Where two series cover the same bank
  (KXRBADECISION / KXCBDECISIONAUSTRALIA, KXBOJDECISION / KXCBDECISIONJAPAN, FEDDECISION / KXFEDDECISION),
  meetings are de-duplicated by bank and decision date, keeping the event with more volume.
- Decision time D: the earliest close_time (or occurrence_datetime, if earlier) among the event's markets.
- Prices: hourly candlesticks; a bar is used at its end_period_ts, and only if end_period_ts <= D - 1 h and
  >= D - 168 h. The bar's closing yes ask is the price. Before scoring, the stamp is checked: the hourly
  bar's closing ask must equal the closing ask of the 1-minute bar with the same end time on at least
  one market; if it matches the bar an hour later instead, bars are shifted by one hour.
- Fee: Kalshi taker fee ceil(0.07 x p x (1 - p) x 100) / 100 per contract. Cost c = p + fee. Return per
  dollar r = settle / c - 1, settle 1 if the bucket's result is yes, else 0.
- Groups: **Fed**; **G10 other** (ECB, BoE, BoJ, BoC, RBA, RBNZ, SNB, Norges Bank, Riksbank); **non-G10**
  (all other banks).
- Uncertainty: 10,000 bootstrap resamples of meetings, seed 20261215; one-sided 95% lower bound.

**N1. Replication of the member on Kalshi.** Fire on the first bar where any bucket's ask >= 0.90; buy that
bucket at that ask. One fire per meeting.
- N1a Fed, N1b G10 other, N1c non-G10 are each scored.
- Pass (link joins v2 as paper-ready candidate): Fed and G10 pooled, mean r > 0 and lower bound > 0.
- Depth contrast (point 4): loss rate non-G10 vs Fed + G10, Fisher exact one-sided. Pass: p < 0.05 with
  non-G10 higher. Reported either way.

**N2. The untested 0.80 to 0.90 band.** Fire on the first bar where the highest bucket ask is >= 0.80;
keep only fires whose entry ask is below 0.90. Fed and G10 pooled. Pass: mean r > 0 and lower bound > 0.
Power is low; a FAIL does not close the band.

**N3. Information age within the member.** N1's Fed and G10 fires split by entry 1 to 24 h before D against
more than 24 h. Description only.

## Part 3. R1: recency of the current ETF links (point 5)

From `mandel/archive/data/daily-history-*.jsonl.gz`, dividends added back with adjclose as in E4.
- T-549 overnight QQQ and IWM: close to next open, every session, less 2 bp a night.
- T-349 pre-holiday IWM: close to close on the last session before a weekday the market is shut.
- T-574 IEF month end: close of the second-to-last session of the month to the close of the last.
- Turn of month SPY (T-559's slot): close-to-close returns on trading days -4..+3.
For each: d_full over the whole history to 2026-09-30, d_recent over 2016-10-01 to 2026-09-30. These are
measurements feeding point 5, not verdicts.
