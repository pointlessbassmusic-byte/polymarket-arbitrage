# Program 2, batch 7 (written before scoring, 2026-12-16 21:55 UTC)

Registry check (harness names and claim text, ledger fetched now): the 16th-of-month payday effect, sell in May,
fear-and-greed and accruals are registered, so not taken. No theory on sector-momentum timing by dispersion (implied or
realised), on drift in BTC or GLD on CPI days, or on oil around the weekly EIA inventory report.

7.1 Implied dispersion times sector momentum: the sector SPDR momentum spread (3.2's construction, top 3 minus bottom 3,
    12-1) in months after DSPX closed above its trailing 12-month median at the prior month end, minus the other
    months, 2015-2026, Welch t. Own bar t >= 2.
7.2 Realised dispersion times sector momentum: the same split by the cross-sectional sd of the nine SPDRs' returns in the
    prior month (above its trailing 36-month median), 2002-2026, Welch t. Own bar t >= 2.
7.3 Announcement premium in bitcoin: BTC-USD close-to-close return on CPI release days against other days, 2015-2026,
    Welch t. Own bar t >= 2.
7.4 Announcement premium in gold: GLD close-to-close return on CPI release days against other days, 2005-2026, Welch t.
    Own bar t >= 2.
7.5 Oil inventory-report premium: USO close-to-close return on Wednesdays (the weekly EIA report) against other weekdays,
    2006-2026, Welch t. Own bar t >= 2.

## After scoring (the registration above is unchanged)
All five fail. 7.1 and 7.2 first scored with empty groups (a numpy-bool comparison with `is True` matched nothing) and
NaN p-values, which also broke the joint BH count. Corrections 7.1c and 7.2c (same registered tests, bug fixed):
7.1c dispersion-timed sector momentum -0.22% a month, t -0.33; 7.2c realised dispersion +0.06%, t +0.13. Rows 7.1 and
7.2 are marked superseded_by, and their NaN p was set to null so BH can sort (the only change to an existing row; the
statistic text still shows the empty run). 7.3 BTC on CPI days +25 bp, t +0.67; 7.4 GLD on CPI days +8.2 bp, t +1.21;
7.5 USO on Wednesdays +6.9 bp, t +0.83.
