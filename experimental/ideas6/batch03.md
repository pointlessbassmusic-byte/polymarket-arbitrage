# Batch 3: slow funds follow fast markets (registered 2026-12-24, before any fund price is fetched and before batch 1 is scored)

Why. Municipal bonds, bank loans, junk bonds, preferreds and the closed-end funds that hold them trade by appointment. Their funds
trade every second, but many holders are individuals. If prices adjust late, the last week of the fast market predicts the next
week of the slow one. Registry check, by asset name (MUB, muni, BKLN, loan, PFF, preferred, BIZD, BDC, CWB, HYG, JNK, EMB) as well as
by idea: no theory has a muni, loan, preferred or BDC fund as the thing traded.
Data. Alpaca daily bars, adjustment=all, 2016-01 to 2026-11-30: slow.py's funds, plus batch 1's closed-end funds. Costs as in batch 1
(median quoted spread at 15:50 on the same 8 dates); the leader leg is charged its own spread.
Weekly. Signal: the leader's return over the week ending at the last session t. Outcome: the follower group's average return minus
beta x the leader's, from the close of t+1 to the close one session after the next week's end. Beta from the prior 104 weeks of
same-week returns (min 52). Statistic for A and B: sign(leader's week) x outcome, bp a week, averaged over the groups named, t over weeks.
Part C: long only. Hold the group when the leader's week was up, else hold nothing; return minus beta x leader, net of one spread for
each entry and each exit half; all years. t over the weeks held.

3.1 Treasuries (IEF) lead muni funds. A 2021-2026, B 2016-2020, C as above.
3.2 Junk bonds (HYG) lead loan funds. Same parts.
3.3 Stocks (SPY) lead junk, preferred, BDC and mortgage REIT, emerging debt and convertible funds: the five groups averaged. Same parts.
3.4 The class ETF leads closed-end funds (MUB, HYG, SPY to muni, credit, equity classes; batch 1's eligibility). Same parts.
3.5 The same as 3.4 with the daily clock: the ETF's day t, outcome from the open of t+1 to the close of t+1, all sessions. Position only
    when the ETF's move is in the outer fifths of its prior 252 sessions. C: long only on top-fifth days, net of a full spread.
Reported: each group alone and the plain slope. Bar as in PROGRAM.md.

Note before scoring (2026-12-24): the nearest neighbour is T-601 (SPY leads HYG over 60-minute bars, 2025-26, not_supported). It is a
different horizon; 3.3's junk group overlaps it in asset. Tests 3.4 and 3.5 need the opens and closes already fetched for batch 1.

## After scoring (2026-12-24)
None passes. The lag is real but small, and spreads take it.
- 3.1 Muni funds follow Treasuries: +9.0 bp a week (t 2.87) in 2021-26, same size but noisy before (t 0.94, bar 1.0). Near miss.
- 3.2 Loan funds follow junk bonds: strong slope over all years (t 7.6), long side net +9.3 bp a week (t 3.49), but the main sample
  2021-26 is only +2.5 (t 1.12): fading, fails.
- 3.3 Stocks do not lead junk, preferred, BDC or emerging debt funds. 3.4 and 3.5: closed-end funds lag their ETF a little (t 2.6 and 3.2);
  the long side loses 5 and 21 bp net.
