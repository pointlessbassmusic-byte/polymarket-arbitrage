import random

import pytest

from mandel.experiments import batch23_tennis_traits as b

DAY = 86400
T0 = 1_790_000_000 - 1_790_000_000 % DAY


def _res(slug, day, a, c, score, px):
    from datetime import datetime, timezone
    return {"slug": slug, "start": datetime.fromtimestamp(T0 + day * DAY, timezone.utc).isoformat(), "period": "FT", "score": score, "px": px,
            "long": {"id": a, "ranking": "10"}, "short": {"id": c, "ranking": "20"}}


def test_scores_with_tiebreaks_and_short_deciders():
    assert b.sets("6-7(3-7), 7-5, 10-6") == [(6, 7, True), (7, 5, False), (10, 6, False)]


def test_traits_use_only_matches_a_day_old_and_read_both_sides():
    H = b.history([_res("m1", 0, "A", "B", "3-6, 7-6(7-2), 6-4", "1"), _res("m2", 9.5, "A", "C", "0-6, 0-6", "0")])
    a, c = b.traits(H, "A", T0 + 10 * DAY), b.traits(H, "B", T0 + 10 * DAY)
    assert a["n"] == 1 and a["comeback"] == pytest.approx(2.25 / 6)              # the match half a day old is not seen
    assert a["tight"] == pytest.approx(4 / 6) and c["tight"] == pytest.approx(2 / 6)
    assert c["set_one"] == pytest.approx(3 / 5) and a["rec"]["B"] == [1] and c["rec"]["A"] == [-1]


def test_features_change_sign_when_the_sides_are_swapped():
    H = b.history([_res("m1", 0, "A", "B", "3-6, 7-6(7-2), 6-4", "1"), _res("m2", 1, "A", "C", "6-1, 6-1", "1"), _res("m3", 2, "C", "B", "6-1, 6-1", "1")])
    a, c = b.traits(H, "A", T0 + 10 * DAY), b.traits(H, "B", T0 + 10 * DAY)
    x, y = b.features(a, c, ("A", "B"), 0.6, 0.4, 0.45), b.features(c, a, ("B", "A"), 0.4, 0.6, 0.55)
    assert x == pytest.approx([-v for v in y]) and x[6] > 0 and x[5] > 0 and x[4] > 0


def _world(edge, n=1600, seed=5):
    rng, P, R = random.Random(seed), [], []
    for i in range(n):
        day = 40 + i % 60
        good = i % 2
        R += [_res(f"h{i}-{k}", 1 + k, f"L{i}", f"x{i}{k}", "6-1, 6-1" if good else "1-6, 1-6", "1" if good else "0") for k in range(4)]
        t0 = T0 + day * DAY + 60 * (i % 600)
        win = rng.random() < 0.5 + (edge if good else -edge)
        q = [[t0 + 60 * m, 0.56 if m == 5 else 0.505, 0.45 if m == 5 else 0.505] for m in range(-3, 95)]
        P.append({"slug": f"p{i}", "tag": "tennis", "t0": t0, "px": "1" if win else "0", "q": q, "day": "2026-10-01" if i % 4 < 2 else "2026-12-01"})
        R.append(_res(f"p{i}", day, f"L{i}", f"S{i}", "6-1, 6-1" if win else "1-6, 1-6", "1" if win else "0"))
    return P, R


def test_a_trait_the_price_ignores_is_found_and_paid():
    r = b.run(b.points(*_world(0.2)))
    assert b.verdict(r)[0] == "supported" and r["trades"]["mean_c"] > 10
    assert r["log_loss_gain_over_slope"] > 0


def test_a_gain_that_is_only_the_slope_of_the_price_is_no_pass():
    r = dict(b.run(b.points(*_world(0.2))), log_loss_gain_over_slope=-0.001)
    assert b.verdict(r)[0] == "not_supported"


def test_a_price_that_holds_everything_gives_no_pass():
    assert b.verdict(b.run(b.points(*_world(0.0))))[0] != "supported"


def test_a_match_still_waiting_for_a_court_is_skipped():
    P, R = _world(0.0, 4)
    for p in P:
        p["q"] = [[t, 0.505, 0.505] for t, _, _ in p["q"]]
    assert b.points(P, R) == []
