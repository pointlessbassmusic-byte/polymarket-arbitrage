# SDT-031 Table tennis: does recent form measured against the price say more than the price?

Registered 2026-12-26, before any price of a match that started before 2026-10-23 was read and before the forward book
ran. User direction: find and paper trade new strategies.

## Where it comes from (development, not evidence)
Minute history of 2026-10-23 to 12-21, split at 11-22. Nine player features were each added to the last pre-start price
in a logistic fit (table tennis, 8,072 and 10,256 matches where both players had 5 or more earlier ones). Form against
price had coefficient +0.114 (t 2.1) and +0.113 (t 2.3) in the two months. In tennis it did not repeat (+0.62, +0.02).
Buying the side with the better form when the gap was 0.75 or more: about +1.1c a share at the ask after the fee in each month (n 702
and 819), about +4c if bought at the bid without a fee. Roughly 80 rows were looked at here, after about 230 before.

## Claim
The market is slow to move a player's price after a run of results better or worse than their prices implied.

## Rule
- Form of a player before a match: over their last 10 finished matches on Polymarket US, those with a usable pre-start
  price, the sum of (result - normalised mid at the scheduled start), divided by 5. Matches count from the moment they
  finished; both players need 5 earlier matches.
- Trade: gap in form of 0.75 or more; buy the player with the better form at the ask at the last book at or before the scheduled
  start; spread at most 5c, ask between 0.03 and 0.98; hold. Equal shares. Fee 0.0695 p (1-p).

## Arm 1, history (unread)
Table-tennis matches that started 2026-09-23 to 2026-10-22, features built inside that month. If the venue keeps no
prices that far back, the arm is void and only arm 2 counts.
- Alive: coefficient of the form gap given the price > 0 with one-sided p < 0.05, and mean return at the ask > 0.
- Kill: coefficient <= 0, or mean return at the ask <= -1c with n >= 300. Otherwise INCONCLUSIVE.
Shown: gap 0.50 and 1.00, the bid version (every order filled), by league.

## Arm 2, forward paper book (`harness/form_paper.py`), 10 shares a bet
Book read in the last 90 seconds before the scheduled start. Read once at 1,000 settled bets. Pass: mean > 0 with
t >= 2 and both date halves positive. Kill: mean <= 0. Stopped early only if arm 1 is a kill. A pass needs both arms.

## Known weaknesses
An effect of 1c with 47c of noise a bet needs thousands of bets; 1,000 can show only about 3c. The mid at the
scheduled start may already be in play. Same players daily, so bets are not independent. Rule 9: form against price is
also what a player who sometimes loses on purpose looks like.

## Prior
0.10.
