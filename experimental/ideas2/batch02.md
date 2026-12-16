# Program 2, batch 2 (written before scoring, 2026-12-16 19:05 UTC)

Registry check (harness names and claim text, Mandel's ledger fetched now): b13_calendar_a_vix_buildup_fomc is about
VIX rising before FOMC, b13_intraday_a_vix1d_fomc_ratio about VIX1D on FOMC days, macro_fomc_im_hm_filter about
information versus monetary shocks; none conditions a cross-asset rotation. No theory on rotation on other central
banks' days, by SEP meeting, by Kalshi pre-meeting uncertainty, or by cuts. Unscheduled Fed actions were planned but
dropped: the file holds only 5, too few.
Basket = T-858's four pairs (EFA-SPY, SLV-GLD, SPHB-SPLV, XLK-XLU), equal-weight mean of those available that day.

2.1 SEP meetings (March, June, September, December: projections and, until 2019, the only press conferences) against
    other FOMC meetings, 2007-2026: basket difference, Welch t. Own bar t >= 2 (more information, bigger relief).
2.2 Other central banks: ECB, BoE, BoJ, BoC and RBA decision dates in the Kalshi central-bank cache (2022-2026),
    excluding FOMC days and the day after; basket on those days against days with no central-bank event, Welch t.
    Own bar t >= 2.
2.3 Kalshi Fed uncertainty: for Fed meetings in the Kalshi cache, u = 1 - the favourite bucket's mid at the last bar
    at or before D-48h (as in kalshi_cb). OLS of the decision-day basket on u, HC1 t. Own bar t >= 2.
2.4 Fear level: FOMC days with VIX's previous close above the median of all FOMC days' previous closes, minus the rest,
    1999-2026, basket difference, Welch t. Own bar t >= 2.
2.5 Cuts: FOMC days where the fed funds rate (fred-DFF) 5 days after is at least 15 bp below 5 days before, minus the
    other FOMC days, 1999-2026, basket difference, Welch t. Own bar t >= 2.

## After scoring (the registration above is unchanged)
All five fail. 2.1 SEP meetings t -1.00; 2.2 other central banks' days t -0.32 (21 days): the rotation is Fed-only;
2.4 high-VIX meetings +16.2 bp, t +1.36; 2.5 cut meetings -42.0 bp, t -1.60.
2.3 came out strongly the other way (t -4.32), but a check (batch02_check23.json, description only) shows one broken
input: on 2024-01-31 the measured favourite mid was 0.005 (no two-sided book on the favourite at D-48h), so u = 0.995.
Without that meeting t -1.89; also without u > 0.4, t -0.83. Nothing to reverse; recorded as note 2.3-note.
