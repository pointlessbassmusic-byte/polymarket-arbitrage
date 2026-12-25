# Polymarket US 5- and 15-minute crypto: paper build note (T-1068, T-1069)

The user asked on 2026-12-24 for a Polymarket 5- and 15-minute strategy to sit on top of the Kalshi 15-minute one.
This is the paper stage. No order is sent, and nothing here arms a live switch.

**Rules live in one file:** `mandel/live/updown_core.py`. Copy it unchanged; its sha256 is in ledger rows 8175 and 8176.
It decides, fills, grades and reads. The host only feeds it and stores what it returns. A changed rule needs a new
registration, so please report a problem and leave the file as it is.

## What the host supplies

| Input | Source on the box | Notes |
|---|---|---|
| `quote` | `QuoteFeed.quote(slug)` | `at` is the time the last book message arrived (`t`). Use the raw stream quote, never the public 30 s copy. No live quote means `wait`. |
| `values` | index candle stamped T-1 from `/v1/asset-prices/history` | This equalled the venue's settlement in 185 of 185 windows. Check each one against the published settlement later; drop and count an order whose run was wrong. |
| `prints`, `covered` | trade subscription, `TapeStore` | Subscribe before the window opens. Coverage starts 5 s after a subscribe is sent, so a late one gives `no_tape`. |
| mid after 60 s | `QuoteFeed.quote(slug)` 60 s after the fill | None when no live quote stood then. |

## Loop, for each coin (BTC, ETH, SOL) and each length (5, 15)

1. Before the open, watch and subscribe to the next window's slug (`slug()`).
2. From the open, call `decide()` once a second until it answers `order` or `skip`. Store every `skip` with its reason.
3. At `cancel_at`, call `fill_time()`. Store `filled`, `unfilled` or `no_tape`.
4. 60 s after a fill, store the mid. After settlement, call `grade()`.
5. Publish only what `verdict()` returns, plus counts of orders, fills, `no_tape`, `over_cap` and skips by reason.

For a 15-minute order, also store Kalshi's best bid and size on the same side at the same second and what `route()`
answers. The market is the same contract on both venues, so a bid on each would be one bet at twice the size.

## Limits

- Its own process and its own sqlite file. It must not restart, redeploy or share a book with a live sleeve: a live
  sleeve that restarts on another commit falls back to paper.
- Gateway reads at one a second at most. A 429 stops the reads for that window; no retry.
- Three coins only until the read. More coins is a new registration.

## The read

T-1068: first 600 fills. T-1069: first 300. Pass: the price 60 s after a fill is above what was paid (t 2.5 or more, both
halves positive) and the settled result is above zero. A pass makes a candidate for a minimum-size live test that only the
user can start. A fail parks the arm.
