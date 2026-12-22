# SDT-017 rules, written out in full for a second implementer

This restates `prereg/SDT-017_tennis_micro_tagged.md`, the SDT-007 rules it inherits, and their amendments,
in one place. Nothing here is new. The reference implementation is `harness/micro_paper.py` (book) reading
ticks written by `harness/live_paper.py` (recorder). Where this text and that code differ, the code is what
the paper record did; tell sportsdaytrader.

## Universe
Polymarket US gateway, sports whose code starts with `itf`, `atp`, `wta` or `chal`; moneyline market only
(`sportsMarketTypeV2 == SPORTS_MARKET_TYPE_MONEYLINE`), event state type `tennis`, `live` true, not `ended`,
market not `closed`. Never `utr`. Never table tennis.

## Inputs, every 15 s per live match
- Score string `eventState.score`, e.g. `3-6, 1-1:15-30` (sets, then games in the current set, then points).
- Server: `eventState.tennisState.servingTeamId`; side A is the market side with `long: true`.
- Best bid b and best ask a of the long side from `/v1/markets/{slug}/bbo`.
- `eventState.updatedAt` (age of the score state).

## Model
`sportsbot/core/markov.py`, `tennis_win_prob_from_state(pA, pB, server_a, best_of=3, sets, games, points)`,
tiebreak at 6-6 in every set. Serve-point probabilities pA = 0.60 + d, pB = 0.60 - d.
- In a tiebreak (6-6) the server passed to the model is the tiebreak's first server: with n points played,
  flip the current server when ((n + 1) // 2) is odd.
- Anchor (once per match): the first tick with a score that parses, a known server, 0 < a - b <= 0.03 and
  mid in [0.10, 0.90]. Solve d by bisection on [-0.35, 0.35] so the model equals the mid at that score.
  d is frozen for the match. Record the completed-games count at the anchor.
- Fair value f = model at the current score and server with that d.

## Fee
0.11 x p x (1 - p) per share, at the price p traded. Buying the other side at 1 - b uses fee(b), which is
the same number.

## Ticks that are ignored entirely
- The score does not parse.
- Completed games are fewer than on the match's previous tick (the feed went backwards).

## Entry (all must hold)
1. No open position in the match, and at least 120 s since the last exit in it.
2. 0 < a - b <= 0.03, and mid in [0.08, 0.92].
3. At least one game completed since the anchor.
4. Score state no older than 180 s.
5. The match is not at one set all (amendment 1 to SDT-017: some events play a match tiebreak there, which
   the model does not price).
6. Signal: long when f - a - fee(a) >= 0.03, buying at a. Otherwise other side when b - f - fee(b) >= 0.03,
   buying the short side at 1 - b.
7. Persistence: the same side signalled on the match's previous tick, and the price now is no worse than
   then. The first sighting only arms the signal; any tick without the signal disarms it.
Size: floor(0.50 / price) shares, at least 1. Skip if cash is short. One position per match.

## Exit
Checked on every valid tick with 0 < a - b <= 0.03 while a position is open:
- Long: sell at b when b - fee(b) >= f.
- Other side: sell at 1 - a when (1 - a) - fee(a) >= 1 - f.
No stop and no time limit. Otherwise the position is held to settlement (no fee at settlement).

## Tags stored at entry (bought side's view)
price; underdog (price <= 0.35); phase (`set1`, `set2`, `tiebreak` when games are 6-6); games margin in the
current set (behind, level, ahead); lost both of the last two completed games; serving.

## What a live sleeve should log per order, to compare with paper
Signal time, side, the a and b seen, f, limit price sent, fill price, shares filled, fee charged, time to
fill, and the US mid five minutes after the fill. Paper assumes a full fill at the displayed touch on the
second tick with no depth check; the difference between that and real fills is the main unknown.

## Known gaps a live implementer should hear
- Paper sees prices every 15 s; signals have flipped within 30-45 s near the end of a set.
- In sets one and two the model still assumes a full third set on events that play a match tiebreak.
- Doubles are traded under the same singles serve model.
- Evidence when this was written: SDT-007 +$10.29 on 14 closed trades; SDT-017 two entries. Nothing has passed.
