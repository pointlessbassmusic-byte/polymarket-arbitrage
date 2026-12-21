# Program 3, batch 6 (last; written before any score, 2026-12-21)

Registry check (harness names and claim text, ledger fetched today): weekly cross-sectional stock reversal and
Avellaneda-Lee mean reversion are registered and not supported, so no reversal test is taken. Nothing on 52-week-high
momentum or the MAX (lottery) effect at stock level. Low volatility is registered through factor files and ETFs
(fact_bab_etf), not at stock level: 6.2 is a variation. Put-write against buy-write is registered on Cboe indices
(b6b_bw_putwrite_vs_spy; T-170 supported): 6.5 is its real-quote variation. No iron condor at real quotes.
Stock set, stated now: the 389 stocks added to or removed from the S&P 500 in 2016-2026 with Alpaca daily bars
(2015-11 to 2026-12; adjusted). It is not the full index and not survivorship-free in the usual sense (it holds both
entrants and leavers); results describe this set. Portfolios: equal weight, monthly rebalance on the last session,
quintiles of the stocks with data; long minus short, next month's return. No Alpaca fetch is needed (data on disk).
Three-part bar (PROGRAM.md). No result is printed before all five are recorded.

6.1 52-week-high momentum (George & Hwang 2004): rank by close / highest close of the prior 250 sessions; long the top
    quintile, short the bottom. A: 2021-2026, mean > 0, t >= 2. B: 2017-2020, t >= 1. C: the same on returns with each
    stock's market beta (trailing 250 sessions, against SPY) removed, 2017-2026, t >= 1.
6.2 (variation of the low-volatility family) Low minus high volatility: rank by the sd of daily returns over the prior 60
    sessions; long the lowest quintile, short the highest, on beta-removed returns. A: 2021-2026, t >= 2.
    B: 2017-2020, t >= 1. C: raw returns, 2017-2026, t >= 1.
6.3 MAX (lottery) effect (Bali, Cakici & Whitelaw 2011): rank by the highest daily return of the prior month; long the
    lowest quintile, short the highest. A: 2021-2026, t >= 2. B: 2017-2020, t >= 1. C: beta-removed returns, 2017-2026,
    t >= 1.
6.4 SPY iron condor at real quotes (dolt-chain-SPY): first quote date of each month, expiry nearest 30 days (21-45);
    sell the put nearest 5% below and the call nearest 5% above spot at their bids, buy the put nearest 10% below and the
    call nearest 10% above at their asks; hold to expiry. P&L per unit of maximum loss. A: 2019-2026, mean > 0, t >= 2.
    B: mid-month entries, t >= 1. C: 3%/8% strikes, t >= 1.
6.5 (real-quote variation of T-170) Put-write beats buy-write: same entries and expiry; put-write = sell the put nearest
    spot at its bid, cash-secured, return on strike; buy-write = buy SPY at the close, sell the call nearest spot at its
    bid, return on cost, both to expiry. Put-write minus buy-write per month. A: first-of-month entries, mean > 0,
    t >= 2. B: mid-month entries, t >= 1. C: strikes 2% out of the money on each side, t >= 1.

## After scoring (the registration above is unchanged)
All five fail. 6.1 52-week-high momentum +0.60% a month (t +0.66); 6.2 low minus high volatility, beta-removed, nil
(t -0.02); 6.3 MAX effect the wrong way (-1.2% a month, t -1.15); 6.4 iron condor at real quotes about zero (-0.3% of
max loss, t -0.12): the call side gives back what the put side earns (4.2: +3.5%).
6.5 put-write minus buy-write: -8.7 bp a month (t -3.07; mid-month -12.0, t -4.53), the opposite of T-170. This is a
flaw in my registered design, not evidence against T-170: the put-write leg was not credited the Treasury-bill interest
on its cash collateral (the Cboe PUT index is), worth roughly 20 bp a month over 2019-2026, more than the gap. By
put-call parity the two should differ by about that interest. Recorded as a fail of the test as registered; no reversal
is claimed and none is queued.
