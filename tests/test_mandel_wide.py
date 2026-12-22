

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
    assert lim == 5.0 and how.startswith("quoted cost") and "capped at the width" in how
    assert S.closing_limit(date(2026, 12, 15), exp, 1.88, None, 5.0)[0] == 1.88                           # no two-sided quote
    # no price, no order: the label starts with 'none' (the four prefixes are what the tracker splits its reads on)
    assert S.closing_limit(date(2026, 12, 15), exp, None, 2.0, 5.0) == (None, "none: no quote")
    assert S.closing_limit(date(2026, 12, 15), exp, -0.05, -0.02, 5.0)[0] == 0.0                          # never a negative debit
    assert S.occ_strike("GLD261218P00340000") == 340.0


def test_the_closing_order_reads_the_columns_that_were_once_record_only():
    """wide.quoted_sides was added on 2026-12-21 as record-only columns. Since 2026-12-22 the closing order is priced
    from the same legs, through the one quote test in sleeves, so a change to that test is a change to an order."""
    from datetime import date

    from mandel.live import sleeves as S
    from mandel.live import wide as W
    assert W.quoted_sides is not S.quoted_sides                    # wide keeps its own name importable
    legs = ((0.30, 0.40), (0.10, 0.20))
    cols = W.quoted_sides(*legs, opening=False)
    priced = S.closing_columns(date(2026, 12, 14), date(2026, 12, 18), *legs, 5.0)
    assert priced["closing_limit"] == priced["quoted_cost"] == cols["buyback_ask_side"] == 0.30
    for bad in (((0.0, 0.40), (0.10, 0.20)), ((0.30, 0.40), (0.10, 0.0)), ((0.45, 0.40), (0.10, 0.20)), ((0.30, 0.40), None)):
        assert W.quoted_sides(*bad, opening=False)["buyback_ask_side"] is None
        assert S.closing_columns(date(2026, 12, 14), date(2026, 12, 18), *bad, 5.0)["closing_limit"] is None
    assert "change no order" not in (W.quoted_sides.__doc__ or "") and "change no order" not in (W.__doc__ or "")
    assert "a day limit at the mid and" not in (W.__doc__ or "")
