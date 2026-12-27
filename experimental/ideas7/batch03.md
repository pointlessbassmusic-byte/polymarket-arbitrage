# Batch 3: company financial statements (registered 2026-12-27, the user's request; only table structure and share counts of six known names were looked at)

The program is reopened for one batch. Balance sheets, income and cash-flow statements from the same source (quarters since 2016, years since 2012, about 9,500 companies,
vanished ones included).
What is known beforehand. All ideas here are famous. Mandel tested published factor returns or funds for some: T-383 quality fund, T-386 profitability factor, T-449 share issuance
(all not_supported), T-445 accruals (parked), T-451 F-score (inconclusive). How value and profitability did after 2018 is widely reported, so these are not blind tests. What is new: single
companies, including those that vanished, equal weights, and the long side net of costs, which is what a small account could hold.
Timing. The tables carry the fiscal period end and no publication date. A quarter is used from 90 days after its end, a yearly cash-flow figure from 120 days. Most companies report sooner. Values are used up
to 270 days (quarters) or 480 days (years) after the period end. Figures may include later corrections by the source: a limit that cannot be checked.
Trailing year = the last four quarters, all present, spanning 250 to 290 days between first and last period end.
Market value = shares outstanding at the period end, moved to the signal date by splits, times the raw close of the signal month. A split within 100 days after the period end counts as already in the share
count if the count jumped from the previous quarter by more than the square root of the split ratio.
Companies with no current assets reported (banks, most insurers) are left out: these ratios mean nothing for them.
Universe, clock, controls, statistic and parts: batch 2 (percentile ranks; controls: momentum, last month, volatility, dollar volume; A slope 2022-26 t >= 2; B slope 2018-21 t >= 1; C top tenth minus universe, net of
20 bp a round trip, all years, t >= 1). The universe average now covers the same names that have the signal.

3.1 Cheap: trailing operating income (income_after_depreciation_and_amortization) / (market value + long-term debt + notes payable + current debt - cash).
3.2 Profitable: trailing gross profit / total assets.
3.3 Cheap and profitable: the average of the ranks of 3.1 and 3.2.
3.4 Buying back shares: minus the change in log split-adjusted shares over four quarters.
3.5 Slow growth: minus the change in total assets over four quarters.
3.6 Cash behind the earnings: (yearly operating cash flow - yearly net income) / total assets.
3.7 All together: the average rank of 3.1, 3.2, 3.4, 3.5 and 3.6 (at least four present).
Next step on a pass: a fresh check on names outside this universe (fewer than three analysts, $0.5 to 2 million a day) and on 2013-2017 with yearly statements, before any forward record.
On no pass: the statements are closed for monthly trading.
