# Program 3, batch 1 (written before any fetch or score, 2026-12-21)

Registry check (harness names and claim text, ledger fetched today): nothing on Treasury bill supply, the Treasury cash
balance (TGA), reserves or liquidity drains, tax-payment dates, or the bitcoin ETF fixing hour. Short-volume ratio is
registered on SPY (b13_short_a_svr_spy_10d) and cross-sectionally on stocks (b13_short_b_svr_xs_monthly); 1.3 is a
variation on ETFs other than SPY. Intraday momentum on hourly SPY failed (T-427), so no closing-hour idea is taken.

1.1 Bill supply drains cash from risk assets. Weekly (Friday-to-Friday) net bill issuance = bills issued that week
    (total accepted) minus bills maturing that week; z against the trailing 52 weeks. Next week's SPY return on z.
    A: 2003-2026, HC1 slope t <= -2. B: 1994-2002 (SPY), slope t <= -1. C: QQQ 2003-2026, t <= -1.
1.2 The Treasury's cash balance (TGA) drains reserves. Weekly change in the Treasury General Account (Federal Reserve
    account, closing balance), z against the trailing 52 weeks; next week's SPY return. A: 2015-2026 slope t <= -2.
    B: 2006-2014, t <= -1. C: QQQ 2015-2026, t <= -1.
1.3 Short-volume pressure in ETFs (variation of b13_short_a_svr_spy_10d, not SPY): daily short-volume ratio (FINRA
    ShortVolume / TotalVolume) for XLB XLE XLF XLI XLK XLP XLU XLV XLY TLT IEF GLD SLV IWM QQQ EFA; z against each
    fund's trailing 60 days; next 5-session return; pooled, clustered by date. A: 2024-01 to 2026-12, slope t <= -2.
    B: 2022-01 to 2023-12, t <= -1. C: the bond and metal funds alone (TLT IEF GLD SLV) over A's window, t <= -1.
1.4 The bitcoin ETF fixing hour: US spot bitcoin ETFs strike NAV at 4 pm ET, so creations are hedged into the
    15:00-16:00 ET hour. Coinbase BTC-USD hourly; that hour's return minus the mean of the other 23 hours, per day.
    A: ETF era 2024-01-11 to 2026-12, t >= 2. B (placebo era): 2022-01-01 to 2024-01-10, the same hour weaker
    (A minus B > 0, t >= 1). C: ETH-USD over A's window (ETH ETFs from 2024-07-23 only), t >= 1.
1.5 Tax-payment drains (unrelated to prior themes): corporate and individual tax dates (the 15th, or next business day,
    of April, June, September, December) drain reserves into the TGA. SPY close-to-close on that day and the next
    session, against all other sessions. A: 1994-2026, Welch t <= -2. B: the same days' TGA change is positive
    (2006-2026; the mechanism), t >= 1. C: QQQ 1999-2026, t <= -1.
Volatility-matched placebo for 1.4: the hour's absolute return is compared with the other hours as a description.

Amendment before any score (2026-12-21): (1) the archived ETF prices end 2026-09-30, so every "to 2026-12" window ends
2026-09-30. (2) TGA balance series = "Federal Reserve Account" closing balance (2005-10 to 2021-09), then "Treasury
General Account (TGA)" (2021-10 to 2022-04-15), then "Treasury General Account (TGA) Closing Balance" (from 2022-04-18),
all in $ millions. (3) FINRA files are requested for trading days only: a missing holiday file answers 403, which the
first run stopped on as if it were a refusal. (4) Coinbase candle times are bar starts; the 15:00-16:00 ET bar is the
one starting at 15:00 ET; an hour's return is close / open - 1.

## After scoring (the registration above is unchanged)
All five fail; none passes part A. Four of the five point the other way from the registered claim:
- 1.1 bill supply: no link (A t +0.70; B +0.12; C +0.76).
- 1.2 TGA builds: next-week SPY slightly higher, not lower (A t +0.81; B 2006-2014 t +2.07 the wrong way).
- 1.3 ETF short-volume ratio: higher short volume is followed by higher, not lower, 5-session returns (A t +1.48; the
  bond and metal funds t +2.15). Consistent with market makers' short sales filling buy orders (ETF short volume is
  mostly liquidity provision, not bearish bets). Wrong direction, so not a pass; noted for a fresh test only.
- 1.4 BTC 15:00-16:00 ET hour: -2.7 bp against other hours in the ETF era (t -1.57), similar before the ETFs (-4.3 bp):
  no ETF fixing effect.
- 1.5 tax days: the mechanism is real (TGA rises by $30.8bn more than other days, t 8.3), but SPY rises on those days
  (+11.0 bp, t +1.50; QQQ +16.7, t +1.40), the opposite of a reserve-drain effect.
The first dry run printed 1.1, 1.2, 1.4 and 1.5 before 1.3's data arrived; the recorded rows are those same numbers.
