# SDT-005 Intra-event coherence: FAIL (no gap, not even before fees)

2026-12-21. Pre-registration: `prereg/SDT-005_intra_event_coherence.md` and amendment 1 (US arm).
Harnesses: `harness/coherence_scan.py`, `coherence_us.py`, `coherence_report.py`. Brief item 5.

## Verdict
**FAIL: no tradable incoherence pre-game.** In 36 rounds five minutes apart (about 07:00-10:00 UTC), across
184 open events on the main CLOB and 12 soccer matches on Polymarket US, not one package of related asks
cost less than its guaranteed payout, before or after fees. Zero episodes against a bar of 20.

## Result

| venue, check | packages | package-rounds | median gap before fees | best gap before fees | best after fees | tradable |
|---|---|---|---|---|---|---|
| main, C0 both sides of one market | 1,908 | 68,373 | -3.0c | -0.1c | -0.5c | 0 |
| main, C1a soccer three-way, all YES | 12 | 432 | -2.0c | 0.0c | -3.3c | 0 |
| main, C1b soccer three-way, all NO | 12 | 432 | -2.0c | -1.0c | -3.4c | 0 |
| main, C2 adjacent spread lines | 811 | 28,968 | -7.0c | -1.5c | -1.9c | 0 |
| main, C3 adjacent total lines | 763 | 27,200 | -12.0c | -1.3c | -1.4c | 0 |
| main, C4 moneyline against spread | 64 | 2,304 | -5.0c | -1.0c | -3.1c | 0 |
| US, C1a soccer three-way, all YES | 12 | 360 | -2.0c | -1.0c | -4.5c | 0 |
| US, C1b soccer three-way, all NO | 12 | 360 | -2.0c | 0.0c | -3.7c | 0 |

127,709 main-CLOB package-rounds, no failed round, no package with legs read more than 10 s apart.
The closest packages were looked at by hand: both sides of one alt-line spread at 0.010 and 0.994, a real
pairing, 0.1c short of free before a 0.4c fee.

## Reading
1. The books are coherent to the tick. The best a taker can do anywhere is pay 0.1c for nothing, before
   fees. A soccer three-way sums to exactly 1.00 at best and 1.02 typically, on both venues.
2. Side markets are wide, not mispriced. Adjacent spread and total lines carry 7c and 12c of combined spread at
   the median: that is the cost of crossing two thin books, which is why no arbitrageur needs to police them.
3. On Polymarket US a three-way costs 2c over fair before fees and 6c after, at a 0.11 fee coefficient.

## Limits (stated, not excused)
- **Pre-game only.** No event went live during the panel (no US league game starts before 17:00 UTC). In-play,
  where books re-form after each score, is untested and needs the hosted recorder slot.
- 184 events against a registered minimum of 200: enough for a FAIL, not for a pass, as amendment 1 said.
- C5 (other complete neg-risk game sets) built no package: every such open event was flagged augmented or
  was not accepting orders. Untested.
- Brief 5c (series and outright prices against the product of game prices) was not tested, as registered:
  the later games are not listed, so the product is a model, not a package.
- One morning, 5-minute spacing: a gap that opens and closes inside five minutes is invisible here. A
  taker that polls would not catch it either.

## What it closes
Pre-game intra-event arbitrage on these leagues. An in-play version is the only open question, with my
prior at 0.03 and a real cost (a hosted recorder reading thousands of books a minute); not recommended
ahead of the items in `OVERLOOKED.md`.
