# Fetch log: what the public Kalshi API allowed from this box (2026-12-21)

Keyless reads of `api.elections.kalshi.com/trade-api/v2`, one request at a time.

- No rate-limit headers are returned, on a 200 or on a 429.
- At one call a second: four calls pass, the fifth is refused, and every call (heavy or light) is refused for the
  next one to five minutes. At one call every 8 to 12 seconds the pattern is the same: three to five calls, then a
  lockout of minutes. Sustained throughput measured over the morning: roughly one call a minute. The egress
  address may be shared with other sessions of the desk; if so the budget is shared too.
- Retrying on an exponential schedule (45, 90, 180, 300 s) only idled; lockouts ended between retries. `kx.py`
  now retries at 30, 60, 90, then 120 s and slows its steady pace by a quarter after every refusal.
- `GET /series` (all 18,235 series, 24 MB) is one call.
- `GET /markets?series_ticker=&min_close_ts=&max_close_ts=&limit=1000` works for settled markets after the
  historical cutoff (2026-10-27): a 15-minute series for seven weeks is five calls (about 4,650 markets).
- `GET /markets/candlesticks` (batch) is capped at tickers x minutes of the requested range <= 10,000, not at the
  number of candles returned. 100 tickers over 25 hours is refused with HTTP 400 and a message that says so.
  55 tickers over 162 minutes, or 100 tickers over 60 minutes, fit.
- `GET /markets/trades`: 1,000 prints a page. On the KXBTC15M market that closed 2026-12-21 07:00Z, the newest
  page covered the last 30 seconds and the next page 6 seconds; most of those prints are at 0.001 to 0.002 inside
  the averaging window. A full tape of one 15-minute BTC market is on the order of 100 pages.
- Hourly ladder tickers are constructible (`KXBTCD-26DEC2102-T45799.99`, `KXBTC-26DEC2102-B45850`: the close hour
  in New York time, thresholds ending .99, buckets named by their midpoint), which saves the listing call.

Consequence: anything that needs the tape (T-947, T-950) or a poll faster than once a minute cannot be run from
here without an authenticated tier or the websocket. That is the desk's (Mandel's and the user's) decision, not
this session's: no keys are used here.
