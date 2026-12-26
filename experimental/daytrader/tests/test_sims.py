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


def test_program6_sessions_and_series():
    from experimental.daytrader import program6 as P
    def day(date, p0, p1000, p1530, close, drop=False):
        out = []
        for i, (h, m) in enumerate(P.SLOTS):
            if drop and i == 5:
                continue
            o = p1530 if (h, m) == (15, 30) else p0
            c = p1000 if (h, m) == (9, 30) else (close if (h, m) == (15, 30) else p0)
            out.append({"t": f"{date}T{h + 5:02d}:{m:02d}:00Z", "o": o, "c": c})  # winter: NY = UTC-5
        out.append({"t": f"{date}T09:00:00Z", "o": 1, "c": 1})  # pre-market bar, ignored
        return out
    bars = day("2022-01-03", 100, 100, 100, 100) + day("2022-01-04", 100, 101, 102, 103) \
        + day("2022-01-05", 103, 102, 100, 99) + day("2022-01-06", 99, 99, 99, 99, drop=True)
    S = P.sessions(bars)
    assert sorted(S) == [20220103, 20220104, 20220105] and S[20220104] == (101, 102, 103)
    T = {"SPY": P.trades(S)}
    a = P.series(T, ["SPY"], "a"); b = P.series(T, ["SPY"], "b")
    import math
    assert abs(a[20220104] - 1e4 * math.log(103 / 102)) < 1e-6        # up morning, long, wins
    assert abs(a[20220105] - 1e4 * -math.log(99 / 100)) < 1e-6       # down morning, short, wins
    assert 20220104 in b and 20220105 in b
    assert list(P.series(T, ["SPY"], "a", 1)) == [20220104]


def test_program7_run_picks_and_costs():
    import datetime as dt
    import numpy as np
    from experimental.daytrader import program7 as P
    n = 40
    cal = [dt.date(2024, 1, 1) + dt.timedelta(days=i) for i in range(n)]
    px = np.ones((n, 12)); dv = np.ones((n, 12))
    px[-2, 0] = 1.10                      # coin 0 jumped on d-1 -> top pick on the last day
    px[-1, 0] = 1.10 * 1.02               # and gains 2% on d
    px[-2, 1] = 0.90; px[-1, 1] = 0.90 * 0.97   # coin 1 fell on d-1, falls 3% more on d
    top = P.run(cal, px, dv, "top", k=1); bot = P.run(cal, px, dv, "bottom", k=1)
    assert abs(top[cal[-1]][0] - 200) < 1e-6 and abs(bot[cal[-1]][0] + 300) < 1e-6
    assert top[cal[-1]][1] == 1.0         # the name is new that day
    assert abs(top[cal[-1]][2] - 1e4 * (0.02 - 0.03) / 12) < 1e-6


def test_program9_hold():
    import numpy as np
    from experimental.daytrader.program9 import hold
    T = 6
    D = np.arange(T, dtype=float).reshape(T, 1) * 0.01          # day legs 0,1,2,..
    N = np.arange(T, dtype=float).reshape(T, 1) * 0.001         # night into day t
    o = np.ones((T, 1))
    h1 = hold(o, D, N, 1); h3 = hold(o, D, N, 3)
    assert abs(h1[2, 0] - (0.02 + 0.003)) < 1e-12 and np.isnan(h1[5, 0])
    assert abs(h3[1, 0] - (0.01 + 0.02 + 0.03 + 0.002 + 0.003 + 0.004)) < 1e-12 and np.isnan(h3[3, 0])


def test_program14_trade():
    from experimental.daytrader.program14 import trade
    r = {"close": 10.0, "entry": {"bp": 10.00, "ap": 10.10}, "exit": {"bp": 10.30, "ap": 10.40}}
    ret, spread, vs_close = trade(r)
    assert abs(ret - 1e4 * (10.30 / 10.10 - 1)) < 1e-9 and abs(vs_close - 100) < 1e-6
    assert trade({"close": 10, "entry": None, "exit": None}) == "no_entry_quote"
    assert trade({"close": 10, "entry": {"bp": 9.0, "ap": 10.0}, "exit": None}) == "spread_over_3pct"
    assert trade({"close": 10, "entry": {"bp": 10.0, "ap": 10.1}, "exit": None}) == "no_exit_quote"


def test_forward1_ledger_entry_exit_and_open():
    from experimental.daytrader.forward1 import ledger
    # (day, pos1530, px1530, close, ibs)
    S = [(1, 0.9, 100, 100, 0.9), (2, 0.1, 100, 99, 0.1), (3, 0.5, 100, 100, 0.4), (4, 0.6, 101, 102, 0.8), (5, 0.2, 101, 100, 0.2)]
    rows = ledger(S, 2)
    assert rows[0]["entry_day"] == 2 and rows[0]["exit_day"] == 4 and rows[0]["sessions"] == 2
    assert abs(rows[0]["net_bp_primary"] - (1e4 * __import__("math").log(102 / 100) - 2)) < 0.06
    assert rows[1] == {"entry_day": 5, "pos_1530": 0.2, "status": "open"}
    assert ledger(S, 6) == []


def test_forward2_simulate_cash_accounting():
    from experimental.daytrader.forward2 import simulate
    days = [1, 2, 3]
    signal = {1: [True, False, False], 2: [False, False, False], 3: [False, False, False]}
    ibs = {1: [0.1, 0.9, 0.9], 2: [0.4, 0.9, 0.9], 3: [0.8, 0.9, 0.9]}
    close = {1: [100.0, 50, 50], 2: [101.0, 50, 50], 3: [103.0, 50, 50]}
    r = simulate(days, signal, ibs, close, 0.0, 9000.0)
    assert r["closed_trades"] == 1 and r["open_positions"] == 0
    assert abs(r["equity"] - (9000 + 3000 * 0.03)) < 0.01
    r2 = simulate(days, signal, ibs, close, 1e-4, 9000.0)
    assert r2["equity"] < r["equity"]
    assert simulate([], {}, {}, {}, 0.0)["equity"] == 10000.0


def test_forward4_ledger_exits_on_1550_position():
    from experimental.daytrader.forward4 import ledger4
    S = [(1, 0.1, 100.0, 99, 0.1), (2, 0.4, 100.5, 100, 0.9), (3, 0.7, 102.0, 101, 0.2), (4, 0.2, 101.0, 100, 0.2)]
    rows = ledger4(S, 1)
    assert rows[0]["exit_day"] == 3 and rows[0]["sessions"] == 2
    assert abs(rows[0]["net_bp"] - (1e4 * __import__("math").log(1.02) - 2)) < 0.06
    assert rows[1]["status"] == "open" and rows[1]["entry_day"] == 4


def test_forward_common_append_only_and_mismatch():
    from experimental.daytrader.forward_common import to_events, merge, stat
    t1 = [{"sym": "SPY", "entry_day": 1, "pos_1550": 0.1, "status": "open"}]
    ev, app, mm = merge([], to_events(t1, ["net_bp"]))
    assert len(ev) == 1 and len(app) == 1 and not mm and "written_utc" in ev[0]
    t2 = [{"sym": "SPY", "entry_day": 1, "pos_1550": 0.1, "status": "closed", "exit_day": 3, "sessions": 2, "net_bp": 12.0}]
    ev2, app2, mm2 = merge(ev, to_events(t2, ["net_bp"]))
    assert len(ev2) == 2 and len(app2) == 1 and not mm2 and ev2[0] is ev[0]
    t3 = [dict(t2[0], net_bp=40.0)]
    ev3, app3, mm3 = merge(ev2, to_events(t3, ["net_bp"]))
    assert not app3 and mm3 and [e for e in ev3 if e["type"] == "exit"][0]["net_bp"] == 12.0
    ev4, app4, mm4 = merge(ev2, [])
    assert len(ev4) == 2 and len(mm4) == 2
    assert stat(ev2, "net_bp")["closed_trades"] == 1


def test_half_days_skipped_even_with_after_hours_bars():
    from datetime import datetime, timedelta, timezone
    from experimental.daytrader.halfdays import is_half_day
    from experimental.daytrader.forward1 import sessions
    from experimental.daytrader.forward3 import sessions10
    assert [d for d in (20261224, 20261127, 20250703, 20261223, 20211224, 20200703, 20261120) if is_half_day(d)] == [20261224, 20261127, 20250703]
    for fn, step, n in ((sessions, 30, 13), (sessions10, 10, 39)):
        bars = []
        for day in (23, 24):
            t0 = datetime(2026, 12, day, 14, 30, tzinfo=timezone.utc)
            bars += [{"t": (t0 + timedelta(minutes=step * k)).strftime("%Y-%m-%dT%H:%M:%SZ"), "o": 10, "h": 11, "l": 9, "c": 10, "v": 1} for k in range(n)]
        assert [s[0] for s in fn(bars, datetime(2026, 12, 26, tzinfo=timezone.utc))] == [20261223]
