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

## After scoring (the registration above is unchanged)
9.1 PASS: sector SPDRs earn 4.0 bp more overnight than intraday (t +2.88). Check (batch09_robustness.json, description
only): 2000-2012 t +2.97 but 2013-2026 +1.4 bp, t +0.86: faded. Verdict PARK.
9.5 PASS: GLD earns 4.3 bp more overnight than intraday (t +2.89). Check: 2005-2015 t +1.21, 2016-2026 +5.9 bp, t +3.10
(stronger recently); holding only overnight nets +2.4 bp a day after a 2 bp round trip (t +2.19). Gold trades through
Asian and European hours while the ETF is shut. Verdict FORWARD (paper): buy GLD at the close, sell at the next open.
9.2 Halloween on sectors +0.78% a month, t +1.68; 9.3 pre-holiday on sectors +10.6 bp, t +1.85; 9.4 EFA vs AGG
rebalancing -34.5 bp, t -1.88: all three point the registered way but miss the bar.
