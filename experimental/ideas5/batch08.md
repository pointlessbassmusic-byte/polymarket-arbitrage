# Program 5 batch 8 (registered 2026-12-22, before any price is read): earnings days on large stocks

The user chose this batch. Probes so far read only dates, table names and row counts.
Stocks, fixed without hindsight: the Dow Jones Industrial Average as it stood in February 2019 (the start of the option
archive), less the two whose tickers later changed (DWDP, UTX): MMM AXP AAPL BA CAT CVX CSCO KO DIS XOM GS HD IBM INTC
JNJ JPM MCD MRK MSFT NKE PFE PG TRV UNH VZ V WMT WBA (28). Stocks that later left the index or stopped trading stay in
until their data ends. Today's largest companies are NOT used (they are past winners).
Data: earnings dates from DoltHub post-no-preference/earnings (earnings_calendar, 2020-01 on; not committed, licence not
checked); option quotes from post-no-preference/options by point query on snapshot dates (CC BY-SA 4.0, committed with
attribution); daily bars raw, split-adjusted and fully adjusted from Alpaca (not committed). Events: earnings dates
2020-02-01 to 2026-10-31. Registry check (theories/THEORIES.md today): Mandel has index-level variance-premium tests
and no single-stock earnings test at quotes.
d = the calendar's earnings date. Because the hour is not always given, every test treats d-1's close as "before" and
d+1's close as "after" (trading days).

8.1 Selling the earnings straddle at real quotes.
    Entry snapshot: the last archive snapshot with quote date before d and at most 6 calendar days before it.
    Expiry: the earliest listed expiry at least 2 calendar days after d (and within 45 days of entry).
    Strike: among strikes with a valid call and put (bid > 0, ask > bid), the one where call mid and put mid are
    closest. Sell both at the BID; hold to expiry; settle on the raw close of the expiry date.
    pnl = call bid + put bid - |S - K|; return = pnl / K, in bp. Events with a split between entry and expiry (the
    split-adjusted to raw ratio changes) are dropped and counted.
    A: all events, mean > 0, t >= 2, clusters = calendar month of the expiry. B: 2023-2026, t >= 1.
    C: earnings minus placebo > 0, Welch t >= 1. Placebo: the identical trade on the same stock entered at the first
    snapshot at least 40 calendar days after d, with the snapshot's quote date standing in for d, and dropped if the
    stock's next earnings date falls on or before the placebo's expiry.
    Reported: the same at mids, mean days held for both groups, win rate, worst event, credit as a share of K.
8.2 Drift after earnings. reaction = stock return from close(d-1) to close(d+1) minus SPY's. Position = sign of the
    reaction, held from close(d+1) to close(d+21), stock minus SPY, net of 4 bp. Adjusted closes.
    A: mean > 0, t >= 2, clusters = calendar month of d. B: |reaction| >= 3% only, t >= 1. C: 2023-2026, t >= 1.
8.3 Run-up before earnings. Stock minus SPY from close(d-6) to close(d-1), net of 4 bp.
    A: mean > 0, t >= 2, clustered by month of d. B: 2023-2026, t >= 1.
    C: minus the same window ending 30 trading days after d (placebo), Welch t >= 1.
Accounting: 8.1 is uncovered short options; the return is on the strike (stock value), not on margin, and has an
unbounded worst case. Dividends inside the holding period are small against the straddle and ignored (stated).
Early exercise ignored. 8.2 and 8.3 use dividend-adjusted closes.

## Amendment A1 (2026-12-22, before any return is computed): scoring in two steps
The option source answers in about 45 seconds a query today, so the 8.1 pull (about 650 queries) takes roughly eight
hours. 8.2 and 8.3 use only daily bars and share nothing with 8.1. They are scored now (batch08.py) and 8.1 is scored
when its quotes are complete (batch08_opt.py). The tests, samples and bars are unchanged.

## After scoring 8.2 and 8.3 (2026-12-22; 8.1 follows when its quotes are complete)
Both fail.
- 8.2 Drift after earnings: +8.07 bp over 20 days net (t 0.38, 729 events); large reactions +31.79 bp (t 1.01);
  2023-2026 +22.93 bp (t 0.82). After good reactions the stocks drifted -2.5 bp, after bad ones they rebounded: in
  these very large stocks there is no drift to trade. The mean two-day reaction is 4.1%.
- 8.3 Run-up before earnings: +4.76 bp over 5 days net (t 0.33); 2023-2026 -8.62 bp; no excess over a placebo window.
Fetch note for 8.1: the first run was stopped by hand to time the source (about 45 s a query whatever the filter); the
truncated file tail was repaired, and the fetcher now keeps whole lines on resume.
