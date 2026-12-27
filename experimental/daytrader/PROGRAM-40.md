# daytrader program 40: trading the open after each kind of 8-K (DT-40)

Written 2026-12-27, before any 8-K item other than 2.02 was fetched.

## Why

Price patterns on this data are mostly exhausted. Companies must report material events on Form
8-K under numbered items: contracts, executive departures, delisting notices, impairments. The
first reaction to a filing made outside market hours is in the next opening price (Program 14
showed it cannot be beaten after hours). The question here is whether prices keep moving, or
reverse, after that open, for any kind of event.

## Data

SEC EDGAR submissions (item codes, acceptance times) for today's US-listed non-fund stocks that
ever reached $5M median daily dollar volume; Alpaca daily bars, split-adjusted, 2020-06 to
2026-12-18. **Survivorship: today's names only** (ticker-to-company map), which flatters longs and
hurts shorts. Eligible: previous close at least $5 and prior 20-session median dollar volume at
least $5M.

## Event

8-K accepted after 16:00 New York time of one session and before 09:25 of session d. Filings
that include item 2.02 (earnings) are dropped, since Programs 4 and 8 covered them. A filing
counts once under each of its items: 1.01 1.02 1.03 2.01 2.03 2.05 2.06 3.01 3.02 3.03 4.01 4.02
5.01 5.02 5.03 5.07 7.01 8.01 (18). One event per stock, item and session.

## Candidates (108)

Enter at the open of d. Exit at the close of d, of d+1 or of d+2. Long or short. Return is
measured minus SPY's over the same window. Cost per round trip including the SPY hedge: 15 bp
long, 25 bp short. A day's return is the mean over that day's events.

## Procedure

1. In sample (d from 2020-08-03 to 2023-12-29): keep net mean > 0, NW t >= 3 (5 lags, unrounded),
   at least 100 event days. Take the best by t, at most three, one per item.
2. Out of sample (2024-01-02 on): score those once, Holm one-sided 0.05. **Confirmed** if net
   mean > 0, Holm p < 0.05, t >= 2, positive at double cost and positive among stocks trading at
   least $20M a day. If nothing passes step 1 the out-of-sample data is not read.

Trial count rises by 108 to 1,343.
