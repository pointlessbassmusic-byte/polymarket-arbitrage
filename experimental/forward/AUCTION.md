# Forward record: long-bond auction days inside the session (registered 2026-12-21, before any forward row)

Source: program 4, test 2.2 (experimental/ideas4/batch02.md). In sample, 2016-2026, 338 auction days: TLT fell 5.0 bp
from the 09:30 open to 13:00 (t -1.92) and rose 6.4 bp from 13:00 to 16:00 (t +2.24); other days were flat. Short the
morning and long the afternoon: +11.5 bp an auction day gross (t +3.25), positive in 2016-19, 2020-22 and 2023-26
(+16.0, +11.5, +8.3; the morning leg has faded). Passed its own three-part bar (p 0.015); not a BH survivor. Not funded.

Frozen rule. Event: a day with a nominal 10-, 20- or 30-year Treasury auction (original issue or reopening; no TIPS, no
floating-rate notes) whose competitive bidding closes at 13:00 New York time, known from the Treasury's announcement
before the day. Trade on paper: sell TLT at the 09:30 open, buy it back at 13:00 and go long, sell at 16:00.
Prices as program 4 rule 6 (half-hour bars; 13:00 = open of the 13:00 bar; 16:00 = close of the 15:30 bar).
Row = (13:00-16:00 return) - (09:30-13:00 return) - 4 bp (2 bp a round trip, two round trips). Early closes skipped.
Rows from the first auction day after 2026-12-21. Never backfilled.
Read once at 68 auction days (about two years): PASS if the mean net row > 0 with t >= 2. The two legs are logged
separately and reported, not judged. Script: auction_forward.py (`log`, `read`).
Data: Alpaca market data, read-only, not committed; the rows are.
