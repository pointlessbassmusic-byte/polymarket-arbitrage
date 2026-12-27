from explore_tired import games
from tired_score import orders


def m(t, a, b, g, h=None, w=1.0, fin=None):
    return {"t": t, "fin": fin or t + 5400, "p": (a, b), "w": w, "g": (g, 2), "h": h, "q": None}


def test_games_counts_a_match_tiebreak_as_half():
    assert games("6-4, 4-6, 10-8") == (29, 3)


def test_fresher_side_price_and_fill():
    T = 1_000_000
    prev = [m(T - 86400, "a", "x", 30), m(T - 86400, "b", "y", 16)]
    h = [[T - 7000, .62, .41], [T - 3000, .66, .38], [T - 60, .9, .2]]
    o = {x["who"]: x for x in orders(prev + [m(T, "a", "b", 20, h, w=0.0)])}
    f = o["fresher"]                                     # b, whose bid is 1 - 0.62
    assert abs(f["px"] - .38) < 1e-9 and f["touch"] and not f["through"] and abs(f["pnl"] - .62) < 1e-9
    assert not o["tired"]["touch"]


def test_start_stamped_after_play_is_left_out():
    T = 1_000_000
    prev = [m(T - 86400, "a", "x", 30), m(T - 86400, "b", "y", 16)]
    assert not list(orders(prev + [m(T, "a", "b", 20, [[T - 7000, .62, .41]], fin=T - 100)]))
