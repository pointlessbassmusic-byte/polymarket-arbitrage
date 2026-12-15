# Batch 2 (written before scoring): the four stalled items made testable now, and the book gate replicated

2.1 Our forecast blended with the price (item: combining our forecasts with the market). Kalshi central-bank meetings in
    date order (all banks). At D-48h take the favourite (highest mid). Our forecast: the Jeffreys win rate of earlier
    meetings' favourites in the same group (Fed / G10 other / non-G10) and the same price band (0.5-0.8, 0.8-0.9,
    0.9-1), using only meetings decided before this one (at least 20). Blend = logistic of the mean of the two logits.
    Score each meeting from the 41st on: Brier(blend) - Brier(price). Bar: mean < 0 with t <= -2.
2.2 The 2-year Treasury leads the Fed buckets. Kalshi Fed meetings (cached week before each decision). Implied change
    = sum of bucket mid x its bp move (hold 0, 25 up/down, 50+ as 50). Daily at 21:00 UTC. Regress the next day's change
    in implied bp on today's change in FRED DGS2 (bp) and today's change in implied bp. Bar: DGS2 coefficient > 0, t >= 2.
2.3 Soil screen, rolling origin (item: screening new theories). E1's model refitted on the first 40%, 60% and 80% of
    decided theories by number, each scored on the next 20%. Pooled log-loss gain over the training base rate; 2,000
    bootstraps. Bar: gain > 0 with 5th percentile > 0. The coefficients fitted on all decided theories today are frozen
    in soil_frozen.json for forward scoring of theories registered from 2026-12-16 (E9).
2.4 Maker upper bound on central-bank favourites (item: maker strategies). First bar within D-168h..D-24h with a bucket
    mid >= 0.85: rest a bid at that bar's bid; filled if any of the next 24 hourly bars trades at or below it
    (price low <= bid; front of the queue, so an upper bound). Maker fee ceil(0.0175 p (1-p) x 100) / 100. Return at
    settlement. Bar: mean > 0 with t >= 2 clustered by meeting. Taker at the same bar's ask reported beside it.
2.5 Book gate replicated on new markets. Kalshi monthly CPI (KXCPI, KXCPICORE) and payrolls (PAYROLLS) history, keyless,
    downloaded from now. Per event, the first market whose mid reaches >= 0.90 on a bar within D-168h..D-1h (D = the
    market's close); bought at the ask with the taker fee. Wide book: ask - bid >= 0.05 on that bar, or no bid.
    Bar: wide fires lose more often, Fisher one-sided p < 0.05. Scored when the download completes.

Description only (no p-value, not in the program's correction): the book gate's loss rates at thresholds 0.02, 0.03,
0.05, 0.08 on all central-bank fires.

Amendment to 2.5, written before any CPI or payrolls candle was downloaded (2026-12-15 ~12:15 UTC): the three series
hold 120 events and 1,028 markets, more than the shared rate budget can fetch in the ten hours. Events are fetched
newest first and 2.5 is scored at batch 10 on every event whose markets are all downloaded by then.
