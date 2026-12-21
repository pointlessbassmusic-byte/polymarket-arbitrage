# daytrader program 4: earnings-gap day trade across US stocks (DT-6)

Pre-registered 2026-12-21, before any SEC filing index was fetched and before the all-stock daily
bars (still downloading for program 3) were read for this purpose.

## Idea and mechanism

Post-earnings drift is slow reaction to news. If it starts on the first session, a stock that opens
with a large gap after an earnings release should keep moving the same way from the open to the
close. This is a same-day trade over the whole stock universe. It is a different mechanism from the
tests Mandel already ran (T-333 SPY gap fade, T-604 S&P reversal, T-661/T-671 attention sorts) and
from Hurst's `pead-revisit` (a 20-day hold sorted on analyst surprise).

## Data

- Earnings releases: SEC EDGAR 8-K filings carrying Item 2.02 ("Results of Operations"), from each
  company's `submissions` JSON, with the acceptance timestamp. EDGAR is public; requests carry a
  generic client name only.
- Prices: Alpaca SIP daily bars (split-adjusted), 2020-06 to 2026-12, from program 3's download.
- Universe: non-ETF symbols in today's Nasdaq Trader lists that map to an SEC CIK, with prior close
  > $5 and 14-session mean volume >= 1,000,000 shares on the event day.
- **Survivorship: today's names only** (the ticker-to-CIK map is current). The trade is held for
  hours and takes both directions, so survivorship alone cannot produce the sign. The result is
  still labelled survivor-only.

## Rule

Event day d: the first session whose open follows an Item 2.02 8-K accepted after 16:00 ET of the
previous session and before 09:25 ET of d. Filings accepted during regular hours are dropped.
Gap g = open_d / close_{d-1} - 1. If |g| >= 2%: take the gap's direction at the open (long after
a gap up, short after a gap down), exit at the close. One trade per event.
Trade return = sign(g) x (close_d / open_d - 1).

## Costs and account

Market-on-open and market-on-close orders, one share, cash account. Cost **10 bp per round trip**
(5 bp a side, for the gap between a retail MOO/MOC fill and the print in a stock on a news day),
sensitivity **20 bp**. Shorts need a margin account and borrow, so the long side (gap up) and short
side (gap down) are reported separately. If the rule passes, the 09:31 NBBO cost is measured on a
quote sample before any paper arm.

## Claim DT-6a (one trial; cumulative daytrader N = 38)

Statistic: the per-day mean trade return net of 10 bp (one number per day with at least one
event), NW t with 5 lags.
Periods: in sample 2020-08-03..2023-12-29; **out of sample 2024-01-02..latest**.
Pass (all): OOS mean > 0 with t >= 2.0; in-sample mean > 0; OOS mean > 0 separately on
Nasdaq-listed and on other-listed stocks (the second universe); OOS mean exceeds the same rule on
non-earnings gap days of the same universe (the control: is it earnings, or just any gap?);
at least 1,000 OOS events; DSR at N = 38 >= 0.95 on the OOS daily series.
Supported if all hold; not supported if the OOS mean <= 0 or t < 1; else inconclusive.

Reported, not trials: long side and short side; |g| bands 2-5%, 5-10%, >10%; the 20 bp case; the
in-sample numbers; the non-earnings control; hit rate and worst day. If the result is
significantly negative (a fade), that is a new observation to register separately, not a pass.
