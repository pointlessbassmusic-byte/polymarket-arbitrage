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
