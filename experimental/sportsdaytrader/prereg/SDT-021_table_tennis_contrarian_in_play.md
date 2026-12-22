# SDT-021 Table tennis in play: follow the move that makes no sense ("contrarian")

Registered 2026-12-22, before the rule below has been computed on any data. User's strategy: with match
fixing in mind, find where the "illogical" bet ends up right. Paper here; the user has asked for $5 live on
it through the desk's trading bot, which is their decision and not evidence.

## What I had seen
SDT-018's trades and its flag count: 18 matches with a 15c move and no score change. Its underdog trades did
better inside flagged matches (+$4.23 in all, +$1.71 unflagged), which leans against this claim: those trades
fade the market. No flagged move has been traced to its result.

## Claim
When the price moves sharply while the score has not changed, and moves away from what the score implies,
someone knows something. The side the money moved toward wins more often than the price after the move says.

## Rule (fixed)
- Data: the SDT-018 recorder's 15 s ticks (score, bid, ask, model value f).
- Jump: two consecutive ticks no more than 40 s apart, same score, both with spreads of 5c or less, mid moved
  by J or more, and the new mid is further from f than the old one and at least 0.10 from f.
- Entry: the side the price moved toward, at its ask on the first tick 30 s or more after the jump (public
  quotes are cached for 30 s), within 120 s, spread 3c or less, ask between 0.08 and 0.92. Otherwise missed.
- One entry a match, the first jump only. Stake $0.50, floor(0.50 / ask) shares, at least one.
- Hold to settlement (the claim is about who wins). Fee 0.11 x p x (1 - p).
- Settlement from the resolved market's long side, 1 or 0 only.

## Cells
J >= 0.10, J >= 0.15 (primary). Control: the same jump size and no score change, but moving toward f.
A delayed score explains many jumps: if the first later score change goes to the moved-toward side within
45 s, the entry is tagged "late score". Reported with and without; the primary keeps all, since the tag is
not known at entry.

## Plain inverse
As registered in SDT-020: the opposite of every SDT-018 trade. Shown beside this one, not counted here.

## Statistics and bars
Mean return per share and per dollar, one observation a match. Family 2, one-sided Holm.
- Ticks recorded before this registration are a first look only. The verdict uses matches after it.
- Pass (an integrity warning first): primary has 100 matches after registration, mean > 0, t >= 2, both date
  halves positive, two leagues with 30 or more each, and beats the control.
- Kill: mean <= 0 at 100 matches. Otherwise INCONCLUSIVE.

## Weaknesses
Most jumps are probably the score feed running late, in which case the price is already right and the trade
loses the spread and fee. 15 s ticks on a 30 s cache blur the timing.

## Prior
0.04.
