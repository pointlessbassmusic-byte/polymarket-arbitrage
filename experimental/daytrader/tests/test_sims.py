import numpy as np
from experimental.daytrader.program3 import sim, sim_from, sec_bp
from experimental.daytrader.program4 import event_sessions

B = lambda rows: np.array(rows, dtype=float)  # (minute, o, h, l, c)


def test_never_triggered():
    assert sim(1, 10.0, 1.0, B([(0, 9.5, 9.9, 9.4, 9.8)]), 9.8) is None


def test_long_runs_to_close():
    e, x, stopped, m, i = sim(1, 10.0, 1.0, B([(5, 9.9, 10.05, 9.95, 10.04), (6, 10.04, 10.5, 10.0, 10.4)]), 10.6)
    assert abs(e - 10.01) < 1e-9 and x == 10.6 and not stopped and m == 5 and i == 0


def test_long_stopped_next_bar_with_tick():
    e, x, stopped, *_ = sim(1, 10.0, 1.0, B([(5, 9.9, 10.05, 9.95, 10.0), (6, 10.0, 10.0, 9.8, 9.85)]), 11)
    assert stopped and abs(x - (10.01 - 0.1 - 0.01)) < 1e-9


def test_entry_bar_touching_stop_counts_as_stopped():
    e, x, stopped, *_ = sim(1, 10.0, 1.0, B([(5, 9.95, 10.05, 9.85, 10.0)]), 11)
    assert stopped


def test_gap_through_entry_and_stop():
    e, x, stopped, *_ = sim(1, 10.0, 1.0, B([(5, 10.2, 10.3, 10.15, 10.25), (6, 9.9, 9.95, 9.8, 9.9)]), 11)
    assert e == 10.2 and stopped and x == 9.9


def test_short_mirror():
    e, x, stopped, *_ = sim(-1, 10.0, 1.0, B([(5, 10.05, 10.05, 9.95, 9.97), (6, 9.97, 9.99, 9.5, 9.6)]), 9.4)
    assert abs(e - 9.99) < 1e-9 and x == 9.4 and not stopped


def test_opposite_arm():
    x, stopped = sim_from(-1, 10.0, 1.0, B([(5, 10.0, 10.05, 9.9, 9.95), (6, 9.95, 10.2, 9.9, 10.1)]), 9.0)
    assert stopped and abs(x - 10.11) < 1e-9


def test_sec_fee():
    assert abs(sec_bp(20240601) - 0.278) < 1e-9 and sec_bp(20250601) == 0.0


def test_event_sessions():
    sessions = np.array([20240102, 20240103, 20240104, 20240105, 20240108])
    ss = set(sessions.tolist())
    # after the close on Jan 2 (21:10 UTC = 16:10 ET) -> Jan 3; pre-market Jan 4 (12:00 UTC = 07:00 ET) -> Jan 4
    # during hours Jan 4 (16:00 UTC = 11:00 ET) -> dropped; Saturday Jan 6 -> Jan 8
    got = event_sessions(["2024-01-02T21:10:00.000Z", "2024-01-04T12:00:00.000Z", "2024-01-04T16:00:00.000Z",
                          "2024-01-06T15:00:00.000Z"], sessions, ss)
    assert got == {20240103, 20240104, 20240108}


def test_roll_sum_and_deciles():
    import numpy as np
    from experimental.daytrader.program5 import roll_sum, decile_series
    x = np.arange(12, dtype=float).reshape(6, 2)
    r = roll_sum(x, 2)
    assert np.isnan(r[:2]).all()
    assert r[2, 0] == 0 + 2 and r[5, 1] == 7 + 9  # rows t-2, t-1 only
    x[3, 0] = np.nan
    r = roll_sum(x, 2)
    assert np.isnan(r[4, 0]) and np.isnan(r[5, 0]) and r[5, 1] == 16
    sig = np.tile(np.arange(200.0), (1, 1)); leg = sig / 1e4
    dec, uni, n, tops = decile_series(sig, leg, np.ones((1, 200), bool))
    assert abs(dec[0, 9] - 189.5) < 1e-9 and abs(dec[0, 0] - 9.5) < 1e-9 and n[0] == 20
