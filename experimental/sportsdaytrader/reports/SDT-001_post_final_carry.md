# SDT-001 Post-final carry: FAIL (there is no ask to lift)

2026-12-21. Pre-registration: `prereg/SDT-001_post_final_carry.md`. Harness: `harness/post_final.py`.
Venue read: main CLOB tape (research read). Brief item 1.

## Verdict
**FAIL.** After Polymarket's own final stamp nobody sells the winner below the top tick. A taker cannot buy
the decided side at a discount; the flow runs the other way.

## What was measured
- Population: 695 games, 1,211 moneyline markets, start 2026-11-21 to 12-19 (NBA 168, NHL 210, NFL 59,
  EPL 55, La Liga 46, Serie A 45, Bundesliga 41, UCL 36, Ligue 1 35). No tape walk fell short.
- Loss tail: 3,526 moneyline markets since 2026-09-01.

| | result | bar |
|---|---|---|
| Games with an ask lifted on the decided side at 0.90-0.999, final + 60 s or later | **1 of 695 (0.14%)** | 25% |
| Price of those prints | all 10 at 0.999 | |
| Same, final + 180 s / + 600 s | 1 game / 0 games | |
| Wrong-side or void resolutions | **0 of 3,526** (95% upper bound 0.085%) | |
| Final stamp to resolution | median 15.8 min, p90 27 min, longest 5.6 h | |
| Net edge per $1 at +60 s, Polymarket US fee, after the tail bound | +0.008c on one game | > 0 with size in 25% of games |

The one positive number is a single game's 0.999 prints; the size condition fails by two orders of magnitude.

## What actually happens after a final
20,785 prints landed after the final stamp in 1,104 of the 1,211 markets. From +60 s on, 99.9% of them are
holders **selling the winner into a resting bid**: $10.3M in four weeks, 99.8% of it at 0.999 (the top tick on
a 0.001 grid) and the rest at 0.990. The carry trade exists and is already run by whoever sits first in the
0.999 bid queue. Its whole pool is about $10k a month across nine leagues before the tail; a bid one tick
lower (0.998) would have been traded through for a total profit of $41 in four weeks. This paragraph is
exploration on the sample already seen, not a registered result, and it is not worth a test.

The only asks lifted near the final are in the 10 seconds after the stamp (702 prints). The stamp itself
trails ESPN's last play by a median 24.5 s (30 NBA games, minimum 5 s), so that buying happens when the
game is already over on the floor: an arena-speed race, the same finding as Results 23, 25 and 27.

## What it gives the desk
- A measured tail for any hold-to-resolution arm on these leagues: 0 wrong-side resolutions in 3,526
  markets, upper bound 0.085%. One NFL tie (Giants-Commanders, 27-27) resolved 50/50 as the rules say.
- Never sell a winner at 0.999 after the final: resolution comes in 16 minutes at the median and the sale
  gives up 0.1c per $1 for nothing unless the cash is needed that quarter-hour.
- Polymarket US was not measured: it has no keyless tape and its tick is 0.01, so its top tick is 0.99.
  Whether its post-final bid sits at 0.99 is a one-evening public-book reading (see OVERLOOKED item 2).

## Leak checks
The decided side is read from the score, never from the resolution; 0 mismatches in 3,526 confirms the
score orientation. The entry window closes before `closedTime`. The anchor does not precede the real final.
