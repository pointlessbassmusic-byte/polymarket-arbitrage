import asyncio
import datetime as dt
import math
import random

import pytest

from cryptobot import strategy_runner as R
from cryptobot.execution.perp_exchange import Fill


def _rows(n, seed=1, last_moves=()):
    rng = random.Random(seed)
    d, c, out = dt.date(2024, 1, 1), 100.0, []
    moves = [rng.gauss(0, 0.02) for _ in range(n - len(last_moves))] + list(last_moves)
    for m in moves:
        c *= math.exp(m)
        out.append((d, c, 1000.0))
        d += dt.timedelta(days=1)
    return out


class Market:
    def __init__(self, mids):
        self.mids = mids

    async def all_mids(self):
        return dict(self.mids)


class Exec:
    def __init__(self, armed=True, fail_close=False):
        self.armed, self.fail_close, self.calls = armed, fail_close, []

    async def open_long(self, coin, usd, mid):
        self.calls.append(("open", coin, usd))
        return Fill(coin, "long", usd / mid, mid * 1.0004, order_id=1, fee_usd=0.02)

    async def close_long(self, coin, qty, mid):
        if self.fail_close:
            raise RuntimeError("IOC did not fill")
        self.calls.append(("close", coin, qty))
        return Fill(coin, "close", qty, mid * 0.9996, order_id=2, fee_usd=0.02)


def _runner(tmp_path, rows_by_coin, mids, ex=None):
    spec = R.StrategySpec("majors-breakout", "asset-tuned-entries-exits", tuple(rows_by_coin))

    async def hist(coin):
        return rows_by_coin[coin]
    return R.StrategyRunner(tmp_path, {spec.name: spec}, executor=ex, market=Market(mids), history=hist)


def test_signal_matches_the_study():
    up = _rows(400, last_moves=(0.06, 0.06, 0.06, 0.06))
    st = R.breakout_state(up, R.DEFAULTS["majors-breakout"])
    assert st["signal"] and st["band"] == 2 and st["day"] == up[-1][0].isoformat()
    down = _rows(400, last_moves=(-0.06, -0.06, -0.06, -0.06))
    assert R.breakout_state(down, R.DEFAULTS["majors-breakout"])["signal"] is False
    assert R.breakout_state(_rows(100), R.DEFAULTS["majors-breakout"]) is None


def test_exit_rules():
    spec = R.DEFAULTS["majors-breakout"]
    pos = {"entry_day": "2026-01-10", "ref_entry": 100.0, "sigma": 0.02}
    lvl = 0.02 * math.sqrt(3)
    assert R.exit_reason(pos, "2026-01-10", 200.0, spec) is None           # the entry close itself
    assert R.exit_reason(pos, "2026-01-11", 100 * (1 + lvl) + 0.01, spec) == "target"
    assert R.exit_reason(pos, "2026-01-11", 100 * (1 - lvl) - 0.01, spec) == "stop"
    assert R.exit_reason(pos, "2026-01-12", 100.5, spec) is None
    assert R.exit_reason(pos, "2026-01-13", 100.5, spec) == "time"


def test_paper_round_trip_and_idempotence(tmp_path):
    rows = _rows(400, last_moves=(0.06, 0.06, 0.06, 0.06))
    data = {"BTC": rows}
    r = _runner(tmp_path, data, {"BTC": rows[-1][1]})
    notes = asyncio.run(r.step("majors-breakout"))
    assert any("paper long $250" in n for n in notes)
    assert asyncio.run(r.step("majors-breakout")) == []                      # same close: nothing new
    pos = r.ledgers["majors-breakout"].positions()["BTC"]
    assert pos["stage"] == "paper" and abs(pos["entry"] / rows[-1][1] - 1 - R.PAPER_COST_SIDE) < 1e-9 and R.PAPER_COST_SIDE == 0.0012
    # next day a big drop: stop
    nxt = rows + [(rows[-1][0] + dt.timedelta(days=1), rows[-1][1] * 0.80, 1000.0)]
    data["BTC"] = nxt
    r.market.mids["BTC"] = nxt[-1][1]
    notes = asyncio.run(r.step("majors-breakout"))
    assert any("closed paper (stop)" in n for n in notes)
    t = r.ledgers["majors-breakout"].trades()[0]
    assert t["why"] == "stop" and -0.2035 < t["net_pct"] < -0.199
    assert r.ledgers["majors-breakout"].positions() == {}
    assert "paper   1 closed" in R.report(tmp_path, r.specs)


def _paper_trades(led, n, net):
    for i in range(n):
        led.add_trade({"coin": "BTC", "stage": "paper", "net_pct": net, "pnl_usd": 250 * net, "closed_at": 1.0 + i})


def test_gates(tmp_path, monkeypatch):
    spec = R.DEFAULTS["majors-breakout"]
    monkeypatch.setattr(R, "registry_verdict", lambda _id: "inconclusive")
    led = R.Ledger(tmp_path, spec.name)
    assert R.gate(spec, led.trades(), "paper", armed=False)[0]
    assert not R.gate(spec, led.trades(), "micro", armed=True)[0]            # no paper record
    _paper_trades(led, 20, 0.004)
    assert R.gate(spec, led.trades(), "micro", armed=True)[0]
    assert not R.gate(spec, led.trades(), "micro", armed=False)[0]           # desk not armed
    assert not R.gate(spec, led.trades(), "real", armed=True)[0]             # no micro record
    monkeypatch.setattr(R, "registry_verdict", lambda _id: "killed")
    assert not R.gate(spec, led.trades(), "micro", armed=True)[0]
    led2 = R.Ledger(tmp_path / "b", spec.name)
    monkeypatch.setattr(R, "registry_verdict", lambda _id: "inconclusive")
    _paper_trades(led2, 25, -0.001)
    assert not R.gate(spec, led2.trades(), "micro", armed=True)[0]           # paper lost money


def test_micro_sends_real_orders_and_falls_back(tmp_path, monkeypatch):
    monkeypatch.setattr(R, "registry_verdict", lambda _id: "inconclusive")
    rows = _rows(400, last_moves=(0.06, 0.06, 0.06, 0.06))
    data = {"BTC": rows}
    ex = Exec()
    r = _runner(tmp_path, data, {"BTC": rows[-1][1]}, ex)
    _paper_trades(r.ledgers["majors-breakout"], 20, 0.004)
    R.write_stage(tmp_path, "majors-breakout", "micro")
    asyncio.run(r.step("majors-breakout"))
    assert ex.calls == [("open", "BTC", 40.0)]
    pos = r.ledgers["majors-breakout"].positions()["BTC"]
    assert pos["stage"] == "micro"
    # a failed exit keeps the position and asks for a retry
    nxt = rows + [(rows[-1][0] + dt.timedelta(days=1), rows[-1][1] * 0.80, 1000.0)]
    data["BTC"] = nxt
    r.market.mids["BTC"] = nxt[-1][1]
    ex.fail_close = True
    notes = asyncio.run(r.step("majors-breakout"))
    assert r.retry and "BTC" in r.ledgers["majors-breakout"].positions() and any("not filled" in n for n in notes)
    ex.fail_close = False
    asyncio.run(r.step("majors-breakout"))
    t = [x for x in r.ledgers["majors-breakout"].trades() if x["stage"] == "micro"][0]
    assert t["fee_usd"] == pytest.approx(0.04) and t["pnl_usd"] < 0
    # disarmed: a real stage drops to paper by itself
    ex.armed = False
    notes = asyncio.run(r.step("majors-breakout"))
    assert r.stage("majors-breakout") == "paper" and any("micro -> paper" in n for n in notes)


def test_loss_limit_drops_a_real_stage_to_paper(tmp_path, monkeypatch):
    monkeypatch.setattr(R, "registry_verdict", lambda _id: "inconclusive")
    rows = _rows(400)
    r = _runner(tmp_path, {"BTC": rows}, {"BTC": rows[-1][1]}, Exec())
    led = r.ledgers["majors-breakout"]
    _paper_trades(led, 20, 0.004)
    R.write_stage(tmp_path, "majors-breakout", "micro")
    since = r.stage_since("majors-breakout")
    for i in range(7):
        led.add_trade({"coin": "BTC", "stage": "micro", "net_pct": -0.25, "pnl_usd": -10.0, "closed_at": since + 1 + i})
    notes = asyncio.run(r.step("majors-breakout"))
    assert r.stage("majors-breakout") == "paper" and any("limit" in n for n in notes)
