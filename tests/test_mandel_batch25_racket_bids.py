import random

import pytest

from mandel.experiments import batch25_racket_bids as b

T0 = 1_796_860_800


def _row(prices, px="1", slug="m", start=T0, day="2026-10-01"):
    p = [0.53, 0.47] + [0.50] * 18 + prices
    return {"slug": slug, "px": px, "t0": start, "tag": "tennis", "day": day, "q": [[start + 60 * i, a, round(1.01 - a, 4)] for i, a in enumerate(p)]}


def test_a_bid_fills_only_when_the_ask_comes_down_to_it():
    o = b.orders(_row([0.70, 0.70, 0.70, 0.69]), "tennis")["F1"]
    assert o["p"] == pytest.approx(0.69) and o["filled"] and o["r"] == pytest.approx(0.31)
    assert not b.orders(_row([0.70, 0.70, 0.71, 0.75]), "tennis")["F1"]["filled"]
    assert not b.orders(_row([0.70, 0.70] + [0.70] * 10 + [0.60]), "tennis")["F1"]["filled"]     # too late: cancelled


def test_the_minute_the_bid_is_placed_cannot_fill_it():
    assert not b.orders(_row([0.70, 0.66]), "tennis")["F1"]["filled"]


def test_only_favourite_cells_are_traded():
    assert set(b.orders(_row([0.70, 0.70, 0.60]), "tennis")) <= set(b.CELLS)


@pytest.mark.parametrize("edge,passed", [(0.0, []), (0.12, ["tennis F1"])])
def test_made_up_worlds(edge, passed):
    rng = random.Random(4)
    rows = [_row([0.70, 0.70, 0.69, 0.69], "1" if rng.random() < 0.67 + edge else "0", f"s{i}", T0 + 7200 * i, "2026-10-01" if i % 2 else "2026-12-01") for i in range(1200)]
    assert b.evaluate(rows)["passed"] == passed
