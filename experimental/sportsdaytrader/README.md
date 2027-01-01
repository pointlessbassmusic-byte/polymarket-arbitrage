# sportsdaytrader

Research child of Mandel (created 2026-12-21). Same-day sports trading rules on Polymarket, tested against
real costs. Research and records only: no order code, no keys, no live switch. Brief: `BRIEF.md`.

## Registry
`registry.py` keeps `registry.jsonl`, an append-only, hash-chained log. A test is registered (its document
under `prereg/` is pinned by sha256) and pushed before its data is read; verdicts and amendments are new rows.

    python3 registry.py list
    python3 registry.py verify

| id | brief item | prior | verdict | one line |
|---|---|---|---|---|
| SDT-001 | 1 post-final carry | 0.10 | FAIL | no ask to lift after the final: 1 of 695 games; holders sell into a 0.999 bid |
| SDT-003 | 3 no-event moves | 0.08 | FAIL | fading loses: NFL maker -2.44c at +60 s (t -8.2), taker -1.48c (t -6.9) |
| SDT-005 | 5 intra-event coherence | 0.03 | FAIL | 128k package-rounds pre-game, none below payout even before fees |
| SDT-006 | 6 NHL and soccer latency | 0.03 | INCONCLUSIVE | arena-speed only; the one formal pass (soccer goal +10 s) is a survivorship leak (VAR) |
| SDT-008 | my item 7, in-play near-certainty (buy at 0.90+ and hold) | 0.03 | FAIL | fair after fee: pooled +0.86c at 0.90-0.95 (t 1.7), -0.23c at 0.99+; best cell soccer +1.63c, Holm p 0.14 |
| SDT-009 | follow-up to SDT-008, resting bid on the in-play leader | 0.20 | FAIL | touch fill +0.64c (t 1.1); honest through fill -2.1c to -2.7c; the SDT-008 hint did not replicate |
| SDT-010 | my item 8, soccer state holder between goals | 0.04 | FAIL | leader by one fair (-2.1c to +0.8c); draw when level +1.1c to +3.6c, not significant (best Holm 0.57) |
| SDT-011 | replication of the SDT-010 late-draw lead | 0.10 | FAIL | sign reversed on 583 unread matches: taker -1.9c, -3.9c, -6.5c at 70/80/85; pooled about zero |
| SDT-013 | intermission drift fade | 0.05 | FAIL | pooled -1.33c at +5 min (n 248, t -2.2), -0.49c before the fee; rare (one game in eight) |
| SDT-012 | sportsbook close vs pre-game price | 0.15 | INCONCLUSIVE | gap of 2c after fee in 17 of 4,239 outcomes; prices agree within 0.96c and are equally calibrated |
| SDT-014 | line-move lag, forward record (Polymarket US vs DraftKings line vs main CLOB) | 0.07 | recording | `harness/line_lag.py`; session recorder, needs a hosted process |
| SDT-015 | pre-game drift, a day out into the start | 0.05 | FAIL | no predictability (slope 0.011, t 0.2); momentum -1.60c, fade -1.17c net of fee |
| SDT-016 | head-to-head underdog, NBA and NHL (user's line, via Mandel) | 0.03 | INCONCLUSIVE | n 95 of 100; H underdogs win 22.1% at 25.4%, same shortfall as controls; all underdogs -3.51c (t -2.2) |
| SDT-017 | tennis micro-stake paper book ($10, $0.50 a bet) with state tags: underdog, set margin, phase, momentum | 0.05 | **FAIL** | five-minute CLV -4.3% a dollar, t -1.28 (n 99, 67 matches); no contrast survives, underdogs no better; `reports/SDT-017_micro_tagged.md` |
| SDT-018 | table-tennis underdog swing: $10 paper book, 8-minute holds, head-to-head and in-match tags, integrity screen (brief rule 9: any edge suspect) | 0.04 | **FAIL** | re-priced +3.3% a dollar, t 0.36 (n 97); second half negative; paper +31.9% was stale quotes. `reports/SDT-018_table_tennis_upset_swing.md` |
| SDT-019 | table-tennis game momentum: exchangeability test on 12,612 results, no prices | 0.35 | FAIL | previous game's winner wins game 3 at 1-1 48.9% (n 5,756), game 5 at 2-2 48.4% (n 3,945); Holm 0.09; no momentum, reversal lean not established |
| SDT-020 | table-tennis pre-match drift against the favourite (follow the money), plus the plain inverse of SDT-018 (user's idea, via Mandel) | 0.05 | recording | `rec_ttpre/` rules version 2 (registry seq 38); `harness/tt_pre.py` rows are not scored |
| SDT-021 | table-tennis contrarian: follow in-play price jumps that defy the score (user's strategy) | 0.04 | recording | `harness/tt_contrarian.py`; first look 76 matches: 1 signal; plain inverse of SDT-018 -20.4c a share (n 43), -14.4c 30 s later |
| SDT-022 | tennis exit rules: six variants on one set of entries (user request) | 0.04 | recording | `harness/exit_rules.py`; first look: no stop helps, `reports/SDT-022_first_look.md` |
| SDT-023 | tennis exit structures on identical single entries: out for good, switch sides, trailing, bank half (user request) | 0.04 | recording | `harness/exit_structures.py`; first look: half stop and out cuts the worst loss 31%, break-even at best; switching sides loses |
| SDT-024 | tennis entry gap 3c, 6c, 10c, and 3c re-checked at the fill | 0.05 | recording | `harness/entry_gap.py`; first look: bigger gaps move against us (-8c at 5 min, n 7); re-checked 3c is break-even |
| SDT-025 | tennis salvage roll: move money recovered at a stop into a strong trade (user's idea) | 0.04 | recording | `harness/salvage_roll.py`; first look: 2 moves, +$0.07; adding to winners in general -0.20 per $ (n 6) |
| SDT-026 | real-time books: SDT-007 and SDT-018 rules on a current order book paired with the current score | 0.05 | **FAIL**, both sports | tennis -16.8% a dollar, t -2.15 (n 100), `reports/SDT-026_tennis.md`; table tennis -7.2%, t -0.69 (n 100), `reports/SDT-026_table_tennis.md`; `harness/rt_paper.py`; `harness/gap_split.py` splits the old gap |
| SDT-027 | tennis: serve points, break points, price drift and next server on top of the price, held to the end (user's direction, split with T-993) | 0.04 | **FAIL** 28 Dec | -1.6% a dollar on 150 bets, t -0.37, halves -3.1% and -0.2%; 118 won at 79c on average. Forecasts slightly better than the price (log-loss t 1.88), but by less than the cost (`harness/serve_state.py`) |
| SDT-028 | table tennis: bet against a 70c+ favourite that collapses under 45c | 0.10 | **FAIL** | 12,040 unread matches: -4.39c a share, n 742, t -2.53; the +6.8c lead on 129 matches was chance |
| SDT-029 | favourites in small tennis and table-tennis events, bought at the ask | 0.07 | **FAIL** | -0.80c tennis (n 6,106), -1.57c table tennis (n 10,763); underdogs -3.3c: the bias is real but smaller than spread plus fee |
| SDT-030 | resting buy order on the favourite before the match, no spread or fee | 0.12 | **FAIL (both sports)** | `harness/rest_paper.py`, queue model on traded shares; arm 1 on an unread month: inconclusive once voids are counted: tennis +0.36c (t 0.83), table tennis +0.92c (t 1.87) if every order fills, -2.2c and -3.6c on orders the price fell to. Table tennis verdict 2026-12-27, first 200 fills: orders filled 0.69c worse than the last price before the start (t -3.41), with the favourite lean -0.55c; settled +0.39c, t 0.12. Tennis verdict 2027-01-01, first 200 fills: orders filled 0.64c worse (t -2.01), with the favourite lean -0.76c; settled -6.20c, t -1.87 (`harness/rest_verdict.py`). |
| SDT-031 | table tennis: back the player whose last ten results most outran their prices | 0.10 | **FAIL** | unread month 2026-09-23..10-22: -6.84c a share, n 626, t -3.56; coefficient changed sign (`harness/form_score.py`) |
| SDT-032 | tour doubles favourites at the ask | 0.12 | **FAIL** | 795 unread favourites before 2026-10-23: -0.15c net (t -0.10), lean over the mid +1.9c (t 1.25); `harness/dbl_score.py`; same-day rematch and daily load in table tennis were stopped in development |
| SDT-033 | esoccer three-way sets below their payout, in real size | 0.03 | **FAIL** | no gap at 10 shares in 518 matches (27,227 looks); cheapest set 1.044 for a payout of 1, 2.019 for 2; one-share gaps worth $0.01 each; recorder stopped |
| SDT-034 | table tennis: buy the strong favourite after a longshot (5-20c) surges 1.5 times | 0.08 | recording | arm 1 on unread in-play rows: +0.14c a share, n 120, t 0.03: alive by the letter of the rule, no evidence; forward book `harness/surge_paper.py`, read at 200 signals |
| SDT-035 | table tennis before the start: buy the side with a far larger waiting order | 0.06 | **FAIL** 31 Dec | early stop at 400 bets: lean against the middle price -0.19c (t -0.08), net of the ask and fee -2.51c a share (t -1.03); development had a +3.9c lean (`harness/imbalance_score.py`) |
| SDT-036 | tennis: resting buy on the player whose previous match, the day before, was 4+ games shorter | 0.08 | **FAIL** | unread month 2026-09-23..10-22: -0.68c a share, n 548, t -0.37; the tired control +1.04c, so the development pattern (+2.7c against -2.3c, best of 36 rows) reversed (`harness/tired_score.py`) |
| SDT-037 | table tennis: back the favourite who lost to the same opponent earlier the same day | 0.15 | **INCONCLUSIVE** | 2026-07-01..09-22, unread: -1.40c a share after the fee, n 112 (150 needed; fewer than half of the 718 rematches had a usable price), t -0.30, both halves below zero; development had +7.06c (n 204, t 2.15, best of 21 rows). Not confirmed, no paper book (`harness/rematch_score.py`) |
| SDT-038 | table tennis: the SDT-034 rule on unread July to September matches | 0.10 | **PASS** 28 Dec, history only | +6.36c a share, t 2.69, n 295, halves +9.04c and +3.71c. No leak found (`harness/surge_leak.py`), but the edge is gone at the worst ask of the next 3 minutes (+0.16c) and at longshots of 20c to 30c (-4.27c). Real money still waits for SDT-034 arm 2 |
| SDT-039 | table tennis: SDT-034's bet on the second and later surges in a match | 0.07 | recording | development only: +5.69c a share, n 179, t 1.97, best of 15 rows (`harness/explore_surge_when.py`); forward book `harness/surge2_paper.py`, read at 100 (early stop) and 200 |
| SDT-007 | 7 tennis Markov fade, forward paper record on Polymarket US | 0.05 | **FAIL** | five-minute CLV -1.32c, t -1.12 (n 98 of 100, re-priced, fee 0.11); -0.55c at 0.0695; `reports/SDT-007_tennis_fade.md` |

Looked at in development and dropped, not registered (2026-12-26): betting against the real-time table-tennis model
(`harness/explore_inverse.py`, `explore_inverse2.py`, 20 variants). +4.4c (t 2.5) as first found fell to about zero (n 554, t -0.01)
when the fill waits for the next book and 10 shares. The model has no information either way: its books lose the trading cost.

Also dropped (2026-12-26): following or fading a pre-match price move between 90 and 20 minutes before the start
(`harness/explore_rise.py`, 32 cells on two months already read). No cell is positive in both months except table-tennis
players who fell 7c or more (+1.2c, +1.9c after the fee, t 0.6 and 0.8): too weak to register.

Also dropped (2026-12-26): a resting buy 2c to 10c below the bid (`harness/explore_deep.py`, 20 rows, two months already read, queue
ignored). Tennis and all underdogs lose or flip sign; table-tennis favourites 4c to 10c lower make +0.4c to +2.0c in both months, best t 1.0.

Also dropped (2026-12-26): resting buys on both players at once to collect the spread (`harness/explore_twoside.py`, 24 rows, two months
already read). Both sides fill in only 3% to 9% of the 1c-spread pairs with a fill. All fills together lose (touch fill rule): tennis -0.3c to -1.7c held to the end,
table tennis -2.6c to -3.6c, worse if sold before the start. The few positive wide-spread rows do not hold in both months or rest on under 160 pairs.

Also dropped (2026-12-26): buying the underdog and leaving a resting sell at 1.25 to 3 times the price (`harness/explore_target.py`, two months
already read). Every row loses after costs, and almost every target does worse than holding: the price jumps 2c to 9c past the target.

Also dropped (2026-12-26): placing the resting buy on the favourite earlier or later, 110 to 8 minutes before the start
(`harness/explore_when.py`, 24 rows, two months already read). Table tennis loses at every time in both months; tennis changes sign between
months, except placed 15 and 8 minutes before under the generous fill rule (0.0c to +1.8c, t under 0.9), which turns negative in one month under the strict one.
The cross-venue comparison with Kalshi is parked for good: one more public read, 16 hours after the last, was answered 429.

Also dropped (2026-12-26): telling good resting fills from bad ones when they fill (`harness/explore_close.py`, 24 rows, two months already read):
by wait, price, spread, or a sudden drop of 3c. Fills on a sudden drop lose in both sports and both months (-0.7c to -3.7c), but leaving them out does not
make the rest pay. Only tennis orders placed at a spread of 2c or more are clearly up in both months (+7.0c, +2.2c, n 84 and 74): too few to register.

Lopsided order size during play (`harness/explore_imb_live.py`, 22 to 26 December, 12 variants, two date halves): backing the side with 200+
shares and 3, 10 or 30 times the other lost after costs in 21 of 24 cells, table tennis in all 12. Dropped. It is a mark against SDT-035,
which makes the same claim before the start; that test runs on unchanged.

Payout and id audit, 27 December (`reports/PAYOUT_audit.md`): stored payouts re-read, no verdict changes; SDT-032 on final payouts only is
-0.01c instead of -0.15c. SDT-018's head-to-head join on ids gives the same groups as a join on names.

Also dropped (2026-12-27): a table-tennis player's next match being slow to price the match that just ended (`harness/explore_nextmatch.py`,
18 rows, two months already read, 19,836 pairs). The lag is real: with the last result known, the price still drifts 0.4c towards it before the
start (t 9.6 and 13.6). Fee and spread cost about 2.3c, so buying loses in both months in 12 of 18 rows; the 6 others, all surprises of 70c or more, flip sign.

The same lag with a resting buy, which pays no fee, was dropped too (`harness/explore_nextrest.py`, 36 rows, same two months): no row makes money in
both. Fills on the player the last result favours lose less than fills on the opponent when all prices are taken together, but
not by enough to make a profit.

Also dropped (2026-12-27): a tennis rating built from games won, added to the price (`harness/explore_games.py`, 16 rows, `harness/games_rule.py`;
three months already read). The rating carries a little (z 1.7 with one set of weights), but buying whenever it shows an edge after the fee makes +0.2c
a share (n 582, t 0.1). The +4.1c and +2.0c first seen came from weights refitted per period. Matches of 2026-07-01 to 09-22 are listed (scores only,
22,706 tennis singles, `data/hist5`); their prices are unread and kept for a stronger idea.

Also dropped as a trade (2026-12-27): tennis layoffs (`harness/explore_layoff.py`, 18 rows, then `harness/explore_unseen.py`, prices 2026-09-23 to 12-21,
matches listed from 07-01). A player back after 21 or more days shows nothing steady. An active player against one the venue has never listed did better
than the middle price, +2.96c (n 1,092, t 2.69, picked from 18 rows, so not significant after deflation), but only +1.00c (t 0.91) at the ask with the
fee. A resting buy 90 minutes before the start made +0.32c when touched (n 219) and missed +4.69c (n 731). Shorter lookbacks are weaker. Not registered:
at +1c a test needs about 6,000 bets, and the unread months hold far fewer. Possible use: a small tilt inside another tennis rule.

Table tennis, a player's day so far (`harness/explore_session.py`, 21 rows, `harness/explore_rematch.py`; 2026-09-23 to 12-21): matches already
played, rest between matches and results earlier that day give nothing that lasts through both periods after the fee. The one row that did, same-day
rematches, became SDT-037 and did not repeat.

Table tennis, regulars against newcomers (`harness/explore_tt_unseen.py`, 15 rows, 2026-09-23 to 12-21; dropped 2026-12-27). Against a player with 1 to 9
listed matches the regular made +1.8c and +6.4c after the fee in the two periods (n 443 and 152, t 0.8 and 1.8), but against one never listed -9.3c
(n 157, t -2.5) and then too few to read. The two should agree if new players were too dear; they do not. Not registered.

Tennis, the previous match ended in a retirement (`harness/explore_retired.py`, 16 rows, 2026-09-23 to 12-21; dropped 2026-12-27). Backing the
opponent of a player who retired in the last 30 days changes sign between the two periods (-2.06c and +1.94c after the fee, n 908 and 327). The
player who won that way did better than the middle price within 3 days (+1.26c and +3.50c, n 1,094 and 447, t 0.95 and 1.72), but at the ask that is
about +1.2c before a fee of about the same size. Not registered.

Strength of each player built from the market's own past prices (`harness/explore_mktrate.py`, 32 rows, both sports, 2026-09-23 to 12-21; dropped
2026-12-28). When today's price strays 3c to 15c from it, neither side pays after the fee: table tennis loses in all 16 rows in both periods, and tennis's
best row is -0.38c and +0.35c. The larger tennis gaps lean towards the price move being right (+1.5c and +2.2c before costs, t 1.4 and 1.9).

Tennis match tie-breaks, underdog too cheap when one starts (`harness/explore_mtb.py`, 24 rows; `harness/mtb_live.py`; dropped 2026-12-28). Clocked
back from the finish, the underdog shows +10c to +24c: a leak, since only matches that later reached a decider are picked, and the full-set control
shows it too. On recorded live scores at the real start of 24 tie-breaks the underdog made -8.9c (t -0.95). No row clocked from the finish is evidence.

Exits for the surge bet (`harness/explore_surge_exit.py`, development, 10 rules on 790 bets of all months read): holding to the end is best, +4.16c a share. Every early sale or stop earned less (+0.8c to +3.7c), because each pays the spread and fee again. SDT-034 keeps holding.

Waiting orders for the surge bet (`harness/explore_surge_rest.py`, development, 8 orders on the same 790 bets): no order 1c to 10c below the ask helps. The filled ones lose (-0.3c to -5.2c) and the missed ones are the winners; buying at the ask when an order lapses makes -0.5c to +1.6c against +4.2c for buying at once. SDT-034 keeps buying at once.

Timing and speed of the surge (`harness/explore_surge_when.py`, development, same 790 bets): how late it comes makes no steady difference (+2.2c to +5.3c). Rises of 20c or more in 3 minutes made +8.0c (n 125) and rises under 10c lost, but both swing between months. Not used; second surges went to SDT-039.

## Layout
- `prereg/` registered test documents (never edited after registration; `verify` checks).
- `harness/` public-read harnesses: `post_final.py`, `no_event.py`, `coherence_scan.py`, `coherence_us.py`,
  `coherence_report.py`, shared `common.py` and `espn.py`.
- `reports/` verdict reports, source scoping for items 2, 6, 7, and the overlooked list.
- `data/` raw and cached reads, gitignored.

## Rerun
    cd harness
    python3 post_final.py                 # SDT-001
    python3 no_event.py fetch && python3 no_event.py report      # SDT-003
    python3 coherence_scan.py --rounds 36 --every 300            # SDT-005 main CLOB panel
    python3 coherence_us.py --rounds 30 --every 300              # SDT-005 Polymarket US arm
    python3 coherence_report.py
    python3 latency.py                    # SDT-006
    python3 near_certainty.py fetch && python3 near_certainty.py   # SDT-008
    python3 resting_bid.py fetch && python3 resting_bid.py         # SDT-009
    python3 soccer_state.py prep && python3 soccer_state.py        # SDT-010
    SS_WINDOW=2025-08-01,2026-03-01 SS_OUT=soccer_state_011 python3 soccer_state.py   # SDT-011 (prep first)
    python3 book_line.py prep && python3 book_line.py              # SDT-012
    python3 line_lag.py run               # SDT-014 recorder
    python3 pregame_drift.py fetch && python3 pregame_drift.py     # SDT-015
    python3 h2h.py prep && python3 h2h.py                          # SDT-016
    python3 micro_paper.py run            # SDT-017 book (needs live_paper.py run alongside)
    python3 tt_paper.py history 30 && python3 tt_paper.py run     # SDT-018 results history, then recorder
    python3 verdict_books.py && python3 tt_verdict.py             # SDT-018 verdict tables
    python3 tt_momentum.py                # SDT-019
    python3 fresh_book.py run             # first order book that postdates each paper signal
    python3 stale_fill.py                 # paper books re-priced at a later quote
    python3 fresh_score.py                # paper books re-scored at the first fresh order book
    python3 tt_contrarian.py              # SDT-021 and the plain inverse
    MANDEL_REC_STATE=/some/dir python3 -m experimental.sportsdaytrader.rec_ttpre   # SDT-020 hosted recorder (from the repo root)
    python3 break_drift.py                # SDT-013
    SPORTS_REPO=<path to pointless-repo> python3 live_paper.py run   # SDT-007 recorder + paper book
    SPORTS_REPO=<path to pointless-repo> python3 rt_paper.py run     # SDT-026, needs live_paper.py and tt_paper.py running
    python3 rt_tags.py                                             # tags for each SDT-026 signal, record only
    python3 fee_rescore.py                                         # every book at 0.11 and 0.0695
    python3 rt_verdict.py                                          # SDT-026 registered statistics
    python3 serve_state.py fetch && python3 serve_state.py fit     # SDT-027 development; then: score 2026-12-22T22:59:06Z
    MANDEL_REC_STATE=<dir> python3 -m experimental.sportsdaytrader.rec_serve   # from the repo root: tour serve statistics (Kalshi) beside the Polymarket US book; data only
    python3 hist_clock.py                                          # which moment a minute-history row describes
    python3 hist_pull.py list 2026-11-22 2026-12-22 && python3 hist_pull.py prices tt   # minute history of finished matches
    python3 hist_score.py 28              # SDT-028; 29 for SDT-029
    python3 explore_hist.py tennis        # development search on that history (also explore_hist2.py)
    python3 surge_after.py                # surge bets: wins against the price, ask after entry against matched moments (shown only)
    python3 rest_paper.py run             # SDT-030 forward book
    HIST=hist2 python3 void_check.py      # SDT-030 arm 1 on final payouts only
Reads are throttled; the trades API rate limit (429) is waited out, never worked around.
