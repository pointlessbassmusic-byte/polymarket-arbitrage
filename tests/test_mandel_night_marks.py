import math
from datetime import datetime, timedelta

from mandel.data import night_marks as N

AT = datetime(2026, 12, 15, 4, 15, tzinfo=N.ET)
q = lambda s, b, a: {"t": N._iso(AT + timedelta(seconds=s)), "bp": b, "ap": a}


def test_a_mark_takes_the_nearest_valid_quote_on_its_own_side():
    qs = [q(-3, 99, 101), q(-1, 100, 100), q(2, 0, 101), q(4, 100, 102), q(9, 103, 104)]
    assert N.reduce(N.pick(qs, AT, "before"), AT, 100.0) == {"m": 0.0, "spread": 200.0, "age": 3.0}
    r = N.reduce(N.pick(qs, AT, "after"), AT, 100.0)
    assert r["age"] == 4 and abs(r["m"] - 1e4 * math.log(1.01)) < 1e-3
    assert N.reduce(N.pick([], AT, "after"), AT, 100.0) is None


def test_a_fund_with_nothing_in_the_short_window_is_asked_for_again():
    asked = []

    class R(N.Reader):
        def __init__(self): pass

        def get(self, **p):
            asked.append(p)
            return {"quotes": {s: [q(1, 99, 101)] for s in p["symbols"].split(",") if s != "SLV" or "," not in p["symbols"]}}
    got = R().mark(AT, "after", 20)
    assert all(got.values()) and [p["symbols"] for p in asked][1:] == ["SLV"]
    rows = N.session(R(), "2026-12-14", "2026-12-15", {s: {"2026-12-14": 100.0} for s in N.FUNDS if s != "SIL"} | {"SIL": {}})
    assert len(rows) == 6 and rows[0]["p"] == "2026-12-14" and rows[0]["0415"]["m"] == 0.0
