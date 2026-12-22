# daytrader program 36: is the weak-close edge concentrated in downtrends? Second sample (DT-37)

Written 2026-12-22, after Program 35's table and before the sector funds were split by trend.

## Why

Program 35 tested whether the rule earns less when SPY is below its 200-day average and found
the opposite on SPY, QQQ and IWM: +49.5 bp a trade below against +12.4 bp above (Welch t 4.21,
both halves). Every year of those three funds has now been read, so the reverse claim cannot be
tested on them. The nine sector SPDRs are the second universe this family has used before
(Programs 10, 15, 18); their trades have not been split by market trend.

## Test (one trial)

Mandel's daily archive, XLB XLE XLF XLI XLK XLP XLU XLV XLY, entries from 2002. The confirmed
rule on each fund (IBS below 0.30; exit first close with IBS above 0.5, five sessions at most),
4 bp. Each trade labelled by whether SPY closed above or below its own 200-day average on the
entry day.

**Claim DT-37:** trades entered with SPY below its 200-day average earn more than the others:
difference > 0 with t >= 2, where the t is Newey-West on per-entry-day means (below-days against
above-days, Welch on the day means), and the same sign in 2002-2013 and 2014-2026; and the
above-average trades still have a positive mean. Day means are used because nine funds signal
together.

A pass means the edge is mostly a downtrend effect: a candidate for sizing by regime in a new
forward record, and an explanation of the flat months of 2026. It changes no existing record.
Trial count rises by 1 to 1,217.
