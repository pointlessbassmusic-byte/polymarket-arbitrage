# Batch 4 (written before scoring, 2026-12-15 14:15 UTC)

Registry check: no theory uses treasury-auctions (0 harnesses). Pre-FOMC drift (fomc_pre_drift_oos), Halloween (T-548)
and overnight-vs-intraday are already registered, so they are not taken. The X ideas (new Kalshi markets) wait until
the CPI/payrolls download finishes; a second fetcher would break the shared Kalshi rate budget.

Common data: daily closes (adjclose) from mandel/archive/data, 2002-07 to 2026-09-30. Auction dates from
treasury-auctions (auction-result rows; the schedule is announced about a week ahead, so dates are known in advance).
"10-year family" = Notes whose term starts with "9-Year" or "10-Year" (new issues and reopenings).
"30-year family" = Bonds whose term starts with "29-Year" or "30-Year". One row per auction date.

4.1 (Q1, reversed claim, out of sample) Quarter-end bond month-end is weaker. For TLT, AGG and MBB (not IEF, which
    suggested it): last-session close-to-close return of each month, averaged across the funds available that month.
    Quarter-end months minus other months, Welch t. Own bar t <= -2. p one-sided (lower tail).
4.2 Treasury auction cycle, 10-year (Lou, Yan & Zhang 2013, RFS: dealers demand a price concession before new
    supply, and it reverses after). IEF. Per 10-year auction: post = return close(d-1) to close(d+3);
    pre = return close(d-5) to close(d-1). Statistic: post - pre per auction, mean and t. Own bar t >= 2.
4.3 The same cycle, 30-year bonds on TLT (30-year family auctions). Same statistic and bar.
4.4 Auction demand as a signal (new thesis: weak demand is absorbed slowly). 10-year family auctions; z = bid-to-cover
    minus the mean of the previous 6 same-family auctions, over their sd. IEF return close(d) to close(d+5) regressed
    on z, HC1 t on the slope. Own bar slope t >= 2.
4.5 Supply size and the concession (new thesis: a bigger concession when supply grows). 10-year family; offering
    amount up vs the previous same-family auction, against not up. IEF pre return (as in 4.2), up minus not up,
    Welch t. Own bar t <= -2. p one-sided (lower tail).

All p-values go into the program's Benjamini-Hochberg table (q 0.10). Recommend only if own bar AND BH survive.
