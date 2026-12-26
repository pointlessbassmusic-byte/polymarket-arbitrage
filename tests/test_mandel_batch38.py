"""Batch 38: the new tennis and table tennis rules on made-up matches."""
from mandel.experiments import batch38_racket_new as B

T0 = 1_790_000_000 // 3600 * 3600
D = 86400


def row(q, px="1", slug="aec-itfme-a-b", tag="tennis"):
    return {"slug": slug, "t0": T0, "px": px, "tag": tag, "day": "2026-10-01", "q": q}


def h(days, league="itfme", n=2):
    return (T0 - days * D, league, n)


def test_the_tired_player_is_opposed_and_a_match_under_four_hours_old_is_not_used():
    assert B.pick("tired", [h(1, n=3)], [h(1)], "itfme", T0) == 1
    assert B.pick("tired", [h(1)], [h(1, n=3)], "itfme", T0) == 0
    assert B.pick("tired", [h(1, n=3)], [h(1, n=3)], "itfme", T0) is None
    assert B.pick("tired", [h(5), h(0.1, n=3)], [h(1)], "itfme", T0) is None


def test_class_drop_needs_three_higher_matches_against_none():
    up = [h(k, "atp") for k in (30, 20, 10)]
    assert B.pick("class", up, [h(3)], "itfme", T0) == 0
    assert B.pick("class", up[:2], [h(3)], "itfme", T0) is None
    assert B.pick("class", up, [h(9, "atp"), h(3)], "itfme", T0) is None
    assert B.pick("class", up, [h(3)], "atp", T0) is None


def test_layoff_takes_the_active_player():
    assert B.pick("layoff", [h(40)], [h(5)], "itfme", T0) == 1
    assert B.pick("layoff", [h(5)], [h(40)], "itfme", T0) == 0
    assert B.pick("layoff", [h(15)], [h(40)], "itfme", T0) is None
    assert B.pick("layoff", [], [h(5)], "itfme", T0) is None


def test_the_last_quote_stops_two_minutes_before_the_start():
    assert B.last_quote(row([[T0 - 120, .5, .52], [T0 - 60, .9, .12]])) == (.5, .52)
    assert B.last_quote(row([[T0 - 120, .5, .6]])) is None


def test_both_sides_filled_locks_the_gap_and_one_side_carries_the_result():
    q = [[T0 - 1200, .55, .55], [T0 - 900, .48, .60], [T0 - 600, .60, .48]]
    a = B.pair_bets([row(q)], "tennis")[0]
    assert a["legs"] == 2 and abs(a["r"] - 0.04) < 1e-9
    b = B.pair_bets([row(q[:2], px="0")], "tennis")[0]
    assert b["legs"] == 1 and abs(b["r"] + 0.48) < 1e-9
    late = q[:1] + [[T0 - 60, .40, .62]]
    assert B.pair_bets([row(late)], "tennis")[0]["legs"] == 0


def test_voids_count_at_what_they_paid_and_the_bar_needs_both_periods():
    assert B.paid("0.5") == 0.5 and B.paid(None) is None
    v = [dict(p=.5, win=1, hour=i, day=i // 5, date="2026-10-01" if i % 2 else "2026-12-01", r=.05 + .01 * (i % 3), r_app=0) for i in range(200)]
    assert B.judge(v)[0] == "supported"
    assert B.judge([{**x, "r": x["r"] if x["date"] < B.SPLIT else -.01} for x in v])[0] == "inconclusive"
    assert B.judge([{**x, "r": -x["r"]} for x in v])[0] == "not_supported"
    assert B.judge(v[:100])[0] == "inconclusive"


def test_one_player_on_three_tours_is_one_history():
    def m(slug, a, b, i, day):
        return {"slug": slug, "period": "FT", "start": f"2026-09-{day:02d}T10:00:00Z", "score": "6-4, 6-4", "long": {"id": i, "name": a}, "short": {"id": i + 1, "name": b}}
    H = B.history([m("aec-atp-x", "Joao Pérez Silva", "A B", 1, 3), m("aec-itfme-y", "Joao Perez Silva", "C D", 50, 2), m("aec-utr-z", "Perez Silva, Joao", "E, F", 90, 1)])
    assert [x[1] for x in H[B.key("Joao Perez Silva")]] == ["utr", "itfme", "atp"]
