import datetime as dt
import random
from collections import namedtuple

from cryptobot import late_day_study as L

Bar = namedtuple("Bar", "ts close")


def _bars(days, seed, momentum=0.0):
    rng = random.Random(seed)
    out, px, day = [], 100.0, dt.date(2021, 1, 4)
    while len({dt.datetime.fromtimestamp(b.ts, L.ET).date() for b in out}) < days:
        if day.weekday() < 5:
            r_open = rng.gauss(0, 0.004)
            px *= 1 + r_open
            t = lambda h, m: dt.datetime(day.year, day.month, day.day, h, m, tzinfo=L.ET).timestamp()
            out.append(Bar(t(9, 55), px))
            px *= 1 + rng.gauss(0, 0.003)
            out.append(Bar(t(15, 25), px))
            px *= 1 + momentum * (1 if r_open > 0 else -1) + rng.gauss(0, 0.001)
            out.append(Bar(t(15, 55), px))
        day += dt.timedelta(days=1)
    return out


def test_sessions_and_planted_momentum():
    res = L.run({"SPY": _bars(1500, 1, momentum=0.0010), "QQQ": _bars(1500, 2, momentum=0.0)})
    spy, qqq = res["SPY"], res["QQQ"]
    assert spy["sessions"] == 1499                        # the first day has no prior close
    assert spy["variants"]["all days"]["mean_bp"] > 5 and spy["verdict"] == "candidate"
    assert abs(qqq["variants"]["all days"]["mean_bp"] + 2) < 2 and qqq["verdict"] != "candidate"
    assert spy["variants"]["big open"]["n"] < spy["variants"]["all days"]["n"]
    assert "SPY verdict: candidate" in L.render(res)


def test_half_day_is_skipped_and_breaks_the_prior_close():
    bars = _bars(5, 3)
    days = sorted({dt.datetime.fromtimestamp(b.ts, L.ET).date() for b in bars})
    cut = [b for b in bars if not (dt.datetime.fromtimestamp(b.ts, L.ET).date() == days[2]
                                   and dt.datetime.fromtimestamp(b.ts, L.ET).strftime("%H:%M") == "15:55")]
    got = [r["day"] for r in L.sessions(cut)]
    assert got == [days[1], days[4]]


def test_alpaca_data_waits_out_a_rate_limit():
    import asyncio
    import httpx
    from cryptobot.data.alpaca import AlpacaData
    calls = []

    def handler(req):
        calls.append(1)
        if len(calls) < 3:
            return httpx.Response(429, json={"message": "too many requests."})
        return httpx.Response(200, json={"bars": {"SPY": [{"t": "2026-12-18T14:30:00Z", "o": 1, "h": 1, "l": 1, "c": 1, "v": 1}]}})

    async def go():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as c:
            d = AlpacaData("k", "s", client=c)
            d.retries_429, d.wait_429_s = 5, 0.0
            return await d.bars("SPY")
    assert len(asyncio.run(go())) == 1 and len(calls) == 3
