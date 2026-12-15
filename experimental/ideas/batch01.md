# Batch 1 (written before scoring). Data: cached Kalshi central-bank history, all 153 meetings.

Gated fire (used by 1.1, 1.2, 1.5): first hourly bar within D-168h..D-1h where a bucket's mid >= 0.90 and ask - bid < 0.05.

1.1 Hold against move. Gated fires on "hold" buckets lose less often than fires on hike or cut buckets.
    Fisher one-sided (move loses more). Bar p < 0.05.
1.2 Runner-up strength. At the fire bar, if the second-highest bucket mid >= 0.05 the favourite loses more often.
    Fisher one-sided. Bar p < 0.05.
1.3 Late momentum. Every meeting's favourite (highest mid) at D-48h with mid in 0.50..0.95: regress (won - mid48) on
    (mid48 - mid72). Bar: slope > 0 with t >= 2 (one-sided p from normal).
1.4 Longshot NO. Every bucket with mid in 0.02..0.15 at D-48h: buy NO at 1 - bid plus fee. Bar: mean net return > 0 with
    t >= 2, clustered by meeting.
1.5 Volume confirmation. Gated fires on meetings whose total volume is above the median of fired meetings lose less often.
    Fisher one-sided. Bar p < 0.05.
Registry check: none of these appear (searched hold/move, runner-up, momentum, longshot NO on central-bank buckets).
