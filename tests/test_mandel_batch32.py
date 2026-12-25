from mandel.experiments import batch32_updown_horizons as b


def test_nested_reads_the_quarter_hour_after_a_run_and_nothing_before_it():
    v, x = {0: 100}, 100
    for i in range(1, 13):                       # four quarter hours: three up, then down, up, up
        x += 1 if i <= 9 or i > 10 else -5
        v[300 * i] = x
    out = b.nested(v, v, 0, 3600)
    assert len(out) == 1
    t, w, agree = out[0]
    assert t == 2700 and agree and w == {"first": 1, "second": 0, "third": 0, "full": 1}


def test_a_missing_boundary_ends_the_run_and_a_tie_is_up():
    v = {300 * i: 100 for i in range(16)}        # all ties: every window Up
    assert [t for t, *_ in b.nested(v, v, 0, 4500)] == [2700, 3600]
    assert b.nested(v, v, 0, 4500)[0][1]["first"] == 0
    del v[1800]
    assert b.nested(v, v, 0, 4500) == []


def test_samples_end_where_the_registration_says():
    assert (b.HI - b.LO) % 86400 == 0 and b.LO < b.Y24 < b.Y26 < b.HI
    assert len(b.NEED) == 48 + 60
