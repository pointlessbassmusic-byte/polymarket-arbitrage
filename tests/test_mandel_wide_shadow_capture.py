"""Widened sleeves (T-567, T-568), the shadow recorder (T-565, T-566) and the capture status. No network."""

import json
from datetime import date, datetime, time as dtime, timedelta

import pytest

from mandel.live import wide as W
from mandel.live import shadow as SH


def _sess(start=date(2026, 6, 25), end=date(2026, 7, 15), closed=(date(2026, 7, 3),), early=None):
    out, d = {}, start
    while d <= end:
        if d.weekday() < 5 and d not in closed:
            out[d] = (early or {}).get(d, dtime(16, 0))
        d += timedelta(days=1)
    return out


def test_pre_holiday_detection_and_target():
    s = _sess()                                       # 2026-07-03 (Fri) observed Independence Day: Jul 2 is pre-holiday
    assert W.is_pre_holiday(date(2026, 7, 2), s) and not W.is_pre_holiday(date(2026, 7, 1), s)
    assert not W.is_pre_holiday(date(2026, 7, 10), s)            # a normal Friday before a weekend
    assert W.prehol_target(date(2026, 7, 1), s) is True          # buy at Jul 1 close, hold over Jul 2
    assert W.prehol_target(date(2026, 7, 2), s) is False         # sell at the pre-holiday close


def test_close_window_follows_the_sessions_close_time():
    ny = W.ET
    assert W.in_close_window(datetime(2026, 12, 24, 12, 46, tzinfo=ny), dtime(13, 0))
    assert not W.in_close_window(datetime(2026, 12, 24, 15, 46, tzinfo=ny), dtime(13, 0))
    assert W.in_close_window(datetime(2026, 12, 23, 15, 46, tzinfo=ny), dtime(16, 0))
    assert not W.in_close_window(datetime(2026, 12, 23, 12, 46, tzinfo=ny), dtime(16, 0))


def test_spread_plan_uses_the_underlyings_width_and_budget():
    today = date(2026, 10, 21)
    exp = date(2026, 11, 20)
    book = {exp: {k: (0.50, 0.60) if k == 90.0 else (0.20, 0.30) for k in (85.0, 88.0, 90.0, 91.0)}}
    plan, why = W.plan_spread("TLT", today, 95.0, book, 500)            # 95% of 95 = 90.25 -> short 90, long 88
    assert plan and plan.short_strike == 90.0 and plan.long_strike == 88.0 and plan.credit_mid == pytest.approx(0.30)
    assert plan.max_loss == pytest.approx(170.0)
    g = W.plan_spread("GLD", today, 95.0, book, 500)[0]                # GLD width 5: short 90, long 85, max loss 470
    assert g and g.long_strike == 85.0 and g.max_loss == pytest.approx(470.0)
    assert W.plan_spread("TLT", today, 95.0, book, 100)[0] is None      # over budget


class FakeApi:
    live = False

    def __init__(self, cash="10000"):
        self.sent, self.cash = [], cash

    def calendar(self, a, b):
        return [{"date": d.isoformat(), "close": "16:00"} for d in _sess(date.fromisoformat(a), date.fromisoformat(b))]

    def account(self):
        return {"equity": "10000", "cash": self.cash}

    def positions(self):
        return []

    def stock_snapshots(self, syms):
        return {s: {"latestTrade": {"p": 200.0}} for s in syms}

    def submit(self, o):
        self.sent.append(o); return {"id": "x", "status": "accepted"}


def test_wide_close_buys_iwm_before_a_pre_holiday_and_never_borrows(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(W, "STATE", tmp_path); monkeypatch.setattr(W, "KILL", tmp_path / "KILL")
    monkeypatch.setattr(W, "JOURNAL", tmp_path / "j.jsonl")
    api = FakeApi()
    W.phase_close(api, dry=True, now=datetime(2026, 7, 1, 15, 46, tzinfo=W.ET))
    out = capsys.readouterr().out
    assert '"qty": "10"' in out and "IWM" in out and api.sent == []          # 40% of 5,000 = 2,000 / 200 = 10 shares
    api2 = FakeApi(cash="450")
    W.phase_close(api2, dry=True, now=datetime(2026, 7, 1, 15, 46, tzinfo=W.ET))
    assert '"qty": "2"' in capsys.readouterr().out                        # capped by cash: 450 / 200 = 2


def test_wide_closing_order_needs_a_two_sided_quote_on_both_legs(monkeypatch, tmp_path):
    """Runs on the capture box at install, so the box proves the closing rule it is about to run. TLT 77/75 on
    2026-12-15..18 had a short leg nobody bid for and four closing orders at 0.00 that could not fill. The full set of
    cases is in tests/test_mandel_closing_rule.py."""
    st = {"expiry": "2026-12-18", "short": "TLT261218P00077000", "long": "TLT261218P00075000", "credit": 0.07, "opened": "2026-11-04"}

    class Held(FakeApi):
        quotes: dict = {}

        def positions(self):
            return [{"symbol": st["short"], "qty": "-1"}, {"symbol": st["long"], "qty": "1"}]

        def option_contracts(self, *a):
            return []

        def option_snapshots(self, syms):
            return {s: {"latestQuote": {"bp": self.quotes[s][0], "ap": self.quotes[s][1]}} for s in syms if s in self.quotes}

        def activities(self, after, until=None):
            return []
    sent = {}
    for name, quotes in (("nobid", {st["short"]: (0.0, 0.02), st["long"]: (0.0, 0.05)}), ("quoted", {st["short"]: (0.05, 0.07), st["long"]: (0.0, 0.02)})):
        d = tmp_path / name
        d.mkdir()
        monkeypatch.setattr(W, "STATE", d); monkeypatch.setattr(W, "KILL", d / "KILL"); monkeypatch.setattr(W, "JOURNAL", d / "j.jsonl")
        (d / "spread-TLT.json").write_text(json.dumps(st))
        api = Held()
        api.quotes = quotes
        W.phase_options(api, dry=False, now=datetime(2026, 12, 15, 15, 27, tzinfo=W.ET))        # three days to expiry
        rows = [json.loads(x) for x in (d / "j.jsonl").read_text().splitlines()]
        sent[name] = ([o["limit_price"] for o in api.sent], next(r for r in rows if r["kind"] == "spread.check"))
        assert all(r["commit"] == W.COMMIT for r in rows)
    orders, check = sent["nobid"]
    assert orders == [] and "no bid" in check["no_order"] and check["closing_price_rule"].startswith("none") and check["closing_limit"] is None
    orders, check = sent["quoted"]                                 # a real two-sided quote: the quoted cost, short ask minus long bid
    assert orders == ["0.07"] and check["closing_price_rule"].startswith("quoted cost") and check["cap_binds"] is False


def test_monthend_target_holds_ief_over_the_last_session():
    s = _sess(date(2026, 9, 20), date(2026, 10, 10), closed=())
    assert W.monthend_target(date(2026, 9, 29), s) is True        # next session Sep 30 is the month's last
    assert W.monthend_target(date(2026, 9, 30), s) is False       # sell at the last close
    assert W.monthend_target(date(2026, 9, 28), s) is False


def test_shadow_record_from_bars_is_point_in_time():
    models = SH.load_models()
    import numpy as np
    rng = np.random.default_rng(3)
    px = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, 300)))
    bars = [{"t": f"2026-{1 + i // 28 % 12:02d}-{1 + i % 28:02d}T04:00:00Z", "c": float(p)} for i, p in enumerate(px)]
    full = SH.record_from_bars(bars, bars, models)
    part = SH.record_from_bars(bars[:200], bars[:200], models)
    assert 0 <= full["T-565"]["p_high"] <= 1 and 0 < full["T-566"]["w"] <= 1
    assert part["T-565"]["n_returns"] == 199 and full["T-565"]["n_returns"] == 299


def test_capture_status_summarises_families(monkeypatch, tmp_path):
    from mandel.archive import Archive
    from mandel.ledger import Ledger
    from mandel.live import capture as C
    a = Archive(root=tmp_path / "arch", ledger=Ledger(tmp_path / "l.jsonl"))
    for d in ("2026-10-21", "2026-10-22"):
        a.store(f"options-chain-SPX-{d}", "data", [{"x": 1}], recipe="test", in_git=False)
    monkeypatch.setattr(C, "OUT", tmp_path / "out")
    monkeypatch.setattr("mandel.archive.ARCHIVE_ROOT", tmp_path / "arch")
    import mandel.archive as AR
    monkeypatch.setattr(AR.Archive.__init__, "__defaults__", (tmp_path / "arch", Ledger(tmp_path / "l.jsonl")))
    st = C.status()
    assert st["families"]["options-chain-SPX"] == {"latest": "2026-10-22", "count": 2, "bytes": st["families"]["options-chain-SPX"]["bytes"]}
    assert json.loads((tmp_path / "out" / "status.json").read_text())["families"]


def test_calibration_scores_yesterdays_forecast_and_flags_only_with_evidence():
    import numpy as np
    from mandel.live import calibration as CB
    rng = np.random.default_rng(5)
    r = rng.normal(0, 0.01, 3000)
    days = [f"d{i:05d}" for i in range(3000)]
    frozen = {"spx_hmm": CB.MK.fit(r[:2500]), "qqq_hmm": CB.MK.fit(r[:2500]),
              "qqq_msm": {"m0": 1.4, "gamma1": 0.02, "b": 2.0, "sigma": 0.01, "k": 4}}
    state = {"pending": {}, "challenger": {}}
    s1, p1, c1 = CB.step("qqq_hmm", days[:2999], r[:2999], state, frozen)
    assert s1 is None and p1["for_after"] == days[2998] and p1["h_challenger"] > 0
    state["pending"]["qqq_hmm"] = p1
    s2, p2, _ = CB.step("qqq_hmm", days, r, state, frozen)
    assert s2["day"] == days[-1] and s2["r"] == pytest.approx(r[-1])
    lines = [dict(s2, loss_frozen=1.0, loss_challenger=0.0) for _ in range(59)]
    assert CB.summarise(lines, state, {})["qqq_hmm"]["flags"] == []           # 59 days: below the 60-day minimum
    lines += [dict(s2, loss_frozen=1.1, loss_challenger=0.0)]
    assert any("recalibration" in f for f in CB.summarise(lines, state, {})["qqq_hmm"]["flags"])
