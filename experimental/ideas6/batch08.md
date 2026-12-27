# Batch 8: company events with a control group (registered 2026-12-27; only event counts for three sample months were looked at, no prices)

Why. Splits, special dividends and dividend rises are public, dated and frequent, so there are thousands of independent events. The claimed
cause is slow reaction or steady buying by individuals, strongest outside the S&P 500, where big funds hold less.
Registry check by asset and synonym: no theory on stock splits, special dividends or dividend increases. T-374 (run-up into the predicted ex-date,
current S&P 500, not_supported) and T-629 (initiations, S&P 500, not_supported) are neighbours: 8.5 is a variation of T-374 on a wider list and
a whole month, and is labelled so.
Data. Alpaca corporate actions (cash dividends, forward splits), 2016-01 to 2026-11-30, by ex-date, delisted names included. Alpaca daily bars,
adjustment=all, for the names used. Fund flags from DoltHub post-no-preference/stocks (is_etf).
A company here: symbol without a dot or suffix, not flagged as a fund, not in funds.py or funds_fresh.py. A regular payer: at least 6 non-special
dividends, median gap 80 to 100 days, and at least half of consecutive dividends equal (fund payouts change every time; company payouts do not).
Liquidity at entry: price (adjusted) >= $3 and 60-session median daily dollar volume >= $1,000,000.
Costs: 20 bp a round trip per name (mid and small companies), charged in part C. Daily moves beyond +-50% inside a hold are kept (they are real for stocks).
A name with no bars after a delisting is sold at its last close.
Returns are excess over a control, in bp per event; averaged by entry month first; t over months (Newey-West, lags = holding months, at least 1).
A: 2021-2026 gross, t >= 2. B: 2016-2020 gross, t >= 1. C: all years net against SPY (what a holder really gives up), t >= 1.

8.1 Forward splits of 3-for-2 or larger. Buy the close one session after the ex-date, hold 60 sessions. Control: SPY.
8.2 Special dividends of 2% to 25% of price. Buy the close one session after the ex-date, hold 60 sessions. Control: regular payers' average over the
    same days.
8.3 Special dividend, the ex-day itself: buy the last close before the ex-date, sell the ex-date close, dividend included. Control: the payers' average that
    day. (The price is said to fall by less than the dividend. Taxes ignored and stated.)
8.4 Dividend rises of 10% or more on the last regular dividend (regular payers). Buy the close one session after the ex-date, hold 60 sessions. Control:
    regular payers with an unchanged dividend whose ex-date falls in the same month, same entry rule.
8.5 Expected dividend month (variation of T-374). At each month end, hold for the next month the regular payers that had a regular ex-date in that calendar
    month a year before. Control: all other regular payers. Equal weights. C: against SPY, net of 20 bp a round trip on what turns over.
Reported: events, months, the share of months above zero, large names (volume above $20 million) alone, and the control's own gap to SPY.
If one passes: fresh check on its own terms before a forward record, as in batches 4 and 7.

## Amendment A1 (2026-12-27, before any price is fetched)
- The $3 price floor is dropped. On split-adjusted prices it would remove stocks that later rose and split, using knowledge of the future. The dollar-volume floor
  stays (volume and price are adjusted together, so splits do not distort it).
- The size of a special dividend is its rate over the UNADJUSTED close before the ex-date, so raw closes are fetched for those names.
- "Without a suffix" means one to four letters, or five letters not ending in P, Q, R, W, X, Y or Z (preferreds, bankruptcies, rights, warrants, funds, foreign lines).

## Amendment A2 (2026-12-27, prices are downloading, none has been read)
The filters leave 3,082 regular payers, too many for companies alone: exchange-traded notes and preferreds with plain tickers also pay a constant amount each
quarter. A name is dropped from every list if the standard deviation of its daily returns over its whole life, days beyond +-20% left out, is under 0.8%. Listed
companies are not that calm; notes and preferreds are. Counts are reported. Event counts: 418 splits, 1,869 special dividends.

## After scoring (2026-12-27; check08.py for the diagnostics)
All five fail. 701 calm or priceless names were dropped; 2,605 regular payers remain.
- 8.1 Splits (237 events): the mean is carried by a few names (SEZL +345%); the median split stock trails SPY by 2.2% over 60 sessions and only 43% beat it.
- 8.2 Special dividends (411): +21 bp against other payers since 2021 (t 0.17); median -2.6%. The feed flags few before 2021 (10 months), so part B is thin.
- 8.3 The ex-day (420): -8 bp (t -0.38). The price falls by about the dividend.
- 8.4 Dividend rises of 10% or more (3,938): +74 bp over unchanged payers since 2021 (t 2.20), +22 before (t 0.35), and -42 against SPY after costs (t -0.84). Near
  miss in one half only. A holder would have done better in SPY.
- 8.5 Expected dividend month (118 months, about 420 names held): -3.6 and +7.6 bp. Nothing, which agrees with T-374.
