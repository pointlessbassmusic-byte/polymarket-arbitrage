import datetime as dt
import random

from cryptobot import stock_reversal_study as R
from cryptobot import turn_of_month_study as T


def _days(n, start=dt.date(2015, 1, 5)):
    out, d = [], start
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d.isoformat())
        d += dt.timedelta(days=1)
    return out


def test_reversal_finds_a_planted_reversal_and_charges_turnover():
    rng = random.Random(1)
    days = _days(5 * 420)
    data = {}
    for s in R.ALL[:40]:
        px, rows, last = 100.0, [], 0.0
        for i, d in enumerate(days):
            if i % 5 == 0:                               # each week reverses 30% of the last one, plus noise
                last = -0.3 * last + rng.gauss(0, 0.03)
            px *= 1 + last / 5
            rows.append([d, px])
        data[s] = rows
    ws = R.weeks(data, R.ALL, 0.0020)
    s = R.summarize(ws)
    assert s["n"] > 350 and s["gross"] > 0.004 and s["t"] > 5 and 0 < s["turnover"] <= 1
    assert abs((s["gross"] - s["net"]) - 0.0020 * s["turnover"]) < 1e-9
    assert R.verdict({"ALL": s}) == "CANDIDATE"
    flat = dict(s, net=-0.001)
    assert R.verdict({"ALL": flat, "LIQUID": flat}) == "KILLED"


def test_turn_of_month_window_and_rule():
    days = _days(252 * 26, dt.date(2000, 1, 3))
    month = [d[:7] for d in days]
    px, rows = 100.0, []
    for i, d in enumerate(days):
        last_day = i + 1 < len(days) and month[i] != month[i + 1]
        first3 = i >= 3 and month[i] != month[i - 3]
        px *= 1 + (0.003 if last_day or first3 else -0.0001) + (0.0005 if i % 2 else -0.0005)
        rows.append([d, px])
    trades, inside, outside = T.windows(rows)
    assert len(inside) == 4 * len(trades) and abs(trades[0]["gross"] - 0.012) < 0.003
    s = T.summarize(rows)
    assert s["n"] > 300 and s["in_day"] > 0.002 > s["out_day"] and T.verdict({"SPY": s}) == "CANDIDATE"
    assert T.verdict({"SPY": dict(s, diff2=-1e-5), "QQQ": dict(s, diff2=0.0)}) == "KILLED"
