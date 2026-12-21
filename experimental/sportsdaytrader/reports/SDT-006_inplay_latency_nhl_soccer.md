# SDT-006 In-play latency, NHL goals and soccer goals and red cards: INCONCLUSIVE (one formal pass, voided by a source defect)

2026-12-21. Pre-registration: `prereg/SDT-006_inplay_latency_nhl_soccer.md`. Harness: `harness/latency.py`.
Main-CLOB tape, ESPN summaries. Brief item 6.

## Verdict
**INCONCLUSIVE, and not a candidate.** One cell clears the registered bar on its face: buying the scoring
team's win market 10 s after ESPN's goal stamp, +0.83c per share (n 566 goals, 220 games, t 2.7, Holm p
0.042, both halves positive). I do not accept it, for a reason found after the run and stated here rather
than hidden: **ESPN's final feed lists only the goals that stood.** The registration promised "every event,
no filter"; the source broke that promise, so the soccer goal cells are not a valid test of the claim.

## Sample
292 of 318 games used (26 soccer games had no unique ESPN match; no tape fell short).
NHL 361 goals in 55 games; soccer 729 goals in 222 games; 47 red cards in 44 games.

## Result: cents per share, net of the 0.05 fee, clustered by game

| class | lag | n (games) | markout 60-180 s | t | held to settlement | registered reading |
|---|---|---|---|---|---|---|
| NHL goal | 0 s | 261 (54) | +6.41 | 14.5 | +6.04 (t 4.9) | pass, arena speed |
| NHL goal | 5 s | 222 (52) | +1.42 | 5.7 | +0.32 (t 0.2) | pass, arena speed |
| NHL goal | 10 s | 198 (52) | +0.41 | 1.4 | +1.17 (t 0.7) | under n |
| NHL goal | 20 s | 170 (51) | -0.16 | -0.4 | -0.03 | under n |
| NHL goal | 30 s | 171 (49) | -0.26 | -0.6 | -2.01 | under n |
| soccer goal | 0 s | 589 (221) | +2.00 | 5.5 | -1.11 (t -0.6) | pass, arena speed |
| soccer goal | 5 s | 573 (220) | +1.18 | 3.7 | -2.12 (t -1.1) | pass, arena speed |
| soccer goal | 10 s | 566 (220) | **+0.83** | 2.7 | -2.35 (t -1.2) | **formal pass, voided** |
| soccer goal | 20 s | 566 (220) | +0.61 | 2.0 | -2.65 | fail (Holm 0.20) |
| soccer goal | 30 s | 561 (219) | +0.68 | 2.2 | -2.62 | fail (Holm 0.14) |
| soccer red card | 0-30 s | 36-38 (33-35) | +2.7 to +4.2 | 1.2-1.9 | +6.6 to +8.8 | under n |

Speed of the book (events where the price ended 4c or more higher): NHL covers half the move a median 4 s
after ESPN's stamp (quartiles 2-9 s). Soccer covers half the move a median **2 s before** ESPN's stamp
(quartiles -4 to 0 s): ESPN's soccer stamp is late, so "stamp + 0" there is already after the move.

## The leak
- In the same 237 cached soccer summaries the commentary records about 23 goals overturned by VAR (46 rows,
  two per goal) against 753 that stood: roughly 3% of goal signals. They are absent from `keyEvents`.
- A live reader buys those too and loses the whole goal move when the goal is struck off. A goal is worth
  very roughly 12-20c on the win market, so the missing losers cost about 0.4-0.6c per signal, most of the
  +0.83c. What remains is inside one standard error of zero.
- The survivors drift up as the VAR check clears. That drift is the "markout". It is the same mistake as
  Result 27's move filter: the event list was selected on what happened next.
- Two more reasons it is not money: the markout is to the median print with no exit cost (selling at the bid
  costs about the edge), and holding to settlement instead returned -2.4c (t -1.2).
- The NHL has the same defect (goals wiped out on a coach's challenge are not in the final feed), which
  flatters every NHL cell. Even so, NHL at 10 s or later is +0.41c or less with t under 1.5.

## Reading
1. The NHL is a feed race like the other leagues: +6.4c at the stamp, +1.4c at 5 s, nothing by 20 s. ESPN's
   public feed does not reach a reader in 5 s. Arena-speed information, not a trade.
2. Soccer goals are priced before ESPN stamps them. Nothing here supports a feed-driven taker.
3. Red cards: 47 events, far under the minimum. Positive in every cell, noise-sized (t under 2), and driven by
   the first date half (+5 to +8c against +0.4 to +1.0c in the second).

## What would settle it
A forward recorder that logs goals as the feed first shows them, including those later disallowed, and the
book at that moment. Polymarket US's own game state is keyless and is the natural feed. Until then: write no
in-play taker code for the NHL or soccer.
