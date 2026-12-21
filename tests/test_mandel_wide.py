

def test_quoted_sides_price_the_takers_side_and_never_guess():
    from mandel.live import wide as W
    o = W.quoted_sides((1.00, 1.10), (0.40, 0.48), opening=True)
    assert o["credit_bid_side"] == 0.52 and o["quoted_width"] == 0.18 and o["quotes"]["feed"] == "indicative"
    c = W.quoted_sides((1.00, 1.10), (0.40, 0.48), opening=False)
    assert c["buyback_ask_side"] == 0.70
    for bad in ((None, (0.4, 0.5)), ((0, 1.1), (0.4, 0.5)), ((1.2, 1.1), (0.4, 0.5)), ((1.0, None), (0.4, 0.5))):
        assert W.quoted_sides(*bad, opening=True) == {"quotes": None, "quoted_width": None, "credit_bid_side": None}
    assert W._leg_quote({"X": {"latestQuote": {"bp": 1.0, "ap": 1.1}}}, "X") == (1.0, 1.1) and W._leg_quote({}, "X") is None
