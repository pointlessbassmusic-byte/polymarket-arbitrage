# daytrader program 26: buying extreme opening gap-downs in stocks (DT-28)

Written 2026-12-22, before any extreme-gap return was computed.

## Why

Program 11 sorted liquid stocks into gap deciles and found nothing, and Program 20 found nothing
on index funds. Deciles hide the tail: a stock that opens 15% to 40% below its previous close is
a different event (forced selling, margin calls, stop orders into the opening auction), where a
same-day or two-day rebound is plausible and large enough to clear small-stock costs. Long only,
auction in and auction out, so it fits a cash account.

## Data

Alpaca SIP daily bars, split-adjusted, 2020-06 to 2026-12-18, all non-ETF US stocks in the
Program 3 universe, which includes names since delisted where Alpaca still serves them.
Eligible on day d: previous close at least $2 and median dollar volume of the prior 20 sessions
at least $2M. Gaps below -90% are treated as data errors. Known contamination: spin-offs and
special dividends look like gap-downs and are not removed (they dilute the result toward zero).
Survivorship: a stock that stops trading inside the hold is dropped, which favours the claim;
the count of such drops is reported.

## Candidates (6)

Gap = open / previous close - 1 at or below -15%, -25% or -40%. Buy at the open. Sell at that
day's close, or at the close two sessions later. Cost 30 bp per round trip (60 bp sensitivity).
A day's return is the mean over that day's events.

## Procedure

1. In sample (2020-08-03..2023-12-29): keep candidates with net mean > 0, NW t >= 3 and at least
   100 event days; take the best by t.
2. Out of sample (2024-01-02 on): score it once. **Confirmed** if OOS net mean > 0 with t >= 2,
   positive at 60 bp, median trade positive, and positive among stocks with dollar volume of at
   least $20M. If nothing passes step 1 the out-of-sample data is not read.

Trial count rises by 6 to 1,194.
