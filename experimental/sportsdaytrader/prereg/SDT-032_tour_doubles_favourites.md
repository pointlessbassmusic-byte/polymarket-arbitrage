# SDT-032 Tour doubles: is the favourite underpriced?

Registered 2026-12-26, before any price of a tour doubles match that started before 2026-10-23 was read (902 listed,
counted only). User direction, relayed by Mandel: new tennis and table-tennis strategies. Question 3 of three.

## The other two questions, closed in development (2026-10-23 to 12-21, 30 rows in all)
Judged against the limit Mandel set beforehand: stop if the lean over the mid is under about 2c.
- Same-day rematch, table tennis: winner of the first meeting -2.0c in the first month, +4.3c in the second, +0.7c in
  both (n 676, t 0.4). No direction to fix. Stopped.
- Load, table tennis: two or more matches more than the opponent today +1.6c (n 806, t 0.9); 30 minutes or more less
  rest +1.5c (n 6,378, t 2.6, both months positive) but -0.8c at the ask net of the fee. Under the limit. Stopped.

## Where this one comes from (development, not evidence)
atpdb and wtadb, price two minutes before the start, voids at what they paid: favourites at 0.50 to 0.97 won 3.1c
more than the mid said (n 985, t 2.2; +2.9c and +3.4c in the two months); at the ask net of the fee +1.1c (+0.9c, +1.4c).
Smaller doubles (ITF) lean the same way, +1.8c (n 420), and lose at the ask. Singles +0.2c (n 15,621).

## Claim
Doubles draw few informed bettors and the price stays too close to even, so favourites return more than ask plus fee.

## Rule and data
Every atpdb and wtadb winner market on Polymarket US that started before 2026-10-23 and has minute prices. Buy the
side with the higher ask at the last row two minutes or more before the scheduled start; ask 0.50 to 0.97, spread at
most 5c; hold; equal shares; fee 0.0695 p (1-p); voids and retirements at what the venue paid. One judged cell.

## Bars
- Pass: mean at the ask net of the fee > 0 with t >= 2.
- Alive: that mean > 0 and the lean over the mid > 0 with one-sided p < 0.05. Then a forward paper book is registered
  by an amendment, read once at 600 settled bets.
- Kill: mean at the ask <= 0. Anything else, or n under 300: INCONCLUSIVE.
Shown, not judged: every order filled at the bid; by tour; by price band; by month.

## Known weaknesses
One bet has about 44c of noise, so 800 matches resolve about 3c: a true +1c cannot pass here, only stay alive. The bands
are not to be mined: 0.70 to 0.80 looked best (+6.0c, n 210) and is not a rule. Scheduled doubles starts often slip.

## Prior
0.12.
