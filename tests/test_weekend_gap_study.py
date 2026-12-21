import datetime as dt
import random

from cryptobot import weekend_gap_study as W


def test_gaps_rule_and_roll_window():
    assert W.roll_window(dt.date(2026, 12, 11)) and W.roll_window(dt.date(2026, 12, 18))
    assert not W.roll_window(dt.date(2026, 12, 4)) and not W.roll_window(dt.date(2026, 11, 20))
    rng = random.Random(3)
    rows, px, d = [], 100.0, dt.date(2005, 1, 3)
    while d < dt.date(2026, 1, 1):
        if d.weekday() < 5:
            op = px
            if d.weekday() == 0:                          # Monday reopens with a gap and the session takes back 40% of it
                g = rng.gauss(0, 0.008)
                op = px * (1 + g)
                px = op * (1 - 0.4 * g + rng.gauss(0, 0.002))
            else:
                px = op * (1 + rng.gauss(0, 0.002))
            rows.append([d.isoformat(), op, px])
        d += dt.timedelta(days=1)
    gs = W.gaps(rows)
    assert all(dt.date.fromisoformat(g["date"]).weekday() == 0 for g in gs) and 900 < len(gs) < 1100
    s = W.summarize(gs)
    assert s["slope"] < -0.3 and s["FADE"]["net"] > 0.002 and s["FOLLOW"]["net"] < 0
    assert abs(s["FADE"]["net"] + s["FOLLOW"]["net"] + 2 * W.COST) < 1e-12
    assert W.verdict({"US500": s}) == "CANDIDATE"
    dead = dict(s, FADE=dict(s["FADE"], net=-0.0004), FOLLOW=dict(s["FOLLOW"], net=-0.0016))
    assert W.verdict({"US500": dead}) == "KILLED"
