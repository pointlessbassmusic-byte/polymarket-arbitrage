# Program 2, batch 9 (written before scoring, 2026-12-16 23:00 UTC)

Differentiated variations of Mandel's theories on assets they were not run on, all tradeable on Alpaca. Registry check
(harness names, claim text and the assets each experiment used): overnight-vs-intraday (T-348/T-549) ran on SPY, QQQ,
IWM; sell in May (T-352) on ^GSPC and SPY; Halloween (T-548) on 21 country ETFs; pre-holiday (T-349, supported) on IWM
with robustness on other indices; month-end rebalancing (T-345, supported) on SPY vs TLT. None on the sector SPDRs, GLD
or EFA vs AGG. SVXY term-structure timing is registered (svxy_regime), so not taken.
SECTORS = XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY.

9.1 (variation of T-549) Overnight minus intraday on the sector SPDRs: per day, mean over sectors of (close-to-next-open,
    dividends added back as in recency.overnight) minus (open-to-close), 2000-2026, t. Own bar t >= 2.
9.2 (variation of T-548) Halloween on the sector SPDRs: monthly returns averaged over sectors, November-April minus
    May-October, 1999-2026, Welch t. Own bar t >= 2.
9.3 (variation of T-349) Pre-holiday on the sector SPDRs: per day, mean over sectors on the last session before a
    weekday holiday against all other sessions, 1999-2026, Welch t. Own bar t >= 2.
9.4 (variation of T-345) Rebalancing on EFA vs AGG: months when EFA beat AGG month-to-date by more than 2 pp at the
    close three sessions before month end; EFA's return over the last two sessions in those months minus other
    months, 2004-2026, Welch t. Own bar t <= -2.
9.5 (variation of T-549) Overnight minus intraday on GLD, 2005-2026, t. Own bar t >= 2.
Before recording, the scorer asserts every group is non-empty and every p is finite.
