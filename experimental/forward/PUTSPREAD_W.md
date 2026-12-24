# Forward paper record: SPY bull put spread entered every week (registered 2026-12-21, before any entry)

Origin: program 5 test 6.1 (experimental/ideas5/batch06.md). The monthly rule of PUTSPREAD.md entered every week at
archived bid/ask earned +4% of maximum loss a trade over 401 weekly entries (t 2.44 with expiry-month clusters; weeks
the monthly test did not use t 2.42; 2023-2026 t 3.87). It is the same premium as PUTSPREAD.md, measured four times as
often, not a second independent idea. This record runs beside the monthly one, which is unchanged.
Paper only: no order is ever sent. Data and caveat as in PUTSPREAD.md (Alpaca indicative option snapshots, SPY raw
daily closes; indicative quotes are not the consolidated NBBO).
Rule, fixed now:
- Entry: on the first run in each ISO week on or after that week's first trading day (first entry: the week of
  2027-01-04). SPY's latest daily close S; among put expiries 21-45 calendar days away, the one nearest 30 days; short
  the put nearest 0.95 S at its bid, long the put nearest 0.90 S at its ask. Skip the week (logged) if a quote is
  missing, the credit is <= 0, or the credit is >= the width.
- Exit: hold to expiry; settle at intrinsic value on SPY's close on the expiry date. P&L per unit of maximum loss.
- About four spreads are open at once. Capital held = the sum of open maximum losses; reported beside each read.
- Read at 104 settled entries: pass if the mean return on maximum loss > 0 with t >= 2, where t uses clusters = the
  calendar month of the expiration. Reported weekly meanwhile as a record, not a verdict.
- Known risk, stated now: a fall of more than 10% inside a month loses every open spread in full at the same time.
Append-only: experimental/forward/PUTSPREAD_W.jsonl (kinds: entry, skip, settle).

## Amendment A1, 2026-12-22 (before any entry; the record file is still empty)

Made after a peer replication of test 6.1 and a brief from Mandel. Nothing above is deleted; where the two differ, this section rules.

1. One rule. The entry now drops invalid quotes first (bid <= 0 or ask <= bid) and then picks the strikes nearest 0.95 S and 0.90 S among what is left.
   That is exactly what test 6.1 did (`ideas5/batch06.py`, `run()`), so the forward read tests the rule the backtest measured. No re-score of 6.1 is needed.
   Before this amendment the script picked strikes first and skipped the week on a bad quote. That ordering is one of the two choices that moved the backtest t between about 1.9 and 2.7.
2. Power, stated now. 104 weekly entries cover about 25 expiry months, against 93 in the backtest.
   If the backtest effect held in full, the expected t at the read is about 1.3 to 1.4 and the chance of t >= 2 is about one in four. If the true effect is half that, the chance is under one in ten.
   So the read has three outcomes, fixed now:
   - PASS: mean > 0 and clustered t >= 2.
   - COUNTS AGAINST THE RULE: clustered t <= -1 (a mean below zero by more than one standard error).
   - NOT CONFIRMED: anything else. This is the most likely outcome even if the rule is real. It is not a refutation and it does not fund anything.
3. One bet. This record and PUTSPREAD.md are the same exposure, and Mandel's T-560 and T-568 paper arms hold related premium.
   A fall of more than 10% inside a month loses about four open spreads together. `read` reports the two records as one book with one drawdown figure.
   The combined-book Sharpe of 1.40 from `ideas5/combined_book.json` is an upper bound, selected in sample, and is never quoted without those words.
4. Prices are paper marks, not achievable fills. They are Alpaca's indicative quotes read before the open. Every row carries that label.
   Each entry records bid and ask of both legs, the bid/ask credit and the mid credit; each settlement records the return both ways. The verdict uses bid/ask.
5. Gaps. A scheduled task in one chat session writes the rows, and its container has restarted before. Rows are committed as written.
   A week with no run is a gap in the record. It is never backfilled.

Correction to A1 point 1, same day: the options-desk switched one rule at a time (its commit 2a7697b). The quote-filter ordering changes nothing in the backtest (t stays 1.89).
The gap came from how entries are dated (quote date against snapshot date) and whether a stale flag drops a row or a whole date.
The rule in point 1 stands, because it is what 6.1 did. Only the stated reason was wrong. Neither dating choice arises in this forward record: each entry uses the live chain at the run.

## Amendment A2, 2026-12-23 (before any entry; the record file is still empty)

Record only. No order is ever placed, and settlement at SPY's close on the expiry date is a model price, not a fill. Each settlement
row says so (`settle_basis`). The rule, the bar and the counts are unchanged.
What a real SPY spread adds that this record cannot see: SPY options are American and settle in shares, so the short put can be
assigned early or on expiry day, and a broker can close the position itself that day at a poor price. On Mandel's paper account a
GLD spread lost 437 dollars against a declared maximum of 415 this way (T-568). Losses beyond the "maximum" are possible.
So a pass here does not clear this trade for orders. Before any order, paper or live, one of these has to be registered first:
a rule for closing before expiry with its cost, plus early assignment; or the same rule on XSP, which is cash settled and
European, at XSP's own quotes. Either is a different rule and needs its own record.

Note, 2026-12-24 (before any entry; no rule changes). Mandel read its T-1017 on the 401 backtest entries of test 6.1, by its report:
closing 12 to 17 days before expiry costs 2.1 to 2.7% of maximum loss a trade (se 0.9) and leaves about +1.0% of the +3.7% held to
expiry, while the worst 5% of trades get about 40% smaller. So the early-close route in A2 gives up most of the premium. The XSP
route (cash settled, European, held to expiry) is the one to register if an order-ready version is ever wanted. Not reproduced here.
