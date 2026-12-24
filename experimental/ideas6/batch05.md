# Batch 5: can a patient buyer keep the one-week reversal? (registered 2026-12-24, before highs and lows are fetched)

4.4 shows a real one-week reversal in closed-end funds that is about as large as the quoted spread. The last question is whether resting
orders can earn it, given that orders fill most easily when the price is about to go lower (program 5 batch 7: resting orders lost).
Signal: rule 4.3 (bottom fifth of its class by 5-session return at the week's last close t; out when it leaves the bottom half).
Buy: a limit at close(t) less half the fund's median spread, live for session t+1 only. Filled only if the low is at least 1 cent below the
    limit. Not filled: no trade, no chase; it may try again the next week if still in the bottom fifth.
Sell: when out, a limit at close(t') plus half the spread in session t'+1; filled only if the high is at least 1 cent above the limit.
    Not filled: sold at that session's close less half the spread. A position still open after 13 weeks is sold the same way.
Return of a trade: from the limit price to the sale price, all adjusted for distributions, minus the class average return between the close of the
    entry session and the close before the exit session. Nothing is subtracted on the entry and exit sessions, so a buyer filled in a
    falling market carries that loss.
Statistic: mean over trades entered in a week, averaged by week; t clustered by calendar month of entry. In bp a trade.
5.1 One-week signal. A: old funds 2021-2026. B: old funds 2016-2020. C: fresh funds, all years.
5.2 Three-month signal (rule 1.2, monthly, out at the next month's signal if it left the bottom half), the same orders. Same parts.
Reported: share of orders filled; share of sales at the limit; days held; result if every buy had filled at the limit (to show the cost of
adverse selection); by class.
If 5.1 passes: a forward record with quotes, before anything else. If it fails, the closed-end fund reversal is closed.
Adjusted highs and lows come from the same daily bars (adjustment=all).

## After scoring (2026-12-24)
Both fail; the closed-end fund reversal is closed.
- 5.1 One-week signal: -16.2 bp a trade (t -2.62) in 2021-26, -17.0 before, -29.5 (t -3.36) on fresh funds. If every order had filled at its limit it would
  have earned +16 to +19 bp. Only 63% fill, and the fills are the ones that keep falling: 32 to 48 bp a trade of adverse selection.
- 5.2 Three-month signal: +77.5 bp (t 2.81) in 2021-26, -11.6 in 2016-20, -68.5 on fresh funds. Fails.
- Seen after the fact and not claimed: muni funds alone are positive in almost every monthly version (4.1 +27.0, t 3.66; fresh +18.2, t 1.41; 5.2 +68.9
  and +39.3) while equity funds drag. Muni funds hold nearly the same assets, so their gap is mostly discount, which fits the story. But the class
  was picked after seeing the results, and batch 4's decision rule already said no to a forward record. It stays a note. A test would need
  net asset values (Mandel's T-380), which would measure the discount instead of guessing it.
