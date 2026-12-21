# Source scoping for brief items 2, 6 and 7

2026-12-21. Every row was probed once from a datacenter address with a plain client that names itself. No
key, no browser headers. "Refuses" means the source answered 403 and was left alone. Nothing here is
registered yet: a test is registered only after its source is confirmed to carry an honest timestamp.

## Summary

| item | testable now on history? | why |
|---|---|---|
| 6 NHL goals | **yes** | ESPN NHL summary: every play carries `wallclock` (326 of 326 on the probe game) |
| 6 soccer goals, red cards | **yes** | ESPN soccer summary: `keyEvents` carry `wallclock` (goals, red cards, subs, halftime) |
| 6 tennis breaks, UFC | no | no keyless stamped feed found (below) |
| 2 scheduled information | **forward only** | no keyless source publishes its own publish time; a recorder must stamp what it sees |
| 7 tennis overreaction | **forward only, game level** | Polymarket's own live score in Gamma, polled; no point-level stamps anywhere keyless |

## Item 6: in-play latency on untested sports

| source | reach | stamp | verdict |
|---|---|---|---|
| ESPN NHL `summary?event=` `plays[]` | 200, keyless | `wallclock` on every play; goals flagged `scoringPlay`; penalties, stoppages, period ends typed | **use it.** Same method as Result 27. The stamp's offset from the real goal must be hand-checked on late goals first, as Result 27 did |
| NHL `api-web.nhle.com/v1/gamecenter/{id}/play-by-play` | 200, keyless | game clock only (`timeInPeriod`), no wall clock | cross-check for ESPN, not a stamp source |
| ESPN soccer `summary?event=` `keyEvents[]` | 200, keyless | `wallclock` on goals, red and yellow cards, substitutions, kickoff, halftime | **use it.** Covers the six registered leagues (`soccer/eng.1` etc.) |
| ESPN UFC | scoreboard 200; `summary` 404 | fight end only, no round or strike stamps | **not testable.** A UFC fight has one price-moving event, its end |
| ESPN tennis | scoreboard 200 (tournament level, off season) | set scores, no per-game stamps seen | **not testable on history** |

Ready to register next: NHL goals and soccer goals / red cards, every event, no move filter, taker at
stamp + L, the market's own fee (0.05) and its one-second matching delay.

## Item 2: scheduled information before the game

The test needs two clocks: when the source published, and when the book moved. The book side is fine (the
tape is stamped to the second; books can be polled). The source side is the problem.

| information | source | reach | does it carry a publish time? |
|---|---|---|---|
| NBA injury report | official PDF (`ak-static.cms.nba.com/referee/injury/...`) | **refuses (403)**; left alone | would have: the file name is the report hour |
| NBA injury report | `official.nba.com` report page | 200 | links to the same refused PDFs |
| NBA injuries | ESPN `basketball/nba/injuries` | 200, keyless | a `date` per entry at minute precision; it is ESPN's edit time, later than the league's release by an unknown lag |
| MLB lineup cards, probable pitchers | MLB Stats API `schedule?hydrate=lineups,probablePitcher` | 200, keyless | no publish time; out of season until late March |
| NHL starting goalies | none official before warm-up; the usual source is a website | not probed further | no |
| Soccer lineups | ESPN soccer summary `rosters[]` (with `formation`) | 200, keyless | no publish time. Gamma's event metadata carries `lineupAdded`, so the venue receives lineups from its own data vendor |
| Tennis withdrawals | no keyless feed found; tour sites not probed beyond ESPN | - | no |

Honest position: **no keyless source gives a trustworthy historical publish time**, so item 2 cannot be
backtested. It can be measured forward by a recorder that polls every 15-30 s and stamps the first sight of a
change (NBA status flips on ESPN, soccer `rosters` appearing, MLB lineups from late March) next to the Polymarket
US and main books. Its resolution is the polling interval, and because ESPN lags the league, a null result
would not prove the book is fast against the true release. That recorder must be hosted (a chat session
sleeps; see the December FOMC gap in the sports repo guide) and belongs with the existing recorders workflow.
Recommended first target: soccer lineups, one hour before kickoff, on a fixed clock, with three-way books on
both venues.

## Item 7: tennis in-play overreaction

Point-level timestamps are not available keyless: Sackmann's point-by-point files have no wall clock and
their upstream is gone; ESPN shows set scores. What exists is the venue's own state: Gamma live events carry
`score` (for example `6-4, 0-1`) and `period`, readable keyless, refreshed about every few seconds.
Polled, that gives game-level score changes with our own stamps, enough to detect a break of serve (the
server alternates) and a lost set, and `sportsbot/core/markov.py` turns a game score into a match
probability. So item 7 is a **forward, game-level** test: record score and book together, then ask whether
the price overshoots the Markov value after a break and returns. Two warnings to write into its
pre-registration: the venue's score feed is what the market makers also read, so its stamp is not earlier
than the price; and the Markov value needs serve-hold rates the market knows better than a prior does.
My prior that it survives: 0.05.
