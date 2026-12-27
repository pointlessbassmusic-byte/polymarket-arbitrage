"""T-1065: the calendar, the signal, the fills and the read, on made-up quotes."""

import random
from datetime import date, datetime, timedelta

from mandel.data import night_lag as L
from mandel.experiments import batch45_night_lag as B


def test_nights_skip_fridays_holidays_and_roll_weeks():
    shut = {"2025-11-27", "2025-12-25"}
    days = [date(2025, 11, 24) + timedelta(days=i) for i in range(38)]
    n = L.nights([d.isoformat() for d in days if d.weekday() < 5 and d.isoformat() not in shut])
    assert "2025-11-25" in n and "2025-11-26" not in n and "2025-11-28" not in n and "2025-11-30" not in n
    assert not any("2025-12-08" <= d <= "2025-12-19" for d in n) and "2025-12-22" in n


def feed(price):
    """A venue that quotes 1 bp either side of price(t) once a second."""
    def get(symbols, start, end, limit, feed, sort="asc"):
        a, b = (datetime.fromisoformat(x.replace("Z", "+00:00")) for x in (start, end))
        ts = [a + timedelta(seconds=i) for i in range(int((b - a).total_seconds()) + 1)]
        ts = (ts[::-1] if sort == "desc" else ts)[:limit]
        return {"quotes": {symbols: [{"t": L._iso(t), "bp": price(t) * 0.9999, "ap": price(t) * 1.0001, "bs": 100, "as": 100} for t in ts]}}
    return get


def bars(fn, d="2025-11-25"):
    t0 = datetime.combine(date.fromisoformat(d), datetime.min.time(), L.ET) + timedelta(hours=19)
    return {int((t0 + timedelta(hours=i)).timestamp()): fn(t0 + timedelta(hours=i)) for i in range(10)}


def test_a_fund_that_follows_ten_minutes_late_pays_and_one_on_time_never_triggers():
    f = lambda t: 100 * (1.001 if t.astimezone(L.ET).hour >= 22 or t.astimezone(L.ET).hour < 12 else 1.0)
    late = L.night(feed(lambda t: f(t - timedelta(minutes=10))), "2025-11-25", "QQQ", bars(f), 0.0)
    on = L.night(feed(f), "2025-11-25", "QQQ", bars(f), 0.0)
    r = [x for x in late if x["side"]]
    assert [x["h"] for x in late] == [21, 22, 23, 0, 1, 2] and len(r) == 1 and r[0]["h"] == 22 and r[0]["side"] == 1 and abs(r[0]["net"] - 8) < 0.1
    assert [x["h"] for x in on if x["side"]] == []


def test_the_dividend_is_not_a_gap_and_selling_pays_the_other_side():
    r = L.night(feed(lambda t: 100.0 if t.astimezone(L.ET).hour == 18 or t.astimezone(L.ET).hour == 19 else 99.5), "2025-11-25", "QQQ", bars(lambda t: 50.0), 0.5)
    assert not any(x["side"] for x in r)
    a, b = {"bp": 100.0, "ap": 100.1}, {"bp": 99.0, "ap": 99.1}
    assert 80 < L.trade(-1, a, b) < 91 and L.trade(1, a, b) < -100


def test_the_read():
    R = random.Random(1)
    row = lambda i, s, m: {"d": f"d{i // 3}", "s": s, "h": 21, "gap": 5.0, "half": 1.0, "side": 1, "net": R.gauss(m, 3), "zero": R.gauss(m, 3), "mid": R.gauss(m, 3)}
    class A:
        def __init__(s, m): s.r = [{"value": row(i, k, m)} for i in range(900) for k in ("QQQ", "SPY")]
        def load(s, n): return s.r
        def has(s, n): return True
        def index(s): return {B.ROWS: {}}
    old, B._need = B._need, lambda a, n: []
    try:
        good, bad = (B.b45_night_lag(A(m)) for m in (1.0, -0.5))
    finally:
        B._need = old
    assert "supported" in str(good) and "not_supported" not in str(good) and "not_supported" in str(bad)
