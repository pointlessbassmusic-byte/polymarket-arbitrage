# Batch 7: the breakout rule on fresh assets (registered 2026-12-27, before any of these returns is computed)

Rule 6.1 of batch06.md, frozen: at a month end buy a fund whose adjusted close is its highest month end in 12 months (13 month ends needed);
sell when it closes a month below its 10-month average; each listed fund has an equal slot; idle slots earn T-bills (RF from the French file).
No parameter changes. A fund is listed once it has 13 month ends.
7.1 Country funds (fresh): the iShares single-country funds in Mandel's archive (EWA EWC EWD EWG EWH EWI EWJ EWK EWL EWM EWN EWO EWP EWQ EWS EWT EWU EWW EWY EWZ
    EZA FXI ECH), 1997 to 2026-10. The files are only in Mandel's session, so Mandel runs batch07.py there. Nobody has scored this rule on them.
    Neighbours: T-547, T-548, T-471 use the same funds for other rules; T-300 and T-301 are momentum and moving averages on indexes.
7.2 Sector funds (not fresh: they hold the same stocks as French's industries): XLB XLE XLF XLI XLK XLP XLU XLV XLY, 1999-12 to 2026-10. It says
    whether 6.1 can be bought.
Statistic: monthly alpha over T-bills, Newey-West t with 6 lags. Months need 5 listed funds.
A: against the equal-weight basket of the same listed funds, all months, gross, t >= 2.
B: against the US market (Mkt-RF), all months, gross, t >= 1.
C: against the basket, 2010-01 on, net of 10 bp a side, t >= 1.
Decision: 6.1 becomes a forward record only if 7.1 passes. 7.2 alone cannot carry it.

## 7.2 scored (2026-12-27): fails
Sector funds, 2000 to 2026: +15.0 bp a month over the basket (t 1.64, bar 2), +18.0 over the market (t 1.95), net since 2010 +6.6 (t 0.73, bar 1). 6.1% a
year against 9.0%, worst fall 10% against 49%, 55% invested. The same picture as 6.1: less risk, less return, no proof of extra return.
7.1 waits for Mandel's run.

## 7.1 scored (2026-12-27, run once by Mandel with the frozen script; all 23 files present): FAILS
+19.8 bp a month over the basket (t 1.81, bar 2), +16.8 over the US market (t 1.33), net since 2010 +4.1 (t 0.41, bar 1). By the registered decision the
breakout rule gets no forward record and is closed.
What the three samples agree on (industries, sectors, countries): alpha of 14 to 20 bp a month with t of 1.6 to 1.8, about half invested, worst falls of 10 to 14%
where holding everything fell 49 to 59%, and almost nothing in excess since 2010. They share the same crashes, so they are not three independent
votes. It is a way to hold less risk, not a source of extra return.
