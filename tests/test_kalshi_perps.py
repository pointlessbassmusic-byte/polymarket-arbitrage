"""Kalshi perpetuals: signing, IOC order payloads and fills, positions,
balance, the market-data adapter and venue wiring."""
import json
import pickle
import time

import pytest

from cryptobot.data.geckoterminal import Candle
from cryptobot.data.kalshi_perps import KalshiMarketData
from cryptobot.execution.kalshi_perps import (
    CONTRACTS, US_COINS, KalshiExecConfig, KalshiPerpsExecutor, SizeTooSmall, presign_text)


class Resp:
    def __init__(self, body, status=200):
        self.body, self.status_code = body, status
        self.content = json.dumps(body).encode()
        self.text = self.content.decode()

    def json(self):
        return self.body

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(self.status_code)


class FakeHttp:
    def __init__(self, routes):
        self.routes = routes          # (method, path-suffix) -> body or callable(json)
        self.calls = []

    async def request(self, method, url, params=None, json=None, headers=None):
        self.calls.append((method, url, params, json, headers))
        for (m, suffix), body in self.routes.items():
            if m == method and url.endswith(suffix):
                return Resp(body(json) if callable(body) else body)
        return Resp({"error": "no route"}, 404)

    async def get(self, url, params=None):
        return await self.request("GET", url, params=params)

    async def aclose(self):
        pass


def armed(monkeypatch, http, **kw):
    monkeypatch.setenv("CRYPTOBOT_ARM_LIVE", "yes")
    return KalshiPerpsExecutor(KalshiExecConfig(live=True, **kw), client=http, key_id="kid",
                               key_pem="-----BEGIN PRIVATE KEY-----\\nabc\\n-----END PRIVATE KEY-----")


def test_presign_text_drops_query_and_keeps_prefix():
    assert presign_text(1700000000000, "get", "/trade-api/v2/margin/orders?limit=5") == \
        "1700000000000GET/trade-api/v2/margin/orders"


def test_contract_units_match_kalshi_market_listing():
    """GET /margin/markets 2026-10-08: KXDOGEPERP contract_size 100 x 1,
    KXKSHIBPERP 1000 x 1000 (1K kSHIB = 1M SHIB), KXKPEPEPERP 1000 x 1000."""
    assert CONTRACTS["DOGE"].units_per_contract == 100.0
    assert CONTRACTS["kSHIB"].units_per_contract == 1_000.0
    assert CONTRACTS["kPEPE"].units_per_contract == 1_000.0
    assert CONTRACTS["US500"].units_per_contract == 0.001 and CONTRACTS["GOLD"].units_per_contract == 0.001
    assert CONTRACTS["BTC"].units_per_contract == 0.0001 and CONTRACTS["ETH"].units_per_contract == 0.001
    assert CONTRACTS["BTC"].ticker == "KXBTCPERP" and "BTC" not in US_COINS
    assert US_COINS == ("DOGE", "kSHIB")                                     # index/metals are not in the universe


@pytest.mark.asyncio
async def test_open_short_sends_ioc_ask_at_contract_price(monkeypatch):
    def create(body):
        assert body["side"] == "ask" and body["time_in_force"] == "immediate_or_cancel"
        assert body["count"] == "35" and body["reduce_only"] is False
        assert body["ticker"] == "KXDOGEPERP" and body["price"] == "8.3580"   # 8.40 contract x (1 - 0.5%)
        return {"order_id": "o1", "fill_count": "35.00", "remaining_count": "0.00",
                "average_fill_price": "8.3900", "average_fee_paid": "0.003356"}
    http = FakeHttp({("POST", "/margin/orders"): create})
    monkeypatch.setattr("cryptobot.execution.kalshi_perps.sign", lambda pem, msg: "sig")
    ex = armed(monkeypatch, http, max_trade_usd=5000)
    fill = await ex.open_short("DOGE", 300.0, 0.084)          # $300 / $8.40 = 35 contracts
    assert fill.qty == pytest.approx(3500.0) and fill.price == pytest.approx(0.0839)
    assert fill.fee_usd == pytest.approx(35 * 0.003356) and fill.order_id == "o1"
    headers = http.calls[0][4]
    assert headers["KALSHI-ACCESS-KEY"] == "kid" and headers["KALSHI-ACCESS-SIGNATURE"] == "sig"


@pytest.mark.asyncio
async def test_unfilled_ioc_raises_and_close_is_reduce_only_bid(monkeypatch):
    http = FakeHttp({("POST", "/margin/orders"): lambda b: {"order_id": "o2", "fill_count": "0.00",
                                                              "remaining_count": "0.00"}})
    monkeypatch.setattr("cryptobot.execution.kalshi_perps.sign", lambda pem, msg: "sig")
    ex = armed(monkeypatch, http, max_trade_usd=5000)
    with pytest.raises(RuntimeError, match="did not fill"):
        await ex.close("DOGE", 3500.0, 0.084)
    body = http.calls[0][3]
    assert body["side"] == "bid" and body["reduce_only"] is True and body["count"] == "35"
    assert body["price"] == "8.4420"                                  # 8.40 x (1 + 0.5%)


@pytest.mark.asyncio
async def test_sub_contract_slot_raises_without_sending(monkeypatch):
    http = FakeHttp({})
    ex = armed(monkeypatch, http, max_trade_usd=5000)
    with pytest.raises(SizeTooSmall):
        await ex.open_short("DOGE", 5.0, 0.084)
    assert http.calls == []


@pytest.mark.asyncio
async def test_positions_and_balance(monkeypatch):
    http = FakeHttp({
        ("GET", "/margin/positions"): {"positions": [
            {"market_ticker": "KXDOGEPERP", "position": "-35.00", "entry_price": "8.39"},
            {"market_ticker": "KXKSHIBPERP", "position": "10.00"},
            {"market_ticker": "KXZECPERP", "position": "-1.00"}]},   # not in the contract table: ignored
        ("GET", "/margin/balance"): {"settled_funds": "900.0000", "subaccount_balances": [
            {"subaccount": 0, "account_equity": "950.00", "available_balance": "600.00",
             "maintenance_margin": "120.00", "initial_margin": "300.00", "position_value": "-294.00"}]},
    })
    monkeypatch.setattr("cryptobot.execution.kalshi_perps.sign", lambda pem, msg: "sig")
    ex = armed(monkeypatch, http)
    assert await ex.positions() == {"DOGE": -3500.0, "kSHIB": 10_000.0}
    bal = await ex.balance()
    assert bal["total_usd_balance"] == 950.0 and bal["available_margin"] == 600.0


def test_dry_run_without_arming(monkeypatch):
    monkeypatch.delenv("CRYPTOBOT_ARM_LIVE", raising=False)
    ex = KalshiPerpsExecutor(KalshiExecConfig(live=True), client=FakeHttp({}), key_id="k", key_pem="p")
    assert not ex.armed and ex.has_key


def test_sign_round_trip_with_ed25519_key():
    """Skips where the cryptography build is unusable (missing cffi; the
    failure there is a Rust panic, not a Python exception)."""
    import base64
    pytest.importorskip("_cffi_backend")
    try:
        from cryptography.hazmat.primitives import serialization
        from cryptography.hazmat.primitives.asymmetric import ed25519
        key = ed25519.Ed25519PrivateKey.generate()
        pem = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                serialization.NoEncryption()).decode()
        from cryptobot.execution.kalshi_perps import sign
        sig = sign(pem, "1700000000000POST/trade-api/v2/margin/orders")
    except Exception as exc:
        pytest.skip(f"cryptography unusable here: {exc}")
    key.public_key().verify(base64.b64decode(sig), b"1700000000000POST/trade-api/v2/margin/orders")


class Meta:
    def __init__(self, symbol):
        self.symbol = symbol


MARKETS = {"markets": [
    {"ticker": "KXDOGEPERP", "status": "active", "bid": "8.4446", "ask": "8.4513", "price": "8.4406"},
    {"ticker": "KXKSHIBPERP", "status": "active", "bid": "5.3164", "ask": "5.3199", "price": "5.3183"},
    {"ticker": "KXKPEPEPERP", "status": "inactive", "bid": "0", "ask": "0", "price": "0"}]}


@pytest.mark.asyncio
async def test_market_data_divides_contract_prices_and_seeds_history(tmp_path):
    day = 86400
    t0 = 1_780_000_000 - (1_780_000_000 % day)
    seed = {"DOGE": (Meta("DOGE"), [Candle(ts=t0 + i * day, open=0.1, high=0.11, low=0.09, close=0.1, volume_usd=1e6)
                                    for i in range(5)])}
    p = tmp_path / "seed.pkl"
    p.write_bytes(pickle.dumps(seed))
    http = FakeHttp({
        ("GET", "/margin/markets"): MARKETS,
        ("GET", "/candlesticks"): {"candlesticks": [
            {"end_period_ts": t0 + 4 * day, "price": {"open": "8.0", "high": "8.5", "low": "7.9", "close": "8.4"},
             "volume_notional_value_dollars": "100000"},
            {"end_period_ts": t0 + 5 * day, "price": {"open": "8.4", "high": "8.6", "low": "8.3", "close": "8.5"},
             "volume_notional_value_dollars": "120000"}]},
        ("GET", "/margin/funding_rates/estimate"): {"funding_rate": 0.00024, "market_ticker": "KXDOGEPERP"},
    })
    md = KalshiMarketData(history_seed=p, client=http)
    cs = await md.candles("DOGE")
    assert [c.ts for c in cs] == [t0 + i * day for i in range(5)]       # 3 seed days + 2 Kalshi days
    assert cs[3].close == pytest.approx(0.084) and cs[3].volume_usd == 100000.0
    mids = await md.all_mids()
    assert mids["DOGE"] == pytest.approx((8.4446 + 8.4513) / 2 / 100) and "kPEPE" not in mids
    assert mids["kSHIB"] == pytest.approx((5.3164 + 5.3199) / 2 / 1000)
    assert await md.universe() == ["DOGE", "kSHIB"]
    rates = await md.funding_rates()
    assert rates["DOGE"] == pytest.approx(0.00024 / 8)
    assert await md.margin_rates() == {}


def test_build_kalshi_venue(tmp_path, monkeypatch):
    from cryptobot import perp_bot as PB
    monkeypatch.delenv("CRYPTOBOT_ARM_LIVE", raising=False)
    bot = PB.build({"perp": {"venue": "kalshi"}, "allocation": {"carry": 0.0, "bounce_short": 1.0}}, tmp_path)
    assert tuple(bot.cfg.coins) == US_COINS
    assert isinstance(bot.executor, KalshiPerpsExecutor) and isinstance(bot.client, KalshiMarketData)
    assert bot.cfg.taker_fee == 0.0010 and bot.cfg.min_fee_per_lot == 0.0
    assert bot.cfg.contract_units == {"DOGE": 100.0, "kSHIB": 1000.0}


def test_kalshi_preflight_lines():
    from cryptobot import desk as D
    cfg = {"perp": {"venue": "kalshi", "live": True, "max_trade_usd": 500},
           "allocation": {"carry": 0.0, "bounce_short": 1.0}, "risk": {"bankroll_usd": 200}}
    env = {"CRYPTOBOT_ARM_LIVE": "yes", "CRYPTOBOT_KALSHI_KEY_ID": "k", "CRYPTOBOT_KALSHI_KEY_PEM": "p"}
    plan = D.capital_plan(cfg)
    assert plan["kalshi_usd"] == 200 and plan["coinbase_usd"] == 0 and plan["bounce_slot"] == 100
    checks = D.preflight(cfg, env, {"kalshi_usd": 250.0},
                         {"DOGE": 8.44, "kSHIB": 5.32, "_inactive": ["kPEPE"], "_enabled": True})
    names = {n: ok for n, ok, _ in checks}
    assert names["Kalshi API key id + private key PEM"] is True
    assert names["each live slot ($50 at 50% deployed) buys at least one contract"] is True
    assert names["Kalshi perps enabled for this account"] is True
    assert names["kalshi_usd >= $200.00"] is True
    assert not any("Coinbase" in n or "Hyperliquid" in n for n in names)


@pytest.mark.asyncio
async def test_signed_path_tolerates_trailing_slash_in_base_url(monkeypatch):
    seen = {}
    def fake_sign(pem, msg):
        seen["msg"] = msg
        return "sig"
    monkeypatch.setattr("cryptobot.execution.kalshi_perps.sign", fake_sign)
    http = FakeHttp({("GET", "/margin/enabled"): {"enabled": True}})
    ex = armed(monkeypatch, http, base_url="https://external-api.demo.kalshi.co/trade-api/v2/")
    assert await ex.enabled() is True
    assert seen["msg"].endswith("GET/trade-api/v2/margin/enabled")
    assert http.calls[0][1] == "https://external-api.demo.kalshi.co/trade-api/v2/margin/enabled"


def test_size_too_small_is_shared_across_venues():
    from cryptobot.execution import coinbase_futures, kalshi_perps, perp_exchange
    assert coinbase_futures.SizeTooSmall is kalshi_perps.SizeTooSmall is perp_exchange.SizeTooSmall


@pytest.mark.asyncio
async def test_mids_refuse_a_one_sided_or_wide_book_and_hold_back_jumps():
    """2026-10-29: the DOGE perp had no ask for two hours and the old mid
    (the listing's 'price' fallback) stopped a paper short at 4.6e12."""
    from cryptobot.data import kalshi_perps as KP
    rows = {"markets": [
        {"ticker": "KXDOGEPERP", "status": "active", "bid": "7.4400", "ask": None, "price": "456000000000000"},
        {"ticker": "KXKSHIBPERP", "status": "active", "bid": "5.0", "ask": "5.3", "price": "5.1"}]}
    http = FakeHttp({("GET", "/margin/markets"): rows})
    md = KalshiMarketData(client=http)
    assert await md.all_mids() == {}                     # no ask; 6% wide
    assert KP.book_mid({"bid": "8.0", "ask": "7.9"}) is None and KP.book_mid({"bid": "8.0", "ask": "8.01"}) == pytest.approx(8.005)

    md = KalshiMarketData(client=FakeHttp({("GET", "/margin/markets"): MARKETS}))
    assert "DOGE" in await md.all_mids()
    jumped = {"markets": [dict(MARKETS["markets"][0], bid="16.0", ask="16.01")]}
    for i in range(KP.CONFIRM):
        md._markets = (time.time(), {m["ticker"]: m for m in jumped["markets"]})
        got = await md.all_mids()
        assert ("DOGE" in got) == (i == KP.CONFIRM - 1)  # a doubling is used only on the third reading
    assert got["DOGE"] == pytest.approx(16.005 / 100)


@pytest.mark.asyncio
async def test_long_orders_mirror_the_short_ones(monkeypatch):
    """open_long buys (IOC bid above the mid); close_long sells reduce-only below it."""
    assert CONTRACTS["SOL"].units_per_contract == 0.1 and CONTRACTS["XRP"].units_per_contract == 1.0
    seen = []

    def create(body):
        seen.append(body)
        return {"order_id": f"o{len(seen)}", "fill_count": body["count"], "remaining_count": "0.00",
                "average_fill_price": "9.0100" if body["side"] == "bid" else "8.9900", "average_fee_paid": "0.0036"}
    http = FakeHttp({("POST", "/margin/orders"): create})
    monkeypatch.setattr("cryptobot.execution.kalshi_perps.sign", lambda pem, msg: "sig")
    ex = armed(monkeypatch, http, max_trade_usd=300)
    fill = await ex.open_long("BTC", 40.0, 90_000.0)          # $9 a contract: 4 contracts
    assert seen[0]["side"] == "bid" and seen[0]["reduce_only"] is False and seen[0]["count"] == "4"
    assert seen[0]["ticker"] == "KXBTCPERP" and seen[0]["price"] == "9.0450"   # 9.00 x (1 + 0.5%)
    assert fill.side == "long" and fill.qty == pytest.approx(0.0004) and fill.price == pytest.approx(90_100.0)
    out = await ex.close_long("BTC", fill.qty, 90_000.0)
    assert seen[1]["side"] == "ask" and seen[1]["reduce_only"] is True and seen[1]["count"] == "4"
    assert seen[1]["price"] == "8.9550" and out.price == pytest.approx(89_900.0)
    with pytest.raises(SizeTooSmall):
        await ex.open_long("BTC", 5.0, 90_000.0)


def test_long_orders_are_dry_run_when_not_armed(monkeypatch):
    import asyncio
    monkeypatch.delenv("CRYPTOBOT_ARM_LIVE", raising=False)
    ex = KalshiPerpsExecutor(KalshiExecConfig(live=True), client=FakeHttp({}), key_id="kid", key_pem="pem")
    fill = asyncio.run(ex.open_long("ETH", 40.0, 3000.0))
    assert fill.dry_run and ex._c.calls == []


LIVE45 = {"perp": {"venue": "kalshi", "live": True, "max_trade_usd": 500},
          "allocation": {"carry": 0.0, "bounce_short": 1.0}, "risk": {"bankroll_usd": 45}}
LIVE_ENV = {"CRYPTOBOT_ARM_LIVE": "yes", "CRYPTOBOT_KALSHI_KEY_ID": "k", "CRYPTOBOT_KALSHI_KEY_PEM": "p"}
SIZES = {"DOGE": 4.75, "kSHIB": 3.13, "US500": 12.92, "BTC": 4.48, "_inactive": ["kPEPE"], "_enabled": True}


def _gate_inputs(monkeypatch, sizes, balances):
    from cryptobot import desk as D

    async def prices(cfg, env):
        return sizes

    async def bal(cfg, env):
        return balances
    monkeypatch.setattr(D, "kalshi_contract_prices", prices)
    monkeypatch.setattr(D, "read_balances", bal)
    return D


def test_preflight_ignores_contracts_the_bounce_short_never_trades():
    from cryptobot import desk as D
    assert all(ok for _, ok, _ in D.preflight(LIVE45, LIVE_ENV, {"kalshi_usd": 52.0}, SIZES))      # US500 at 12.92 > the 11.25 slot
    assert not all(ok for _, ok, _ in D.preflight(LIVE45, LIVE_ENV, {"kalshi_usd": 52.0}, {**SIZES, "DOGE": 11.30}))


@pytest.mark.asyncio
async def test_real_gate_enforces_the_preflight_and_fails_closed(monkeypatch):
    D = _gate_inputs(monkeypatch, SIZES, {"kalshi_usd": 52.0})
    assert await D.real_gate(LIVE45, LIVE_ENV) == (True, "")
    _gate_inputs(monkeypatch, SIZES, {"kalshi_usd": 30.0})
    ok, why = await D.real_gate(LIVE45, LIVE_ENV)
    assert not ok and "kalshi_usd >= $45.00" in why
    _gate_inputs(monkeypatch, SIZES, {})                                                            # balance unreadable
    assert not (await D.real_gate(LIVE45, LIVE_ENV))[0]
    _gate_inputs(monkeypatch, {k: v for k, v in SIZES.items() if k != "DOGE"}, {"kalshi_usd": 52.0})
    assert "no Kalshi price for DOGE" in (await D.real_gate(LIVE45, LIVE_ENV))[1]


@pytest.mark.asyncio
async def test_gate_stands_on_every_switch_to_real_and_never_on_paper():
    from fastapi.testclient import TestClient
    from cryptobot import desk as D
    from cryptobot.dashboard import create_app, gated_set_mode

    class Bot:
        mode, real_armed = "sim", True

        def set_mode(self, mode):
            self.mode = mode
            return True, ""

        def state(self):
            return {}

        async def real_gate(self):
            return False, "preflight not passed: x"
    bot = Bot()
    assert await gated_set_mode(bot, "real") == (False, "preflight not passed: x") and bot.mode == "sim"
    h = {"x-dashboard-token": "tok"}
    c = TestClient(D.create_desk_app({"bounce": bot}, "tok", {"testserver"}))
    r = c.post("/api/strategy_mode", json={"strategy": "bounce", "mode": "real"}, headers=h)
    assert r.status_code == 400 and "preflight" in r.json()["error"] and bot.mode == "sim"
    r = c.post("/bounce/api/mode", json={"mode": "real"}, headers=h)                                # the bot's own page
    assert r.json()["ok"] is False and bot.mode == "sim"
    bot.mode = "real"
    assert c.post("/api/strategy_mode", json={"strategy": "bounce", "mode": "sim"}, headers=h).json()["mode"] == "sim"


def test_status_says_when_the_bounce_short_is_already_real(tmp_path):
    from cryptobot import desk as D
    assert D.real_mode_now(LIVE45, LIVE_ENV, tmp_path) is False
    (tmp_path / "perp_mode.json").write_text('{"mode": "real"}')
    assert D.real_mode_now(LIVE45, LIVE_ENV, tmp_path) is True and D.real_mode_now(LIVE45, {}, tmp_path) is False
    out = D.render_preflight(LIVE45, [("x", False, "fix")], True)
    assert "NOT ready" in out and "REAL mode now" in out and "paper trading only" not in out
