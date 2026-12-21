# Program 5 batch 7 (registered 2026-12-21, before scoring): price levels with resting orders

The user asked for tests "relative to price levels" at 15- and 30-minute, hourly, daily and weekly horizons. Batch 5
showed that chasing a level with a stop order loses to slippage. This batch does the opposite: a resting LIMIT order at
a known level, which fills at the level or better and pays no spread on entry. The adverse selection of such fills
(they happen when price is moving against the order) is inside the measured return.
Data: the 30-minute bars with high and low already on disk (SPY QQQ TLT GLD SLV IEF USO, 2016-01-04 to 2026-11-30). No
fetch. Registry check (theories/THEORIES.md, today): no test of resting orders at the prior day's high or low, at the
prior close after a gap, or at the weekly open. Mandel's IBS rule (T-574 family) buys weak closes at the close; that
is a daily close rule, not an intraday level.
Fill rule. A buy limit at level L rests from the open. If the 09:30 bar opens below L, the fill is that open (a limit
fills at the better price). Otherwise it fills AT L in the first bar whose low is strictly below L. Mirror for sell
limits. One fill a side a day. Exit prices are bar closes. Cost: no entry cost; exit pays half the median spread
at that fund and time from costmap.json (SPY 0.1, QQQ 0.2, GLD 0.2, TLT 0.6, USO 0.7 bp at the close; the 15:00 column
is used for exits inside the session). Returns in bp, signed by side; days with no fill are not in the sample.
7.1 Fade the prior day's range in stocks: buy at the prior full session's low, sell short at its high, exit 16:00.
    A: SPY 2016-2026, both sides pooled, net, mean > 0, t >= 2. B: QQQ, t >= 1. C: SPY 2021-2026, t >= 1.
7.2 The same in bonds, gold and oil. A: GLD, t >= 2. B: TLT, t >= 1. C: USO, t >= 1.
7.3 The same fills, short horizon: exit at the close of the bar AFTER the fill bar (30 to 60 minutes later).
    A: SPY, t >= 2. B: QQQ, t >= 1. C: GLD, t >= 1.
7.4 The prior close as a level after a gap: when the session opens above the prior close, a buy limit rests at the
    prior close (mirror for opens below); exit 16:00. A: SPY, t >= 2. B: QQQ, t >= 1. C: GLD, t >= 1.
7.5 The weekly open as a level: from the second session of a week on, a buy limit rests at the week's first 09:30
    open if the session opens above it, a sell limit if it opens below; exit 16:00.
    A: SPY, t >= 2. B: QQQ, t >= 1. C: TLT, t >= 1.
Reported: longs and shorts apart, share of days with a fill, the mean of the opposite (breakout) side for 7.1.
Known weakness, stated now: with half-hour bars a fill is known to have happened in the bar but not what followed
inside it; exits at bar closes avoid needing that order. A pass here goes to a one-minute refill before any forward
record, as batch 5 did for breakouts.
