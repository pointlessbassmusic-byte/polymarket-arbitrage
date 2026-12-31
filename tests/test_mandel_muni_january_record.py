from datetime import datetime, timezone

from mandel.data import muni_january_record as R


def res(*days):
    ts = [int(datetime.fromisoformat(f"{d}T14:30:00+00:00").timestamp()) for d in days]
    p = [10.0 + i for i in range(len(days))]
    return {"meta": {"dataGranularity": "1d"}, "timestamp": ts, "indicators": {"quote": [{k: p for k in ("open", "high", "low", "close", "volume")}]}}


def test_a_nav_of_the_day_before_is_not_todays():
    assert R.bar_of(res("2026-12-29"), "2026-12-30") is None
    assert R.bar_of(res("2026-12-29", "2026-12-30"), "2026-12-30")["close"] == 11.0
    assert R.bar_of(None, "2026-12-30") is None


def test_an_empty_bar_falls_back_to_a_header_of_the_same_day_only():
    r = res("2026-12-29", "2026-12-30")
    r["indicators"]["quote"][0]["close"] = [10.0, None]
    r["meta"].update(regularMarketPrice=10.2, regularMarketTime=int(datetime(2026, 12, 30, 23, 49, tzinfo=timezone.utc).timestamp()))
    assert R.price_of(r, "2026-12-30") == (10.2, "header")
    assert R.price_of(r, "2026-12-31") == (None, None)
    assert R.price_of(r, "2026-12-29") == (10.0, "bar")
