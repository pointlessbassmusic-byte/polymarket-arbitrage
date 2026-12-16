# Program 2, batch 5 (written before scoring, 2026-12-16 19:58 UTC)

Registry check (harness names and claim text, ledger fetched now): bond time-series momentum is registered
(b6c_misc_bond_tsmom_fred), so not taken; COT ideas are registered or failed. No theory tests industries, BAB or
momentum on FOMC days, or breakevens leading oil futures before 2006.
Fresh data for program 2's two candidates: FOMC meetings of 1994-1998 (before the sector ETFs existed) through Ken
French's industry returns, and 2003-2005 for 3.4 (before DBC existed) through oil futures.

5.1 Fresh era for XLK-XLU: French industries, mean(Hardw, Chips) minus Util, on FOMC decision days 1994-1998 against
    other days 1994-1998, Welch t. Own bar t >= 2.
5.2 Fresh era for XLY-XLP (1.1): mean(Rtail, Autos, Meals, Fun) minus mean(Food, Hshld, Beer, Smoke), FOMC days
    1994-1998 against other days, Welch t. Own bar t >= 2.
5.3 Betting-against-beta (AQR BAB-USA daily) on FOMC decision days against other days, 1994-2026, Welch t. Own bar
    t <= -2 (high beta wins on FOMC days, so BAB loses).
5.4 Momentum (Ken French Mom daily) on FOMC decision days against other days, 1994-2026, Welch t. Own bar t <= -2
    (a risk-on day favours recent losers).
5.5 Fresh window for 3.4: breakeven change over month m against oil futures (CL=F) minus SPY over month m+1, months
    2003-01 to 2005-12 only (36 months, before DBC), HC1 slope. Own bar t >= 2. Low power is accepted.
