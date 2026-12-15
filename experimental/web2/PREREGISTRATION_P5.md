# P5: dollars per $100, original weighting (v2) against v2.2, walk-forward (written 2026-12-15, before scoring)

Rules (tradeable on Alpaca, rebuilt from mandel/archive/data, dividends added back):
overnight QQQ and overnight IWM (close to next open, less 2 bp a night); pre-holiday IWM (close to close, less 2 bp an
event); turn of month SPY (close to close on days -4..+3, less 2 bp a window, charged on its first day); IEF month end
(close to close on the month's last session, less 2 bp an event).

Walk-forward, test years 2008 to 2025 (2026 reported to September as description). At each 1 January, using only data
before it, per rule: forward window = observations in the last 365 days; in-sample = everything before that.
- v2 (original weighting as v2 kept it): w = (30 x 0.31 x d_is + m x d_fw) / (30 + m) x f_rec, f_rec = clip(d over the last
  ten years of history / d over all history, 0, 1).
- v2.2: w = (n0 x 0.44 x d_is + m x d_fw) / (n0 + m), n0 = max(30, 1 / (0.0558 x |d_is|)^2); no recency factor.
- Equal weight: 1/5 each (reference).
$100 is split across rules in proportion to max(w, 0) (all zero: held as cash, earning nothing). A rule's share earns
its net return on each of its events in the year (simple sum, no compounding, no leverage).

Score: dollars per $100 per year. v2.2 wins if its mean yearly dollars exceed v2's; the paired yearly difference is
reported with its t. ADOPT the v2.2 weighting for sizing if it wins with paired t >= 2; if it wins with t < 2, FORWARD;
if it loses, REJECT.
