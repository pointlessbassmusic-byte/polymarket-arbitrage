

def test_quoted_sides_price_the_takers_side_and_never_guess():
    from mandel.live import wide as W
    o = W.quoted_sides((1.00, 1.10), (0.40, 0.48), opening=True)
    assert o["credit_bid_side"] == 0.52 and o["quoted_width"] == 0.18 and o["quotes"]["feed"] == "indicative"
    c = W.quoted_sides((1.00, 1.10), (0.40, 0.48), opening=False)
    assert c["buyback_ask_side"] == 0.70
    for bad in ((None, (0.4, 0.5)), ((0, 1.1), (0.4, 0.5)), ((1.2, 1.1), (0.4, 0.5)), ((1.0, None), (0.4, 0.5))):
        assert W.quoted_sides(*bad, opening=True) == {"quotes": None, "quoted_width": None, "credit_bid_side": None}
    assert W._leg_quote({"X": {"latestQuote": {"bp": 1.0, "ap": 1.1}}}, "X") == (1.0, 1.1) and W._leg_quote({}, "X") is None


def test_closing_limit_moves_toward_the_quoted_cost_as_expiry_nears():
    from datetime import date

    from mandel.live import sleeves as S
    exp = date(2026, 12, 18)
    assert S.closing_limit(date(2026, 11, 27), exp, 1.00, 1.40, 5.0) == (1.00, "mid")                    # 21 days out
    lim, how = S.closing_limit(date(2026, 12, 9), exp, 1.00, 1.40, 5.0)                                   # 9 days
    assert lim == 1.20 and how.startswith("halfway")
    lim, how = S.closing_limit(date(2026, 12, 15), exp, 1.88, 2.30, 5.0)                                  # expiry week
    assert lim == 2.30 and how.startswith("quoted cost")
    lim, how = S.closing_limit(date(2026, 12, 18), exp, 4.88, 5.22, 5.0)                                  # the GLD case
    assert lim == 5.0 and "capped at the width" in how
    assert S.closing_limit(date(2026, 12, 15), exp, 1.88, None, 5.0)[0] == 1.88                           # no two-sided quote
    assert S.closing_limit(date(2026, 12, 15), exp, None, 2.0, 5.0) == (None, "no quote")
    assert S.closing_limit(date(2026, 12, 15), exp, -0.05, -0.02, 5.0)[0] == 0.0                          # never a negative debit
    assert S.occ_strike("GLD261218P00340000") == 340.0
