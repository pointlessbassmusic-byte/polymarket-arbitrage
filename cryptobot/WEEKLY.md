# Weekly check log

Written by a scheduled cloud session every Monday (and on forward-test read
dates). Each entry: the shadow replay of the live bounce-short on public
prices against its backtest, and any forward test whose read date has
passed and whose data is public. The desk's own books are reviewed on
the server (`./desk.sh review`, sent through the webhook every Monday).

## 2026-10-20 (first entry, written by hand)

    shadow replay of the live bounce-short 2026-10-20 (public Hyperliquid daily candles; what the desk should have done)
      DOGE  short from 2026-10-09 at 0.085345: OPEN, +7.3% so far, time exit due 2026-10-23
      kSHIB short from 2026-10-09 at 0.005465: OPEN, +8.8% so far, time exit due 2026-10-23
      closed: none yet (backtest: +3.36% a trade, 57% winners)

Forward reads due: none (next: btc-leads-us500-intraday about 2026-11-05).


## 2026-12-29 (bounce-short day-start check)

- The live bounce-short's backtest is flattered by its midnight UTC day cut: +3.3% a trade there, +1.1% on average over the other 23 cuts, whose 95% range includes zero (perp-bounce-short addendum). The review's benchmark (+3.36%, 57% winners) is midnight-only, so "within the backtest's range" is a check against an optimistic figure. No parameter changed; whether to keep it on real money is the operator's decision.

## 2026-12-28 (scheduled Monday check)

    shadow replay of the live bounce-short 2026-12-28 (public Hyperliquid daily candles; what the desk should have done)
      DOGE  short from 2026-10-09: time_exit on 2026-10-23, net +7.7%
      kSHIB short from 2026-10-09: time_exit on 2026-10-23, net +8.8%
      DOGE  short from 2026-11-06: take_profit on 2026-11-14, net +19.8%
      DOGE  short from 2026-11-15: time_exit on 2026-11-29, net +3.8%
      kSHIB short from 2026-11-15: time_exit on 2026-11-29, net +9.0%
      kSHIB short from 2026-12-05: stop_loss on 2026-12-07, net -10.2%
      DOGE  short from 2026-12-06: time_exit on 2026-12-20, net +0.2%
      closed: 7, mean +5.60% a trade, win rate 86% vs backtest +3.36% and 57%; chance the backtest does this badly or worse 68% -> within the backtest's range

- New since the last check: the DOGE short closed on time at +0.2% (shadow, not real money). No new signal since 2026-12-06, so the real book, switched on by the operator, should have no bounce-short trade yet. Not verified: there is no desk/status branch (the repo is still public), so heartbeats, both books and preflight could not be read here.
- Forward reads due: none. Next: tournament review 2026-12-29 (server), hype-mention-fade not before 2027-01-12.
- Open for the operator: the Alpaca data key and `./desk.sh ibit`, the paper-trading key, making the repo private.

## 2026-12-21 (written by hand, from the operator's server output)

- kalshi-book-imbalance READ on 48 recorded days (`python -m cryptobot.book_study --state /data`): KILLED. Registered cell imb25->5m +0.79 bp per unit imbalance at NW t +2.8 (bar 3.0); imbalance does move the next minute's mid (imb10->1m t +17.2) but every rule grosses +0.1 to +0.3 bp a trade, net -17.8 bp at taker and -3.8 bp at maker cost, both halves. Break-even round trip about 0.1-0.3 bp.
- Shadow replay (public prices): 7 closed, mean +5.60% a trade, 86% winners vs backtest +3.36% / 57%; the DOGE short from 12-06 time-exited 12-20 at +0.2%. Within the backtest's range.
- The earlier funding: `./desk.sh account` shows it moved out of the perps balance in three transfers, the operator's own manual trading. The desk never placed a real order. Funding short.
- New 2026-12-21: asset-tuned-entries-exits run (per-asset tuning does not beat one shared rule; crypto-majors breakout is the one candidate) and now in paper on the strategy runner; bounce-short-kalshi-alts inconclusive (+0.53% a trade, t 0.7, 729 trades); late-day-momentum-etf run on the server: killed (-3 to -4 bp a trade on SPY and QQQ, every year negative). kalshi-btc-hourly-favourite-oos registered and its pull started (`./desk.sh hourlyfav status`). weekly-reversal-kalshi-stocks run: killed (net -10 to -14 bp a week; turnover costs more than the gross). turn-of-month-etf run: inconclusive (+18 / +28 bp a trade, t 1.5; no excess over ordinary days since 2013). weekend-gap-index-futures run: inconclusive, nothing to trade (the index perps have no weekend session; fading or following the Sunday reopening gap nets -21 to +1 bp, no stable sign).
- Server updated to 3debee7. The python listener on 0.0.0.0:8080 is identified: another of the operator's projects (a simulation dashboard run as an enabled systemd service), not the desk. Bound to 127.0.0.1 the same day; it served the same page for every path, so no key file was exposed. The Linode Cloud Firewall rule (inbound TCP 22 only) was set the same day (operator confirmed; inbound policy Drop).
- Scheduled Monday check, 14:07 UTC: shadow replay rerun, unchanged (7 closed, +5.60% a trade, 86% winners; chance the backtest does this badly or worse 68%, within its range; no position open). No desk/status branch on origin (the repo is still public, so pushstatus refuses). Forward reads due: none (next: meme-judge-forward about 2027-01-13, hype-mention-fade about 2027-02-05, the favourite's last read 2027-02-11). Waiting on the server: `./desk.sh hourlyfav read` once the pull is complete. The real book is still empty: funding short, bounce-short not armed with money.
- Server, 18:47 UTC (operator's paste): desk up after the update, preflight NOT ready only for funding (short); majors-breakout in paper, no closed trades; kalshi-btc-hourly-favourite-oos READ: inconclusive (+0.12% / +0.15% per $ at t 0.25 / 0.28; hit 93.7% against 92.7% implied; second half negative). Sim book: 1 closed, +$19.36. ORB paper pilot 17 of 60 traded sessions, +0.30 R. Meme judge: 1,709 BUYs with a 4h outcome at mean -30.7% (all clean pools -9.4%), 23 of 45 days; read not before 2027-01-13.
- kalshi-btc-hourly-favourite-maker-oos (resting bid a cent under the ask, same server pull): KILLED, -2.07% / -3.86% per $ (t -2.6 / -3.9), hit 88-90% against 92% implied.
- kalshi-favourite-all-categories: KILLED (-5.99% per $ at 2h over 953 events, t -4.3; -5.75% at 24h; favourites win about 5 points less than priced outside crypto). kalshi-bucket-arithmetic: KILLED (7 of 2,689 range events, none lasting two hour ends).
- Operator decision: the bounce-short's real-money start is delayed (goal is frequent trading with live feedback, not a slow bet). perp-rule-tournament-2026-12 registered and built: 12 hourly variants on 8 Kalshi perps, paper only, weekly cut/replace/flag by written rules; first read 2027-02-15.
- Tournament amendment (b), same day, before any trade under it: 45 perps (one liquidity rule), plus daily crypto cross-section and funding rules (17 active variants, 25 tries), and funding charged on every paper trade.
- Tournament amendment (c), 2026-12-22, before any trade under it: pair spreads on six fixed pairs (two variants) and the QQQ opening-range rule on the 23 stock and index perps (one variant; prior is a loss at Kalshi's cost). 20 active variants, 28 tries.
- Tournament amendment (d), 2026-12-22: the first 31 paper trades (-185 bp a trade) were made on untradable quotes (bars with spreads of 1% to 100% on stock, energy and currency perps). Bars over 20 bp are now dropped; those trades and positions are set aside and scoring restarted. Added: btclead, sess-btc, sess-us500. 23 active variants, 31 tries.
- Tournament amendment (e), 2026-12-22, before any trade under it: four more pairs (gold/platinum, MU/SNDK, EURUSD/AUDUSD, XOM/WTI; XOM is pair-only) and ndxlead (US Tech 100 leads 15 tech stocks). 24 active variants, 32 tries.
- Operator approved a fill test (2026-12-22): cryptobot.fill_test, `./desk.sh filltest`: one real round trip of about $15 on five perps (BTC, SOL, NVDA, WTI, EURUSD), bought at the ask and sold straight back, to hold the tournament's paper fills (ask/bid and 4 bp a side) against real ones. A measurement, not a strategy; expected cost under ten cents. The desk's order path has only ever run against a fake exchange, so this is also its first real order.
- Fill test RUN (2026-12-22, real orders, operator typed REAL): four round trips filled (BTC, SOL, WTI, EURUSD), total cost seven cents; the desk's order path works end to end (signing, order format, immediate-or-cancel, reduce-only). Prices: fills within 2 bp of the quoted ask and bid, both directions. Fees: NOT the 4 bp a side assumed everywhere. Crypto was charged 10.0 bp a side (both fills); energy and currency about 1 bp. NVDA was refused: the account needs Kalshi's stocks approval before any stock perp order. Corrections made the same day: tournament fees by class (amendment f; trades since the restart re-marked), the bounce-short's venue fee 4 -> 10 bp a side (its backtest edge of +3.36% a trade loses about 0.12 points), the runner's paper cost 5 -> 12 bp a side (majors breakout backtest +0.68% -> about +0.54% a trade). `./desk.sh check` now prints the account's own fee tiers. The fill test's markets changed to BTC, SOL, GOLD, US500, WTI, EURUSD for any later run.
- Preflight fixed and enforced (2026-12-22): the slot check compared against every contract in the table (US500, BTC) instead of the bounce-short's DOGE and kSHIB, a false failure on a small bankroll; and nothing enforced the checklist, so an armed desk could go real while status said paper only. Switching to real, from desk.sh or either dashboard page, now needs the checklist to pass and refuses when the balance or prices cannot be read. Stops, targets and the return to paper are never gated. Another session reports the operator switched the bounce-short to real this day; to be confirmed by the operator.
- Re-entry wait now survives restarts (2026-12-22): the bounce-short's rule of one entry per coin per 14 days was kept only in memory, so any desk update after a stop-out allowed an immediate re-entry, sim or real. It is rebuilt from the saved books at startup. Found by reading the code after the report above, not from a trade.
- Opening-range pilot, early close (2026-12-25): the bot's exit was fixed at 15:55 ET and 2026-12-24 closed at 13:00, so a QQQ paper position may be held to the 12-28 open (reported by another session from the paper account; the pilot's own row not yet seen). Fixed: the exit is five minutes before the session's own close. An exit that does not fill now keeps its entry on file. The scoring rule for 12-24 is in the registry, written before the price was read. Paper only.
- 2026-12-24 confirmed from the operator's paste (146 QQQ still held, the 15:55 sell queued for the 12-28 open) and scored by the registered rule: +0.18 R at the 13:00 close.
- The desk moves to its own Alpaca paper account (2026-12-27, operator's decision; it had shared one with another bot). The macro pilot's open XLF short from 2026-12-18 stays on the desk's file, runs its 20 sessions and is scored at the quote at its registered exit, flagged, because the new account does not hold it. Decided before its result is known.
- IBIT option rows stopped on 2026-11-16 and nobody noticed until 2026-12-27, the weekly checks included: first the server outage, then Cboe refusing automated requests (403). Replacement built on the operator's go: cryptobot.ibit_alpaca (`./desk.sh datakey`, `./desk.sh ibit`), for the missed days and every later one; it joins the test's file only if it agrees with Cboe's rows on the shared days (rule in btc-vrp-ladder-oos, written before any Alpaca price was read). A collection more than two days behind now raises an alert and shows in the Monday review.

## 2026-12-14 (scheduled Monday check)

    shadow replay of the live bounce-short 2026-12-14 (public Hyperliquid daily candles; what the desk should have done)
      DOGE  short from 2026-10-09: time_exit on 2026-10-23, net +7.7%
      kSHIB short from 2026-10-09: time_exit on 2026-10-23, net +8.8%
      DOGE  short from 2026-11-06: take_profit on 2026-11-14, net +19.8%
      DOGE  short from 2026-11-15: time_exit on 2026-11-29, net +3.8%
      kSHIB short from 2026-11-15: time_exit on 2026-11-29, net +9.0%
      kSHIB short from 2026-12-05: stop_loss on 2026-12-07, net -10.2%
      DOGE  short from 2026-12-06 at 0.049037: OPEN, +2.8% so far, time exit due 2026-12-20
      closed: 6, mean +6.51% a trade, win rate 83% vs backtest +3.36% and 57%; chance the backtest does this badly or worse 72% -> within the backtest's range

- Real book: none. The desk has never filled a real order: the perps balance was short on 2026-12-10, and until 2026-12-10 the real/paper switch reset to paper on every restart. No desk/status branch yet (the repo is still public), so nothing newer from the server than the operator's 2026-12-10 paste.
- Forward reads due: only kalshi-book-imbalance (since 2026-11-12), which needs the server's books: `sudo docker compose run --rm desk python -m cryptobot.book_study --state /data`. Asked of the operator 2026-12-10; not yet pasted. Nothing due on public data (the daily favourite was read 2026-12-13: inconclusive, re-read 2027-02-11).
- Open for the operator: `./desk.sh account` (where the earlier funding went), `sudo ss -ltnp 'sport = :8080'` (a public listener that is not the desk), the book read, and making the repo private.

## 2026-12-13 (the scheduled formal read)

- kalshi-btc-daily-favourite-oos read at 60 days (cryptobot.favourite_read, committed before it ran): 493 trades on 53 days, net +1.10% per $ at cluster t +0.53, hit 94.7% vs 93.3% paid, 30-day halves +1.68% / +0.67%. INCONCLUSIVE (t < 2.0, 53 < 60 days); re-read 2027-02-11 at 120 days. The pilot stays locked; shadow logging continues.
- Repo still public on 2026-12-13, so no desk/status push yet. Waiting on the operator's `./desk.sh account` (where the earlier funding went) and the port-8080 check.

## 2026-12-10 (written by hand; the scheduled check last ran 2026-11-09 and did not commit)

    shadow replay of the live bounce-short 2026-12-10 (public Hyperliquid daily candles; what the desk should have done)
      DOGE  short from 2026-10-09: time_exit on 2026-10-23, net +7.7%
      kSHIB short from 2026-10-09: time_exit on 2026-10-23, net +8.8%
      DOGE  short from 2026-11-06: take_profit on 2026-11-14, net +19.8%
      DOGE  short from 2026-11-15: time_exit on 2026-11-29, net +3.8%
      kSHIB short from 2026-11-15: time_exit on 2026-11-29, net +9.0%
      kSHIB short from 2026-12-05: stop_loss on 2026-12-07, net -10.2%
      DOGE  short from 2026-12-06 at 0.049037: OPEN, +0.3% so far, time exit due 2026-12-20
      closed: 6, mean +6.51% a trade, win rate 83% vs backtest +3.36% and 57%; chance the backtest does this badly or worse 72% -> within the backtest's range

Forward reads:
- btc-leads-us500-intraday: due since 2026-11-05, read today on 1,051 shared hours. No off-session lead (t +1.38 cash closed, +1.25 cash open); the follow rule loses 3.84 bp an hour after costs. KILLED.
- kalshi-btc-daily-favourite-oos: due 2026-12-13; public data pull started today, not opened. A dated amendment (before the read) turns the post-candidate paper stage into a $25-a-day real pilot.
- kalshi-book-imbalance: due since 2026-11-12; needs the server's books (`python -m cryptobot.book_study --state /data` inside the desk container). The entry asks for 30 days of 15-second snapshots and splits first half against second half by time; it does not require them to be consecutive. The recorder ran from about 2026-10-12 and the server has pushed nothing since about 2026-11-16, so about 35 days are probably on file: the read can run on what exists, and the hole is reported with it, not filled.
- Public data paths checked 2026-12-10: Kalshi perps (margin markets) and event contracts (markets, candles), Hyperliquid daily candles, Coinbase spot 15-minute candles and Coinbase futures mids all answer. Alpaca paper can only be checked on the server (`./desk.sh orbcheck`).
- The scheduled weekly check ran on 2026-11-09 in a fresh session with no repository attached and never pushed (no branch appeared on origin). Every scheduled task on the account stopped firing after 2026-11-13. Replaced 2026-12-10 by a Monday check bound to the desk's own session, which can push; the old one is paused, not deleted.
- hype-mention-fade (2027-01-12), kalshi-btc-carry-etf-hedge (2027-02-12): not due.
- Later on 2026-12-10: the server was gone, not just quiet. The hosting account lapsed after 2026-11-16 and the box was removed; it was restored today from a recovery image (same address, booted about 01:54 UTC, disk as it stopped, new SSH host keys). Every recorder has a hole from about 2026-11-17 to 2026-12-10. Each affected registry entry now has a dated HOLE note written before any data after the hole was read. Read dates move: hype-mention-fade to about 2027-02-05 (90 days WITH rows; its 7-day baseline is now calendar time), meme-judge-forward to about 2027-01-13 (45 recorded days), btc-vrp-ladder-oos to 2027-11, and the ORB/day-trade/macro pilots by about the hole. kalshi-book-imbalance counts days with snapshots and is readable now. `./desk.sh export` shows each recorder's days on file and holes.
