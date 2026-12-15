"""The daily and weekly capture fetchers never store a refusal as data (mocked HTTP only, no network).

2026-12-10: Yahoo answered 429 'Too Many Requests' to all 43 symbols of one ``unlock-fetch all`` run and collect_history
replaced every stored ``daily-history-*`` bundle with a zero-row one; the same day Cloudflare answered 403 to every Cboe
delayed chain, which would have left an empty ``options-surface-<day>`` that reads as a fresh capture."""

import os
import sys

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


# ------------------------------------------------------------ a refusal is recorded, and asked only once --

def test_a_refusing_host_is_asked_once_and_a_throttling_one_is_retried(no_sleep):
    from mandel.data import fetch
    for code in fetch.REFUSED:
        seen = []
        with httpx.Client(transport=httpx.MockTransport(lambda r: seen.append(r) or httpx.Response(code, json={}))) as c:  # noqa: B023
            assert fetch._get(c, "https://api.stocktwits.com/api/2/streams/trending.json", None, Throttle(0)) is None
        assert len(seen) == 1, code                                # until 2026-12-15: four requests to a host that said no
    for code in (429, 500, 503):
        seen = []
        with httpx.Client(transport=httpx.MockTransport(lambda r: seen.append(r) or httpx.Response(code, json={}))) as c:  # noqa: B023
            assert fetch._get(c, "https://api.stocktwits.com/x.json", None, Throttle(0)) is None
        assert len(seen) == 4, code
    answers = iter([httpx.Response(503), httpx.Response(200, json={"ok": 1})])
    with httpx.Client(transport=httpx.MockTransport(lambda r: next(answers))) as c:
        assert fetch._get(c, "https://api.stocktwits.com/x.json", None, Throttle(0)) == {"ok": 1}


@pytest.fixture
def notes(tmp_path, monkeypatch):
    """fetchlog installed in this process on a fresh notes file; httpx.Client.send is restored after the test."""
    from mandel.data import fetchlog
    log = tmp_path / "notes.jsonl"
    monkeypatch.setattr(httpx.Client, "send", httpx.Client.send)   # install() wraps it for the process
    monkeypatch.setattr(fetchlog, "_installed", False)
    monkeypatch.setattr(fetchlog, "_lost", 0)
    monkeypatch.setenv(fetchlog.ENV, str(log))
    assert fetchlog.install() is True
    return log


def _closed(log):
    """The step's process has ended: its closing line is written (at exit, in a real step)."""
    import os
    from mandel.data import fetchlog
    fetchlog._close(str(log), os.getpid())
    return fetchlog.read(log)


def test_the_fetch_notes_count_what_a_step_was_refused_and_never_touch_the_fetch(tmp_path, monkeypatch):
    from mandel.data import fetchlog
    log = tmp_path / "notes.jsonl"
    monkeypatch.setattr(httpx.Client, "send", httpx.Client.send)   # restored after the test: install() wraps it for the process
    monkeypatch.setattr(fetchlog, "_installed", False)
    monkeypatch.setattr(fetchlog, "_lost", 0)
    monkeypatch.delenv(fetchlog.ENV, raising=False)
    assert fetchlog.install() is False and not log.exists()        # no env: nothing is wrapped, nothing is written
    monkeypatch.setenv(fetchlog.ENV, str(log))
    assert fetchlog.install() is True and fetchlog.install() is False              # once per process
    assert log.read_text() == '{"installed": 1}\n'                 # the marker comes first, before any request

    def net(r):
        if r.url.host == "down.example":
            raise httpx.ConnectError("no route", request=r)
        return httpx.Response({"api.stocktwits.com": 403, "www.reddit.com": 404, "query1.finance.yahoo.com": 429}.get(r.url.host, 200), json={"ok": 1})
    with httpx.Client(transport=httpx.MockTransport(net)) as c:
        assert c.get("https://ok.example/a?key=SECRET").json() == {"ok": 1}         # an answer passes through unchanged
        for _ in range(3):
            assert c.get("https://api.stocktwits.com/api/2/streams/trending.json?token=SECRET").status_code == 403
        assert c.get("https://www.reddit.com/r/x/new/.rss").status_code == 404
        assert c.get("https://query1.finance.yahoo.com/v8/finance/chart/SPY").status_code == 429
        with pytest.raises(httpx.ConnectError):                    # an error is noted and still raised
            c.get("https://down.example/")
    assert "SECRET" not in log.read_text() and "streams" not in log.read_text()     # hosts and codes only
    got = _closed(log)
    assert log.read_text().splitlines()[-1] == '{"done": 1, "lost": 0}'
    assert got == {"http_failures": [{"host": "api.stocktwits.com", "status": 403, "n": 3, "also_ok": False},
                                     {"host": "down.example", "error": "ConnectError", "n": 1, "also_ok": False},
                                     {"host": "query1.finance.yahoo.com", "status": 429, "n": 1, "also_ok": False},
                                     {"host": "www.reddit.com", "status": 404, "n": 1, "also_ok": False}]}
    assert fetchlog.refused([got, {"http_failures": None}, {}]) == ["api.stocktwits.com 403", "www.reddit.com 404"]   # a 429 is not a refusal
    # a note that cannot be written is lost; nothing is raised into the fetch
    fetchlog._note(str(tmp_path / "no" / "such" / "dir" / "x.jsonl"), httpx.Request("GET", "https://api.stocktwits.com/x"), status=403)


def test_a_host_that_also_answered_in_the_step_is_not_listed_as_refusing(notes):
    """CAP-2. unlocks.fetch_vx asks for VX_<Wednesday>.csv and falls back a day when the file is missing; the CDN
    answers a missing file 403. A weekly run that fetched every existing file listed cdn.cboe.com under `refused`."""
    from mandel.data import fetchlog

    def net(r):
        if r.url.host == "cdn.cboe.com":
            return httpx.Response(403 if "missing" in r.url.path else 200, text="x")
        return httpx.Response({"api.stocktwits.com": 403, "gone.example": 404}[r.url.host])
    with httpx.Client(transport=httpx.MockTransport(net)) as c:
        for i in range(40):
            c.get(f"https://cdn.cboe.com/VX_{i}.csv")
        for i in range(5):
            c.get(f"https://cdn.cboe.com/missing_{i}.csv")
        c.get("https://api.stocktwits.com/a"); c.get("https://gone.example/b")
    lines = notes.read_text().splitlines()
    assert lines.count('{"host": "cdn.cboe.com", "ok": 1}') == 1 and len(lines) == 1 + 1 + 5 + 2       # one line per host that answered, not per request
    got = _closed(notes)
    assert got["http_failures"] == [{"host": "cdn.cboe.com", "status": 403, "n": 5, "also_ok": True},  # every failure is still listed
                                    {"host": "api.stocktwits.com", "status": 403, "n": 1, "also_ok": False},
                                    {"host": "gone.example", "status": 404, "n": 1, "also_ok": False}]
    assert fetchlog.refused([got]) == ["api.stocktwits.com 403", "gone.example 404"]
    assert fetchlog.refused_unknown([{"step": "a", **got}]) == []
    # per step: a host that answered in one step and refused in another is named for the step it refused
    other = {"step": "b", "http_failures": [{"host": "cdn.cboe.com", "status": 403, "n": 1, "also_ok": False}]}
    assert fetchlog.refused([got, other]) == ["api.stocktwits.com 403", "cdn.cboe.com 403", "gone.example 404"]


def test_the_note_names_the_host_that_answered_after_a_redirect(notes):
    """CAP-8. cdn.cboe.com answers 307 to cdn-api.cboe.com: a refusal by the second was filed under the first."""
    from mandel.data import fetchlog

    def net(r):
        if r.url.host == "cdn.cboe.com":
            return httpx.Response(307, headers={"location": str(r.url).replace("cdn.cboe.com", "cdn-api.cboe.com")})
        if r.url.host == "moved.example":
            return httpx.Response(302, headers={"location": "https://ok.example/x"})
        if r.url.host == "down.example":
            raise httpx.ConnectError("no route", request=r)
        return httpx.Response(403 if r.url.host == "cdn-api.cboe.com" else 200)
    with httpx.Client(transport=httpx.MockTransport(net), follow_redirects=True) as c:
        r = c.get("https://cdn.cboe.com/api/global/delayed_quotes/options/SPY.json")
        assert r.status_code == 403 and len(r.history) == 1        # the answer itself is untouched
        assert c.get("https://moved.example/a").status_code == 200
        with pytest.raises(httpx.ConnectError):
            c.get("https://down.example/")                         # a transport error keeps the host that was asked
    with httpx.Client(transport=httpx.MockTransport(net)) as c:    # not followed: the 307 is the answer, from the host asked
        assert c.get("https://cdn.cboe.com/y").status_code == 307
    got = _closed(notes)
    assert got["http_failures"] == [{"host": "cdn-api.cboe.com", "status": 403, "n": 1, "also_ok": False},
                                    {"host": "down.example", "error": "ConnectError", "n": 1, "also_ok": False}]
    assert fetchlog.refused([got]) == ["cdn-api.cboe.com 403"]
    assert '{"host": "ok.example", "ok": 1}' in notes.read_text()


def test_a_host_whose_files_arrive_through_its_redirect_is_not_listed_as_refusing(notes):
    """NEW-1. cdn.cboe.com answers an existing file with a 307 to cdn-api.cboe.com and a missing one 403 itself. The
    answer below 400 was credited to the redirect target only, so a weekly run that fetched every existing file
    listed cdn.cboe.com under `refused` again (CAP-2). A redirect that ENDS in a refusal credits nobody."""
    from mandel.data import fetchlog

    def net(r):
        if r.url.host == "cdn.cboe.com":
            if "missing" in r.url.path:
                return httpx.Response(403)
            return httpx.Response(307, headers={"location": str(r.url).replace("cdn.cboe.com", "cdn-api.cboe.com")})
        if r.url.host == "hop.example":
            return httpx.Response(302, headers={"location": "https://closed.example/x"})
        return httpx.Response(403 if r.url.host == "closed.example" else 200, text="Trade Date")
    with httpx.Client(transport=httpx.MockTransport(net), follow_redirects=True) as c:
        for i in range(4):
            assert c.get(f"https://cdn.cboe.com/VX_{i}.csv").status_code == 200
        for i in range(5):
            assert c.get(f"https://cdn.cboe.com/missing_{i}.csv").status_code == 403
        assert c.get("https://hop.example/a").status_code == 403
        assert c.get("https://hop.example/missing").status_code == 403
    lines = notes.read_text().splitlines()
    assert lines.count('{"host": "cdn.cboe.com", "ok": 1}') == 1 and lines.count('{"host": "cdn-api.cboe.com", "ok": 1}') == 1    # still one line per host
    assert not [x for x in lines if "hop.example" in x]            # it only passed a refusal on: no answer of its own to count
    got = _closed(notes)
    assert got["http_failures"] == [{"host": "cdn.cboe.com", "status": 403, "n": 5, "also_ok": True},
                                    {"host": "closed.example", "status": 403, "n": 2, "also_ok": False}]
    assert fetchlog.refused([got]) == ["closed.example 403"]


def test_notes_that_are_not_known_never_read_as_nothing_refused(tmp_path, monkeypatch):
    """CAP-6. An absent notes file read as http_failures [] and the row's `refused` as []: a step whose wrapper never
    installed, and was refused, read as clean."""
    from mandel.data import fetchlog
    absent = fetchlog.read(tmp_path / "absent.jsonl")
    assert absent == {"http_failures": None, "http_log_error": fetchlog.NO_FILE}
    (tmp_path / "unmarked.jsonl").write_text('{"host": "a.example", "status": 403}\n')
    unmarked = fetchlog.read(tmp_path / "unmarked.jsonl")
    assert unmarked == {"http_failures": None, "http_log_error": fetchlog.NO_MARKER}
    (tmp_path / "empty.jsonl").write_text("")
    assert fetchlog.read(tmp_path / "empty.jsonl")["http_failures"] is None
    (tmp_path / "quiet.jsonl").write_text('{"installed": 1}\n{"done": 1, "lost": 0}\n')     # installed, closed, none failed: known
    assert fetchlog.read(tmp_path / "quiet.jsonl") == {"http_failures": []}
    (tmp_path / "torn.jsonl").write_text('{"installed": 1}\n{"host": "a", "status": 403}\n{"host": ')
    torn = fetchlog.read(tmp_path / "torn.jsonl")
    (tmp_path / "adir.jsonl").mkdir()
    adir = fetchlog.read(tmp_path / "adir.jsonl")
    assert torn == {"http_failures": None, "http_log_error": f"JSONDecodeError: {fetchlog.UNREADABLE}"}
    assert adir == {"http_failures": None, "http_log_error": f"IsADirectoryError: {fetchlog.UNREADABLE}"}
    for r in (absent, unmarked, torn, adir):                       # the class name and a fixed phrase: never a path
        assert str(tmp_path) not in r["http_log_error"] and "/" not in r["http_log_error"]
    steps = [{"step": "social-fetch", **absent}, {"step": "book-snapshot", "http_failures": []}, {"step": "options-fetch", **torn}]
    assert fetchlog.refused(steps) == [] and fetchlog.refused_unknown(steps) == ["social-fetch", "options-fetch"]
    # a marker that cannot be written: nothing is wrapped, and the reader finds no notes
    send = httpx.Client.send
    monkeypatch.setattr(fetchlog, "_installed", False)
    monkeypatch.setenv(fetchlog.ENV, str(tmp_path / "adir.jsonl"))
    assert fetchlog.install() is False and httpx.Client.send is send


def test_notes_lost_after_the_marker_never_read_as_nothing_refused(tmp_path, monkeypatch):
    """NEW-3. The marker was written, then the disk filled: every later note was lost and the reader, finding a marker
    and no failure, said "known, nothing refused" for a step that was answered 403. The process now writes a closing
    line at exit with the number of notes it lost; notes without one, or with lost notes, are incomplete."""
    from mandel.data import fetchlog
    open_ = tmp_path / "open.jsonl"                                # the marker and nothing else: killed, or no write after it worked
    open_.write_text('{"installed": 1}\n')
    assert fetchlog.read(open_) == {"http_failures": None, "http_log_error": fetchlog.NOT_CLOSED}
    part = tmp_path / "part.jsonl"                                 # what WAS noted is still listed, and the step is still not known
    part.write_text('{"installed": 1}\n{"host": "a.example", "status": 403}\n')
    assert fetchlog.read(part) == {"http_failures": [{"host": "a.example", "status": 403, "n": 1, "also_ok": False}], "http_log_error": fetchlog.NOT_CLOSED}
    lost = tmp_path / "lost.jsonl"
    lost.write_text('{"installed": 1}\n{"done": 1, "lost": 2}\n')
    assert fetchlog.read(lost) == {"http_failures": None, "http_log_error": "2 notes could not be written"}
    steps = [{"step": "a", **fetchlog.read(open_)}, {"step": "b", **fetchlog.read(part)}, {"step": "c", **fetchlog.read(lost)}, {"step": "d", "http_failures": []}]
    assert fetchlog.refused(steps) == ["a.example 403"] and fetchlog.refused_unknown(steps) == ["a", "b", "c"]
    # in the process: a note that cannot be written is counted, and the closing line carries the count
    log = tmp_path / "notes.jsonl"
    monkeypatch.setattr(httpx.Client, "send", httpx.Client.send)
    monkeypatch.setattr(fetchlog, "_installed", False)
    monkeypatch.setattr(fetchlog, "_lost", 0)
    monkeypatch.setenv(fetchlog.ENV, str(log))
    assert fetchlog.install() is True
    real_write = fetchlog._write
    full = {"on": True}

    def write(path, row):                                          # the disk is full for a while
        return real_write(str(tmp_path / "no" / "such" / "dir" / "x") if full["on"] else path, row)
    monkeypatch.setattr(fetchlog, "_write", write)
    with httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(403))) as c:
        assert c.get("https://api.stocktwits.com/a").status_code == 403         # the fetch is untouched
    full["on"] = False
    got = _closed(log)
    assert log.read_text() == '{"installed": 1}\n{"done": 1, "lost": 1}\n'
    assert got == {"http_failures": None, "http_log_error": "1 notes could not be written"}


# --------------------------------------------------------------------------------- the capture's `-c` steps --

@pytest.fixture
def decoy_cwd(tmp_path, monkeypatch):
    """A current directory that holds another `mandel` package (an older checkout, in miniature) and nothing else, with
    PYTHONPATH unset: where `python -c` would import the decoy, since the current directory comes first for it."""
    d = tmp_path / "elsewhere"
    (d / "mandel").mkdir(parents=True)
    (d / "mandel" / "__init__.py").write_text("")
    monkeypatch.chdir(d)
    monkeypatch.delenv("PYTHONPATH", raising=False)
    return d


def _capture_out(tmp_path, monkeypatch):
    from mandel.live import capture
    import mandel.archive
    import mandel.paths
    out = tmp_path / "out"
    monkeypatch.setattr(capture, "OUT", out)
    monkeypatch.setattr(mandel.archive, "ARCHIVE_ROOT", tmp_path / "archive")     # run_steps holds the stored histories: never the checkout's
    monkeypatch.setattr(mandel.paths, "DATA_ROOT", tmp_path / "state")
    monkeypatch.setenv("MANDEL_ARCHIVE_ROOT", str(tmp_path / "archive"))          # and the steps' own processes store there too
    monkeypatch.setenv("MANDEL_DATA_ROOT", str(tmp_path / "state"))
    monkeypatch.delenv("PYTHONOPTIMIZE", raising=False)            # NEW-5: -OO strips the docstring a step prints, as it does for plain `python -c`
    monkeypatch.delenv("MANDEL_CHAIN_SOURCES", raising=False)      # CAP-5: the caller's shell may export either
    monkeypatch.delenv("MANDEL_SOCIAL_SOURCES", raising=False)
    return capture, out


STEP = ("import httpx\n"
        "def net(r):\n"
        "    return httpx.Response({'api.stocktwits.com': 403, 'query1.finance.yahoo.com': 429}.get(r.url.host, 404 if 'missing' in r.url.path else 200), json={})\n"
        "with httpx.Client(transport=httpx.MockTransport(net)) as c:\n"
        "    [c.get('https://api.stocktwits.com/a') for _ in range(2)]; c.get('https://query1.finance.yahoo.com/b')\n"
        "    [c.get('https://ok.example/c') for _ in range(3)]; c.get('https://ok.example/missing')\n"
        "print('done')\n")


def test_the_run_row_names_the_hosts_that_refused_each_step(tmp_path, monkeypatch, decoy_cwd):
    """2026-12-10 and 12-11: Cboe answered 403 and Reddit 404 and both nightly rows were rc 0 with tails that said
    nothing. The five-day bar's fourth check reads this row. CAP-1: the installer runs this test from wherever the user
    stands; from inside an older checkout the step imported THAT mandel, noted nothing, and the installer rolled back."""
    import json
    capture, out = _capture_out(tmp_path, monkeypatch)
    res = capture.run_steps([["-c", STEP], ["-c", "print('quiet')"]], "daily.jsonl")
    assert [r["rc"] for r in res] == [0, 0] and res[0]["tail"] == ["done"]
    assert res[0]["http_failures"] == [{"host": "api.stocktwits.com", "status": 403, "n": 2, "also_ok": False},
                                       {"host": "ok.example", "status": 404, "n": 1, "also_ok": True},
                                       {"host": "query1.finance.yahoo.com", "status": 429, "n": 1, "also_ok": False}]
    assert res[1]["http_failures"] == [] and "http_log_error" not in res[1]        # no request, wrapper installed: known, nothing failed
    assert [r["kept"] for r in res] == [[], []]                    # no stored history was emptied
    row = json.loads((out / "daily.jsonl").read_text().splitlines()[-1])
    assert row["refused"] == ["api.stocktwits.com 403"] and row["refused_unknown"] == []
    assert "cboe-delayed-chains" in row["sources_closed"]
    assert not list(out.glob(".fetchlog-*"))                       # the notes are folded into the row and removed
    assert str(tmp_path) not in json.dumps(row) and str(capture.Path(capture.__file__).resolve().parents[2]) not in json.dumps(row)


def test_a_step_whose_notes_are_not_known_is_named_in_the_row(tmp_path, monkeypatch, decoy_cwd):
    """CAP-6, end to end: the step is refused, its notes cannot be written, and the row must not read as a clean run."""
    import json
    import os
    capture, out = _capture_out(tmp_path, monkeypatch)
    (out / f".fetchlog-{os.getpid()}-0.jsonl").mkdir(parents=True)                # the first step's notes path is not a file
    res = capture.run_steps([["-c", STEP], ["-c", "print('quiet')"]], "weekly.jsonl")
    assert [r["rc"] for r in res] == [0, 0] and res[0]["tail"] == ["done"]         # the step itself still runs
    assert res[0]["http_failures"] is None and res[0]["http_log_error"] == "IsADirectoryError: the step's notes could not be read"
    assert res[1]["http_failures"] == []
    text = (out / "weekly.jsonl").read_text()
    row = json.loads(text.splitlines()[-1])
    assert row["refused"] == [] and row["refused_unknown"] == [res[0]["step"]] and "sources_closed" not in row
    assert str(tmp_path) not in text and ".fetchlog" not in text   # the row is pushed to a public branch: no local path


def test_a_dash_c_step_runs_as_plain_python_dash_c_would(tmp_path, monkeypatch, decoy_cwd):
    """CAP-7. The notes were started by prepending four lines of source to the step's code: a step beginning with
    `from __future__ import` became a SyntaxError, its docstring was lost and its tracebacks were four lines off."""
    import os
    import subprocess
    import sys
    capture, out = _capture_out(tmp_path, monkeypatch)
    root = str(capture.Path(capture.__file__).resolve().parents[2])
    assert capture.step_command(["social-fetch"]) == [sys.executable, "-m", "mandel", "social-fetch"]      # `-m mandel` argv: unchanged
    assert capture.step_command(["unlock-fetch", "all"]) == [sys.executable, "-m", "mandel", "unlock-fetch", "all"]
    future = ('"""the step doc"""\n'
              "from __future__ import annotations\n"
              "import sys\n"
              "x: not_a_name = 1\n"
              "print(__doc__, __name__, sys.argv, sorted(k for k in globals() if not k.startswith('__')), __annotations__)\n")
    cases = {"future": future,
             "exit": "import sys; print('out'); print('err', file=sys.stderr); sys.exit(3)",
             "raise": "import os\ndef f():\n    raise ValueError('boom')\nf()\n",
             "syntax": "x = (1,\nprint(2\n",
             "exit text": "raise SystemExit('bye')",
             # NEW-2: the step ran in a dict that was not sys.modules["__main__"], so pickle, multiprocessing and typing
             # could not find the names it defined, and a BaseException showed the wrapper's own frame
             "main module": "x = 1\nimport __main__\nprint(__main__.x, __main__.__dict__ is globals(), sorted(globals()))",
             "pickle": "import pickle\ndef f(): return 1\nprint(pickle.loads(pickle.dumps(f))())",
             "type hints": ("from __future__ import annotations\nfrom dataclasses import dataclass\nfrom typing import get_type_hints\n"
                            "class T: pass\n@dataclass\nclass A:\n    a: T = None\nprint(get_type_hints(A))"),
             "base exception": "class B(BaseException): pass\ndef f():\n    raise B('b')\nf()",
             "interrupt": "import signal\nsignal.signal(signal.SIGINT, signal.default_int_handler)\nraise KeyboardInterrupt",
             "own hook": "import sys\nsys.excepthook = lambda *a: print('HOOK', a[0].__name__, a[2].tb_next)\n1/0",
             "at exit": "import atexit, sys\natexit.register(lambda: print('bye', sys.excepthook is sys.__excepthook__))\n1/0"}
    env = {k: v for k, v in os.environ.items() if k != "MANDEL_FETCH_LOG"}
    for name, code in cases.items():
        cmd = capture.step_command(["-c", code, "ARG", "-x"])
        assert cmd[:2] == [sys.executable, "-c"] and cmd[3:] == [code, "ARG", "-x"], name    # the code is an argument, never joined to source
        plain = subprocess.run([sys.executable, "-c", code, "ARG", "-x"], capture_output=True, text=True, env=env)
        step = subprocess.run(cmd, capture_output=True, text=True, env=env)
        assert (step.returncode, step.stdout, step.stderr) == (plain.returncode, plain.stdout, plain.stderr), name
    res = capture.run_steps([["-c", future, "ARG"], ["-c", cases["exit"]], ["-c", cases["raise"]]], "weekly.jsonl")
    assert [r["rc"] for r in res] == [0, 3, 1] and [r["http_failures"] for r in res] == [[], [], []]
    assert all("http_log_error" not in r for r in res)             # each step's notes are closed at its exit, whatever its rc
    assert res[0]["tail"] == ["the step doc __main__ ['-c', 'ARG'] ['annotations', 'sys', 'x'] {'x': 'not_a_name'}"]
    assert res[1]["tail"] == ["out", "err"] and res[2]["tail"][-1] == "ValueError: boom" and '"<string>", line 3, in f' in res[2]["tail"][-2 if sys.version_info < (3, 13) else -3]
    # the step imports THIS checkout, not the package in the current directory
    which = capture.run_steps([["-c", "import mandel, mandel.data.fetchlog, os; print(os.path.dirname(os.path.dirname(mandel.__file__)))"]], "weekly.jsonl")
    assert which[0]["tail"] == [os.path.basename(root)] != [decoy_cwd.name] and (decoy_cwd / "mandel" / "__init__.py").exists()   # NEW-4: its last component


def test_a_step_that_loses_its_notes_after_the_marker_is_named_in_the_row(tmp_path, monkeypatch, decoy_cwd):
    """NEW-3, end to end: the step's file-size limit drops to zero after the wrapper installed (every later append
    fails, as on a full disk) and it is then answered 403. The row read http_failures [], refused [], unknown []."""
    import json
    pytest.importorskip("resource")
    capture, out = _capture_out(tmp_path, monkeypatch)
    step = ("import httpx, resource, signal\n"
            "signal.signal(signal.SIGXFSZ, signal.SIG_IGN); resource.setrlimit(resource.RLIMIT_FSIZE, (0, 0))\n"
            "with httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(403))) as c:\n"
            "    print('status', c.get('https://api.stocktwits.com/a').status_code)\n")
    res = capture.run_steps([["-c", step], ["-c", "import os; os._exit(0)"]], "weekly.jsonl")
    assert res[0]["rc"] == 0 and res[0]["tail"] == ["status 403"]
    assert res[0]["http_failures"] is None and res[0]["http_log_error"] == "no closing line: notes may be missing"
    assert res[1]["http_failures"] is None                         # a step that never reaches its exit handlers is not known either
    row = json.loads((out / "weekly.jsonl").read_text().splitlines()[-1])
    assert row["refused"] == [] and row["refused_unknown"] == [res[0]["step"], res[1]["step"]]


def test_a_failing_steps_tail_carries_no_path_and_no_url_into_the_row(tmp_path, monkeypatch, decoy_cwd):
    """NEW-4. `tail` is a failing step's traceback: interpreter and checkout paths, a message quoting a file, an httpx
    error quoting the whole URL with its user and query. All of it went into the pushed row."""
    capture, out = _capture_out(tmp_path, monkeypatch)
    pl = capture.public_line
    assert pl("FileNotFoundError: [Errno 2] No such file or directory: '/root/secret-dir/keys.env'") == "FileNotFoundError: [Errno 2] No such file or directory: 'keys.env'"
    assert pl('  File "/opt/mandel/checkout/mandel/data/social.py", line 12, in f') == '  File "social.py", line 12, in f'
    assert pl("/home/someone/venv/bin/python: No module named mandel") == "python: No module named mandel"
    assert pl("see ~/keys/alpaca.env and /etc") == "see alpaca.env and etc"
    assert pl("httpx.HTTPStatusError: Client error '403 Forbidden' for url 'https://user:PASSWORD@h.example:8443/p/q?apikey=SECRETKEY'") == \
        "httpx.HTTPStatusError: Client error '403 Forbidden' for url 'https://h.example'"
    for same in ("ValueError: boom", '  File "<string>", line 3, in f', "{'rows': 177, 'n_missing': 5, 'ratio': 1/3}", "options-fetch --smile: 12 rows / 3 days",
                 "error: HTTP 403 (cdn.cboe.com) 2026-12-15T23:51:00+00:00", "ModuleNotFoundError: No module named 'pandas'"):
        assert pl(same) == same                                    # what a reader needs from a tail is left alone
    steps = [["-c", f"open({str(tmp_path / 'secret-dir' / 'keys.env')!r})"],
             ["-c", "import httpx\nwith httpx.Client(transport=httpx.MockTransport(lambda r: httpx.Response(403))) as c:\n"
                    "    c.get('https://h.example/p/q', params={'apikey': 'SECRETKEY'}, auth=None).raise_for_status()"],
             ["-c", "import mandel.data.fetch as f; f.no_such_name"],
             ["no-such-command"]]
    res = capture.run_steps(steps, "daily.jsonl")
    assert [r["rc"] for r in res[:3]] == [1, 1, 1] and res[3]["rc"] != 0
    assert res[0]["tail"][-1] == "FileNotFoundError: [Errno 2] No such file or directory: 'keys.env'"
    assert "for url 'https://h.example'" in " ".join(res[1]["tail"]) and res[2]["tail"][-1].startswith("AttributeError: ")
    tails = "\n".join(x for r in res for x in r["tail"])
    root = str(capture.Path(capture.__file__).resolve().parents[2])
    for private in (str(tmp_path), root, "secret-dir", "SECRETKEY", "apikey", "/p/q", os.path.dirname(sys.executable), os.sep + "lib"):
        assert private not in tails, private
    assert res[1]["http_failures"] == [{"host": "h.example", "status": 403, "n": 1, "also_ok": False}]       # the host is still named, where it belongs


# ------------------------------------------------------------ a stored history is never replaced by nothing --

_STORE = ("import sys\nfrom mandel.archive import Archive\na = Archive()\n"
          "for spec in sys.argv[1:]:\n"
          "    name, n = spec.split('=')\n"
          "    print(name, a.store(name, 'data', ({'day': i, 'run': sys.argv[1]} for i in range(int(n))), recipe='test').rows)\n")


def test_a_step_that_stores_no_rows_does_not_replace_a_stored_history(tmp_path, monkeypatch, decoy_cwd):
    """NEW-6. The weekly fetchers store whatever they were given: on a Sunday when Cboe refused the VX files, the
    stored cboe-vx-futures history (177 rows) was replaced by an empty bundle, rc 0, and so were the FOMC, Deribit,
    macro-release and FX histories. The 2026-12-10 daily-history failure, in the weekly run."""
    import json
    import mandel.archive as archive_mod
    from mandel.ledger import Ledger as L
    capture, out = _capture_out(tmp_path, monkeypatch)
    good = capture.run_steps([["-c", _STORE, "cboe-vx-futures=177", "fomc-meetings=3", "fx-spot-g10=0", "social-x-2026-12-13=4"]], "weekly.jsonl")
    assert good[0]["rc"] == 0 and good[0]["kept"] == []
    before = archive_mod.Archive().get("cboe-vx-futures")
    refused = capture.run_steps([["-c", _STORE, "cboe-vx-futures=0", "fomc-meetings=5", "fx-spot-g10=0", "social-x-2026-12-13=0", "new-history=0"],
                                 ["-c", "print('quiet')"]], "weekly.jsonl")
    assert refused[0]["rc"] == 0 and refused[0]["kept"] == ["cboe-vx-futures"] and refused[1]["kept"] == []
    a = archive_mod.Archive()
    assert a.get("cboe-vx-futures") == before and a.verify("cboe-vx-futures")      # the INDEX entry and the bundle are both back
    assert [r["day"] for r in a.load("cboe-vx-futures")] == list(range(177))
    assert a.get("fomc-meetings").rows == 5                        # an answer with rows replaces the history as before
    assert a.get("fx-spot-g10").rows == 0 and a.get("new-history").rows == 0       # nothing stored before: nothing to keep
    assert a.get("social-x-2026-12-13").rows == 0                  # a dated bundle is one day's capture, not a history: not this guard's
    assert a.index_mismatches() == [] and not list((tmp_path / "archive").glob(".keep-*"))
    row = json.loads((out / "weekly.jsonl").read_text().splitlines()[-1])
    assert row["steps"][0]["kept"] == ["cboe-vx-futures"] and str(tmp_path) not in json.dumps(row)
    kept = [e for e in L(tmp_path / "state" / "ledger.jsonl").events() if e.kind == "archive.kept"]
    assert len(kept) == 1 and kept[0].payload["name"] == "cboe-vx-futures" and kept[0].payload["rows"] == 177
    # the guard failing never stops the capture, and the row says the guard did not run
    monkeypatch.setattr(capture, "_hold_histories", lambda: 1 / 0)
    res = capture.run_steps([["-c", "print('ran')"]], "weekly.jsonl")
    assert res[0]["rc"] == 0 and res[0]["tail"] == ["ran"] and res[0]["kept"] is None and res[0]["keep_error"] == "ZeroDivisionError"


# --------------------------------------------------------------------------- no dated bundle with no rows --

def _refuse_all(monkeypatch, hosts, code=403):
    real = httpx.Client
    monkeypatch.setattr(social.httpx, "Client", lambda *a, **k: real(transport=httpx.MockTransport(lambda r: hosts.append(r.url.host) or httpx.Response(code))))
    monkeypatch.setattr(social, "Throttle", lambda s: Throttle(0))


def test_a_night_every_social_source_refuses_writes_no_dated_bundle(tmp_path, monkeypatch):
    """A dated bundle with no rows reads as a capture of that day, and the family's 'latest' advances past the refusal."""
    hosts = []
    _refuse_all(monkeypatch, hosts)
    monkeypatch.delenv("MANDEL_SOCIAL_SOURCES", raising=False)
    monkeypatch.delenv("X_BEARER_TOKEN", raising=False)            # CAP-4: the caller's shell may hold one
    a = _arch(tmp_path)
    out = social.collect_social(ObservationStore(a), capture_day="2026-12-16", watchlist=["SPY"], crypto_st=[], yahoo=["SPY"])
    assert hosts.count("api.stocktwits.com") == 2                  # trending and SPY, each asked once
    assert not [e.name for e in Archive(root=a.root, ledger=a.ledger).entries() if "2026-12-16" in e.name]
    for fam in ("stocktwits", "crypto", "prices", "house_ptr", "derived"):
        assert "no bundle written" in out["bundles"][fam], fam
    assert out["derived_family"] == "stocktwits-derived"
    assert "api.twitter.com" not in hosts and out["bundles"]["x"].startswith("skipped")       # no token: X is not asked


@pytest.mark.parametrize("code", [401, 403, 429])
def test_x_refusing_with_a_token_set_writes_no_dated_bundle(tmp_path, monkeypatch, code):
    """CAP-4. With X_BEARER_TOKEN set and X answering 401/403/429, an empty social-x-<day> was written every night."""
    hosts = []
    _refuse_all(monkeypatch, hosts, code)
    monkeypatch.delenv("MANDEL_SOCIAL_SOURCES", raising=False)
    monkeypatch.setenv("X_BEARER_TOKEN", "test-token")
    a = _arch(tmp_path)
    out = social.collect_social(ObservationStore(a), capture_day="2026-12-16", watchlist=["SPY"], crypto_st=[], yahoo=["SPY"])
    assert hosts.count("api.twitter.com") == 1                     # asked once, never again
    assert not [e.name for e in Archive(root=a.root, ledger=a.ledger).entries() if "2026-12-16" in e.name]
    assert "no bundle written" in out["bundles"]["x"]


def test_x_answering_with_a_token_set_still_writes_its_bundle(tmp_path, monkeypatch):
    real = httpx.Client
    net = lambda r: (httpx.Response(200, json={"data": [{"id": "7", "created_at": "2026-12-16T15:00:00Z", "text": "$SPY"}]})
                     if r.url.host == "api.twitter.com" else httpx.Response(403))
    monkeypatch.setattr(social.httpx, "Client", lambda *a, **k: real(transport=httpx.MockTransport(net)))
    monkeypatch.setattr(social, "Throttle", lambda s: Throttle(0))
    monkeypatch.delenv("MANDEL_SOCIAL_SOURCES", raising=False)
    monkeypatch.setenv("X_BEARER_TOKEN", "test-token")
    a = _arch(tmp_path)
    out = social.collect_social(ObservationStore(a), capture_day="2026-12-16", watchlist=["SPY"], crypto_st=[], yahoo=[])
    assert out["bundles"]["x"] == 1
    assert [e.name for e in Archive(root=a.root, ledger=a.ledger).entries() if "2026-12-16" in e.name] == ["social-x-2026-12-16"]


def _books_net(first_gamma, gamma_calls, n=3):
    def net(r):
        if r.url.host == "gamma-api.polymarket.com":
            gamma_calls.append(r)
            if len(gamma_calls) == 1 and first_gamma != 200:
                return httpx.Response(first_gamma, json={})
            return httpx.Response(200, json=[{"id": i, "question": f"q{i}", "clobTokenIds": f'["y{i}", "n{i}"]'} for i in range(n)])
        return httpx.Response(200, json={"bids": [{"price": "0.4", "size": "10"}], "asks": [{"price": "0.6", "size": "10"}], "timestamp": "1"})
    return net


@pytest.mark.parametrize("code", [401, 403, 404, 451])
def test_a_refused_market_listing_writes_no_dated_book_bundle(tmp_path, monkeypatch, code):
    """CAP-3. One 403/404 on Gamma's first listing page is final (a refusal is asked once), and the snapshot still wrote
    polymarket-books-<day> with 0 rows, rc 0: the family's latest day moved past a night with no capture."""
    from mandel.data import fetch
    gamma = []
    real = httpx.Client
    monkeypatch.setattr(fetch.httpx, "Client", lambda *a, **k: real(transport=httpx.MockTransport(_books_net(code, gamma))))
    monkeypatch.setattr(fetch, "Throttle", lambda s: Throttle(0))
    a = _arch(tmp_path)
    e, calls = fetch.fetch_polymarket_books(ObservationStore(a), n_books=3, day="2026-12-16")
    assert len(gamma) == 1 and calls == 0                          # asked once; no retry was added
    assert not [x.name for x in Archive(root=a.root, ledger=a.ledger).entries()]
    assert not list(a.root.rglob("polymarket-books-*"))
    assert e.name is None and "no bundle written" in e.rows        # what `book-snapshot` prints as bundle and markets


def test_a_market_listing_that_answers_still_writes_the_book_bundle(tmp_path, monkeypatch):
    from mandel.data import fetch
    gamma = []
    real = httpx.Client
    monkeypatch.setattr(fetch.httpx, "Client", lambda *a, **k: real(transport=httpx.MockTransport(_books_net(200, gamma))))
    monkeypatch.setattr(fetch, "Throttle", lambda s: Throttle(0))
    a = _arch(tmp_path)
    e, calls = fetch.fetch_polymarket_books(ObservationStore(a), n_books=3, day="2026-12-16")
    assert (e.name, e.rows, calls) == ("polymarket-books-2026-12-16", 3, 6)
    assert [x.name for x in Archive(root=a.root, ledger=a.ledger).entries()] == ["polymarket-books-2026-12-16"]


def test_the_derived_family_follows_what_was_collected_not_what_was_asked(tmp_path, monkeypatch):
    """MANDEL_SOCIAL_SOURCES=reddit and every feed refused (2026-12-10, 12-11): the rows are StockTwits alone, so they
    do not go into the family the Reddit-plus-StockTwits record reads."""
    def net(r):
        if "reddit" in r.url.host:
            return httpx.Response(404)
        if r.url.host == "api.stocktwits.com":
            return httpx.Response(200, json={"messages": [{"id": 1, "created_at": "2026-12-16T15:00:00Z", "body": "$SPY up", "user": {"username": "u"},
                                                           "symbols": [{"symbol": "SPY"}]}]})
        return httpx.Response(403)
    real = httpx.Client
    monkeypatch.setattr(social.httpx, "Client", lambda *a, **k: real(transport=httpx.MockTransport(net)))
    monkeypatch.setattr(social, "Throttle", lambda s: Throttle(0))
    monkeypatch.setenv("MANDEL_SOCIAL_SOURCES", "reddit")
    monkeypatch.delenv("X_BEARER_TOKEN", raising=False)
    a = _arch(tmp_path)
    out = social.collect_social(ObservationStore(a), capture_day="2026-12-16", subreddits=["stocks"], watchlist=["SPY"], crypto_st=[], yahoo=[])
    names = {e.name for e in Archive(root=a.root, ledger=a.ledger).entries()}
    assert out["derived_family"] == "stocktwits-derived" and "stocktwits-derived-2026-12-16" in names
    assert not [n for n in names if n.startswith(("social-derived-", "social-reddit-"))]
    assert out["reddit_feeds_refused"] == 2 and "429" not in out["bundles"]["reddit"] and "no bundle written" in out["bundles"]["reddit"]
