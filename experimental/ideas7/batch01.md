# Batch 1: forecast changes, rank and earnings surprise (registered 2026-12-27; only table structure and row counts were looked at, no prices)

These effects are published and old (Ball and Brown 1968; Stickel 1991; Chan, Jegadeesh and Lakonishok 1996). Many studies say they faded after 2000 in large stocks. So a
null is likely, and a large result is a leak until shown otherwise.
Universe at a signal: a company symbol (batch 8's rule in program 6: plain ticker, not flagged as a fund), a snapshot in the last 14 days with at least 3 analysts on the
current fiscal year, 60 prior sessions, median daily dollar volume >= $2,000,000 over 60 sessions. Equal weights. No price floor (it would use later splits).
Clock. Signal at the last session of a month with snapshots dated before that session; enter at the close of the next session; exit one session after the
next month's last session. A name that stops trading is sold at its last close.
Costs: 20 bp a round trip on what turns over. Shorting costs are not modelled in A and B.
Returns in bp a month; t is Newey-West with 3 lags.

1.1 One-month revision. Change of the consensus for the same fiscal year end since the snapshot nearest to a month earlier, over max(|old consensus|, $0.10). (After a fiscal
    year rolls over, the old value comes from that snapshot's "Next Year" row.) Top tenth minus bottom tenth.
1.2 Three-month revision, same rule.
1.3 Zacks rank: "Strong Buy" minus "Strong Sell".
    For 1.1 to 1.3: A 2022-2026 gross, B 2018-2021 gross, C the long side minus the universe average, all years, net.
1.4 Earnings surprise. (reported - forecast) / max(|forecast|, $0.10), matched to the first calendar date 5 to 100 days after the period end. Tenths are cut on the
    surprises of the previous 90 days. Enter at the close of the second session after the calendar date, hold 60 sessions. Each event's return is minus the
    universe average over the same days. Series: events averaged by entry month. Top tenth minus bottom tenth. A 2023-2026, B 2020-2022, C top tenth, net, all.
1.5 Surprise confirmed by price: events in the top third by surprise and the top third by reaction (close before the calendar date to the close one session after it,
    minus the universe) against events in the bottom third by both. Same clock and parts as 1.4.
Reported: by size (dollar volume $2 to 20 million, above $20 million), long side against SPY, number of names, turnover, and results without the best and worst month.

## After scoring (2026-12-27)
All five fail. About 2,000 companies a month, 52,089 earnings events, delisted names included.
- 1.2 Three-month revision is closest: +80 bp a month in 2022-26 (t 1.80), nothing in 2018-21 (+0, t 0.00); the long side beats the universe by 39 bp net (t 1.66) and SPY by 17 (t 0.40).
- 1.1 One-month revision: right sign in both eras (+41, +34), t 1.31 and 0.61. 1.3 Zacks rank: +16 then -47; nothing.
- 1.4 Surprise drift: +117 in 2023-26 (t 0.93), -304 in 2020-22. 1.5 Surprise confirmed by price: +124 (t 2.11), -76 before (t -0.53).
- The months of 2020-21 swing by thousands of basis points (junk rallies hurt every "good news minus bad news" book), so these tests had little power.
  The medians of both sides are negative because a few big winners carry the averages.
No result here is large enough to suspect a leak.
