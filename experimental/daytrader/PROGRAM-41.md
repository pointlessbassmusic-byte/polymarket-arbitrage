# daytrader program 41: the days around a stock split (DT-41)

Written 2026-12-27, before any return around a split was computed.

## Why

A split changes nothing about a company, but it draws small buyers: forward splits make shares
look cheap, reverse splits mark companies in trouble. The effective date is public beforehand, so
a trade can be planned. Neither this family nor Mandel has tested it.

## Data

Alpaca corporate actions (forward and reverse splits, 2020-08 to 2026-12) and daily bars,
split-adjusted. Non-fund stocks with prior 20-session median dollar volume of at least $2M and
split-adjusted bars on every day used. Delisted names included where Alpaca serves them.

## Candidates (5)

E = the first session at the new share count.
- Forward splits, long: (1) close E-6 to close E-1; (2) close E-1 to close E; (3) open E to
  close E+2.
- Reverse splits, short: (4) close E-1 to close E; (5) open E to close E+2.
Returns minus SPY over the same window. Cost per round trip including the hedge: 20 bp long,
60 bp short. A day's return is the mean over events with the same E.

Forward split dates are normally public more than a week ahead, but that is not checked per
event. Many reverse-split stocks cannot be borrowed; a pass on 4 or 5 is a statistical result only.

## Procedure

1. In sample (E from 2020-08-03 to 2023-12-29): net mean > 0, NW t >= 2.5 (unrounded), at least
   60 event days. Take the best forward and the best reverse candidate that pass.
2. Out of sample (2024-01-02 on): score those once, Holm one-sided 0.05. **Confirmed** if net
   mean > 0, Holm p < 0.05, t >= 2, median event positive, positive at double cost.
   If nothing passes step 1 the out-of-sample data is not read.

Trial count rises by 5 to 1,348.
