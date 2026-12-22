# SDT-017 Tennis in play, micro stakes: which match states carry the fade's return?

Registered 2026-12-22, before this book's first entry. User request of the same day: a tennis variant with
emphasis on underdogs, who is breaking whom, set phase (first, second, tiebreak) and momentum, at $0.25-0.50 a
bet on a $10 book. Paper only; no order route exists in this repo.

## What I had seen when writing this
The SDT-007 paper book: 14 closed trades (9 up, 5 down, +$10.29 on a $50 book), 60-odd skipped signals, and
two round trips of under a minute at the end of a set. That is where the tags and the cooldown below come
from. Fourteen trades show nothing; this record starts empty and counts only entries made after this file
is pushed.

## Claim
The SDT-007 claim (the US price overshoots a fixed-skill Markov fair value and comes back), plus four
contrasts on where the return sits. Each is a guess written before the data:
- H1 underdog: entries bought at 0.35 or less earn more per dollar than entries above 0.35.
- H2 trailing: entries on a side behind in games in the current set earn more than level or ahead.
- H3 phase: return differs by phase: first set, second set, deciding set, tiebreak (6-6).
- H4 momentum: entries on a side that lost both of the last two completed games earn more than others.
Head-to-head history is not tested: no keyless source carries ITF head-to-head records, and SDT-016 found
nothing in it for NBA and NHL.

## Data
The SDT-007 recorder's own tick file (15 s: score, server, US best bid and ask, model value f). This book
reads that file as it grows and makes no market reads of its own except the settlement price of a match it
holds. Forward only.

## Paper rule
Model, anchor, fee (0.11 x p x (1-p)) and the entry and exit conditions are SDT-007's, with these changes:
- Bank $10. Stake $0.50: floor(0.50 / price) whole shares, at least one (so one share above 50c costs up to
  92c plus fee).
- Fill test: the signal must show on two consecutive ticks of the match at the same price or better; the
  entry is booked at the second tick's price. No depth check (the size is a few shares).
- Deciding sets are traded (SDT-007 amendment 2 barred them), tagged as their own phase.
- Cooldown: no re-entry in a match within 120 s of an exit there.
- One position per match. UTR and table tennis never traded. Stale state (over 180 s) never traded.
No combinations: a parlay of legs without a proven edge only adds variance and a second fee.

## Tags fixed at entry (from the bought side's view)
price paid; underdog (price <= 0.35); phase (set 1, set 2, set 3, tiebreak); games margin in the current set
(behind, level, ahead); lost the last two completed games (yes, no); serving (yes, no).

## Statistics
Per entry: CLV = US mid five minutes after entry, in the position's terms, minus price paid minus fee, per
dollar staked; and the settled return per dollar. Clustered by match. Contrasts H1-H4 are differences in
mean CLV between cells. Family: overall mean plus four contrasts = 5 tests, one-sided Holm.

## Bars
- Overall candidate: at least 100 entries in at least 40 matches, mean CLV > 0 with t >= 2 and settled mean > 0.
- A contrast counts only with at least 40 entries in at least 20 matches in each cell, Holm p < 0.05.
- Kill: mean CLV <= 0 at 100 entries.
- Under those counts: INCONCLUSIVE.

## Known weaknesses
All of SDT-007's. The fill test is weaker than a depth read. Tags overlap (an underdog is usually trailing),
so a contrast is not a cause. The dollar result of a $10 book is noise.

## Prior
Overall 0.05; any one contrast 0.03.
