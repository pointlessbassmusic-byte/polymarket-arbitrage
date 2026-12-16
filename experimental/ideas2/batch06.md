# Program 2, batch 6 (written before scoring, 2026-12-16 20:55 UTC)

Registry check (harness names and claim text, ledger fetched now): no theory on Fed press-conference meetings, on GDP
release days for cross-asset pairs, or on profitability (RMW) / investment (CMA) factors on FOMC days.
Basket = T-858's four pairs (equal-weight mean of those available), as in batch 1.

6.1 Press conferences: 2011-2018, when only some meetings had one (2011-2012: January, April, June, November;
    2013-2018: March, June, September, December). Basket on press-conference meetings minus statement-only meetings,
    Welch t. Own bar t >= 2.
6.2 Era: the basket's FOMC-day excess (decision-day value minus the mean of that era's other days) in 2011-2026 minus
    1999-2010, Welch t. Own bar t >= 2 (more communication, bigger rotation).
6.3 Fed-only check with GDP: the basket on GDP release days (advance and later estimates, as in the file), excluding
    FOMC days, against days with no CPI, payroll, GDP or FOMC event, 1999-2026, Welch t. Own bar t >= 2.
6.4 Quality loses on FOMC days: Ken French RMW (robust minus weak profitability) on FOMC days against other days,
    1994-2026, Welch t. Own bar t <= -2.
6.5 The candidate pair's specificity: XLY minus XLP on CPI and payroll release days (no FOMC that day) against days with
    no event, 1999-2026, Welch t. Own bar t >= 2 (a pass would mean 1.1 is not Fed-specific).
