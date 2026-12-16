# Program 2, batch 8 (written before scoring, 2026-12-16 22:45 UTC)

Differentiated variations of Mandel's supported theories on assets or windows they were not tried on. Registry check
(harness names and claim text, ledger fetched now): IBS reversal is registered on SPY, QQQ, IWM, DIA (T-332, T-570,
b7_cal_ibs_qqq_iwm_dia), not on sector SPDRs, TLT or GLD. GVZ/VIX z-score reversion is registered (T-514,
gvz_vix_zscore_slope), not OVX/VIX or VXTLT/VIX. Turn of month already covers BTC (tom_replication), so not taken.

8.1 (variation of T-332) IBS reversal on the nine sector SPDRs pooled: next close-to-close return after a close with
    IBS = (close - low) / (high - low) < 0.2, minus each fund's unconditional mean, 2000-2026, clustered by date.
    Own bar t >= 2.
8.2 (variation of T-332) IBS < 0.2 reversal on TLT, 2003-2026, next-day excess, t. Own bar t >= 2.
8.3 (variation of T-332) IBS < 0.2 reversal on GLD, 2005-2026, next-day excess, t. Own bar t >= 2.
8.4 (variation of T-514) OVX/VIX reversion: every 20th session from 2010, z = log(OVX/VIX) minus its trailing 252-day
    mean over its sd; OLS of the next 20-session change in log(OVX/VIX) on z (non-overlapping), HC1 t. Own bar t <= -2.
8.5 (variation of T-514) VXTLT/VIX reversion, same design, from 2008. Own bar t <= -2.
Before recording, the scorer checks every group is non-empty and every p is finite.

## After scoring (the registration above is unchanged)
8.1 PASS: sector SPDRs after IBS < 0.2 earn +9.6 bp next day (t +3.23). Check (batch08_robustness.json, description
only): 2000-2012 t +2.73, 2013-2026 t +1.76; on days SPY itself did not close near its low (a sector-only signal) +5.7 bp,
t +1.97; on days SPY did, +12.2 bp: most of 8.1 is T-332's SPY signal seen through sectors. Net of a 2 bp round trip
+7.6 bp. Verdict: PARK (largely T-332, fading after 2013); the sector-only leg is near the bar, not over it.
8.4 PASS (OVX/VIX reversion, slope -0.084 per z, t -5.42) and 8.5 PASS (VXTLT/VIX, -0.050, t -4.69); both halves hold
(t -2.92/-5.39 and -3.95/-2.92). Ratios of volatility indices revert, as T-514 found for GVZ/VIX. No approved venue
trades OVX or VXTLT directly, so verdict PARK: a regime feature for the volatility sleeves, not a trade.
8.2 (TLT IBS, t +1.21) and 8.3 (GLD IBS, t +0.34) fail: the IBS reversal is an equity effect.
