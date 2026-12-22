"""Scenario, not a test: what a SELLER of a same-game combo would have made on the hold-out games, as a function of
how far above this desk's fair value the sale is made, unhedged and hedged with one leg bought at its ask.
Fair value: copula rule with the correlation solved on the fit dates, applied to each hold-out game's leg mids.
Seller pays the combo maker fee 0.03 p (1 - p); the hedge leg pays the single taker fee at the API coefficient."""
import math, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import cs004_score as S
from copula import both
from check_quote import NBA_FIT, solve_r
from fees import pmus_combo_maker, pmus_single_taker
SH = [("1 first-half Over + game Over", "fh_over+game_over", "first-half Over"), ("3 fav wins + fav team total Over", "fav_win+fav_tt_over", "favourite to win"),
      ("2 first-half Under + game Over", "fh_under+game_over", None), ("5 game Over + fav team total Under", "game_over+fav_tt_under", None)]
def stats(v):
    n = len(v); m = sum(v) / n; sd = math.sqrt(sum((x - m) ** 2 for x in v) / (n - 1)); return m, sd, m / (sd / math.sqrt(n)), min(v)
rows, _ = S.load("holdout")
print(f"Hold-out NBA games: {len(rows)}. All figures per $1 of combo payout sold.\n")
print("| shape | sold at | position | mean profit | swing (sd) | profit / swing | worst case | t |\n|---|---|---|---|---|---|---|---|")
for pair, key, hedge in SH:
    r = solve_r(*NBA_FIT[key])
    for mk in (0.0, 0.02, 0.04, 0.07):
        un, he = [], []
        for g in rows:
            y1, y2, a1, a2 = g["legs"][pair]; m1, m2 = a1 - 0.01, a2 - 0.01      # asks less a cent: the mids, near enough
            price = min(0.99, both(m1, m2, r) + mk); y = float(y1 and y2)
            p_un = price - pmus_combo_maker(price) - y; un.append(p_un)
            if hedge: he.append(p_un + float(y1) - a1 - pmus_single_taker(a1))  # buy leg 1 at its ask
        for nm, v in (("unhedged", un), (f"hedged: also buy {hedge}", he)):
            if v:
                m, sd, t, w = stats(v); print(f"| {pair} | fair value + {100*mk:.0f} cents | {nm} | {m:+.3f} | {sd:.3f} | {m/sd:+.2f} | {w:+.2f} | {t:+.1f} |")
