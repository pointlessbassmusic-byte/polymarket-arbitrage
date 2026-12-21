from experimental.sportsdaytrader.rec_tennis.__main__ import fair, mean_c, parse_score, slope, solve_d


def test_parse():
    assert parse_score("3-6, 1-1:15-30") == {"sets_a": 0, "sets_b": 1, "games_a": 1, "games_b": 1, "pts_a": 1, "pts_b": 2, "done": 11}
    assert parse_score("7-6(7-1), 2-1")["sets_a"] == 1
    assert parse_score("6-4, 6-6:5-3")["pts_a"] == 5
    assert parse_score("6-4, 3-2:40-A")["pts_b"] == 4
    assert parse_score("garbage") is None


def test_anchor_round_trip():
    st = parse_score("3-6, 1-1:15-30")
    d = solve_d(st, True, 0.20)
    assert abs(fair(d, st, True) - 0.20) < 1e-4
    assert fair(d, parse_score("3-6, 3-1"), True) > 0.20       # a break ahead raises the trailing player


def test_stats():
    s = slope([0.0, 0.01, 0.02, 0.03], [0.0, 0.005, 0.01, 0.015], ["a", "a", "b", "c"])
    assert abs(s["slope"] - 0.5) < 1e-6
    assert mean_c([0.01, 0.03], ["a", "b"])["mean"] == 0.02
