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

## After scoring (added 14:30 UTC; the registration above is unchanged)
Scores: 4.1 t -2.29 PASS; 4.2 t +2.47 PASS; 4.3 t +2.22 PASS; 4.4 and 4.5 fail. With 20 p-values, Benjamini-Hochberg
keeps 4 (P6.G5, 4.1, 4.2, 4.3), so all four are "recommended" under the program rule.
Notes found after scoring (batch04_robustness.py, description only, not counted as tests):
- The "Note" and "Bond" families as registered include inflation-protected (TIPS) auctions. Nominal auctions only, month
  clusters: IEF t +2.23 (holds), TLT t +1.83 (weaker).
- The auction cycle has faded. Nominal 10-year on IEF: 2002-2013 t +1.88, 2014-2026 t +1.27; the after-auction rally is
  gone since 2014 (+0.3 bp). TLT 2014-2026 t +0.94. Verdict for intake: FORWARD (paper only), not ADOPT.
- 4.1 holds in recent data: since 2014, TLT -31.7 bp (t -2.51), AGG -7.1 (t -1.76), MBB -7.8 (t -1.91). Use: skip the
  IEF/bond month-end rule in March, June, September and December. Verdict for intake: ADOPT as a quarter-end exception.

## Correction (added 2026-12-15 15:20 UTC; nothing above is changed)
The registry check for 4.2 and 4.3 was wrong: it searched for the data bundle name, not the theory. Mandel already
tested this cycle twice, and both were not_supported: b6c_pub_treasury_auction_cycle (X-ef7cb82d: +7.9 bp, p 0.18, 652
auctions) and b13_calendar_a_pre_auction_concession (X-54b93ca1: pre-auction concession -2.6 bp net, p 0.44).
4.2 and 4.3 are another way to measure a theory that already failed, and the earlier tries are not counted in this
program's BH table. With the post-2014 fade (t +1.27, +0.94), the verdict for intake is changed from FORWARD to
PARK: no paper fund. Their rows stay in results.json as scored. 4.4 and 4.5 (bid-to-cover, supply size) are not in
the registry. 4.1 is distinct from T-345 (pension rebalancing signal), which sorts months by stock-bond performance,
not by quarter end. From batch 5 the check also searches harness names and theory text for the idea's keywords.
