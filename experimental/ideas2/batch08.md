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
