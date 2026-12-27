import asyncio
import datetime as dt
import json

import pytest

from cryptobot import ibit_alpaca as I
from cryptobot import review as R
from cryptobot.data.nasdaq import append_jsonl, read_jsonl

NOW = dt.datetime(2026, 12, 28, 2, 0, tzinfo=dt.timezone.utc)
HOLIDAYS = {"2026-11-26", "2026-12-25"}


def _days(a, b):
    out = [a + dt.timedelta(days=i) for i in range((b - a).days + 1)]
    return [d for d in out if d.weekday() < 5 and d.isoformat() not in HOLIDAYS]


SESS = _days(dt.date(2026, 10, 12), dt.date(2026, 12, 24))
CLOSES = {d: 40 + 0.4 * (i % 4) for i, d in enumerate(_days(dt.date(2026, 7, 20), dt.date(2026, 12, 24)))}
EXPIRIES = [dt.date(2026, 10, 23) + dt.timedelta(days=7 * i) for i in range(20)]
STRIKES = [30 + i for i in range(22)]


def _sym(e, r, k):
    return f"IBIT{e:%y%m%d}{r}{int(k * 1000):08d}"


class R200:
    status_code, text = 200, ""

    def __init__(self, body):
        self._b = body

    def json(self):
        return self._b


class Alpaca:
    """Prices every contract from one flat volatility, with a forward a little over the close."""

    def __init__(self, vol=0.45):
        self.vol, self.calls = vol, []

    async def get(self, url, params=None, headers=None):
        self.calls.append((url, params, headers))
        if "nasdaq" in url:
            assert "APCA-API-KEY-ID" not in headers                       # the key goes to Alpaca only
            return R200({"data": {"tradesTable": {"rows": [{"date": d.strftime("%m/%d/%Y"), "close": f"${c:.2f}"} for d, c in CLOSES.items()]}}})
        assert headers["APCA-API-KEY-ID"] == "k" and "/orders" not in url
        if url.endswith("/calendar"):
            return R200([{"date": d.isoformat(), "close": "13:00" if d.isoformat() in ("2026-11-27", "2026-12-24") else "16:00"} for d in SESS])
        if url.endswith("/contracts"):
            live = params["status"] == "active"
            syms = [_sym(e, r, k) for e in EXPIRIES for r in "CP" for k in STRIKES if (e >= dt.date(2026, 12, 28)) == live]
            page = params.get("page_token")
            return R200({"option_contracts": [{"symbol": s} for s in (syms[300:] if page else syms[:300])],
                         "next_page_token": None if page else "2"})
        start = dt.datetime.fromisoformat(params["start"].replace("Z", "+00:00"))
        day = start.astimezone(I.ET).date()
        bars = {}
        assert len(params["symbols"].split(",")) <= 100
        for s in params["symbols"].split(","):
            e, r, k = I.parse_symbol(s)
            px = I.black(CLOSES[day] * 1.004, k, self.vol, (e - day).days / 365, r)
            if px > 0.01:
                bars[s] = [{"t": params["start"], "vw": px, "c": 99.0}, {"t": "2020-01-01T00:00:00Z", "vw": 77.0, "c": 77.0}]
        return R200({"bars": bars, "next_page_token": None})


async def _nosleep(_):
    return None


def _run(tmp_path, client, now=NOW):
    return asyncio.run(I.IbitAlpaca(tmp_path, client, "k", "s", now=lambda: now, sleep=_nosleep).update())


def _cboe(tmp_path, vol, days=25):
    for d in SESS[:days]:
        append_jsonl(I.paths(tmp_path)["rows"], {"date": d.isoformat(), "spot": 40.0, "iv30_atm": vol, "iv30_cboe": vol})
        append_jsonl(I.paths(tmp_path)["closes"], {"date": d.isoformat(), "close": CLOSES[d]})


def test_maths_round_trip_and_refuses_impossible_prices():
    for r, k in (("C", 44), ("P", 36), ("C", 40)):
        assert I.implied(I.black(40, k, 0.5, 0.1, r), 40, k, 0.1, r) == pytest.approx(0.5, abs=1e-6)
    assert I.implied(0.0, 40, 50, 0.1, "C") is None and I.implied(41.0, 40, 40, 0.1, "C") is None


def test_gap_is_filled_and_joined_when_the_sources_agree(tmp_path):
    _cboe(tmp_path, 0.452)
    before = I.paths(tmp_path)["rows"].read_text().splitlines()
    api = Alpaca(0.45)
    r = _run(tmp_path, api)
    assert r["accepted"] and r["added"] == len(SESS) and r["unmeasured"] == [] and r["joined"] == len(SESS) - 25
    rows = read_jsonl(I.paths(tmp_path)["rows"])
    assert [x["date"] for x in rows] == [d.isoformat() for d in SESS]                       # sorted, no gap, no duplicate
    assert [json.loads(x) for x in before] == rows[:25]                                    # Cboe's rows untouched
    assert all(x["iv30_atm"] == pytest.approx(0.45, abs=1e-4) and x["put25_iv30"] == pytest.approx(0.45, abs=1e-4) for x in rows[25:])
    assert rows[-1]["rv20"] == pytest.approx(I.realised_vol(list(CLOSES.values()), 20)) and rows[-1]["gate_open"] is not None
    early = [p["start"] for u, p, _ in api.calls if u.endswith("/bars") and p["start"].startswith("2026-12-24")]
    assert early and all(s == "2026-12-24T17:30:00Z" for s in early)                       # the last half hour of a 13:00 close
    n = len(api.calls)
    assert _run(tmp_path, api)["added"] == 0 and len(api.calls) == n + 1                    # a second run only reads the calendar
    assert "ACCEPTED" in I.status(tmp_path)


def test_a_source_that_disagrees_is_kept_apart_and_the_decision_stands(tmp_path):
    _cboe(tmp_path, 0.40)
    r = _run(tmp_path, Alpaca(0.45))
    assert not r["accepted"] and r["joined"] == 0 and r["added"] == len(SESS)
    assert len(read_jsonl(I.paths(tmp_path)["rows"])) == 25 and "not accepted" in I.status(tmp_path)
    assert I.IbitAlpaca(tmp_path, None, "k", "s").join()["accepted"] is False


def test_join_rule_bounds():
    c = [{"date": str(i), "iv30_atm": 0.40} for i in range(20)]
    a = lambda *d: [{"date": str(i), "iv30_atm": 0.40 + x} for i, x in enumerate(d)]        # noqa: E731
    assert I.accept(c, a(*[0.009] * 20))["ok"] and not I.accept(c, a(*[0.011] * 20))["ok"]
    assert not I.accept(c, a(*([0.03, -0.03, 0.03] + [0.0] * 17)))["ok"]                    # 85% within two points
    assert not I.accept(c, a(*[0.0] * 14))["ok"]                                           # too few shared days
    assert I.accept([r | {"source": "alpaca_trades"} for r in c], a(*[0.0] * 20))["n"] == 0  # never compared with itself


def test_a_day_without_both_sides_of_thirty_days_gets_no_row():
    day = SESS[0]
    px = {_sym(EXPIRIES[0], r, k): I.black(CLOSES[day], k, 0.45, 11 / 365, r) for r in "CP" for k in STRIKES}
    assert I.day_row(day, px, list(CLOSES.items())) is None and I.day_row(day, {}, list(CLOSES.items())) is None


def test_no_key_and_a_refusal_say_so(tmp_path):
    with pytest.raises(RuntimeError, match="datakey"):
        asyncio.run(I.IbitAlpaca(tmp_path, None, "", "").update())

    class No:
        async def get(self, *a, **k):
            r = R200({})
            r.status_code, r.text = 403, "forbidden"
            return r
    with pytest.raises(RuntimeError, match="v2/calendar -> 403: forbidden"):
        _run(tmp_path, No())


def test_stopped_data_is_alerted_once_and_holidays_do_not_count(tmp_path):
    p = I.paths(tmp_path)["rows"]
    append_jsonl(p, {"date": "2026-12-23"})
    assert I.stale(tmp_path, dt.datetime(2026, 12, 29, 18, tzinfo=dt.timezone.utc)) == []   # 24th and 28th: two trading days
    late = dt.datetime(2026, 12, 30, 18, tzinfo=dt.timezone.utc)                            # a Wednesday
    assert "nothing since 2026-12-23 (3 trading days missing)" in I.stale(tmp_path, late)[0]

    class A:
        sent = []

        async def send(self, t):
            self.sent.append(t)
    a = A()
    asyncio.run(R.review_once(tmp_path, a, now=late))
    asyncio.run(R.review_once(tmp_path, a, now=late + dt.timedelta(days=1)))
    assert len([t for t in a.sent if t.startswith("DATA STOPPED")]) == 1
