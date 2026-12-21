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
