# What the desk has overlooked at 15 minutes to 1 hour (2026-12-21)

Each line is an untested idea, not a finding. Priors are mine and are low on purpose. None is registered yet; each
needs a registration before its data is read. Ordered by what I would run first.

## Changes the map

1. **Polymarket US now lists the same contract as Kalshi.** Its 5m, 15m and 1h crypto Up/Down windows settle on
   the CF Benchmarks RTI 60-second average at open and close, the rule Kalshi's 15-minute series use, for the same
   eight coins. The brief assumed Polymarket's short markets were a different contract; that is true of the
   international CLOB only. Two US-legal books on one payoff is the first real cross-venue test at this horizon.
   Test: synchronous top-of-book on both (Polymarket US gateway is keyless with full depth; Kalshi `/markets` gives
   top-of-book size), buy-both-sides cost after both fees, with size and lifetime. Check first that the window
   boundaries and the open-time reference are identical to the second. Prior that a fee-clearing gap lasts longer
   than a few seconds: 0.1. Even a null is useful: the tighter book becomes the fair-value reference for the other.
2. **Polymarket US fees are lower for an API taker until 2026-12-31** (0.0695 coefficient with 70% returned), and
   makers pay nothing. A rule that fails on Kalshi by less than the fee difference should be re-scored there. This
   expires in ten days; record what it is replaced by.
3. **Kalshi's short-horizon catalogue is 171 series, not a handful.** 15-minute and hourly FX (about 25 pairs),
   Treasury yields, commodities, Dow, KOSPI, Nikkei, hourly temperature in nine cities, an hourly earthquake
   series. Most will be empty. The ones that are quoted by a single maker against a Pyth price are where a stale
   quote is most likely and least crowded. First step is a liveness count (volume and two-sided minutes per
   series), then the 21d underlying-lead method on the three or four that trade.

## Mechanisms nobody on the desk has measured

4. **Hourly high and low contracts (KXBTCMAXH, KXBTCMINH and six other coins).** A path-dependent payoff priced
   next to a terminal ladder. Once the hour's running maximum has passed a strike that contract is worth 1; the
   book must update from a public index. Barrier-versus-terminal coherence (P(max > K) >= P(close > K), and the
   reflection-principle ratio near 2 for at-the-money strikes) is a model-light check. Prior of a usable gap: 0.1.
5. **The window-open strike is itself an average.** A 15-minute market's strike is the 60-second average before
   the window opens, and Polymarket US opens trading about 90 seconds before the start. In the first seconds the
   strike is known only to those who computed the average; the venue displays "Target price: TBD". Does the opening
   book price the actual strike or the last spot? This is the opening mirror of the brief's item 2. Needs a
   per-second index proxy (Coinbase trades) and the first minute of quotes. Prior: 0.15.
6. **Pyth-settled contracts settle on one print, not an average.** For FX, metals and yields the terms say the
   value "at that exact date and time". A single-print reference has a wider settlement distribution near the
   strike than a 60-second average, and Pyth's aggregate can differ from the interbank mid a quoter watches. Out of
   market hours (FX weekends, metals' daily break, yields overnight) the Pyth feed is stale or frozen: what do those
   windows settle on, and are they listed? A contract on a frozen feed is a known outcome. Check the listing
   calendar against the feed's hours before anything else. Prior that a listed frozen-feed window exists and is
   quoted away from 0 or 1: 0.05, but the check costs minutes.
7. **Tie rules.** "At least" versus "above": Kalshi 15-minute markets resolve Yes on equality, hourly thresholds
   on strictly above, strikes end in .99 against an index rounded to 2 decimals. For low-priced coins (DOGE, XRP,
   ADA) and for yields quoted to 3 decimals the tie has real probability mass over 15 quiet minutes. Is the Up side
   systematically underpriced in quiet windows on coarse-tick underlyings? Prior: 0.1.
8. **Comparison and race contracts (KXCRYPTOCOMP15M, KXCRYPTOLEAD15M).** Payoff on the relative return of two or
   more coins over 15 minutes. Priced by fewer makers, and the fair value depends on a correlation that a taker
   reacting to one coin ignores. Liveness first.
9. **Day-of-week and session structure of the tape.** The brief's item 7, sharpened: US index 15-minute windows
   exist only in cash hours on Polymarket US, while Kalshi lists Dow and Nasdaq hourlies on a Pyth feed. Around the
   09:30 and 16:00 ET boundaries the two venues quote different sets. The first and last listed window of the day
   is where a book is thinnest.

## Costs and constraints nobody wrote down

10. **Fee rounding is not what the brief says.** Kalshi documents per-fill rounding with a per-order accumulator
    that refunds the overpayment, so an order converges to one rounded fee. The "ceil per order makes one-contract
    orders expensive" rule still holds for a one-contract order, but a 100-lot filled in ten pieces is not charged
    ten ceilings. Above 0.90 and below 0.10 the tick is 0.1c, and 0.07 x p x (1-p) at 0.99 is 0.07c: the fee on a
    near-certain contract is small against a 1c gain but not against a 0.1c tick. Every late-window rule must be
    scored on the 0.1c grid, which is what PS-004 does.
11. **Read budget is a binding constraint for this desk.** From this cloud box the Kalshi public API allowed two
    to four calls and then refused for one to five minutes (see FETCH_LOG). One 15-minute BTC market prints about
    1,000 trades in its last 6 to 30 seconds. T-947 as registered (all prints of 300 markets and 100 hourly events)
    is tens of thousands of calls. Any rule that needs the tape, or a live poll faster than about once a minute,
    is not usable from here on Kalshi without an authenticated tier or a websocket. Polymarket US at 25 requests a
    second does not have this problem, which is a second reason to move measurement there.
12. **Capacity.** The 15-minute BTC market traded 6.35M contracts in one window; the hourly range buckets 26k. A
    rule found on the thin series is capped at tens of dollars a window. State capacity with every candidate.
13. **Settlement delay and capital lock.** Kalshi 15-minute markets show an expected expiration five minutes after
    the close. A rule that recycles capital every window needs to know when cash is released; Polymarket US may
    differ. Unmeasured.

## Method gaps

14. **No per-second history of the settlement index is public.** Every test of the averaging window (brief item 2,
    and 5 above) rests on a proxy. Kalshi's websocket carries a Pyth value channel and Polymarket US serves
    settlement values; a forward recorder of both for a week is the only honest source. It needs no keys on
    Polymarket US.
15. **Candle quotes carry no size.** Minute-end bid and ask closes are the only keyless Kalshi quote history.
    Any pass on them is an upper bound. The forward recorder in 14 should store top-of-book size from the first day.

## Added 2026-12-21 (later the same day)

16. **Item 14 was wrong: a keyless per-second history of the settlement index exists.** Polymarket US serves
    `/v1/asset-prices/history` (documented at docs.polymarket.us, no authentication): one-second candles of the
    reference index (CF Benchmarks RTI for crypto; Chainlink streams for gold, silver, WTI, natural gas and the
    equity indices), up to 3,600 candles a call, readable at least a week back, 1 to 3 seconds behind real time.
    Kalshi's 15-minute crypto contracts settle on the same index, so this is also the missing reference for
    Kalshi's final minute. PS-007 uses it. It also makes brief item 4 (does a thin book lag the underlying) and
    item 5 (scheduled releases on gold, oil and index windows) measurable without a proxy.
17. **Polymarket US stores book-derived price history** (`/v1/price-history`, custom ranges up to 24 hours,
    stored observations that may be more frequent than a minute). Not read yet: it is a possible backfill for
    PS-006 and PS-007 and is held out so those stay forward tests. Any use needs its own registration.
18. **Polymarket US pays resting orders** (liquidity incentive: a per-second score for size near the best
    price, pool per time period, schedule at polymarket.us/rewards). T-933 measured Kalshi makers at about zero
    before fees; a venue that pays the maker changes that sum. Whether short crypto windows are in the schedule,
    and what the pool is worth per contract quoted, is unread.
19. **The two Polymarket US fee numbers are both right, for different channels** (docs.polymarket.us/fees.md,
    read 2026-12-21). 0.11 is the app and web coefficient for an account under $10,000 of trailing 30-day taker
    volume (0.10, 0.09, 0.0695 at $10k, $50k, $250k). Orders placed through the API pay a flat 0.0695 whatever
    the volume, with 70% of that rebated through 2026-12-31. A new account pays 0.0695 for its first 7 days on
    any channel. The market object's `feeCoefficient` 0.11 is the tier-1 app number. So the same contract costs
    a taker 2.75c at 0.50 in the app and 1.74c through the API (0.52c until the rebate ends), against Kalshi's
    1.75c. Maker rebates start at $10M of maker volume: none for this desk.
20. **Polymarket US pays makers a fixed pool on exactly this horizon, and Kalshi does not.** Public listing
    `gateway.polymarket.us/v1/incentives` (keyless), active programs read 2026-12-21, pool in dollars, target
    size in contracts a side, max spread from the mid:

    | market | pool | target size | max spread |
    |---|---|---|---|
    | BTC above, hourly (whole ladder, per day) | 40 | 1,000 | 5c |
    | BTC range, hourly (whole ladder, per day) | 8 | 1,000 | 5c |
    | ETH, SOL above, hourly | 10 | 500 | 5c |
    | ETH, SOL, XRP range, hourly | 3 | 500 | 5c |
    | BTC Up/Down 1h | 25 | 5,000 | 3c |
    | ETH, SOL, XRP Up/Down 1h | 8 | 1,000 | 5c |
    | Gold Up/Down 15m / 1h | 15 / 60 | 2,500 / 3,000 | 3c |
    | Silver Up/Down 15m / 1h | 10 / 40 | 1,500 / 2,000 | 3c |
    | WTI / natural gas Up/Down 1h | 30 / 15 | 1,500 / 750 | 3c |

    No program on the 5-minute or 15-minute crypto windows. The score is size x discount^(ticks from best),
    sampled every second, each side normalised, split pro rata; a one-sided quote earns; payouts under $1 are
    not paid. RESOLVED 2026-12-21 (polymarket.us/rewards): the pool is "the total amount paid out for a time period, shared
    across the program's markets, never summed per market", and the period is a day. So the whole BTC hourly
    ladder pays $40 a day, the BTC 1h Up/Down $25, gold 15m $15. The ceiling for every short-horizon program
    together is a few hundred dollars a day for all makers; a small quote's share is cents to dollars, against
    pick-off on every fill. Registered as PS-008 (pool share as a range, minus fill losses on the same books).

21. **The keyless Polymarket US book is a copy refreshed every 30 seconds** (found by Mandel's sweep, reproduced here
    2026-12-22: every interval between book changes in one-second reads was exactly 30 s). Each response carries
    `transactTime`; date every quote by it. A book read "now" can be 30 s old, which manufactures lags, cross-venue gaps
    and stale-quote edges. Right after a refresh the copy is about 1 s old, so a reader can wait for the refresh.
    Whether the authenticated feed is live is not known to this desk.
22. **The keyless one-second index candle is the trailing 60-second settlement average, not spot.** The candle stamped
    one second before a close is the settlement value, and the one before an open is the strike (185 of 185 windows).
    Useful: the settlement value and the next strike are readable about 1 to 3 s after the boundary, before the venue
    publishes the result. Harmful: read as spot it is about 30 s behind. Take spot from the 5-second bucket.
    CORRECTED 2026-12-22: this holds for the one-second bucket only. The 5-second and 1-minute buckets close on raw
    spot (within 1 to 2 bp of Coinbase), so spot IS available here without a key. Commodities settle on the price at the
    exact time, not an average. The `assets` parameter can be repeated: one call returns all eight assets.
