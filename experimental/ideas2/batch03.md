# Program 2, batch 3 (written before scoring, 2026-12-16 19:20 UTC)

Registry check (harness names and claim text): factor momentum (fact_factor_momentum) and gold/silver COT extremes
(b6c_pub_gold_cot_extremes, not_supported) are registered, so not taken. No theory on industry momentum, the yield
curve leading financials, breakevens leading commodities. Polymarket calibration is registered broadly (late
favourite, low rank, volume, near-certain carry, shock continuation); 3.5 is a differentiated variation of
b6c_pmcal_late_favorite restricted to sports, labelled so.

3.1 Industry momentum (Moskowitz & Grinblatt 1999), after publication: Ken French 49 industries (daily file compounded to
    months), rank by the return over months t-12..t-2, long the top 5 and short the bottom 5, equal weight, held month
    t; 2000-2026. Mean and t. Own bar t >= 2.
3.2 The same on the nine original sector SPDRs (XLB, XLE, XLF, XLI, XLK, XLP, XLU, XLV, XLY): top 3 minus bottom 3,
    2000-2026. Mean and t. Own bar t >= 2.
3.3 Curve leads banks: change in DGS10 - DGS2 over month m against XLF minus SPY over month m+1, 1999-2026, HC1 slope.
    Own bar t >= 2 (steepening helps bank margins with a lag).
3.4 Breakevens lead commodities: change in DGS10 - DFII10 over month m against DBC minus SPY over month m+1, 2006-2026,
    HC1 slope. Own bar t >= 2.
3.5 (variation of b6c_pmcal_late_favorite) Polymarket sports favourites: closed markets on disk whose event slug starts
    with nba, fifwc, premier, champions, nfl, mlb, nhl or ufc; the YES token's last daily price at least 24 h before
    the close, when in 0.60-0.90. Statistic: outcome minus price, clustered by event. Own bar t >= 2 (favourites
    under-priced).

## After scoring (the registration above is unchanged)
3.4 PASS: a 1-point rise in the 10-year breakeven (DGS10 - DFII10) over a month is followed by DBC beating SPY by 6.3%
the next month (t +3.30, 246 months); survives BH in program 2 and jointly. Check (batch03_robustness.json, description
only): 2006-2015 t +3.16, 2016-2026 slope +6.8 but t +1.55; without 2008-2009 t +2.22. As a sign rule: DBC - SPY
+0.92% a month after months when breakevens rose, against when they fell (51% of months rose). Verdict for intake:
FORWARD (paper): monthly, hold DBC over SPY after a month in which the 10-year breakeven rose; both Alpaca-tradeable.
3.1 industry momentum after publication +0.63% a month, t +1.57 (fail, near); 3.2 sector SPDR momentum t +0.30;
3.3 curve leading XLF t +0.02; 3.5 only 7 sports markets qualified (t -0.78), too few to say anything.
