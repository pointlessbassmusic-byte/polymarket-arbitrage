# Batch 9 (written before any fetch or score, 2026-12-16 04:05 UTC)

Registry check (harness names and claim text): KXGOLDVSSILVERD returns no markets from the keyless API, so X6 is
dropped. Turn of month on country ETFs is registered (b7_cal_tom_country_etfs), so it is not taken. FOMC-day drift
(T-341) covered SPY, QQQ, IWM, TLT, GLD, BTC; not DBC, SLV minus GLD, or the 1994-1998 FX meetings. No quarter-end
theory on rate-sensitive equity sectors.

9.1 Fresh data for 5.4c (dollar weakens into FOMC): the scheduled meetings of 1994-1998, which 5.4c's registered
    sample left out. Mean log change in USD per unit across the currencies quoted then, noon the day before to noon on
    the decision day, against other days of 1994-1998, Welch t. Own bar t >= 2.
9.2 Fresh asset for the same thesis: DBC (commodities, priced in dollars) minus SPY, close to close on FOMC decision
    days against other days, 2006-2026, Welch t. Own bar t >= 2.
9.3 Fresh asset, silver over gold on FOMC days (silver is more sensitive to the dollar and to risk): SLV minus GLD,
    close to close, 2006-2026, Welch t. Own bar t >= 2.
9.4 Reverse of 6.2 on fresh days: the S&P book under-prices tails on volatile days. KXINX daily events on 30 days drawn
    (seed 20261216) from 2023-11-15 to 2026-09-30, excluding batch 6's 40 days, with the previous VIX1D close above its
    median over that window. Buckets 3 places above and below the one holding L (SPY bar ending 10:30 am ET x the
    GSPC/SPY ratio). Buy YES at the ask plus fee at the bar ending 5 h before close, only with a two-sided yes book
    under 5 cents wide. Return per $, clustered by day. Own bar t >= 2 (a sample with no wins fails).
9.5 4.1's thesis (balance-sheet selling of bonds at quarter end) in bond-like stocks: VNQ and XLU averaged, last
    session of quarter-end months minus other months, 2005-2026, Welch t. Own bar t <= -2.

All p-values join the program's BH table (q 0.10).

## After scoring (the registration above is unchanged)
9.1 fails: on the 1994-1998 meetings (fresh data for 5.4c) the dollar did not weaken into FOMC (-3.3 bp, t -0.56,
40 meetings). 9.2 fails: DBC minus SPY on FOMC days +2.2 bp, t +0.19. So the fresh-data test of the dollar thesis is
mixed: two of three fresh checks fail, and 5.4c / 8.3 should be read with that in mind.
9.3 PASS: SLV beats GLD by 31.8 bp on FOMC decision days (t +3.08, 163 meetings). Check (batch09_robustness.json,
description only): 2006-2015 t +2.13, 2016-2026 t +2.27; without the 15 days of a 200 bp or larger gap, +24.2 bp
(t +3.38); median +26.2 bp, positive on 64% of meetings. Since DBC and the 1990s dollar show nothing, it reads more
like a risk-on move on FOMC days than a dollar move. Verdict for intake: FORWARD (paper): long SLV, short GLD, close to
close on the decision day; both are Alpaca-tradeable.
9.4 fails: buying S&P tail buckets on volatile days lost 33.9% a dollar (3 of 29 won). 9.5 fails (+15.6 bp, wrong
sign): 4.1's quarter-end weakness does not reach REITs and utilities.
