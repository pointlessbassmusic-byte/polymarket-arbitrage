# Batch 1: closed-end funds (registered 2026-12-24, before any price is fetched)

Why. Closed-end funds are held mostly by individuals and trade at prices that drift from the value of what they own. Discounts are
known to revert (Pontiff 1995; Thompson 1978). Mandel's T-380 is blocked for lack of net asset values. Here the fund's price move
against its own class stands in for the change in its discount: funds of one class hold similar assets, so much of the gap is discount.
This differs from T-380 (no values, shorter horizons, class-relative).

Data. Alpaca daily bars, adjustment=all (distributions reinvested), 2015-12 to 2026-11-30, for the list in funds.py (muni, credit,
equity). A listed fund with no bars, or that ends early, is used for the days it has; its last return is kept. Rights offerings are not
adjusted, which makes some losers look worse than they are and works against tests 1.1 to 1.4. The list is from memory and favours
funds that still exist: a stated bias, small for merged funds (they end near asset value).
Eligible at a signal: 260 prior sessions (1.3), else 70, a bar on the signal and entry sessions, median daily dollar volume over 60
sessions >= $300,000. A class needs 15 eligible funds.
Bad prints: a daily return above +40% or below -40% drops that fund from that holding period; counted.
Fills. Signal at the close of session t; enter at the close of t+1 (closing auction), so the bounce in the signal price is skipped.
Exit at the close one session after the next signal.
Costs. Each fund's own median quoted spread, from one quote at 15:50 New York time on 8 dates (third Wednesday of Feb and Aug, 2023 to
2026). The fund's names that turn over pay half the spread per side. A fund with no quote gets the class's 75th percentile. Spreads
are charged as constant back to 2016.
Portfolios: inside each class, sort into fifths, equal weight; average the classes available. All in bp per period.

1.1 One-week reversal. Signal: last 5 sessions' return, last session of each week. Hold one week.
    A: losers minus winners, 2021-2026, gross. B: 2016-2020, gross.
    C: losers minus the class average, all years, net of the losers' turnover cost.
1.2 Three-month reversal (discount proxy). Signal: last 63 sessions' return, last session of each month. Hold one month. Parts as 1.1.
1.3 Twelve-month reversal. Signal: last 252 sessions. Hold one month. Parts as 1.1.
1.4 December tax selling. Signal: return from the prior year's last session to the last session on or before 15 December. Enter the next
    close, exit at the last session of January. Winters 2016-17 to 2025-26 (10).
    A: losers minus winners, gross, t over winters. B: that minus the same rule run six months later (signal on or before 15 June,
    return since year end; exit last session of July), paired by year. C: losers minus the class average, net.
1.5 Class discounts revert. For each class, weekly residual r = average fund return minus beta x its ETF (MUB, HYG, SPY), beta from the prior
    104 weeks (min 52). Signal: sum of the last 4 weekly residuals. Position: minus its sign, next week's residual (entered one
    session after the signal). A: three classes averaged by week, 2021-2026. B: 2017-2020. C: weeks where the position is long only, all
    years, net of the class median spread on each change of position.
Statistics: t of the period series (non-overlapping). Bar as in PROGRAM.md. Reported: per class, turnover, costs, winners' side.
If a test passes, the next step is a fresh look at quotes on the exact trade days, not funding.

## Amendment A1 (2026-12-24, before scoring; only dates, gaps and jump counts were looked at)
- Bars start 2016-01-04, so signals start when enough history exists. ESD has no bars.
- Two symbols (MHY, PCI) stop for years and come back as other securities. All bars after a gap of more than 15 sessions are dropped.
- 1.5, part C: each change of position is charged one full class median spread. The cost of hedging with the ETF is left out.

## After scoring (2026-12-24)
One of five passes the bar.
- **1.2 Three-month reversal, one-month hold: PASS.** Losers minus winners +95.7 bp a month in 2021-26 (t 4.36), +35.9 in 2016-20 (t 1.46).
  The long side alone beats its class by +19.6 bp a month after the full quoted spread (t 2.23); +33.6 since 2021. About 2.4% a year.
- 1.1 One-week reversal: very strong before costs (+33.5 bp a week, t 7.49; both halves) and zero after them (+0.75, t 0.36).
  It turns over almost completely each week, and the median spread is 16 to 19 bp.
- 1.3 Twelve months: nothing. 1.4 December tax selling: losers lost to winners by 36 bp on average over ten winters; fails.
- 1.5 Class-level discounts: 2021-26 t 2.06, nothing before. Fails.
Doubts to settle before believing 1.2 (a t of 7 to 11 on weekly data is a leak until shown otherwise): (a) closes of thin funds sit on the
bid when holders are selling, and one skipped day may not remove that; (b) the period average of the class is not a trade one can hedge
with; (c) the fund list was written from memory. Batch 4 tests (a) and (c).
