import random

import pytest

from mandel.experiments import batch22_rackets as b

T0 = 1_796_860_800


def _moved(p):
    """The first minutes swing 6c, so the match counts as under way."""
    return [0.53, 0.47] + p[2:]


def _row(prices, px="1", tag="tennis", start=T0, pre=(0.5, 0.51), slug="m", day="2026-10-01", moved=True):
    """prices: long-side asks, one a minute from the start; the short ask leaves a one-cent spread."""
    q = [[start - 120, *pre]] + [[start + 60 * i, p, round(1.01 - p, 4)] for i, p in enumerate(_moved(prices) if moved else prices)]
    return {"slug": slug, "px": px, "t0": start, "q": q, "tag": tag, "day": day}


def test_bought_at_the_next_minutes_ask_with_the_fee():
    path = [0.50] * 20 + [0.70, 0.66] + [0.66] * 5
    e = b.entries(_row(path), "tennis")["F1"]
    assert e["p"] == 0.66 and e["r"] == pytest.approx(1 - 0.66 - 0.0695 * 0.66 * 0.34)      # seen at 0.70, paid 0.66
    assert b.entries(_row(path, px="0"), "tennis")["F1"]["r"] < 0


def test_nothing_is_bought_before_the_wait_or_on_a_wide_or_missing_next_minute():
    assert "F1" not in b.entries(_row([0.70] * 10 + [0.50] * 15), "tennis")
    r = _row([0.50] * 20 + [0.70, 0.70])
    r["q"][-1][2] = 0.40                                                                      # next minute 10c wide
    assert "F1" not in b.entries(r, "tennis")
    r = _row([0.50] * 20 + [0.70])
    assert "F1" not in b.entries(r, "tennis")


def test_dip_high_and_bounce_cells():
    s = lambda ask, mid, hi, lo, pre=None: b.signals(ask, mid, hi, lo, pre)
    assert "D3" in s(0.70, 0.695, 0.735, 0.69) and "D6" not in s(0.70, 0.695, 0.735, 0.69)
    assert "D6" in s(0.70, 0.695, 0.775, 0.69) and "H" not in s(0.70, 0.695, 0.775, 0.69)
    assert "H" in s(0.70, 0.695, 0.70, 0.60)
    assert "UL" in s(0.30, 0.295, 0.40, 0.29) and "UB" in s(0.30, 0.295, 0.40, 0.25)
    assert "PF" in s(0.35, 0.345, 0.35, 0.34, 0.70) and "PD" in s(0.65, 0.645, 0.65, 0.64, 0.30)
    assert not {"PF", "PD"} & set(s(0.35, 0.345, 0.35, 0.34, None))


def test_the_short_side_is_read_as_its_own_side_and_voids_are_dropped():
    path = [0.50] * 20 + [0.31, 0.31, 0.31]                                                   # the short side is at 0.70
    e = b.entries(_row(path, px="0"), "tennis")
    assert e["F1"]["win"] == 1.0 and e["F1"]["p"] == pytest.approx(0.70) and e["U2"]["win"] == 0.0
    assert b.entries(_row(path, px="0.5"), "tennis") == {}


def _world(edge, n=1400, seed=3):
    rng, rows = random.Random(seed), []
    for i in range(n):
        p = 0.65
        win = rng.random() < 0.645 + edge
        rows.append(_row([0.5] * 20 + [p] * 3, px="1" if win else "0", start=T0 + 3600 * i, slug=f"s{i}", day="2026-10-01" if i % 2 else "2026-12-01"))
    return rows


def test_fair_prices_select_nothing_and_an_edge_is_found_then_confirmed():
    r = b.evaluate(_world(0.0))
    assert r["selected"] == [] and r["second"] == {} and r["passed"] == []
    r = b.evaluate(_world(0.12))
    assert "tennis F1" in r["passed"] and r["second"]["tennis F1"]["holm_p"] < 0.05


def test_a_match_listed_twice_counts_once():
    w = _world(0.0, 10)
    assert b.evaluate(w + w)["matches"] == 10


def test_a_price_that_has_not_moved_since_the_scheduled_start_is_not_in_play():
    assert b.entries(_row([0.70] * 30, moved=False), "tennis") == {}


def test_a_wide_minute_sets_no_high():
    r = _row([0.5] * 5 + [0.70] * 14 + [0.70] * 6)
    r["q"][16][2] = 0.10                                               # long mid jumps to 0.80 on a 20c-wide book
    r["q"][16][1] = 0.70
    assert "D6" not in b.entries(r, "tennis") and "D3" not in b.entries(r, "tennis")


def test_the_harder_clustering_decides():
    v = [dict(r=(1 if i // 24 % 2 else -1) * 0.1 + 0.01, r_app=0, p=0.5, win=1, hour=i, day=i // 24) for i in range(480)]
    hourly = [dict(x, day=x["hour"]) for x in v]
    assert b.stat(v)["se_c"] > 3 * b.stat(hourly)["se_c"]
