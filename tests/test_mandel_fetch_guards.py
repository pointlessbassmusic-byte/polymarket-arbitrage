"""The daily and weekly capture fetchers never store a refusal as data (mocked HTTP only, no network).

2026-12-10: Yahoo answered 429 'Too Many Requests' to all 43 symbols of one ``unlock-fetch all`` run and collect_history
replaced every stored ``daily-history-*`` bundle with a zero-row one; the same day Cloudflare answered 403 to every Cboe
delayed chain, which would have left an empty ``options-surface-<day>`` that reads as a fresh capture."""

import httpx
import pytest

from mandel.archive import Archive
from mandel.data import options as options_mod
from mandel.data import social
from mandel.data.fetch import Throttle
from mandel.data.store import ObservationStore
from mandel.ledger import Ledger

DAY = 86400
T0 = 1_600_000_000 - (1_600_000_000 % DAY) + 48600          # 2020-09-13 13:30 UTC: a session-start bar time


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    waits = []
    monkeypatch.setattr(social, "_sleep", lambda s: waits.append(s), raising=False)
    monkeypatch.setattr(social.time, "sleep", lambda s: waits.append(s))       # fetch._get and Throttle pace through time.sleep
    return waits


def _arch(tmp_path, sub="a") -> Archive:
    return Archive(root=tmp_path / sub, ledger=Ledger(tmp_path / sub / "ledger.jsonl"))


def _chart(sym, n):
    ts = [T0 + i * DAY for i in range(n)]
    closes = [100.0 + i for i in range(n)]
    q = {"open": closes, "high": closes, "low": closes, "close": closes, "volume": [1000] * n}
    return httpx.Response(200, json={"chart": {"result": [{"meta": {"symbol": sym, "dataGranularity": "1d"}, "timestamp": ts,
                                                           "indicators": {"quote": [q], "adjclose": [{"adjclose": closes}]}}], "error": None}})


def _throttled(request: httpx.Request) -> httpx.Response:
    """What Yahoo sent on 2026-12-10: 429, text/html, 19 bytes, no Retry-After."""
    return httpx.Response(429, text="Too Many Requests\r\n", headers={"content-type": "text/html"})


def _patch_client(monkeypatch, module, handler):
    real = httpx.Client
    monkeypatch.setattr(module.httpx, "Client", lambda *a, **k: real(transport=httpx.MockTransport(handler), follow_redirects=True))


def test_yahoo_history_retries_a_429_and_falls_back_to_query2(no_sleep):
    calls = []

    def net(request):
        calls.append(request.url.host)
        return _throttled(request) if request.url.host.startswith("query1") else _chart("SPY", 6)

    with httpx.Client(transport=httpx.MockTransport(net)) as c:
        rows = social.yahoo_history("SPY", c, Throttle(0))
    assert len(rows) == 6 and rows[0]["t"] == T0 and rows[-1]["adjclose"] == 105.0
    assert calls == ["query1.finance.yahoo.com", "query2.finance.yahoo.com"] and no_sleep == [2.0]      # one backoff, then the other host


def test_yahoo_history_gives_up_after_its_retries_and_a_404_is_final(no_sleep):
    calls = []

    def down(request):
        calls.append(request.url.host)
        return _throttled(request)

    with httpx.Client(transport=httpx.MockTransport(down)) as c:
        assert social.yahoo_history("SPY", c, Throttle(0)) == []
    assert len(calls) == 4 and no_sleep == [2.0, 4.0, 8.0]                # no wait after the last try
    gone = []
    with httpx.Client(transport=httpx.MockTransport(lambda r: gone.append(r) or httpx.Response(404, json={"chart": {"result": None}}))) as c:
        assert social.yahoo_history("CELG", c, Throttle(0)) == [] and len(gone) == 1


def test_collect_history_keeps_stored_histories_when_yahoo_throttles(tmp_path, monkeypatch):
    a = _arch(tmp_path)
    store = ObservationStore(a)
    good = lambda r: (httpx.Response(200, json={"data": [{"value": "40", "value_classification": "Fear", "timestamp": str(T0)}]})
                      if r.url.host == "api.alternative.me" else _chart(r.url.path.rsplit("/", 1)[-1], 8))
    with monkeypatch.context() as mp:
        _patch_client(mp, social, good)
        first = social.collect_history(store, symbols=("SPY", "^GSPC"))
    assert first["SPY"] == 8 and first["^GSPC"] == 8 and first["fear_greed"] == 1
    before = {n: (a.get(n).rows, a.get(n).sha256) for n in ("daily-history-SPY", "daily-history--GSPC", "crypto-fear-greed-history")}

    with monkeypatch.context() as mp:                       # the whole run is refused: Yahoo 429, alternative.me 503
        _patch_client(mp, social, lambda r: httpx.Response(503, text="") if r.url.host == "api.alternative.me" else _throttled(r))
        out = social.collect_history(store, symbols=("SPY", "^GSPC"))
    fresh = Archive(root=a.root, ledger=a.ledger)                               # as the next process reads the INDEX
    assert {n: (fresh.get(n).rows, fresh.get(n).sha256) for n in before} == before
    assert len(list(fresh.load("daily-history-SPY"))) == 8
    assert out["SPY"] == out["^GSPC"] == out["fear_greed"] == social.UNAVAILABLE

    with monkeypatch.context() as mp:                       # a symbol with nothing stored gets no zero-row bundle either
        _patch_client(mp, social, lambda r: httpx.Response(200, json={"data": []}) if r.url.host == "api.alternative.me" else _throttled(r))
        out = social.collect_history(ObservationStore(_arch(tmp_path, "b")), symbols=("QQQ",))
    assert out["QQQ"] == social.UNAVAILABLE and not (tmp_path / "b" / "data" / "daily-history-QQQ.jsonl.gz").exists()


CLOUDFLARE_403 = httpx.Response(403, text="<!DOCTYPE html><title>Attention Required! | Cloudflare</title>Sorry, you have been blocked",
                                headers={"content-type": "text/html; charset=UTF-8"})
BOOK = {"result": [{"instrument_name": "BTC-25DEC26-90000-C", "bid_price": 0.01, "ask_price": 0.02, "mark_price": 0.015, "mark_iv": 55.0,
                    "open_interest": 10, "volume": 1, "underlying_price": 91000.0, "underlying_index": "BTC-25DEC26",
                    "estimated_delivery_price": 90500.0, "interest_rate": 0.0}]}


def _chain_json(root="SPY"):
    opts = [{"option": f"{root}261218{cp}{int(k * 1000):08d}", "bid": 1.0, "ask": 1.2, "iv": 0.2, "delta": d, "open_interest": 5, "volume": 2}
            for k in (680.0, 690.0, 700.0) for cp, d in (("C", 0.25), ("P", -0.25))]
    return {"timestamp": "2026-12-09 21:00:00", "data": {"current_price": 690.0, "last_trade_time": "2026-12-09T16:00:00", "options": opts}}


def test_collect_options_daily_writes_no_empty_surface_when_every_chain_is_refused(tmp_path, monkeypatch):
    monkeypatch.setenv("MANDEL_CHAIN_SOURCES", "cboe")          # the source as it was before it closed (2026-12-14)
    def net(request):
        if request.url.host == "cdn.cboe.com":             # the 307 to cdn-api.cboe.com the CDN answers since 2026
            return httpx.Response(307, headers={"location": str(request.url).replace("cdn.cboe.com", "cdn-api.cboe.com")})
        if request.url.host == "cdn-api.cboe.com":
            return CLOUDFLARE_403
        return httpx.Response(200, json=BOOK)

    monkeypatch.setattr(options_mod, "_client", lambda: httpx.Client(transport=httpx.MockTransport(net), follow_redirects=True))
    monkeypatch.setattr(options_mod, "Throttle", lambda s: Throttle(0))
    a = _arch(tmp_path)
    out = options_mod.collect_options_daily(ObservationStore(a), capture_day="2026-12-10", symbols=["SPY", "_SPX"], currencies=["BTC"])
    assert out["chains"] == {"SPY": "unavailable", "_SPX": "unavailable"}
    names = {e.name for e in Archive(root=a.root, ledger=a.ledger).entries()}
    assert "options-surface-2026-12-10" not in names                            # no dated bundle: the family's latest day stays the last real capture
    assert isinstance(out["surface_rows"], str) and "no surface bundle" in out["surface_rows"]
    assert {"deribit-book-BTC-2026-12-10", "deribit-surface-BTC-2026-12-10"} <= names and out["deribit"]["BTC"] == 1


def test_collect_options_daily_still_writes_the_surface_when_a_chain_answers(tmp_path, monkeypatch):
    monkeypatch.setenv("MANDEL_CHAIN_SOURCES", "cboe")          # the source as it was before it closed (2026-12-14)
    def net(request):
        if request.url.host.endswith("cboe.com"):
            return httpx.Response(200, json=_chain_json()) if request.url.path.endswith("/SPY.json") else CLOUDFLARE_403
        return httpx.Response(200, json=BOOK)

    monkeypatch.setattr(options_mod, "_client", lambda: httpx.Client(transport=httpx.MockTransport(net), follow_redirects=True))
    monkeypatch.setattr(options_mod, "Throttle", lambda s: Throttle(0))
    a = _arch(tmp_path)
    out = options_mod.collect_options_daily(ObservationStore(a), capture_day="2026-12-10", symbols=["SPY", "_SPX"], currencies=[])
    assert out["chains"] == {"SPY": 6, "_SPX": "unavailable"} and out["surface_rows"] == 1
    row = next(iter(a.load("options-surface-2026-12-10")))["value"]
    assert row["symbol"] == "SPY" and row["quote_date"] == "2026-12-09" and row["expiry"] == "2026-12-18"


def test_collect_options_history_keeps_stored_histories_when_a_source_is_down(tmp_path, monkeypatch):
    up = {"cdn.cboe.com": httpx.Response(200, text="DATE,OPEN,HIGH,LOW,CLOSE\n12/08/2026,17.0,18.0,16.5,17.2\n12/09/2026,17.2,17.9,16.8,17.0\n"),
          "fred.stlouisfed.org": httpx.Response(200, text="observation_date,DTB3\n2026-12-07,3.61\n2026-12-08,3.60\n"),
          "www.deribit.com": httpx.Response(200, json={"result": {"data": [[1796688000000, 40.0, 41.0, 39.0, 40.5]]}})}
    a = _arch(tmp_path)
    store = ObservationStore(a)
    monkeypatch.setattr(options_mod, "Throttle", lambda s: Throttle(0))
    monkeypatch.setattr(options_mod, "_client", lambda: httpx.Client(transport=httpx.MockTransport(lambda r: up[r.url.host])))
    first = options_mod.collect_options_history(store, indices=["VIX"], fred=["DTB3"], currencies=["BTC"])
    assert first == {"VIX": 2, "DTB3": 2, "DVOL-BTC": 1}
    names = ("cboe-VIX-history", "fred-DTB3", "deribit-dvol-BTC-history")
    before = {n: (a.get(n).rows, a.get(n).sha256) for n in names}

    monkeypatch.setattr(options_mod, "_client", lambda: httpx.Client(transport=httpx.MockTransport(
        lambda r: CLOUDFLARE_403 if r.url.host == "cdn.cboe.com" else httpx.Response(503, text="Service Unavailable"))))
    out = options_mod.collect_options_history(store, indices=["VIX"], fred=["DTB3"], currencies=["BTC"])
    fresh = Archive(root=a.root, ledger=a.ledger)
    assert {n: (fresh.get(n).rows, fresh.get(n).sha256) for n in names} == before
    assert out == {"VIX": options_mod.UNAVAILABLE, "DTB3": options_mod.UNAVAILABLE, "DVOL-BTC": options_mod.UNAVAILABLE}


# ------------------------------------------------------------------------- sources that are closed, not refused --

def test_no_request_reaches_cboes_delayed_quotes_or_reddit_unless_the_env_names_them(tmp_path, monkeypatch):
    """2026-12-14. Cboe's delayed-quote endpoint refuses this client (403) and its terms prohibit automated extraction;
    Reddit retired its RSS feeds. Until this change the box still sent 14 and 20 requests a night to them."""
    monkeypatch.delenv("MANDEL_CHAIN_SOURCES", raising=False)
    monkeypatch.delenv("MANDEL_SOCIAL_SOURCES", raising=False)
    hosts = []

    def net(request):
        hosts.append(request.url.host)
        return httpx.Response(200, json=BOOK)

    monkeypatch.setattr(options_mod, "_client", lambda: httpx.Client(transport=httpx.MockTransport(net), follow_redirects=True))
    monkeypatch.setattr(options_mod, "Throttle", lambda s: Throttle(0))
    assert options_mod.chain_sources() == () and social.social_sources() == ()
    a = _arch(tmp_path)
    out = options_mod.collect_options_daily(ObservationStore(a), capture_day="2026-12-14", symbols=["SPY", "_SPX"], currencies=["BTC"])
    assert out["chains"] == {"SPY": "closed", "_SPX": "closed"} and out["chain_source"] == options_mod.CBOE_CHAINS_CLOSED
    assert "no surface bundle" in out["surface_rows"] and out["deribit"]["BTC"] == 1      # the rest of the step still runs
    assert hosts and not [h for h in hosts if "cboe" in h]
    names = {e.name for e in Archive(root=a.root, ledger=a.ledger).entries()}
    assert not [n for n in names if n.startswith(("options-chain-", "options-surface-"))]
    with httpx.Client(transport=httpx.MockTransport(net)) as c:
        n = len(hosts)
        assert options_mod.cboe_chain("SPY", c, Throttle(0)) is None                      # the one door to the endpoint, shut
        assert social.reddit_feed("wallstreetbets", "new", c, Throttle(0)) is None
        assert len(hosts) == n
    monkeypatch.setenv("MANDEL_CHAIN_SOURCES", " CBOE , alpaca")
    monkeypatch.setenv("MANDEL_SOCIAL_SOURCES", "reddit")
    assert options_mod.chain_sources() == ("cboe", "alpaca") and social.social_sources() == ("reddit",)


def test_the_daily_run_row_names_the_closed_sources(tmp_path, monkeypatch):
    from mandel.live import capture as C
    monkeypatch.delenv("MANDEL_CHAIN_SOURCES", raising=False)
    monkeypatch.delenv("MANDEL_SOCIAL_SOURCES", raising=False)
    monkeypatch.setattr(C, "OUT", tmp_path)
    C.run_steps([["-c", "print('ok')"]], "daily.jsonl")
    C.run_steps([["-c", "print('ok')"]], "weekly.jsonl")
    import json as _json
    daily = _json.loads((tmp_path / "daily.jsonl").read_text())
    assert set(daily["sources_closed"]) == {"cboe-delayed-chains", "reddit-rss"} and daily["steps"][0]["rc"] == 0
    assert "403" in daily["sources_closed"]["cboe-delayed-chains"] and "retired" in daily["sources_closed"]["reddit-rss"]
    assert "sources_closed" not in _json.loads((tmp_path / "weekly.jsonl").read_text())
    monkeypatch.setenv("MANDEL_CHAIN_SOURCES", "cboe")
    assert set(C.sources_closed()) == {"reddit-rss"}


def test_social_capture_with_reddit_closed_sends_it_nothing_and_files_stocktwits_rows_under_their_own_name(tmp_path, monkeypatch):
    monkeypatch.delenv("MANDEL_SOCIAL_SOURCES", raising=False)
    monkeypatch.delenv("X_BEARER_TOKEN", raising=False)
    hosts = []
    msg = {"id": 1, "created_at": "2026-12-14T15:00:00Z", "body": "$SPY calls", "user": {"username": "u", "followers": 1},
           "symbols": [{"symbol": "SPY"}], "entities": {"sentiment": {"basic": "Bullish"}}, "likes": {"total": 0}}

    def net(request):
        hosts.append(request.url.host)
        if request.url.host == "api.stocktwits.com":
            return httpx.Response(200, json={"messages": [msg]})
        return httpx.Response(404, json={})

    real = httpx.Client
    monkeypatch.setattr(social.httpx, "Client", lambda *a, **k: real(transport=httpx.MockTransport(net)))
    monkeypatch.setattr(social, "Throttle", lambda s: Throttle(0))
    a = _arch(tmp_path)
    out = social.collect_social(ObservationStore(a), capture_day="2026-12-14", watchlist=["SPY"], crypto_st=[], yahoo=[])
    assert not [h for h in hosts if "reddit" in h] and "api.stocktwits.com" in hosts
    assert out["bundles"]["reddit"] == social.REDDIT_CLOSED and out["reddit_feeds_refused"] == 0
    assert out["derived_family"] == "stocktwits-derived"
    names = {e.name for e in Archive(root=a.root, ledger=a.ledger).entries()}
    assert "stocktwits-derived-2026-12-14" in names and "social-stocktwits-2026-12-14" in names
    assert not [n for n in names if n.startswith(("social-derived-", "social-reddit-"))]
    rows = [r["value"] for r in a.load("stocktwits-derived-2026-12-14")]
    assert rows and {r["source"] for r in rows} == {"stocktwits"}


def test_the_social_harness_does_not_read_stocktwits_only_days_into_the_reddit_record(tmp_path):
    from mandel.experiments import run as RUN
    a = _arch(tmp_path)
    for day in ("2026-11-16", "2026-12-10", "2026-12-11"):
        a.store(f"social-derived-{day}", "data", [{"value": {"source": "stocktwits", "ticker": "SPY", "day": day, "mentions": 3}}], recipe="test")
    got = [r["value"]["day"] for r in RUN._social_derived(a)]
    assert got == ["2026-11-16"]                                   # ledger seq 6995: the record ends with the last Reddit day
    assert len(list(RUN._load_many(a, "social-derived-*"))) == 3   # nothing was deleted: the bundles are still there
