# Batch 8 (written before any fetch or score, 2026-12-16 03:05 UTC)

The user asked whether the failed bets would have won if inverted. Taking the other side of 7.1, 7.2 and 6.2 on the same
data was looked at as description only (see the user update): selling the EUR/USD buckets +0.8% per $ (t +0.14),
selling the 10Y buckets +2.2% (t +0.33), buying S&P tails -25.7%. An inversion chosen after seeing a result is
post hoc, so it counts only when registered and scored on data it was not found on. 8.1 and 8.2 do that.

Registry check (harness names and claim text): no theory sells off-centre Kalshi FX or rate buckets (T-378 bought
near-certain sides across venues; 8.1-8.2 differ: fresh non-event days, symmetric off-centre buckets, book gate). FOMC
statement-day drift (T-341) covered SPY, QQQ, IWM, TLT, GLD, BTC, not EFA minus SPY. Post-FOMC drift (T-584) is about
equities after surprises, not the dollar. No theory on the dollar around CPI or payroll releases.

8.1 Inverse of 7.1 on fresh days: off-centre EUR/USD buckets are overpriced (longshot bias). KXEURUSD 10 am ET events
    on 30 days drawn at random (seed 20261216) from 2022-08 to 2026-12, excluding FOMC decision days and the days
    before them. Entry at the bar ending 3 pm ET the day before; reference = FRED noon EUR rate that day. Buckets 1 and
    2 places above and below the reference bucket. Buy NO at 1 - yes bid plus taker fee when the yes book is two-sided
    and under 5 cents wide and the NO ask <= 0.97. Return per $, clustered by day. Own bar t >= 2 and at least one
    loss (else the Jeffreys bound decides).
8.2 Inverse of 7.2 on fresh weeks: off-centre 10Y buckets are overpriced. KXTNOTEW weekly events on 30 weeks drawn at
    random (same seed) whose week holds no month's last session. Entry at the bar ending 3 pm ET three sessions
    before settle; reference = DGS10 of the session before entry. Buckets 1 and 2 places above and below. Same buy,
    gate, statistic and bar as 8.1.
8.3 The dollar channel in stocks on FOMC days (5.4c moved to equities): EFA minus SPY close-to-close return on
    scheduled FOMC decision days against other days, 2002-2026, Welch t. Own bar t >= 2.
8.4 Does the pre-FOMC dollar drift reverse after the statement? Mean G10 log change in USD per unit from noon on the
    decision day to noon the next FX day, against other days, 1999-2026, Welch t. Own bar t <= -2 (dollar recovers).
8.5 The dollar before CPI and payroll releases (5.4c's thesis on other announcements). Mean G10 log change in USD per
    unit from noon the day before to noon the release day (8:30 am release, inside the window), against days with no
    CPI, payroll or FOMC event, 1999-2026, Welch t. Own bar t >= 2.

X6 (gold vs silver) and a fresh-day test of 6.2's reverse (S&P tails cheap on high-volatility days) wait for batch 9.
All p-values join the program's BH table (q 0.10).
