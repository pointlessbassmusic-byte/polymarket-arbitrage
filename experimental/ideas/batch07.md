# Batch 7 (written before any fetch or score, 2026-12-16 00:50 UTC)

Registry check (harness names and claim text): no theory uses KXEURUSD or KXTNOTEW. Quarter-end theories in the
registry are on IWM only (T-346 quarter_end_reversal, not_supported); none on bonds' first session of a quarter, gold
at quarter end, or the dollar at quarter end. X2 (S&P calendar drifts inside daily Kalshi books) is dropped: a 10 bp
daily drift is too small against 25-point buckets to test with ~40 days. X6 (gold vs silver) is held for a later batch.

Kalshi conventions as in batch 6 (bar-end candles, buy at the ask plus taker fee, return per dollar). A t built from a
sample with no losses is degenerate; then the verdict uses the Jeffreys 95% upper loss rate against breakeven.

7.1 (X7) The dollar before FOMC on Kalshi. KXEURUSD daily events that settle at 10 am ET on a scheduled FOMC decision
    day (before the 2 pm statement), 2022-08 to 2026-12. Entry at the bar ending 3 pm ET the day before. Reference =
    FRED's noon EUR rate that day (known at entry). Buy YES on the 2 buckets just above the bucket holding the
    reference (a bet that EUR/USD rises, the dollar weakens). Return per dollar, clustered by meeting. Own bar t >= 2.
7.2 (X4) Month-end Treasury rally on Kalshi. KXTNOTEW weekly events whose settle week holds a month's last trading
    session L. Entry at the bar ending 3 pm ET on the session before L. Reference = DGS10 of the session before entry.
    Buy YES on the 2 buckets just below the bucket holding the reference (a bet on lower yields). Return per dollar,
    clustered by month. Own bar t >= 2.
7.3 Bonds rebound on a quarter's first session (thesis: dealers shrink balance sheets into quarter end, 4.1, and
    rebuild after). TLT, AGG, MBB, IEF averaged per month; first-session close-to-close return, quarter-start months
    minus other months, 2002-2026, Welch t. Own bar t >= 2.
7.4 Gold at quarter end (the same funding thesis on another asset). GLD last-session return, quarter-end months
    minus other months, 2005-2026, Welch t. Own bar t <= -2.
7.5 The dollar into quarter end (dollar funding squeeze). Mean log change in USD per unit across the FX file's
    currencies from the 4th-last FX day to the last FX day of the month; quarter-end months minus others, 1999-2026,
    Welch t. Own bar t <= -2 (dollar stronger at quarter end).

All p-values join the program's BH table (q 0.10). Passes get a description-only check before any intake verdict.

## After scoring (the registration above is unchanged)
All five fail. 7.1: buying the two EUR/USD buckets above the noon rate the afternoon before FOMC lost 48.5% a dollar
(3 of 31 buys won; 22 of 53 planned buys had no ask under 0.97 at entry). 5.4c's dollar drift does not show up in
Kalshi's thin daily books, where bucket bets carry a large spread. 7.2: month-end 10Y buckets below lost 50.4% (2 of
33 won). 7.3 (quarter-start bond rebound), 7.4 (gold at quarter end) and 7.5 (dollar into quarter end) show nothing;
the quarter-end effect in 4.1 is specific to bonds' last session. 35 p-values; BH keeps the same 7.
