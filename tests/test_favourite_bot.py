import asyncio
import datetime as dt
import json

import httpx

from cryptobot import favourite_bot as F

OPEN = dt.datetime(2026, 12, 9, 21, 0, tzinfo=dt.timezone.utc)
CLOSE = OPEN + dt.timedelta(hours=25)
DECIDE = (CLOSE - dt.timedelta(hours=25 * 0.25)).timestamp()


def _m(ticker, bid, ask, open_=OPEN, close=CLOSE, result=None):
    return {"ticker": ticker, "event_ticker": "KXBTCD-26DEC1017", "open_time": open_.isoformat().replace("+00:00", "Z"),
            "close_time": close.isoformat().replace("+00:00", "Z"), "yes_bid_dollars": f"{bid:.4f}",
            "yes_ask_dollars": f"{ask:.4f}", "result": result}


def test_rule():
    assert F.favourite(0.90, 0.92) == ("yes", 0.92, 0.91)
    side, price, mid = F.favourite(0.05, 0.08)
    assert side == "no" and abs(price - 0.95) < 1e-9 and abs(mid - 0.935) < 1e-9
    assert F.favourite(0.88, 0.95) is None              # spread 7c
    assert F.favourite(0.97, 0.99) is None              # mid 0.98 above the band
    assert F.favourite(0.50, 0.52) is None
    hourly = _m("H", 0.9, 0.92, open_=CLOSE - dt.timedelta(hours=1))
    assert F.decision_ts(hourly) is None
    assert abs(F.decision_ts(_m("D", 0.9, 0.92)) - DECIDE) < 1


def test_pick_window_and_plan():
    ms = [_m("A", 0.90, 0.92), _m("B", 0.04, 0.06), _m("C", 0.40, 0.45)]
    assert F.pick(ms, DECIDE - 60, 900) == []
    c = F.pick(ms, DECIDE + 30, 900)
    assert [x["ticker"] for x in c] == ["A", "B"] and c[1]["side"] == "no"
    assert F.pick(ms, DECIDE + 901, 900) == []
    n = F.plan(c, 25.0)
    assert all(k * (x["ask"] + F.fee_per_contract(x["ask"])) <= 12.5 for k, x in zip(n, c)) and n == [13, 12]
    assert F.order_fee(0.95, 13) == 0.05


def test_depth():
    assert F.ask_depth({"orderbook": {"yes": [[88, 5], [90, 12]], "no": [[3, 7], [8, 40]]}}, "yes") == 40
    assert F.ask_depth({"orderbook": {"yes_dollars": [["0.9000", 12]], "no_dollars": []}}, "no") == 12


def _client(markets, settled=None, orders=None):
    def h(req):
        p = req.url.path
        if p.endswith("/markets") and req.method == "GET":
            return httpx.Response(200, json={"markets": markets, "cursor": ""})
        if p.endswith("/orderbook"):
            return httpx.Response(200, json={"orderbook": {"yes": [[90, 3]], "no": [[8, 20]]}})
        if "/markets/" in p:
            t = p.rsplit("/", 1)[1]
            return httpx.Response(200, json={"market": {"ticker": t, "result": (settled or {}).get(t)}})
        if p.endswith("/portfolio/orders"):
            body = json.loads(req.content)
            (orders if orders is not None else []).append(body)
            return httpx.Response(201, json={"order": {"order_id": "o1", "status": "executed"}})
        if p.endswith("/portfolio/fills"):
            k = orders[-1]["count"] if orders else 13
            return httpx.Response(200, json={"fills": [{"count": k, "yes_price": 92, "no_price": 8}]})
        return httpx.Response(404)
    return httpx.AsyncClient(transport=httpx.MockTransport(h))


def test_shadow_then_settle(tmp_path):
    ms = [_m("A", 0.90, 0.92), _m("B", 0.04, 0.06)]
    t = {"now": DECIDE + 10}
    bot = F.FavouriteBot(tmp_path, F.FavConfig(), client=_client(ms, {"A": "yes", "B": "yes"}), env={}, now=lambda: t["now"])
    assert asyncio.run(bot.step()) == 2
    assert asyncio.run(bot.step()) == 0                  # once per strike
    rows = F.read_jsonl(tmp_path / "favourite" / "decisions.jsonl")
    assert {r["mode"] for r in rows} == {"shadow"} and rows[0]["depth_at_ask"] == 20 and "filled" not in rows[0]
    t["now"] = CLOSE.timestamp() + 600
    assert asyncio.run(bot.settle()) == 2
    r = F.report(tmp_path)
    assert r["shadow"]["n"] == 2 and r["shadow"]["hit"] == 0.5 and "pnl_usd" not in r["shadow"]
    assert "shadow" in F.render(r)


def test_live_gate(tmp_path):
    reg = tmp_path / "reg.yaml"
    env = {"CRYPTOBOT_ARM_LIVE": "yes", "CRYPTOBOT_KALSHI_KEY_ID": "k", "CRYPTOBOT_KALSHI_KEY_PEM": "pem"}
    reg.write_text(f"- id: {F.HYP_ID}\n  verdict: inconclusive\n")
    bot = F.FavouriteBot(tmp_path, F.FavConfig(live=True), client=_client([]), env=env, registry=reg)
    ok, why = bot.live_gate()
    assert not ok and "inconclusive" in why
    assert not F.FavouriteBot(tmp_path, F.FavConfig(live=False), client=_client([]), env=env, registry=reg).live_gate()[0]
    reg.write_text(f"- id: {F.HYP_ID}\n  verdict: alive\n")
    assert bot.live_gate() == (True, "pilot")
    assert not F.FavouriteBot(tmp_path, F.FavConfig(live=True), client=_client([]), env={}, registry=reg).live_gate()[0]
    (tmp_path / "favourite" / "settled.jsonl").write_text(
        json.dumps({"mode": "pilot", "filled": 10, "pnl_usd": -100.5, "event": "E1"}) + "\n")
    ok, why = bot.live_gate()
    assert not ok and "loss" in why


def test_pilot_orders(tmp_path, monkeypatch):
    reg = tmp_path / "reg.yaml"
    reg.write_text(f"- id: {F.HYP_ID}\n  verdict: alive\n")
    monkeypatch.setattr("cryptobot.execution.kalshi_perps.sign", lambda pem, msg: "sig")
    env = {"CRYPTOBOT_ARM_LIVE": "yes", "CRYPTOBOT_KALSHI_KEY_ID": "k", "CRYPTOBOT_KALSHI_KEY_PEM": "pem"}
    sent = []
    t = {"now": DECIDE + 10}
    bot = F.FavouriteBot(tmp_path, F.FavConfig(live=True), client=_client([_m("A", 0.90, 0.92)], {"A": "yes"}, sent),
                         env=env, now=lambda: t["now"], registry=reg)
    assert asyncio.run(bot.step()) == 1
    assert sent and sent[0]["side"] == "yes" and sent[0]["yes_price"] == 92 and sent[0]["time_in_force"] == "immediate_or_cancel"
    assert sent[0]["count"] * 0.92 <= 25
    row = F.read_jsonl(tmp_path / "favourite" / "decisions.jsonl")[0]
    assert row["mode"] == "pilot" and row["filled"] == sent[0]["count"] == 27 and row["fill_px"] == 0.92
    t["now"] = CLOSE.timestamp() + 600
    asyncio.run(bot.settle())
    r = F.report(tmp_path)
    assert abs(r["pilot"]["pnl_usd"] - (27 * 0.08 - row["fee_usd"])) < 1e-9 and r["fill_rate"] == 1.0
