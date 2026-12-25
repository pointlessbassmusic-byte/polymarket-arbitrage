import math

import numpy as np

from mandel.data import night_boats as NB
from mandel.experiments import batch34_night_legs as B
from tests.test_mandel_night_marks import AT, q


def test_the_five_legs_add_up_to_the_night_with_the_dividend_in_the_dark_leg():
    mk = lambda m, **k: {"m": m, "spread": 2.0, "age": 1.0, **k}
    m = {"d": "2026-03-04", "p": "2026-03-03", "1955": mk(3.0), "0415": mk(-5.0), "0800": mk(1.0), "0925": mk(4.0)}
    qr = {"open_mid_bp": 2.0, "open_spread_bp": 1.0, "open_lag_s": 0.1}
    close, opens = {"2026-03-03": 100.0, "2026-03-04": 101.0}, {"2026-03-04": 100.1}
    adj = {"2026-03-03": 99.0, "2026-03-04": 101.0}
    v = B.night_legs(m, qr, close, opens, adj)
    div = 1e4 * math.log(100 / 99)
    assert np.allclose(v, [3, -8 + div, 6, 3, 1e4 * math.log(1.001) + 2 - 4])
    assert np.allclose(B.night_legs(m, qr, close, opens, close), [3, -8, 6, 3, 1e4 * math.log(1.001) - 2])
    for bad in ({"0800": None}, {"0415": mk(1, spread=26)}, {"1955": mk(1, age=121)}):
        assert B.night_legs({**m, **bad}, qr, close, opens, adj) is None
    assert B.night_legs(m, {**qr, "open_mid_bp": None}, close, opens, adj) is None


def test_matched_uses_two_allowed_weeks_each_side():
    v = {f"2026-06-{d:02d}": float(d) for d in (1, 8, 15, 22, 29)} | {"2026-07-06": 100.0}
    assert B.matched(v, "2026-06-15", lambda s: True) == 0
    assert B.matched(v, "2026-06-15", lambda s: s != "2026-06-22") == 15 - (1 + 8 + 29 + 100) / 4
    assert B.matched(v, "2026-06-08", lambda s: True) is None


def test_the_night_table_keeps_a_missing_quote_as_a_miss():
    get = lambda **p: {"quotes": {} if p["symbols"] == "SLV" else {p["symbols"]: [q(1, 99.99, 100.01) | {"bs": 90, "as": 300}]}}
    rows = NB.night(lambda **p: get(**p), "2026-12-15")
    assert len(rows) == 50 and {r["mark"] for r in rows} == {m for m, _ in NB.MARKS}
    assert all(r["half_bp"] is None for r in rows if r["s"] == "SLV")
    assert NB.cell([q(1, 99.99, 100.01) | {"bs": 90, "as": 300}], AT) == {"half_bp": 1.0, "size": 90}


def test_the_quarter_contrast_averages_coins_and_finds_a_planted_gap():
    rng = np.random.default_rng(1)
    calls = [(t, int(rng.random() < (0.6 if t % 900 == 0 else 0.5))) for t in range(0, 86400 * 60, 300) for _ in range(2)]
    a, b = B.contrast(calls, 0), B.contrast(calls, 300)
    assert a["n"] == 60 * 288 and 8 < a["diff_pts"] < 12 and a["t"] > 5 and b["diff_pts"] < 0
