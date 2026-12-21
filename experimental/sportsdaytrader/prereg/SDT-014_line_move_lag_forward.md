# SDT-014 Line-move lag: does the Polymarket US book trail a moving reference price before the start?

Registered 2026-12-21, before the recorder was started. A forward record: nothing in it can be backfilled.
SDT-012 showed that at the start the main CLOB and DraftKings agree within a cent. It could not say whether
Polymarket US (1c tick, thinner) trails by minutes when a reference price moves earlier in the day.

## Claim
When a reference probability for a game moves 2c or more within 10 minutes pre-game and the Polymarket US
touch has not caught up, buying the favoured side at the US touch earns a positive markout: the US book
follows the reference.

## Sources (all keyless public reads)
- Polymarket US gateway: `/v1/events` for NBA, NHL and NFL and `/v1/markets/{slug}/bbo` (best bid, best ask).
- Reference A: ESPN scoreboard current DraftKings moneyline for the same game, de-vigged proportionally.
- Reference B: main-CLOB best bid and ask from Gamma for the same game (mid). Read-only; not a venue to trade.
Recorder: `harness/line_lag.py`, one snapshot of every game starting within 12 hours every 120 s, appended to
`data/line_lag/snaps.jsonl` (gitignored). Gaps are recorded as missing snapshots, never filled.

## Definitions (all fixed here)
- Side: the US book's first outcome (its "long" side). All probabilities are for that outcome.
- Reference move at snapshot t: r(t) - r(t'), where t' is the latest snapshot at least 10 and at most 14
  minutes older. Signal up if the move >= +0.02 and r(t) - ask(t) - fee >= 0.01; signal down if the move
  <= -0.02 and bid(t) - r(t) - fee >= 0.01. fee = 0.11 x p x (1 - p) at the price paid. Pre-game only
  (t before the listed start); at most one signal per game per reference per 60 minutes.
- Entry: at the next snapshot's touch (about 120 s later): up buys the first outcome at the ask a; down buys
  the other side at 1 - bid. A missing next snapshot: no trade, counted.
- Markout M30: US mid of the bought side at the snapshot nearest entry + 30 min (within 3 min), minus the
  price paid, minus the fee. Markout MS: the same with the last pre-game US mid. No exit cost is charged.

## Family and statistic
2 references x 2 markouts = 4 cells. Mean markout in cents per share, standard error clustered by game,
one-sided Holm over the 4.

## Null
Mean markout <= 0: the US book has already moved, or the reference move does not persist.

## Pass bar (per cell)
n >= 100 signals in >= 60 games, mean > 0, Holm-adjusted p < 0.05, same sign in both halves by date. Until a
cell reaches the minimum n the test stays OPEN (recording). A pass is a candidate for a paper book with
resting-exit costs added, nothing more.

## Also reported, not judged
- How often a signal fires per game-day; hold-to-resolution return; the US spread at entry.
- Lead-lag in the other direction (US moves first, reference follows).

## Limits written before the start
- The recorder runs in this session and dies with it. Like SDT-007, the record counts as nothing until a
  hosted process carries it; the code follows the recorder contract so it can be moved.
- ESPN's odds field has no publish stamp; its refresh cadence is unknown and will be measured from how often
  the value changes between snapshots. A stale reference biases against the claim.
- A 120 s cadence cannot see lags shorter than two minutes.

## Prior
Mine: 0.07. Market makers on the US book almost certainly watch the same lines; the 1c tick and the 0.11 fee
coefficient (about 2.7c round the mid at even money, before the spread) leave room only for moves of 4c+.
