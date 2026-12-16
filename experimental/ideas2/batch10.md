# Program 2, batch 10 (last; written before scoring, 2026-12-16 23:35 UTC)

Fresh assets for 9.5's thesis: an ETF whose underlying trades in hours when the ETF is shut earns more overnight than
intraday. Registry check (harness names, claim text and assets, ledger fetched now): overnight harnesses ran on SPY,
QQQ, IWM (T-348, T-549, b7_cal_overnight_qqq_iwm) and on intraday persistence; none on SLV, TLT, USO, IBIT or EFA.
Design as 9.5: per session, (close-to-next-open, dividends added back) minus (open-to-close), t over sessions.

10.1 SLV, 2006-2026. Own bar t >= 2.
10.2 TLT, 2003-2026 (Treasury futures trade overnight). Own bar t >= 2.
10.3 USO, 2006-2026 (oil futures trade overnight). Own bar t >= 2.
10.4 IBIT, 2024-2026 (bitcoin trades around the clock). Own bar t >= 2.
10.5 EFA, 2002-2026 (its stocks trade in Europe and Asia while it is shut). Own bar t >= 2.
The scorer asserts every group is non-empty and every p is finite. After this batch, SUMMARY.md closes program 2.

## After scoring (the registration above is unchanged)
10.1 PASS: SLV overnight minus intraday +9.2 bp a day (t +3.26). Check (batch10_robustness.json, description only):
2006-2015 t +1.58, 2016-2026 t +3.07; overnight-only hold +5.0 bp a day net of 2 bp (t +2.32); its daily gap correlates
0.79 with GLD's, and SLV's gap exceeds GLD's by 4.6 bp (t +2.47). With 9.5 this is one precious-metals overnight rule,
not two. Verdict FORWARD (paper) as a GLD + SLV overnight basket.
10.4 PASS on its bar: IBIT +23.8 bp a day (t +2.02, 681 days), but the second half is t +0.76 and the net overnight hold
t +1.84. Verdict PARK (short sample, fading).
10.2 TLT (t -0.94), 10.3 USO (t -0.11), 10.5 EFA (t -0.63) fail: the overnight edge is not a general "global hours"
effect; it shows in precious metals (and, briefly, bitcoin), not in bonds, oil or foreign stocks.
