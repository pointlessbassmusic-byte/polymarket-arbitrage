"""mandel.data.alpaca_quotes: derived quote rows for T-920 and T-932, with a fake data API."""
from __future__ import annotations

import json
import math
from datetime import date

from mandel.data import alpaca_quotes as Q


def q(t, bp, ap):
    return {"t": t, "bp": bp, "ap": ap}


class Fake:
    """Serves 09:31 and 09:30:30 windows, the close window, and per-symbol fallbacks."""

    def __init__(self):
        self.calls = []

    def __call__(self, url, p):
        self.calls.append((url, dict(p)))
        start = p["start"]
        if url.endswith("/v2/stocks/quotes"):
            if start.startswith("2026-03-02T14:31:00"):      # 09:31 ET (EST, UTC-5)
                return {"quotes": {"GDX": [q("2026-03-02T14:31:00.5Z", 0, 50.0),               # invalid: no bid
                                           q("2026-03-02T14:31:00.900123456Z", 50.0, 50.02)],
                                   "SPY": [q("2026-03-02T14:31:00.1Z", 600.0, 600.0)]}}        # locked: dropped
            if start.startswith("2026-03-02T14:30:30"):
                return {"quotes": {"GDX": [q("2026-03-02T14:30:30.2Z", 49.9, 50.1)]}}
            if start.startswith("2026-03-02T20:59:58"):      # close window before 16:00 ET
                return {"quotes": {"GDX": [q("2026-03-02T20:59:58.1Z", 51.0, 51.04), q("2026-03-02T20:59:59.9Z", 51.0, 51.02)]},
                        "next_page_token": None}
            return {"quotes": {}}
        sym = url.split("/")[-2]
        if sym == "SPY" and p.get("sort") != "desc":
            return {"quotes": [q("2026-03-02T14:31:03Z", 600.0, 600.02)]}
        return {"quotes": []}


def test_session_rows_pick_valid_quotes_and_fall_back():
    f = Q.Fetcher(Fake(), sleep=lambda s: None, min_interval=0)
    prints = {"GDX": {"2026-03-02": {"open": 50.0, "close": 51.0}}, "SPY": {"2026-03-02": {"open": 600.0, "close": 601.0}}}
    rows = {r["s"]: r for r in Q.session_rows(date(2026, 3, 2), "16:00", f, prints, syms=("GDX", "SPY"))}
    g = rows["GDX"]
    assert g["open_spread_bp"] == round(1e4 * 0.02 / 50.01, 3) and g["open_lag_s"] == 0.9
    assert g["open_mid_bp"] == round(1e4 * math.log(50.01 / 50.0), 3)
    assert g["open30_mid_bp"] == 0.0
    assert g["close_spread_bp"] == round(1e4 * 0.02 / 51.01, 3)               # the LAST valid quote before the close
    s = rows["SPY"]
    assert s["open_lag_s"] == 3.0                                             # locked quote dropped, per-symbol fallback used
    assert s["close_spread_bp"] is None and s["close_mid_bp"] is None         # nothing at the close: None, never a guess


def test_split_sized_ratio_drops_the_mid_but_keeps_the_spread():
    assert Q._lbp(185.0, 50.0) is None and Q._lbp(50.5, 50.0) is not None   # 3.7x fits no whole split ratio


def test_run_resumes_and_summarises(tmp_path):
    f = Q.Fetcher(Fake(), sleep=lambda s: None, min_interval=0)
    prints = {"GDX": {"2026-03-02": {"open": 50.0, "close": 51.0}}}
    Q.run(tmp_path, [(date(2026, 3, 2), "16:00")], f, prints, log=lambda *a: None)
    n = f.calls
    s = Q.run(tmp_path, [(date(2026, 3, 2), "16:00")], f, prints, log=lambda *a: None)
    assert f.calls == n                                                       # nothing fetched twice
    assert s["sessions"] == 1 and s["by_symbol"]["GDX"]["open_spread_bp"]["n"] == 1
    assert json.loads((tmp_path / "quote_summary.json").read_text())["rows"] == len(Q.SYMBOLS)


def test_rows_carry_no_prices():
    f = Q.Fetcher(Fake(), sleep=lambda s: None, min_interval=0)
    r = Q.session_rows(date(2026, 3, 2), "16:00", f, {}, syms=("GDX",))[0]
    assert set(r) == {"d", "s", "open_spread_bp", "close_spread_bp", "open_lag_s", "open_mid_bp", "open30_mid_bp", "close_mid_bp"}


def test_lbp_recovers_whole_number_splits():
    from mandel.data.alpaca_quotes import _lbp
    assert abs(_lbp(72.36, 36.20) - 1e4 * __import__("math").log(72.36 / 72.40)) < 0.01   # raw quote, 2-for-1 adjusted print
    assert abs(_lbp(10.0, 100.2) - 1e4 * __import__("math").log(100.0 / 100.2)) < 0.01     # 1-for-10 reverse split
    assert _lbp(72.36, 50.0) is None                                                     # no whole ratio fits
    assert abs(_lbp(100.1, 100.0) - 9.995) < 0.01
