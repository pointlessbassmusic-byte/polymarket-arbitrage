# Program 2, batch 4 (written before scoring, 2026-12-16 19:35 UTC)

Registry check (harness names and claim text, ledger fetched now): no theory uses breakevens to time commodity or
energy assets. On Kalshi CPI, b6c_pmxv_kalshi_cpi_nowcast tests a nowcast model against Kalshi prices; 4.4 and 4.5
are different (pricing of longshots and favourites inside the CPI and payroll books, with the book gate).

4.1 Fresh asset for 3.4: breakeven change (DGS10 - DFII10) over month m against USO minus SPY over month m+1,
    2006-2026, HC1 slope. Own bar t >= 2.
4.2 Fresh asset for 3.4: the same against XLE minus SPY, 2003-2026. Own bar t >= 2.
4.3 Fresh asset for 3.4: the same against GLD minus SPY, 2005-2026. Own bar t >= 2.
4.4 Kalshi CPI and core CPI longshots (cached KXCPI, KXCPICORE): at the last bar at or before D-24h, buckets with
    mid 0.05-0.20 and a two-sided book under 5 cents wide; buy NO at 1 - bid plus the taker fee. Return per $,
    clustered by event. Own bar t >= 2 with at least one loss (else the Jeffreys bound decides).
4.5 Kalshi payroll favourites (cached PAYROLLS): at the last bar at or before D-24h, the highest-mid bucket when its mid
    is 0.60-0.90 and its book is two-sided and under 5 cents wide; buy YES at the ask plus fee. Return per $, one per
    event, t. Own bar t >= 2 with at least one loss.

## After scoring (the registration above is unchanged)
4.1 PASS on its bar: breakeven rise leads USO over SPY next month, slope +13.3% per point, t +2.55. Check
(batch04_robustness.json, description only): without 2008-2009 t +1.54; 2016 on t +1.41; next-month USO-SPY and DBC-SPY
correlate 0.80, so 4.1 is mostly the same bet as 3.4, not independent support. 4.2 (XLE, t -0.93) and 4.3 (GLD,
t +0.13) fail: the signal shows up in oil futures, not in energy stocks or gold. Verdict: 4.1 PARK (same bet as 3.4);
3.4 stays FORWARD but with the caution that its fresh-asset support is weak and leans on 2008-2009.
4.4 Kalshi CPI longshots with the book gate: -0.11% per $, t -0.04 (88 buys, 7 losses): priced about right.
4.5 had no fires: no payroll favourite had a two-sided book under 5 cents at D-24h.
