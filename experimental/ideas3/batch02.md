# Program 3, batch 2 (written before any fetch or score, 2026-12-21)

Registry check (harness names and claim text, ledger fetched today): no theory on perpetual-funding settlement hours,
the CME bitcoin weekend gap, Treasury bill auction concessions (b13_calendar_a_pre_auction_concession is about coupon
auctions), withheld-tax receipts as a payroll nowcast, or ETF short volume as a positive signal.
Three-part bar (PROGRAM.md): A meets its bar; B and C point the same way at |t| >= 1.

2.1 Reversed 1.3, on a fresh era: ETF short-volume ratio z (same 16 ETFs, same construction) leads HIGHER 5-session
    returns. A: 2019-01 to 2021-12 (new FINRA download), slope t >= 2. B: the 12 equity ETFs alone in A's window, t >= 1.
    C: TLT IEF GLD SLV alone in A's window, t >= 1.
2.2 Perpetual-funding settlement hours: most perpetual futures settle funding at 00:00, 08:00 and 16:00 UTC; payers
    close before. Per UTC day, the mean Coinbase BTC-USD return of the three hours ending at those times minus the mean
    of the other 21. A: 2022-2026, t <= -2. B: 2019-2021 (new download), t <= -1. C: ETH-USD 2024-2026, t <= -1.
    Description: the same for absolute returns (volatility control).
2.3 CME bitcoin weekend gap fill: CME futures close Friday and reopen Sunday; traders expect the weekend move to reverse.
    Weekend move = BTC-USD Friday 22:00 UTC to Sunday 22:00 UTC; next = Sunday 22:00 to Monday 22:00 UTC. OLS of next on
    weekend move. A: 2022-2026, slope t <= -2. B: 2019-2021, t <= -1. C: ETH-USD 2024-2026, t <= -1.
2.4 Bill auction concession: 13-week bill auction high investment rate minus the previous business day's DTB3 (bp).
    SPY's next 5 sessions after auctions in the top decile of concession (trailing 104 auctions) against the others.
    A: 2008-2026, Welch t <= -2. B: 1994-2007, t <= -1. C: QQQ 2008-2026, t <= -1.
2.5 Withheld taxes as a payroll nowcast (unrelated to prior themes): from the Daily Treasury Statement, withheld income
    and employment taxes summed over the 20 business days before each payrolls release, growth against the same window a
    year earlier, minus its trailing 12-release mean. TLT close-to-close return on the release day on that surprise.
    A: 2008-2026, slope t <= -2 (strong withholding, strong payrolls, bonds fall). B: 2-year yield change (DGS2) on the
    release day, slope t >= 1 (the same mechanism in yields). C: IEF... not fresh; C = SPY return on the release day,
    slope t >= 1 (a strong labour market lifts stocks).

Amendment before any score (2026-12-21): withheld taxes come from the DTS "federal_tax_deposits" table ("Withheld Income
and Employment Taxes", 2005-10-03 to 2023-02-13) spliced to "deposits_withdrawals_operating_cash" ("Taxes - Withheld
Individual/FICA", from 2023-02-14); one row per day is used (the first line on days with several). Payroll release days
from the archive's macro-release-employment-situation file; DTB3 and DGS2 from the archive's FRED files. The archived ETF
prices end 2026-09-30, so every window ends there. This time no result is printed until all five can be scored together.

## After scoring (the registration above is unchanged)
All five fail. 2.1: on the fresh 2019-2021 era the reversed short-volume signal is absent (A t -0.57; equities -0.15;
bonds and metals -0.92), so 1.3's positive sign was not a stable effect. 2.2: funding-settlement hours are not weaker
(A t -0.60; 2019-21 t -0.06; ETH t -1.19). 2.3: no CME weekend gap fill (A slope +0.26, t +1.24, the wrong way).
2.4: the closest: after top-decile 13-week bill concessions SPY's next 5 sessions are -42.7 bp (t -1.63) and QQQ
-57.3 bp (t -1.80), but 1994-2007 goes the other way (+25.8 bp, t +1.30). 2.5: withheld-tax growth does not move TLT
on payroll days (t +0.13).
