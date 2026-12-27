from hist_score import fee
from rematch_score import bets, rematches


def m(slug, t, a, b, w, fin=None):
    return {"slug": slug, "t": t, "fin": fin or t + 1500, "p": (a, b), "w": w, "lg": "x"}


T = 1_000_000


def test_loser_of_the_earlier_meeting_whatever_the_name_order():
    R = [m("1", T, "a", "b", 1.0), m("2", T + 9000, "b", "a", 1.0)]
    assert [(r["slug"], j) for r, j in rematches(R)] == [("2", 0)]


def test_unfinished_old_and_void_meetings_do_not_count():
    assert not list(rematches([m("1", T, "a", "b", 1.0, T + 8950), m("2", T + 9000, "b", "a", 1.0)]))
    assert not list(rematches([m("1", T, "a", "b", 1.0), m("2", T + 90000, "b", "a", 1.0)]))
    assert not list(rematches([m("1", T, "a", "b", .5), m("2", T + 9000, "b", "a", 1.0)]))


def test_price_side_fee_and_no_later_price():
    R = [m("1", T, "a", "b", 1.0), m("2", T + 9000, "a", "b", 0.0)]
    P = {"2": [[T + 8000, .45, .57], [T + 8990, .9, .12]]}
    b = {x["who"]: x for x in bets(R, P)}
    assert b["loser"]["fav"] and abs(b["loser"]["net"] - (1 - .57 - fee(.57))) < 1e-9
    assert not b["winner"]["fav"] and abs(b["winner"]["net"] + .45 + fee(.45)) < 1e-9
