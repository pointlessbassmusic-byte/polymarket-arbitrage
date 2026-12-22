# daytrader program 23: is the weak-close effect about the range position or about the down day? (DT-25)

Written 2026-12-22, before this regression was run. Prompted by Mandel's T-984 (weak closes on
down days rebound, weak closes on flat or up days do not).

## Test (one trial)

Mandel's daily archive, SPY, QQQ, IWM, total-return adjusted. Every day from 2006-07-03.
y = log return from today's close to the close two sessions later, in bp.
x1 = IBS (0 to 1). x2 = today's close-to-close return divided by the standard deviation of the
previous 20 daily returns. Pooled OLS with ETF intercepts, standard errors clustered by date
with a 2-day overlap allowance (Newey-West on date sums, 5 lags).

**Claim DT-25:** with both in the regression, the day-return term is negative with |t| >= 2 on
2018 onward and on 2006-2017 separately. Reported with it: whether IBS keeps |t| >= 2 beside it,
each term alone, and the mean two-session return of the four cells (IBS below/above 0.30 by day
return below/above -0.5 sd). If only IBS survives, the rule stays as it is. If only day return
survives, a day-return entry rule is a new candidate that needs its own registered test and
forward record; this program does not create a tradeable variant.
Trial count rises by 1 to 1,180. All years here were already read by this family.
