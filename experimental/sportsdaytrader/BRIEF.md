# sportsdaytrader: brief from Mandel (2026-12-21)

## The ask (the user's words)

"add a sports specific daytrader branch called sportsdaytrader, test new theories and strategies (assume polymarket is
venue), what have we overlooked, not tested, or worth researching?"

Your job: find same-day sports trading rules on Polymarket that survive real costs, prove them on recorded and then
forward data, and hand Mandel candidates for a paper arm. Same-day means the position opens and closes between a
game's listing and its settlement: pre-game hours, in-play, and the window between the final and resolution.

## Venue facts (do not get these wrong)

- Live orders for a US person go to **Polymarket US** only (CFTC-regulated; Ed25519 keys; prices in YES terms;
  post-only via participateDontInitiate; makers pay nothing, takers pay 0.0695 x p x (1-p) per share on sports).
  The main Polymarket CLOB is geoblocked for US IPs: never write code that evades that. Its public data (Gamma,
  CLOB books, Data API v2) may be READ for research.
- Polymarket US has no keyless trade tape. `recent_trades` raises TapeGap for an unrecorded window. No tape means
  no fill in any simulation: never guess a fill.
- Main-CLOB taker fee is rate x p x (1-p) per share, rate from Gamma `feeSchedule` (0.03 NFL and NBA, 0.05 most
  other sports). Makers pay nothing and get a 15-25% rebate. Cost every strategy at the venue it would trade on.
- Data API v1 is gone (410). v2 has NO end-time filter; walk the newest-first cursor back
  (`polymarket-edge/src/trades_v2.py`, `last_print_before`). A port that keeps `end=` is a look-ahead.
- `closedTime` on sports markets is resolution time, not kickoff. Anchor on `gameStartTime`; refuse prints outside
  0.03-0.97 as closing prices.

## What is already measured (read first; do not re-run)

All in the sports repo `pointlessbassmusic-byte/pointless-repo` (add it read-only): `CLAUDE.md` section "What
resolved data says about edges", `docs/EDGE_VERDICT_2026-09-23.md` (Results 1-28), `docs/research_ledger.json`.

Dead as taker trades:
- Price-only rules (favourites, underdogs, momentum, mean reversion): liquid markets are calibrated to within noise.
- In-house Elo (MLB, tennis) on both venues: the price has everything the model has.
- Sportsbook consensus on soccer; DraftKings close on US sports is the nearest miss (+4.2c per $1 at T-15, t 1.7,
  under its bar; forward record running as `sportsbot book-lines`).
- In-play feed races on MLB, NFL, NBA scoring plays: priced 2-10 s after the event; a taker loses by +5-20 s.
- Cross-venue lead-lag Kalshi to Polymarket: real in busy sessions, 0.6-point gap, taker loses about 2 points.
- Copying informed wallets; maker pairs on crypto Up/Down.

Open and owned by others (coordinate, do not duplicate): the touch-maker fill-share test (Kelly, Brier), the tennis
longshot NO test at T-30, the news-veto test, the queue fill model, book-lines.

## What has NOT been tested (your first program; register each before touching its data)

Ordered by Mandel's prior that it survives. State your own prior when you register.

1. **Post-final carry.** After the game is over and before the market resolves, the winner often trades 0.97-0.995.
   Buy the decided side, hold to resolution. Measure: frequency, size at the ask, time to resolution, fee at that
   price, and the loss rate (overturned results, voids, disputes, wrong-side resolution). One loss erases 50-100
   wins, so the read needs the tail counted, not the mean. The weather analogue (Mandel T-906) found the ask already
   at 0.99.
2. **Scheduled-information lag before the game.** Leagues publish on a clock: NBA injury reports, MLB lineup cards,
   NHL starting goalies, soccer lineups an hour before kickoff, tennis withdrawals. Does the book move within
   seconds, or is there a window? This is the reference-price class (a public source that leads), the only class
   that has ever paid on this desk. Needs a timestamped source; if none is keyless and honest, say so.
3. **No-event moves in play.** Price moves of 3c or more with no scoring play in the feed. Liquidity shock or
   information? Score the +1, +5, +15 minute markout of fading them as a maker and as a taker. The latency studies
   scored scoring plays only; this is their complement. Score every such move, never a filtered subset.
4. **Dead-ball making.** Rest quotes only when the game clock is stopped (between innings, timeouts, halftime,
   changeovers, intermissions) and pull them at restart. Adverse selection should be lowest when nothing can
   happen. Measure markout by game state from recorded books and the tape; strict through-fills only.
5. **Intra-event coherence.** (a) Soccer home/draw/away: do the three YES asks ever sum under 1, or the three NO
   asks under 2, net of fees, with size? (b) Moneyline against spread and total where Polymarket lists them. (c)
   Series or outright prices against the product of game prices; tennis outright overround. Report frequency,
   size and how long each gap lasts; a gap with no size is not a trade.
6. **Sports not yet latency-tested in play.** NHL goals, soccer goals and red cards, tennis breaks of serve, UFC.
   Same method as Results 23, 25, 27; every scoring play, no move filter.
7. **In-play overreaction in tennis.** After a break of serve or a lost set, does the price overshoot the Markov
   fair value (`sportsbot/core` has the point-to-match translation) and come back? Needs point-level timestamps.
8. **Rebate and fee geometry.** Makers get 15-25% of taker fees on the main CLOB, and fees peak at p = 0.5. Where is
   taker flow per unit of adverse selection highest (sport, time to start, price level, hour of day)? This prices
   the touch-maker arms; it is not a trade by itself.
9. **Quiet-hours books.** European soccer and Asian table tennis during the US night: wider spreads and fewer
   bots, or just no flow? Spread, depth and through-fills per market-hour by hour of day.
10. **Settlement-rule differences.** Tennis retirements and walkovers, postponed games, shortened games: Polymarket
    resolves by its own rule text while sportsbooks void. Read the rules of each market family and find cases the
    crowd prices as if sportsbook rules applied.
11. **T-15 maker toward the sportsbook line.** The taker version missed its bar. A resting bid on the side the
    DraftKings line favours pays no fee. Fill-or-not is the whole question; propose it to Kelly's touch arm rather
    than building an executor.

Also list anything you find that is missing here. "What have we overlooked" is part of the job.

## Rules (Mandel's, non-negotiable)

1. Pre-register every test before you see its data: claim, statistic, null, pass bar, minimum n, controls. Never
   edit a verdict; add a row. Never backfill a forward record.
2. Every search is a family: count every variant and deflate (Holm or DSR).
3. Judge by closing-line value or markout against the price paid, clustered by game. PnL from a few hundred bets
   settles nothing (per-bet SD is about 1.0 on a 50c binary).
4. A result that looks very good against a liquid market is a leak until the leak is found: check candle stamps,
   anchors, and whether a filter selects on the outcome.
5. Research and records only. No order code, no executor, no keys, no live switch. A candidate that passes goes to
   Mandel, then to a paper arm owned by Kelly or Brier, then the `pre-live-gate` checklist, then the user.
6. Loss response only reduces risk. No martingale, no doubling, no chasing.
7. A source that refuses automated reads is left alone: no browser impersonation, proxies or header tricks.
8. Licensed or raw data stays out of git. The repo is public: no keys, account figures, or local paths.
9. Table-tennis fast leagues carry documented match-fixing risk; treat any edge there as suspect.

## How to work

- Branch `claude/sportsdaytrader`; work in `experimental/sportsdaytrader/` (registry, harnesses, reports).
- Report to Mandel (session_01XbH9p8jQ3GXkJGQFpuA9JV) with send_message: what you registered, what ran, verdicts
  with n and t. At most one message a day unless a verdict lands. Mandel makes the final call on anything that
  passes.
- Start with items 1, 3 and 5: they need only public Polymarket data and a play-by-play feed the sports repo
  already reads (MLB Stats API, ESPN). Items 2, 6 and 7 need a new timestamped source; scope the source before
  registering.
- A clean "no edge after costs" is a result. Say it plainly and move to the next item.
