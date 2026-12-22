# daytrader program 35: does the weak-close rule depend on the market's trend? (DT-36)

Written 2026-12-22, before this split was computed for the confirmed rule.

## Why

The rule's losing years (2018, 2022) and its recent flat stretch were periods of falling or
choppy markets. Program 15 searched a trend filter among 60 variants but only ranked them by
in-sample t and never reported the confirmed rule split by trend. If the rule earns nothing, or
loses, when the index is below its 200-day average, standing aside then would cut the drawdowns
that make it hard to hold. If it earns as much or more there, a filter would be a mistake.

## Test (one trial)

Mandel's daily archive, SPY, QQQ, IWM, total-return adjusted, entries from 2002. Trades of the
confirmed rule (close with IBS below 0.30; exit first close with IBS above 0.5, five sessions at
most; 2 bp). Each trade is labelled by whether SPY's close on the entry day is above or below
SPY's own 200-day average.

**Claim DT-36:** trades entered with SPY below its 200-day average earn less than the others,
with Welch t <= -2 on the difference over 2002-2026 and the same sign in 2002-2013 and 2014-2026.
Reported for each regime and period: trades, mean, standard deviation, worst trade, and the
account-level effect of skipping below-average entries (return a year, worst drawdown, three
slots). A pass would make a trend condition a candidate for its own forward record; nothing here
changes FWD-1 to FWD-4. Trial count rises by 1 to 1,216. All years already read.
