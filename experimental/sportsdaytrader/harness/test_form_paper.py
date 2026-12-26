import form_paper as P

T = "Ann vs. Bob"
B = {"t": 1, "bid": .50, "ask": .52, "B": {.50: 40}, "A": {.52: 6}, "v": 0, "n": 0}


def form(k):
    F = P.Form()
    for i in range(k):                                        # Ann wins at 40c, Bob loses at 60c, against others
        F.add(f"a{i}", i * 100, f"Ann vs. X{i}", 1.0, .40)
        F.add(f"b{i}", i * 100, f"Y{i} vs. Bob", 1.0, .40)
    return F


def test_gap_counts_ten_priced_matches_and_needs_five():
    assert form(4).gap(T, 1e6) is None
    assert abs(form(12).gap(T, 1e6) - 2 * 10 * .6 / 5) < 1e-9
    assert abs(form(12).gap("Bob vs. Ann", 1e6) + 2.4) < 1e-9


def test_unfinished_matches_do_not_count():
    assert form(12).of("ann", 460)[1] == 5                    # finished at 0..400, 60 s allowance


def test_bet_side_price_size():
    m = {"slug": "s", "lg": "x", "title": T, "start": 9}
    e = P.bet(m, B, .8)
    assert e["long"] and e["price"] == .52 and e["shares"] == 6
    e = P.bet(m, B, -.8)
    assert not e["long"] and e["price"] == .50 and e["shares"] == 10
    assert P.bet(m, B, .74) is None and P.bet(m, B, None) is None


def test_same_match_twice_counts_once():
    F = form(6)
    F.add("a0", 1, "Ann vs. X0", 1.0, .40)
    assert len(F.h["ann"]) == 6
