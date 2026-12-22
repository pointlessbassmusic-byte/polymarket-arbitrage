"""Judge one combo quote that a person has read off the screen. Research aid only: it places nothing.

  python3 harness/check_quote.py crypto btc eth 0.52 0.49 0.31            # both Up, leg prices, quoted combo price
  python3 harness/check_quote.py crypto btc eth 0.52 0.51 0.09 --mixed    # first Up, second Down (second price = Down price)
  python3 harness/check_quote.py nba fh_over+game_over 0.50 0.51 0.30
  python3 harness/check_quote.py nba fh_over+game_over 0.54 0.49 2.60x          # the app's payout: fee already inside
  python3 harness/check_quote.py crypto5m15m 0.50 0.50 2.90x                    # a coin's first 5 minutes + its 15 minutes
  shapes: fh_over+game_over, fh_under+game_over, fav_win+fav_tt_over, fav_win+dog_tt_over, game_over+fav_tt_under,
          fav_win+dog_covers, ml+total (independent),
          from fit samples only, hold-out unread or re-used (treat as rough): win+win_h2, win+win_h1,
          star_pts+team_win, star_pts+game_over, star_pts+team_tt_over
Leg prices are the price of each leg AS SELECTED. Enter the midpoint of bid and ask; entering the ask makes the
fair value about 1c too high per leg. --theta 0.11 is the app's first fee tier;
use 0.0695 for API orders. The margin is the calibration error measured on unseen dates (3 points crypto, 7 sports: CS-008 ran up to 5 points high by thirds and 8 on one shape).
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from copula import both
from fees import pmus_combo_taker
CRYPTO_R = {"btc-eth": 0.884, "btc-sol": 0.826, "btc-xrp": 0.756, "eth-sol": 0.847, "eth-xrp": 0.781, "sol-xrp": 0.809}  # CS-005, fit dates
# latent correlation solved from the CS-004 / CS-003 fit-sample frequencies (leg 1 freq, leg 2 freq, both)
NBA_FIT = {"fh_over+game_over": (0.473, 0.469, 0.363), "fh_under+game_over": (0.527, 0.469, 0.107),
           "fav_win+fav_tt_over": (0.695, 0.500, 0.450), "fav_win+dog_tt_over": (0.695, 0.477, 0.260),
           "game_over+fav_tt_under": (0.469, 0.500, 0.084), "fav_win+dog_covers": (0.695, 0.492, 0.187)}

ROUGH_R = {"win+win_h2": 0.62, "win+win_h1": 0.78, "star_pts+team_win": 0.31, "star_pts+game_over": 0.43,
           "star_pts+team_tt_over": 0.48}   # CS-010 and CS-007 fit samples
R_5M15M = 0.588                            # CS-014: first 5-minute window with its 15-minute window, both samples

def solve_r(f1, f2, j):
    lo, hi = -0.999, 0.999
    for _ in range(40):
        m = (lo + hi) / 2
        if both(f1, f2, m) < j: lo = m
        else: hi = m
    return (lo + hi) / 2

def main(a):
    theta = float(a[a.index("--theta") + 1]) if "--theta" in a else 0.11
    mixed = "--mixed" in a
    a = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or a[i - 1] != "--theta")]
    if a[0] == "crypto":
        c1, c2, p1, p2, q = a[1], a[2], float(a[3]), float(a[4]), a[5]
        key = f"{c1}-{c2}" if f"{c1}-{c2}" in CRYPTO_R else f"{c2}-{c1}"
        r = CRYPTO_R[key] * (-1 if mixed else 1); margin = 0.03
    elif a[0] == "crypto5m15m":
        p1, p2, q = float(a[1]), float(a[2]), a[3]; r = R_5M15M; margin = 0.03
    else:
        shape, p1, p2, q = a[1], float(a[2]), float(a[3]), a[4]; margin = 0.07
        r = 0.0 if shape == "ml+total" else ROUGH_R[shape] if shape in ROUGH_R else solve_r(*NBA_FIT[shape])
        if shape in ROUGH_R: margin = 0.10
    fair = both(p1, p2, r)
    if str(q).endswith("x"):                     # an app payout: the fee is inside it
        cost = 1 / float(q[:-1]); lo, hi = 0.0, cost
        for _ in range(50):
            m = (lo + hi) / 2
            if m + pmus_combo_taker(m, theta) < cost: lo = m
            else: hi = m
        q = lo; fee = cost - q
    else:
        q = float(q); fee = pmus_combo_taker(q, theta); cost = q + fee
    print(f"legs {p1:.3f} x {p2:.3f}: product {p1*p2:.3f}, smaller leg {min(p1,p2):.3f}, correlation used {r:+.2f}")
    print(f"fair value {fair:.3f}   quote {q:.3f} + taker fee {fee:.4f} = cost {cost:.3f}")
    edge = fair - cost
    if edge > margin: v = f"BUY side has {100*edge:.1f}c over cost, more than the {100*margin:.0f}c error margin: worth a minimum-size test"
    elif edge > 0: v = f"buy edge {100*edge:.1f}c is inside the {100*margin:.0f}c error margin: no trade"
    else: v = f"buyer overpays by {100*-edge:.1f}c: no trade for a buyer"
    print(v)

if __name__ == "__main__":
    main(sys.argv[1:])
