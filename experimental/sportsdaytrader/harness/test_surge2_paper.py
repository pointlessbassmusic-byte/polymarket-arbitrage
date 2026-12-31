import surge2_paper as S
import surge_paper as S1
from test_surge_paper import H, row


def go(rows):
    w = S1.classify(200, H)                                                    # longshot is the long side, 12c, target 18c
    return w, [e for r in rows if (e := S.step(w, r))]


def test_first_surge_is_not_bet_and_a_dip_short_of_the_first_price_does_not_rearm():
    w, E = go([row(300, .20, .22), row(365, .25, .26), row(400, .14, .16), row(410, .2, .22), row(475, .2, .22)])
    assert not E and w["n"] == 1


def test_second_and_third_surges_are_bet_a_minute_later():
    w, E = go([row(300, .20, .22), row(330, .12, .14), row(400, .19, .20), row(430, .3, .31), row(462, .25, .26),
               row(500, .10, .12), row(520, .18, .20), row(585, .22, .24)])
    assert [(e["surge"], e["side"], e["price"], e["t"]) for e in E] == [(2, "short", .75, 462), (3, "short", .78, 585)]


def test_thin_book_skips_that_surge_but_not_the_next():
    w, E = go([row(300, .20, .22), row(330, .12, .14), row(400, .19, .20), row(462, .25, .26, bsz=9), row(500, .10, .12), row(520, .18, .20), row(585, .22, .24)])
    assert [e["surge"] for e in E] == [3]
