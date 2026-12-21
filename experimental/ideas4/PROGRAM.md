# Ideas program 4: inside the day (started 2026-12-21, the user's request)

Theme: where inside the day and night the returns sit. Programs 1-3 used daily bars; the few ideas that lasted
(FOMC-day pairs, metals overnight, the put premium) are all about *when* a return is earned. This program looks inside
the session with data the registry could not reach: half-hour bars with pre-market and after-hours trades for 2016-2026
from Alpaca market data (the user's paper market-data keys, read-only, injected by the proxy for data.alpaca.markets).
Mandel's intraday tests (T-427, T-428, T-657, T-660 to T-671) used about three years of hourly bars from 2023-11; a test
here that revisits one of them is marked as a variation on a longer, mostly earlier sample.
Later batches may leave the theme; each says so.

Rules (program 3's, tightened where its lessons say so):
1. Three-part registration before any fetch or score. A: the main sample with its bar (t >= 2 in the claimed
   direction). B and C: a held-out asset, era or pre-set variant, each with its stated direction, bar t >= 1.
   A test passes only if all three meet their bars. Placebos are reported, not judged, and are named in advance.
   BH uses part A's p.
2. Registry duplicate check on harness names AND claim text, on Mandel's ledger and THEORIES.md fetched the same day.
3. Scorer asserts non-empty groups and finite p-values; scorer sample = registered sample. Nothing is printed for a
   batch until all its tests are recorded.
4. Accounting check before reading a sign (program 3, lesson 4): every return leg, cost and carry is written in the
   registration.
5. Samples end 2026-11-30. Later data is left for forward records.
6. Intraday conventions, fixed now: bars are 30 minutes, stamped at the bar START, converted to New York time. The
   price "at 14:00" is the open of the 14:00 bar. The "16:00" price is the close of the 15:30 bar (the last trade
   before the closing auction prints). A full session has both a 09:30 and a 15:30 bar; early closes are dropped.
   Bars are split- and dividend-adjusted (adjustment=all). Costs: 2 bp per round trip per leg is reported beside each
   gross mean; the t bar is on the gross mean unless the test says net.
7. BH q 0.10 within program 4, and jointly with programs 1-3.
8. Alpaca data is licensed to the account: it is not committed (git-ignored); re-fetch with fetch4.py. The account's own
   rate limit (HTTP 429) is waited out; no trading endpoint is ever called.
9. Research and paper only. Nothing is funded by this program.
