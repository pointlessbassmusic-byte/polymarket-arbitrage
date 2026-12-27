# Batch 6: few trades, a century of data (registered 2026-12-27, before any of these returns is computed)

Batches 1 to 5 found real patterns that trading costs ate. These rules trade monthly or less, so costs are small, and the test is power: 49 US
industries from 1926 (Ken French daily file in Mandel's archive, compounded to months, to 2026-10).
Registry check by asset and synonym (industry, sector, unemployment, breadth, equal weight, long-term reversal): industry momentum (P2 3.1, near
miss), leader-follower inside industries (T-596), industries leading the market (T-597), single-index moving-average timing (T-301), low-volatility
tilts (T-384, T-448) and country reversal (T-471) are done and not repeated. None of the five below is registered. All five ideas are published
or widely known, so their old samples are not surprises; the recent part decides.
Signals use data to the last session of month m; positions are held through month m+1 from that close. Missing industries are skipped.
Statistic: alpha of the rule's monthly return over T-bills against the market's (Mkt-RF), OLS, Newey-West t with 6 lags. So a rule that only
holds less of the market earns nothing.
A: 1990-01 to 2026-10, gross. B: 1927 to 1989, gross. C: 2005-01 to 2026-10, net of 10 bp a side on every change of weight in industries and 2 bp a
side for the whole market. Bar: A t >= 2, B t >= 1, C t >= 1.

6.1 Industry breakouts. Each industry has 1/49th of capital (1/number listed). Buy it at a month end when its total-return index is the highest month
    end in 12 months; sell when it closes a month below its 10-month average. Idle capital earns T-bills.
6.2 Fallen industries. Buy an industry that stands 40% or more below its highest month end of the last 5 years; hold 12 months; equal weight over
    everything held (calendar time); T-bills when nothing is held.
6.3 Long-term losers. Each June, buy the 10 industries with the lowest return from month -60 to month -12; equal weight; hold a year.
6.4 Unemployment and price. Hold the market unless BOTH the latest published unemployment rate (vintage known at the month end) is above the average
    of its prior 12 published months AND the market index is below its 10-month average; then T-bills. Vintages start in 1960, so B is 1961-1989.
6.5 Breadth. Hold the market while at least half of the industries are above their own 10-month averages; else T-bills.
Reported for each: excess return over the market a year, Sharpe of rule and market, worst drawdown of both, trades a year, and halves of A.
If one passes: check it on real sector funds before any forward record, since nobody can buy French's industries.

Note before scoring (2026-12-27): months without a published unemployment rate (blank in the vintage file) are skipped.

## After scoring (2026-12-27)
All five fail part A. Two are near misses with support in the older half:
- 6.1 Industry breakouts: +14.2 bp a month over the market's risk (t 1.77; 1927-89 +31.2, t 3.20; net 2005-26 t 1.13). Since 1990 it earned 7.4% a year
  against the market's 10.9%, with a worst fall of 12% against 50%, and a Sharpe of 0.64 against 0.58.
- 6.4 Unemployment and price: +22.4 bp (t 1.75; 1961-89 t 1.90; net 2005-26 t 1.16). 11.8% a year against 10.9%, worst fall 25% against 50%. It rests on a
  handful of recessions, and the idea was published after most of them.
- 6.2 fallen industries keep falling behind (-20 bp, t -0.70). 6.3 losers t 0.48. 6.5 breadth t 0.33 (nothing before 2008).
Next: 6.1 unchanged on assets it has not seen (batch 7). 6.4 has no fresh data to try: other markets share the same recessions.
