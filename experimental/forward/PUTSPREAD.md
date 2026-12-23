# Forward paper record: SPY bull put spread at real quotes (registered 2026-12-21, before any entry)

Origin: program 3 test 4.2 (experimental/ideas3/batch04.md), the first real-quote test of Mandel's T-131: +3.5% of
maximum loss a month at archived bid/ask, t 1.92 over 92 months (short of the bar). This record decides it forward.
Paper only: no order is ever sent. Data: Alpaca market data (paper keys, data.alpaca.markets only, injected by the
proxy), option snapshots on the free "indicative" feed, SPY daily bars on the SIP feed.
Rule, fixed now:
- Entry: on the first run on or after the first trading day of each month (first entry January 2027), take SPY's latest
  daily close S; among put expiries 21-45 calendar days away, the one nearest 30 days; short the put whose strike is
  nearest 0.95 S at its bid, long the put nearest 0.90 S at its ask. Skip the month (logged) if either quote is missing,
  the credit is <= 0, or the credit is >= the strike width.
- Exit: hold to expiry; settle at intrinsic value on SPY's close on the expiry date. P&L per unit of maximum loss
  (width - credit). No early exits, no adjustments.
- Caveat stated now: indicative quotes are derived, not the consolidated NBBO, so entry prices may differ from what an
  order would get; the archived test used historical chain bid/ask.
- Read at 24 settled months: pass if mean return on maximum loss > 0 with t >= 2. Reported every month meanwhile as a
  record, not a verdict.
Append-only: experimental/forward/PUTSPREAD.jsonl (kinds: entry, skip, settle).

Note, 2026-12-23 (before any entry): amendment A2 of PUTSPREAD_W.md applies here too. This is a record only, settlement at expiry is a
model price, and a real SPY spread can lose more than its stated maximum through assignment or a broker closeout.
