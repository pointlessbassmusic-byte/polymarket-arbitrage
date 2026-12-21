# Program 5 batch 1 (registered 2026-12-21, before scoring): night against day, filled at the auctions

Data: the 30-minute bars already on disk (ideas4/data, 14 funds, 2016-01-04 to 2026-11-30). No new fetch.
Registry check (Mandel's ledger and theories/THEORIES.md fetched today, harness names and claim text): Mandel holds the
overnight drift (T-549 family), market intraday momentum on SPY/QQQ/IWM (failed), IBS and VIX-spike day rules, and a
stock-level overnight/intraday reversal (net -10 bp a day on 426 names). None ranks FUNDS on the night and trades the
day at the auctions, and none uses a bond or metal night as the signal. 1.2 is a cross-sectional variation of the failed
intraday-momentum tests and is marked so.

Definitions. night(d) = 16:00 price of the prior full session to the 09:30 open of d. day(d) = 09:30 open to 16:00.
Equity set E = SPY QQQ IWM EFA XLY XLP XLK XLU SPHB SPLV, on sessions full for all ten. Eras: 2021-2026 and 2016-2020.

1.1 Fund-level tug of war. Each session rank E by night(d). Long the three lowest, short the three highest, equal
    weight, 09:30 open to 16:00. Return = mean(long day) - mean(short day), in bp.
    A: 2021-2026 mean > 0, t >= 2. B: 2016-2020, t >= 1. C: 2016-2026 net of 4 bp (1 bp a side, two legs), t >= 1.
    Reported: the same with night measured against SPY beta 1 (night minus SPY night); the top-bottom spread by year.
1.2 Fund-level intraday momentum (variation). Rank E by the return 09:30 open to 15:30. Long the three highest, short
    the three lowest, 15:30 to 16:00. A: 2021-2026 mean > 0, t >= 2. B: 2016-2020, t >= 1.
    C: 2016-2026 net of 6 bp (entry inside the session 2 bp a side, exit at the close 1 bp a side, two legs), t >= 1.
1.3 Large down gaps are bought back in the session. SPY sessions whose night(d) is in the lowest fifth of the prior
    250 sessions' nights: day(d) minus day on other sessions > 0 (Welch).
    A: SPY 2016-2026, t >= 2. B: QQQ, t >= 1. C: SPY gap days, mean day net of 2 bp > 0, one-sample t >= 1.
    Reported: the highest fifth (up gaps).
1.4 The bond night leads the stock day. HC1 slope of SPY day(d) on TLT night(d) is positive (yields down overnight,
    stocks up in the session). A: 2021-2026, t >= 2. B: 2016-2020, t >= 1. C: the rule "long SPY for the day when
    TLT night > 0, short when < 0" earns > 0 net of 2 bp, 2016-2026, t >= 1.
    Reported: the slope with IEF night; the slope controlling for SPY's own night.
1.5 A strong metal night is given back in the session. HC1 slope of GLD day(d) on GLD night(d) is negative.
    A: GLD 2021-2026, t <= -2. B: SLV 2016-2026, t <= -1. C: the rule "short GLD for the day after a night in its
    highest fifth of the prior 250, long after the lowest fifth" earns > 0 net of 2 bp, 2016-2026, t >= 1.
Accounting: bars are adjusted; no dividend falls between an open and the same day's close; day legs carry no
financing. Short legs are assumed borrowable at no fee (all are large funds); stated as an assumption.
