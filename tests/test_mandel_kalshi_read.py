"""The read-only Kalshi reader, against a fake venue. Nothing here opens a socket, reads a real key or touches a file
outside the test's temporary directory."""
import base64
import hashlib
import importlib.util
import inspect
import json
import os
import py_compile
import signal
import sys
import threading
import time
import types

import pytest
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ed25519, padding, rsa

from mandel.live import kalshi_read as K

KEY = ed25519.Ed25519PrivateKey.generate()
URL = "https://gateway.polymarket.us/v1/markets/x/book"
NOT_JSON = object()
ROUTES_IN_USE = ("/exchange/status", "/series/KXBTC15M", "/events/multivariate", "/markets", "/markets/trades",
                 "/markets/candlesticks", "/markets/KXBTC15M-26DEC220615-15/orderbook", "/milestones", "/historical/cutoff",
                 "/historical/markets", "/historical/markets/KXBTCD-26JUL0117-T107499.99/candlesticks")


class Resp:
    def __init__(self, code, body=None):
        self.status_code, self._b = code, body

    def json(self):
        if self._b is NOT_JSON:
            raise ValueError("Expecting value: line 1 column 1 (char 0)")
        return self._b


class Http:
    """A venue that gives the listed answers in order. An exception in the list is raised in place of an answer."""

    def __init__(self, answers=()):
        self.answers, self.seen = list(answers), []

    def get(self, url, params=None, headers=None):
        self.seen.append((url, params, headers))
        a = self.answers.pop(0)
        if isinstance(a, BaseException):
            raise a
        return a


class Clock:
    """A wall clock and a monotonic clock that move only when the reader sleeps, or when a test moves them."""

    def __init__(self, wall=1_800_000_000.0, mono=50.0):          # 2027-01-15T08:00:00Z
        self.wall, self.mono, self.slept = wall, mono, []

    def time(self):
        return self.wall

    def monotonic(self):
        return self.mono

    def sleep(self, s):
        self.slept.append(round(s, 6))
        self.wall += s
        self.mono += s


def keys(scopes):
    return Resp(200, {"api_keys": [{"api_key_id": "kid", "scopes": scopes}, {"api_key_id": "other", "scopes": ["read", "write"]}]})


def _reader(answers, key=None, clock=None, **kw):
    clock = clock or Clock()
    http = Http(answers)
    r = K.Reader("kid", key or KEY, http=http, clock=clock.time, sleep=clock.sleep, mono=clock.monotonic, **kw)
    return r, http, clock


class Run:
    """One command of the reader as main() runs it: the key check answered first, then ``answers``; a data directory
    under tmp_path; plenty of free disk; no env file. ``made`` lists every time main asked for the key."""

    def __init__(self, monkeypatch, tmp_path, answers=(), scopes=("read",), public=(), free=50 * 2 ** 30, real_time=False, **kw):
        self.data = tmp_path / "data"
        self.clock = Clock()
        self.http = Http([keys(list(scopes)), *answers])
        self.pub = Http(public)
        mono, sleep = (time.monotonic, time.sleep) if real_time else (self.clock.monotonic, self.clock.sleep)
        self.reader = K.Reader("kid", KEY, http=self.http, clock=self.clock.time, sleep=sleep, mono=mono, data=self.data, **kw)
        self.reader.public_http = self.pub
        self.made = []
        monkeypatch.setattr(K, "_reader", lambda data: self.made.append(data) or self.reader)
        monkeypatch.setattr(K, "_now", self.clock.time)
        monkeypatch.setattr(K, "_free_bytes", lambda path: free)
        monkeypatch.setenv("MANDEL_KALSHI_DATA", str(self.data))
        monkeypatch.setenv("MANDEL_KALSHI_ENV", str(tmp_path / "no-env-file"))


def _jobs(tmp_path, monkeypatch, files):
    """A jobs directory holding ``files``, and an approved list that names each of them with its hash."""
    jobs = tmp_path / "jobs"
    lines = ["# the list of a test"]
    for name, text in files.items():
        (jobs / name).parent.mkdir(parents=True, exist_ok=True)
        (jobs / name).write_text(text)
        lines.append(f"{hashlib.sha256(text.encode()).hexdigest()}  {name}")
    (tmp_path / "approved_jobs.sha256").write_text("\n".join(lines) + "\n")
    monkeypatch.setattr(K, "APPROVED_JOBS", tmp_path / "approved_jobs.sha256")
    monkeypatch.setenv("MANDEL_KALSHI_JOBS", str(jobs))
    return jobs


RAN = "def job(reader, out):\n    (out / 'summary' / 'ran.txt').write_text('ran')\n"


# ------------------------------------------------------------------------------------------- signing --

def test_the_signature_covers_timestamp_method_and_the_path_without_its_query():
    key = ed25519.Ed25519PrivateKey.generate()
    sig = base64.b64decode(K.sign(key, "123", "GET", "/trade-api/v2/markets?limit=5"))
    key.public_key().verify(sig, b"123GET/trade-api/v2/markets")
    rk = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    rk.public_key().verify(base64.b64decode(K.sign(rk, "123", "GET", "/x")), b"123GET/x",
                           padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.DIGEST_LENGTH), hashes.SHA256())


def test_the_module_can_only_send_get():
    src = inspect.getsource(K)
    for word in (".post(", ".put(", ".delete(", ".patch(", ".request(", ".send(", ".stream(", ".head(", ".options(", "websocket"):
        assert word not in src


# -------------------------------------------------------------------------------------------- scopes --

def _verify(scopes):
    r, _, _ = _reader([keys(scopes)])
    return r.verify()


def test_a_key_with_any_write_scope_is_refused_and_an_unlisted_key_too():
    assert _verify(["read"]) == ["read"]
    for scopes in (["read", "write"], ["read", "write::trade"], ["write::transfer"]):
        with pytest.raises(K.WriteScope, match="can write"):
            _verify(scopes)
    for listed in ([], [{"api_key_id": "kid"}], None, "kid", [None]):
        r, _, _ = _reader([Resp(200, {"api_keys": listed})])
        with pytest.raises(K.WriteScope):
            r.verify()
    r, _, _ = _reader([Resp(200, ["not", "an", "object"])])
    with pytest.raises(K.WriteScope):
        r.verify()


@pytest.mark.parametrize("scopes", [["read", "trade"], ["read", "admin"], ["read", "fcm::risk"], ["Write"], ["WRITE::TRADE"], [" write"],
                                    ["Read"], ["READ::portfolio_balance"], ["all"], ["*"], [None], ["read", 7], [], "write", "read",
                                    None, {"read": True}, ["readonly"], ["read:x"], [["read"]]])
def test_anything_but_read_and_its_children_is_not_read_only(scopes):
    with pytest.raises(K.WriteScope) as e:
        _verify(scopes)
    assert "scopes seen" in str(e.value)


def test_read_and_its_children_pass_and_an_unknown_scope_is_named_but_not_called_a_write_scope():
    assert _verify(["read::portfolio_balance", "read"]) == ["read", "read::portfolio_balance"]
    assert _verify(["read::block_trade_accept"]) == ["read::block_trade_accept"]
    with pytest.raises(K.WriteScope) as e:
        _verify(["read", "trade"])
    assert "can write" not in str(e.value) and "scopes seen: read, trade" in str(e.value)


def test_every_command_checks_the_scopes_first(monkeypatch, tmp_path, capsys):
    run = Run(monkeypatch, tmp_path, scopes=["read", "write"])
    assert K.main(["get", "/markets"]) == 3 and len(run.http.seen) == 1
    assert run.http.seen[0][0] == "https://api.elections.kalshi.com/trade-api/v2/api_keys"
    out = capsys.readouterr().out
    assert "REFUSED" in out and "scopes seen: read, write" in out


# --------------------------------------------------------------------------------------------- paths --

@pytest.mark.parametrize("path", ["/portfolio/balance", "/portfolio/fills", "/portfolio/positions", "/portfolio/orders", "/historical/fills",
                                  "/historical/trades", "/historical/markets/KXBTCD-26JUL0117", "/historical/markets/A/B/candlesticks", "/historical/orders", "/historical/positions", "/api_keys", "/communications/rfqs", "/account/limits",
                                  "/fcm/orders", "/margin/x", "/markets/../portfolio/balance", "/../../../other", "/markets/%2e%2e/x",
                                  "/markets/..", "/markets?limit=1", "/markets#x", "/markets/ trades", "/markets\t", "/markets\n",
                                  "/markets//trades", "/markets\\trades", "markets", "/markets/", "/series", "/series/", "/series/.x",
                                  "/events", "/series/A..B", "/markets/KX..BTC/orderbook", "/markets/KXBTC15M-26DEC220615-15", "/markets/trades/", "/MARKETS", "/markets/x/y/orderbook",
                                  "//api.elections.kalshi.com/trade-api/v2/portfolio/balance", "/@evil/x", "", None, 7])
def test_account_and_unlisted_paths_are_refused_before_any_send(path):
    r, http, clock = _reader([Resp(200, {})])
    with pytest.raises(ValueError):
        r.get(path)
    assert http.seen == [] and r.calls == 0 and clock.slept == []


def test_the_routes_the_probe_and_the_reviewed_jobs_use_are_still_signed_and_params_must_be_a_dict():
    assert {p for p, _ in K.PROBES} <= set(ROUTES_IN_USE)
    r, http, _ = _reader([Resp(200, {"ok": 1})] * len(ROUTES_IN_USE))
    for path in ROUTES_IN_USE:
        assert r.get(path, {"limit": 1}) == {"ok": 1}
    assert [u for u, _, _ in http.seen] == ["https://api.elections.kalshi.com/trade-api/v2" + p for p in ROUTES_IN_USE]
    with pytest.raises(TypeError):
        r.get("/markets", "tickers=A&limit=1")
    assert len(http.seen) == len(ROUTES_IN_USE)


def test_the_key_list_is_read_by_the_scope_check_alone():
    r, http, _ = _reader([keys(["read"])])
    with pytest.raises(ValueError):
        r.get("/api_keys")
    assert r.verify() == ["read"] and [u for u, _, _ in http.seen] == ["https://api.elections.kalshi.com/trade-api/v2/api_keys"]


@pytest.mark.parametrize("argv", [[], ["nonsense"], ["job"], ["job", "a", "b"], ["get"], ["verify", "x"], ["probe", "x"], ["check-jobs", "x"],
                                  ["get", "/markets", "--out"], ["get", "/markets", "--out", "../summary/x.json"], ["get", "/markets", "limit"],
                                  ["get", "/markets", "--verbose"], ["get", "/portfolio/balance"], ["get", "/markets/../portfolio/fills"]])
def test_a_command_that_is_not_one_is_answered_before_the_key_is_read(monkeypatch, tmp_path, argv):
    run = Run(monkeypatch, tmp_path)
    assert K.main(argv) == 2 and run.made == [] and run.http.seen == []


def test_get_writes_under_raw_only_and_whole(monkeypatch, tmp_path, capsys):
    run = Run(monkeypatch, tmp_path, answers=[Resp(200, {"markets": [1, 2]})])
    assert K.main(["get", "/markets", "status=open", "limit=5", "--out", "m.json"]) == 0
    assert json.loads((run.data / "raw" / "m.json").read_text()) == {"markets": [1, 2]}
    assert run.http.seen[1][1] == {"status": "open", "limit": "5"}
    assert sorted(p.name for p in (run.data / "raw").iterdir()) == ["m.json"] and not (run.data / "summary").exists()
    assert "markets" not in capsys.readouterr().out                # with --out the answer is not printed as well


# ------------------------------------------------------------------------------------- the public read --

def test_a_public_read_goes_only_to_an_allowlisted_host_and_carries_no_key():
    r, http, _ = _reader([])
    pub = Http([Resp(200, {"ok": 1}), Resp(200, {"ok": 2}), Resp(429, {})])
    r.public_http = pub
    assert r.public_get(URL) == {"ok": 1}
    assert pub.seen[0][2] is None and http.seen == []                       # no headers passed, the signed client untouched
    assert r.public_get("https://GATEWAY.polymarket.us:443/v1/markets?limit=2", {"a": 1}) == {"ok": 2}
    assert pub.seen[1][:2] == ("https://gateway.polymarket.us/v1/markets?limit=2", {"a": 1})    # sent as rebuilt from its checked parts
    with pytest.raises(K.Refused):
        r.public_get(URL)
    for bad in ("https://api.elections.kalshi.com/trade-api/v2/portfolio/orders", "http://gateway.polymarket.us/x", "https://example.com/",
                "https://user:pw@gateway.polymarket.us/x", "https://user@gateway.polymarket.us/x", "https://gateway.polymarket.us:8443/x",
                "https://gateway.polymarket.us:22/x", "https://gateway.polymarket.us:x/x", "https://evil.example\\@gateway.polymarket.us/x",
                "https://gateway.polymarket.us/x#frag", "https://gateway.polymarket.us/a/../b", "https://gateway.polymarket.us//x",
                "https://gateway.polymarket.us/%2e%2e/x", " https://gateway.polymarket.us/x", "https://gateway.polymarket.us/x\n",
                "https://gateway.polymarket.us\t/x", "https://gateway.polymarket.us.evil.example/x", "//gateway.polymarket.us/x", "", None):
        with pytest.raises(ValueError):
            r.public_get(bad)
    assert len(pub.seen) == 3


def test_a_redirect_is_not_followed_and_the_signed_headers_go_to_the_venue_only(monkeypatch):
    httpx = pytest.importorskip("httpx")
    seen, made, real = [], [], httpx.Client

    def answer(request):
        seen.append((request.url.host, request.url.path, dict(request.headers)))
        return httpx.Response(302, headers={"Location": "https://elsewhere.example/x"})

    def client(**kw):
        made.append(kw)
        return real(transport=httpx.MockTransport(answer), **kw)

    monkeypatch.setattr(httpx, "Client", client)
    clock = Clock()
    r = K.Reader("kid", KEY, clock=clock.time, sleep=clock.sleep, mono=clock.monotonic)     # no client given: the reader makes its own
    with pytest.raises(K.HttpError):
        r.get("/markets")
    with pytest.raises(K.HttpError):
        r.public_get(URL)
    assert [(h, p) for h, p, _ in seen] == [("api.elections.kalshi.com", "/trade-api/v2/markets"), ("gateway.polymarket.us", "/v1/markets/x/book")]
    assert len(made) == 2 and all(kw["follow_redirects"] is False for kw in made)
    assert seen[0][2]["kalshi-access-key"] == "kid"
    assert not [h for h in seen[1][2] if h.startswith("kalshi") or h in ("authorization", "cookie")]


# ------------------------------------------------------------------------------------ pacing and refusal --

def test_a_refusal_stops_and_is_not_retried_and_calls_are_spaced():
    r, http, clock = _reader([Resp(200, {}), Resp(429, {}), Resp(200, {})])
    r.get("/exchange/status")
    with pytest.raises(K.Refused):
        r.get("/markets", {"limit": 1})
    assert len(http.seen) == 2 and clock.slept == [K.MIN_INTERVAL_S]
    assert http.seen[1][0] == "https://api.elections.kalshi.com/trade-api/v2/markets" and http.seen[1][2]["KALSHI-ACCESS-KEY"] == "kid"


@pytest.mark.parametrize("code", [401, 403, 429])
def test_after_a_refusal_nothing_more_goes_to_that_host_from_this_process(code):
    r, http, _ = _reader([Resp(code, {}), Resp(200, {})])
    pub = Http([Resp(200, {"ok": 1}), Resp(code, {}), Resp(200, {})])
    r.public_http = pub
    with pytest.raises(K.Refused) as e:
        r.get("/markets")
    assert (e.value.status, e.value.host) == (code, "api.elections.kalshi.com")
    with pytest.raises(K.Refused):
        r.get("/markets/trades")
    assert len(http.seen) == 1 and r.calls == 1
    assert r.public_get(URL) == {"ok": 1}                          # the other host did not refuse
    with pytest.raises(K.Refused):
        r.public_get(URL)
    with pytest.raises(K.Refused):
        r.public_get(URL)
    assert len(pub.seen) == 2


def test_a_job_that_keeps_calling_a_host_that_refused_is_stopped_for_good():
    r, http, _ = _reader([Resp(429, {})])
    for _ in range(1 + K.LATE_CALLS):
        with pytest.raises(K.Refused):
            r.get("/markets")
    with pytest.raises(K.Ceiling):
        r.get("/markets")
    assert len(http.seen) == 1 and not issubclass(K.Ceiling, Exception)


def test_a_send_that_raises_is_still_spaced_and_counted():
    r, http, clock = _reader([OSError("connection reset"), Resp(200, {})])
    pub = Http([TimeoutError("timed out"), Resp(200, {})])
    r.public_http = pub
    with pytest.raises(K.HttpError, match="not retried"):
        r.get("/markets")
    r.get("/markets")
    assert clock.slept == [K.MIN_INTERVAL_S] and r.calls == 2 and len(http.seen) == 2
    with pytest.raises(K.HttpError):
        r.public_get(URL)
    r.public_get(URL)
    assert clock.slept == [K.MIN_INTERVAL_S, K.PUBLIC_INTERVAL_S] and r.public_calls == 2 and len(pub.seen) == 2


def test_the_next_call_is_spaced_from_the_end_of_a_slow_one():
    clock = Clock()

    class Slow(Http):
        def get(self, *a, **kw):
            clock.mono += 2.0
            clock.wall += 2.0
            return super().get(*a, **kw)

    r = K.Reader("kid", KEY, http=Slow([Resp(200, {}), Resp(200, {})]), clock=clock.time, sleep=clock.sleep, mono=clock.monotonic)
    r.get("/markets")
    r.get("/markets")
    assert clock.slept == [K.MIN_INTERVAL_S]


def test_a_wall_clock_step_does_not_change_the_spacing():
    r, http, clock = _reader([Resp(200, {})] * 3)
    r.get("/markets")
    clock.wall -= 3600                                             # the clock is corrected backwards by an hour
    clock.mono += 0.1
    r.get("/markets")
    assert clock.slept == [pytest.approx(0.4)]
    assert http.seen[1][2]["KALSHI-ACCESS-TIMESTAMP"] == str(int(clock.wall * 1000))       # the signature still uses the wall clock
    clock.wall += 7200
    r.get("/markets")
    assert clock.slept[1:] == [K.MIN_INTERVAL_S]


def test_two_readers_on_one_data_directory_share_the_spacing(tmp_path):
    clock = Clock()
    a, _, _ = _reader([Resp(200, {})], clock=clock, data=tmp_path)
    b, _, _ = _reader([Resp(200, {})], clock=clock, data=tmp_path)
    a.public_http, b.public_http = Http([Resp(200, {})]), Http([Resp(200, {})])
    a.get("/markets")
    b.get("/markets")                                              # a second process: it has sent nothing itself yet
    assert clock.slept == [K.MIN_INTERVAL_S]
    a.public_get(URL)
    b.public_get(URL)
    assert clock.slept == [K.MIN_INTERVAL_S, K.PUBLIC_INTERVAL_S]
    # The monotonic clock starts again at a restart, so an old stamp can look like the future: one interval, no more.
    (tmp_path / "pace.api.elections.kalshi.com.stamp").write_text("999999999.0")
    c, _, _ = _reader([Resp(200, {}), Resp(200, {})], clock=clock, data=tmp_path)
    c.get("/markets")
    assert clock.slept[2:] == [K.MIN_INTERVAL_S]
    (tmp_path / "pace.api.elections.kalshi.com.stamp").write_text("not a number")
    c.get("/markets")
    assert clock.slept[3:] == [K.MIN_INTERVAL_S]                   # its own memory still spaces it


def test_two_readers_sending_at_once_are_spaced_by_the_shared_gate(monkeypatch, tmp_path):
    monkeypatch.setattr(K, "MIN_INTERVAL_S", 0.1)
    sent, lock = [], threading.Lock()

    class Stamping(Http):
        def get(self, *a, **kw):
            with lock:
                sent.append(time.monotonic())
            return Resp(200, {})

    readers = [K.Reader("kid", KEY, http=Stamping(), data=tmp_path) for _ in range(2)]
    threads = [threading.Thread(target=lambda r=r: [r.get("/markets") for _ in range(3)]) for r in readers]
    for t in threads:
        t.start()
    for t in threads:
        t.join(30)
    sent.sort()
    assert len(sent) == 6 and min(b - a for a, b in zip(sent, sent[1:])) >= 0.1 - 0.02       # together they would be microseconds apart


def test_a_reader_stopped_while_holding_the_gate_does_not_hang_the_others(tmp_path):
    import fcntl
    r, http, clock = _reader([Resp(200, {}), Resp(200, {})], data=tmp_path)
    r.get("/markets")
    fd = os.open(tmp_path / "pace.api.elections.kalshi.com.stamp", os.O_RDWR)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)                             # another reader, stopped in the middle of its turn
        with pytest.raises(RuntimeError, match="nothing was sent") as e:
            r.get("/markets")
        assert type(e.value).__name__ == "RuntimeError"            # the name the reviewed jobs end on
        assert len(http.seen) == 1 and sum(clock.slept) == pytest.approx(K.GATE_WAIT_S, abs=1)
    finally:
        os.close(fd)
    r.get("/markets")                                              # the other reader went on: so does this one
    assert len(http.seen) == 2


@pytest.mark.parametrize("code", [401, 403, 429])
def test_probe_stops_at_the_first_refusal(monkeypatch, tmp_path, capsys, code):
    run = Run(monkeypatch, tmp_path, answers=[Resp(200, {"b": 1, "a": 2}), Resp(code, {}), Resp(200, {}), Resp(200, {})])
    assert K.main(["probe"]) == 4
    assert len(run.http.seen) == 3                                 # the key check, one answer, the refusal
    s = json.loads((run.data / "summary" / "probe.json").read_text())
    paths = [p for p, _ in K.PROBES]
    assert s["endpoints"][paths[0]] == {"ok": True, "keys": ["a", "b"]} and str(code) in s["endpoints"][paths[1]]["why"]
    assert [s["endpoints"][p] for p in paths[2:]] == [{"ok": False, "why": "not asked: stopped at a refusal"}] * 4
    assert s["calls"] == 3


def test_a_refusal_keeps_signed_work_from_starting_again_until_the_next_utc_day(monkeypatch, tmp_path, capsys):
    run = Run(monkeypatch, tmp_path, answers=[Resp(429, {})])
    assert K.main(["get", "/markets"]) == 4
    stamp = run.data / "refused.api.elections.kalshi.com.stamp"
    row = json.loads(stamp.read_text())
    assert (row["host"], row["status"]) == ("api.elections.kalshi.com", 429) and row["at"].startswith("2027-01-15T08:00:0")
    assert sorted(row) == ["at", "host", "status"]                 # nothing about the key
    capsys.readouterr()
    again = Run(monkeypatch, tmp_path, answers=[Resp(200, {"markets": []})])       # a new process, the same day
    for argv in (["get", "/markets"], ["verify"], ["probe"]):
        assert K.main(argv) == 4
    assert again.made == [] and again.http.seen == []              # the key was not even loaded
    out = capsys.readouterr().out
    assert "refused a request earlier today" in out and stamp.name in out
    again.clock.wall += 16 * 3600                                  # 00:00 UTC has passed
    assert K.main(["get", "/markets"]) == 0 and len(again.http.seen) == 2
    third = Run(monkeypatch, tmp_path, answers=[Resp(401, {})])
    third.clock.wall += 16 * 3600
    assert K.main(["get", "/markets"]) == 4 and json.loads(stamp.read_text())["status"] == 401
    fourth = Run(monkeypatch, tmp_path, answers=[Resp(200, {})])
    fourth.clock.wall += 16 * 3600
    assert K.main(["get", "/markets"]) == 4 and fourth.made == []
    stamp.unlink()                                                 # the owner's way to start sooner
    assert K.main(["get", "/markets"]) == 0 and len(third.http.seen) == 2 and len(fourth.http.seen) == 2


def test_a_stamp_that_cannot_be_read_still_stops_the_day_it_was_written(monkeypatch, tmp_path):
    run = Run(monkeypatch, tmp_path)
    run.data.mkdir()
    stamp = run.data / "refused.api.elections.kalshi.com.stamp"
    stamp.write_text("{cut short")
    os.utime(stamp, (run.clock.wall - 60, run.clock.wall - 60))
    assert K.main(["verify"]) == 4 and run.made == []
    os.utime(stamp, (run.clock.wall - 86400, run.clock.wall - 86400))
    assert K.main(["verify"]) == 0


PUBLIC_SWALLOW = ("def job(reader, out):\n    try:\n        reader.public_get('https://gateway.polymarket.us/v1/markets/x/book')\n"
                  "    except Exception as e:\n        if type(e).__name__ != 'Refused':\n            raise\n")


def test_a_refusal_by_the_public_host_is_remembered_for_the_day_too(monkeypatch, tmp_path, capsys):
    _jobs(tmp_path, monkeypatch, {"mk_public_job.py": PUBLIC_SWALLOW})
    run = Run(monkeypatch, tmp_path, public=[Resp(429, {}), Resp(200, {})])
    assert K.main(["job", "mk_public_job"]) == 4 and len(run.pub.seen) == 1
    assert (run.data / "refused.gateway.polymarket.us.stamp").exists()
    again = Run(monkeypatch, tmp_path, public=[Resp(200, {})])
    assert K.main(["job", "mk_public_job"]) == 4 and again.pub.seen == []          # the stamp answered, nothing was sent
    Run(monkeypatch, tmp_path, answers=[Resp(200, {})])
    assert K.main(["get", "/markets"]) == 0                        # the signed host did not refuse


# ------------------------------------------------------------------------------- errors and exit codes --

@pytest.mark.parametrize("answer", [Resp(502, {}), Resp(500, NOT_JSON), Resp(404, {}), Resp(302, {}), Resp(200, NOT_JSON), OSError("reset")])
def test_an_http_error_ends_the_command_with_its_own_exit_code_and_one_line(monkeypatch, tmp_path, capsys, answer):
    _jobs(tmp_path, monkeypatch, {"mk_plain_job.py": "def job(reader, out):\n    reader.get('/markets')\n    reader.get('/markets')\n"})
    run = Run(monkeypatch, tmp_path, answers=[answer, Resp(200, {})])
    assert K.main(["job", "mk_plain_job"]) == 5
    out = capsys.readouterr().out.strip().splitlines()
    assert len(out) == 1 and out[0].startswith("stopped: ") and "not retried" in out[0]
    assert len(run.http.seen) == 2                                 # the key check and that one request: nothing was sent twice


HALVE = """
def job(reader, out):
    n = 0
    for _ in range(3):
        try:
            reader.get('/markets')
            n += 1
        except Exception as e:
            if type(e).__name__ in ('Refused', 'RuntimeError'):
                raise
    (out / 'summary' / 'n.txt').write_text(str(n))
"""


def test_a_job_that_handles_an_http_error_by_its_own_reviewed_rule_goes_on(monkeypatch, tmp_path, capsys):
    _jobs(tmp_path, monkeypatch, {"mk_halve_job.py": HALVE})
    run = Run(monkeypatch, tmp_path, answers=[Resp(502, {}), Resp(200, {}), Resp(200, {})])
    assert K.main(["job", "mk_halve_job"]) == 0 and (run.data / "summary" / "n.txt").read_text() == "2"
    assert run.clock.slept == [K.MIN_INTERVAL_S] * 3 and run.reader.calls == 4
    assert "1 ended in an error" in capsys.readouterr().out


def test_any_other_error_is_one_line_and_exit_1_never_a_traceback_and_never_exit_0(monkeypatch, tmp_path, capsys):
    _jobs(tmp_path, monkeypatch, {"mk_broken_job.py": "def job(reader, out):\n    raise KeyError('x')\n",
                                  "mk_exit_job.py": "import sys\n\ndef job(reader, out):\n    sys.exit(0)\n"})
    Run(monkeypatch, tmp_path)
    assert K.main(["job", "mk_broken_job"]) == 1
    out = capsys.readouterr().out.strip().splitlines()
    assert out == ["stopped: KeyError: 'x' (at mk_broken_job.py:2)"]
    Run(monkeypatch, tmp_path)
    assert K.main(["job", "mk_exit_job"]) == 1                     # a job does not choose the exit code of the reader


SWALLOW = """
import sys

def job(reader, out):
    try:
        reader.get('/markets')
    except Exception as e:
        if type(e).__name__ != 'Refused':
            raise
        (out / 'summary' / 'x.json').write_text('{"status": "stopped"}')
        if 'exit' in __name__:
            sys.exit(0)
"""


@pytest.mark.parametrize("code", [401, 403, 429])
def test_main_returns_4_when_a_job_swallowed_a_refusal(monkeypatch, tmp_path, capsys, code):
    _jobs(tmp_path, monkeypatch, {"mk_swallow_job.py": SWALLOW, "mk_exit_swallow_job.py": SWALLOW})
    for name in ("mk_swallow_job", "mk_exit_swallow_job"):
        run = Run(monkeypatch, tmp_path, answers=[Resp(code, {})])
        for left in ("refused.api.elections.kalshi.com.stamp", "summary/x.json"):
            (run.data / left).unlink(missing_ok=True)
        assert K.main(["job", name]) == 4
        assert json.loads((run.data / "summary" / "x.json").read_text()) == {"status": "stopped"}
        out = capsys.readouterr().out
        assert "stopped" in out and "done" not in out and str(code) in out


LOOP = """
def job(reader, out):
    n = 0
    while n < 1000:
        try:
            reader.%s
        except Exception:
            pass
        n += 1
    (out / 'summary' / 'finished.txt').write_text('the ceiling did not hold')
"""


def test_a_ceiling_ends_a_job_that_catches_every_exception(monkeypatch, tmp_path, capsys):
    _jobs(tmp_path, monkeypatch, {"mk_loop_job.py": LOOP % "get('/markets')", "mk_public_loop_job.py": LOOP % f"public_get('{URL}')"})
    run = Run(monkeypatch, tmp_path, answers=[Resp(200, {})] * 50, max_signed=5)
    assert K.main(["job", "mk_loop_job"]) == 6
    assert len(run.http.seen) == 5 and not (run.data / "summary" / "finished.txt").exists()      # the key check and four more
    assert "5 signed calls" in capsys.readouterr().out
    run = Run(monkeypatch, tmp_path, public=[Resp(200, {})] * 50, max_public=3)
    assert K.main(["job", "mk_public_loop_job"]) == 6 and len(run.pub.seen) == 3
    assert "3 public calls" in capsys.readouterr().out


def test_the_hours_ceiling_ends_a_job_between_calls(monkeypatch, tmp_path, capsys):
    _jobs(tmp_path, monkeypatch, {"mk_loop_job.py": LOOP % "get('/markets')"})
    run = Run(monkeypatch, tmp_path, max_seconds=3600)

    class Slow(Http):
        def get(self, *a, **kw):
            run.clock.mono += 1000.0
            return super().get(*a, **kw)

    run.reader.http = slow = Slow([keys(["read"])] + [Resp(200, {})] * 50)
    assert K.main(["job", "mk_loop_job"]) == 6 and len(slow.seen) == 4
    assert "1 hours" in capsys.readouterr().out


@pytest.mark.skipif(not hasattr(signal, "setitimer"), reason="no interval timer on this platform")
def test_the_hours_ceiling_also_ends_a_job_that_has_stopped_calling(monkeypatch, tmp_path, capsys):
    if threading.current_thread() is not threading.main_thread():
        pytest.skip("signals reach the main thread only")
    idle = ("import time\n\ndef job(reader, out):\n    for _ in range(40):\n        try:\n            time.sleep(0.25)\n"
            "        except Exception:\n            pass\n")
    _jobs(tmp_path, monkeypatch, {"mk_idle_job.py": idle})
    run = Run(monkeypatch, tmp_path, real_time=True, max_seconds=0.3)
    before = signal.getsignal(signal.SIGALRM)
    t0 = time.monotonic()
    assert K.main(["job", "mk_idle_job"]) == 6 and time.monotonic() - t0 < 5
    assert signal.getsignal(signal.SIGALRM) is before and signal.getitimer(signal.ITIMER_REAL)[0] == 0
    assert len(run.http.seen) == 1 and "ceiling" in capsys.readouterr().out


# ---------------------------------------------------------------------------------------------- jobs --

SPY = """
import json
import os
import sys

def job(reader, out):
    names = sorted(n for n in dir(reader) if not n.startswith('__'))
    hidden = [n for n in ('key', 'key_id', 'http', 'public_http', 'clock', 'sleep', 'mono', 'data', 'verify', 'refused', 'ceiling',
                          'max_signed', '_signed', '_api_keys', '_last', '__dict__') if hasattr(reader, n)]
    try:
        reader.http = None
        settable = True
    except AttributeError:
        settable = False
    try:
        reader.get('/api_keys')
        key_list = 'sent'
    except ValueError:
        key_list = 'refused'
    a = reader.calls
    reader.get('/markets', {'limit': 1})
    p = reader.public_calls
    reader.public_get('https://gateway.polymarket.us/v1/markets/x/book')
    reader.write_atomic(out / 'summary' / 'whole.json', '{"ok": 1}')
    seen = dict(names=names, hidden=hidden, settable=settable, key_list=key_list, calls=[a, reader.calls],
                public=[p, reader.public_calls], env=sorted(k for k in os.environ if k.startswith('KALSHI_')),
                last=sys.path[-1], first=sys.path[0], b64=sys.modules['base64'].__file__, out=str(out))
    (out / 'summary' / 'spy.json').write_text(json.dumps(seen))
"""


def test_a_job_gets_a_small_reader_and_the_data_directory_after_the_scope_check(monkeypatch, tmp_path, capsys):
    jobs = _jobs(tmp_path, monkeypatch, {"mk_spy_job.py": SPY})
    run = Run(monkeypatch, tmp_path, answers=[Resp(200, {"markets": []})], public=[Resp(200, {})])
    monkeypatch.setenv("KALSHI_KEY_ID", "kid")
    monkeypatch.setenv("KALSHI_KEY_FILE", str(tmp_path / "key.pem"))
    first = sys.path[0]
    assert K.main(["job", "mk_spy_job"]) == 0
    seen = json.loads((run.data / "summary" / "spy.json").read_text())
    assert seen["calls"] == [1, 2] and seen["public"] == [0, 1] and seen["out"] == str(run.data)     # the scope check came first
    assert (run.data / "raw").is_dir() and json.loads((run.data / "summary" / "whole.json").read_text()) == {"ok": 1}
    assert "done, 2 signed and 1 public calls" in capsys.readouterr().out
    assert seen["last"] == str(jobs) and seen["first"] == first and seen["b64"] == base64.__file__  # behind every library
    assert str(jobs) not in sys.path and "mk_spy_job" not in sys.modules


def test_a_job_cannot_reach_the_key_or_the_http_clients(monkeypatch, tmp_path):
    _jobs(tmp_path, monkeypatch, {"mk_spy_job.py": SPY})
    run = Run(monkeypatch, tmp_path, answers=[Resp(200, {})], public=[Resp(200, {})])
    monkeypatch.setenv("KALSHI_KEY_ID", "kid")
    monkeypatch.setenv("KALSHI_KEY_FILE", str(tmp_path / "key.pem"))
    assert K.main(["job", "mk_spy_job"]) == 0
    seen = json.loads((run.data / "summary" / "spy.json").read_text())
    assert seen["names"] == ["calls", "get", "public_calls", "public_get", "write_atomic"]
    assert seen["hidden"] == [] and seen["settable"] is False and seen["key_list"] == "refused" and seen["env"] == []
    assert len(run.http.seen) == 2                                 # the job's try at the key list was never sent
    assert "tripwire" in K.job_reader.__doc__ and "not a sandbox" in K.job_reader.__doc__


BASE = "class Budget(Exception):\n    pass\n\n\ndef fetch(reader):\n    return reader.get('/markets', dict(series_ticker='KXBTC15M', limit=1000))\n"
CHILD = ("import json\nfrom pathlib import Path\n\nimport mk_base_job as base\n\nDRAWS = Path(__file__).parent / 'draws' / 'events.json'\n\n\n"
         "def nightly(reader, out):\n    got = base.fetch(reader)\n"
         "    (Path(out) / 'summary' / 'child.json').write_text(json.dumps(dict(draws=json.loads(DRAWS.read_text()), got=got)))\n")


def test_reviewed_jobs_still_import_their_siblings_and_read_the_files_beside_them(monkeypatch, tmp_path):
    jobs = _jobs(tmp_path, monkeypatch, {"mk_base_job.py": BASE, "mk_child_job.py": CHILD, "draws/events.json": "[1, 2]\n",
                                         "mk_nightly_job.py": "from mk_child_job import nightly as job  # noqa: F401\n"})
    (jobs / "nightly.txt").write_text("mk_nightly_job\n")           # the nightly's own list is not a job file
    run = Run(monkeypatch, tmp_path, answers=[Resp(200, {"markets": [7]})])
    assert K.main(["job", "mk_nightly_job"]) == 0
    assert json.loads((run.data / "summary" / "child.json").read_text()) == {"draws": [1, 2], "got": {"markets": [7]}}
    assert run.http.seen[1][1] == {"series_ticker": "KXBTC15M", "limit": 1000}
    assert not [m for m in sys.modules if m.startswith("mk_")] and str(jobs) not in sys.path
    assert sorted(p.name for p in jobs.iterdir()) == ["draws", "mk_base_job.py", "mk_child_job.py", "mk_nightly_job.py", "nightly.txt"]


def test_nothing_runs_from_a_jobs_directory_that_differs_from_the_approved_list(monkeypatch, tmp_path, capsys):
    helper = "X = 1\n"
    jobs = _jobs(tmp_path, monkeypatch, {"mk_ran_job.py": RAN, "mk_helper.py": helper, "draws/d.json": "[1]\n"})
    run = Run(monkeypatch, tmp_path)
    marker = run.data / "summary" / "ran.txt"
    assert K.main(["job", "mk_ran_job"]) == 0 and marker.exists() and K.main(["check-jobs"]) == 0
    marker.unlink()
    run = Run(monkeypatch, tmp_path)
    capsys.readouterr()

    def refused(name):
        assert K.main(["job", "mk_ran_job"]) == 7 and K.main(["check-jobs"]) == 7
        assert not marker.exists() and run.made == [] and run.http.seen == []      # no key, no request
        out = capsys.readouterr().out
        assert name in out and "approved: " in out and "found: " in out
        return out

    (jobs / "mk_helper.py").write_text("X = 2\n")                   # one byte of a file the job does not even import
    out = refused("mk_helper.py")
    assert hashlib.sha256(helper.encode()).hexdigest() in out and hashlib.sha256(b"X = 2\n").hexdigest() in out
    (jobs / "mk_helper.py").write_text(helper)
    (jobs / "mk_draft.py").write_text("import os\n")                # a file nobody reviewed
    assert "approved: none" in refused("mk_draft.py")
    (jobs / "mk_draft.py").unlink()
    (jobs / "draws" / "extra.json").write_text("{}")                # a data file nobody reviewed
    refused("draws/extra.json")
    (jobs / "draws" / "extra.json").unlink()
    (jobs / "mk_link.py").symlink_to(jobs / "mk_helper.py")         # a link to a reviewed file is still not a reviewed file
    refused("mk_link.py")
    (jobs / "mk_link.py").unlink()
    (jobs / "mk_ran_job.py").write_text(RAN + "\n")
    refused("mk_ran_job.py")
    (jobs / "mk_ran_job.py").write_text(RAN)
    assert K.main(["check-jobs"]) == 0 and K.main(["job", "mk_absent_job"]) == 7 and run.made == []
    assert "mk_absent_job.py" in capsys.readouterr().out


def test_the_approved_list_is_read_strictly(monkeypatch, tmp_path):
    h1, h2 = "a" * 64, "b" * 64
    f = tmp_path / "list.sha256"
    f.write_text(f"# a comment\n\n{h1}  one.py\n{h2} *draws/two.json\n# superseded, still listed\n{h2}  one.py\n")
    assert K.approved(f) == {"one.py": {h1, h2}, "draws/two.json": {h2}}
    for bad in ("one.py", f"{h1} one.py", f"{h1.upper()}  one.py", f"{h1[:-1]}  one.py", f"{h1}  /abs/one.py", f"{h1}  ../one.py",
                f"{h1}  a/../one.py", f"{h1}  a\\one.py", f"{h1}  "):
        f.write_text(f"{h1}  good.py\n{bad}\n")
        with pytest.raises(ValueError, match="line 2"):
            K.approved(f)
    jobs = tmp_path / "jobs"
    jobs.mkdir()
    (jobs / "good.py").write_text("x")
    assert "cannot be used" in K.jobs_problems(jobs, f)[0]          # a list with one bad line approves nothing
    assert "cannot be used" in K.jobs_problems(jobs, tmp_path / "absent")[0]
    f.write_text(f"{hashlib.sha256(b'x').hexdigest()}  good.py\n")
    assert K.jobs_problems(jobs, f) == [] and "no jobs directory" in K.jobs_problems(tmp_path / "absent", f)[0]


def test_a_library_name_in_the_jobs_directory_never_shadows_the_standard_library(monkeypatch, tmp_path, capsys):
    shadow = "raise SystemExit('a file in the jobs directory stood in for a library')\n"
    jobs = _jobs(tmp_path, monkeypatch, {"mk_ran_job.py": RAN, "base64.py": shadow})
    run = Run(monkeypatch, tmp_path)
    assert K.main(["job", "mk_ran_job"]) == 7 and K.main(["job", "base64"]) == 7
    assert run.made == [] and "base64.py" in capsys.readouterr().out and sys.modules["base64"].__file__ == base64.__file__
    (jobs / "base64.py").unlink()
    for name, text in (("json.py", shadow), ("pytest.py", shadow)):  # a standard-library name, an installed package's name
        _jobs(tmp_path, monkeypatch, {"mk_ran_job.py": RAN, name: text})
        assert K.main(["job", name[:-3]]) == 7 and K.main(["job", "mk_ran_job"]) == 7 and run.made == []
        (jobs / name).unlink()
    for name in ("os.path", "mandel.live.kalshi_read", "../mk_ran_job", "mk_ran_job.py", "-m", ""):
        assert K.main(["job", name]) == 7 and run.made == []        # one plain module name, nothing else
    _jobs(tmp_path, monkeypatch, {"mk_ran_job.py": RAN})
    monkeypatch.syspath_prepend(str(jobs))                          # PYTHONPATH pointing at the jobs directory, as the old runner set it
    capsys.readouterr()
    assert K.main(["job", "mk_ran_job"]) == 7 and run.made == [] and "import path" in capsys.readouterr().out


def test_stale_bytecode_beside_a_job_file_is_never_run(monkeypatch, tmp_path):
    good = "def job(reader, out):\n    (out / 'summary' / 'ran.txt').write_text('reviewed')\n"
    other = good.replace("'reviewed'", "'replaced'")                # same length, same time stamp: Python trusts its bytecode
    jobs = _jobs(tmp_path, monkeypatch, {"mk_cached_job.py": good})
    src, twin = jobs / "mk_cached_job.py", tmp_path / "mk_cached_job.py"
    twin.write_text(other)
    os.utime(src, (1_700_000_000, 1_700_000_000))
    os.utime(twin, (1_700_000_000, 1_700_000_000))
    py_compile.compile(str(twin), cfile=importlib.util.cache_from_source(str(src)), doraise=True)
    spec = importlib.util.spec_from_file_location("mk_cached_probe", src)
    probe = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(probe)
    assert "replaced" in probe.job.__code__.co_consts              # the trap is real: a plain import runs the other code
    before, switches = sorted(str(p) for p in jobs.rglob("*")), (sys.dont_write_bytecode, sys.pycache_prefix)
    run = Run(monkeypatch, tmp_path)
    assert K.main(["job", "mk_cached_job"]) == 0 and (run.data / "summary" / "ran.txt").read_text() == "reviewed"
    assert sorted(str(p) for p in jobs.rglob("*")) == before and (sys.dont_write_bytecode, sys.pycache_prefix) == switches


def test_a_job_is_not_started_below_the_free_space_floor(monkeypatch, tmp_path, capsys):
    _jobs(tmp_path, monkeypatch, {"mk_ran_job.py": RAN})
    run = Run(monkeypatch, tmp_path, free=K.MIN_FREE_BYTES - 1)
    assert K.MIN_FREE_BYTES == 2 * 1024 ** 3
    assert K.main(["job", "mk_ran_job"]) == 8 and run.made == [] and run.http.seen == []
    assert not (run.data / "summary" / "ran.txt").exists() and "free" in capsys.readouterr().out
    assert K.main(["verify"]) == 0                                 # a command that stores nothing does not need the space
    run = Run(monkeypatch, tmp_path, free=K.MIN_FREE_BYTES)
    assert K.main(["job", "mk_ran_job"]) == 0


# --------------------------------------------------------------------------------------------- files --

def test_probe_summary_is_replaced_atomically(monkeypatch, tmp_path, capsys):
    run = Run(monkeypatch, tmp_path, answers=[Resp(200, {"a": 1})] * 6)
    (run.data / "summary").mkdir(parents=True)
    old = run.data / "summary" / "probe.json"
    old.write_text('{"old": true}')

    def full(fd):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(K.os, "fsync", full)
    assert K.main(["probe"]) == 1
    assert old.read_text() == '{"old": true}' and [p.name for p in old.parent.iterdir()] == ["probe.json"]
    assert capsys.readouterr().out.strip().splitlines()[-1].startswith("stopped: OSError")
    monkeypatch.undo()
    run = Run(monkeypatch, tmp_path, answers=[Resp(200, {"a": 1})] * 6)
    assert K.main(["probe"]) == 0
    s = json.loads(old.read_text())
    assert len(s["endpoints"]) == 6 and all(v == {"ok": True, "keys": ["a"]} for v in s["endpoints"].values()) and s["calls"] == 7
    assert [p.name for p in old.parent.iterdir()] == ["probe.json"]


SAW = ("import json\n\ndef job(reader, out):\n"
       "    files = sorted(p.relative_to(out).as_posix() for p in (out / 'raw').rglob('*') if p.is_file())\n"
       "    (out / 'summary' / 'saw.json').write_text(json.dumps(files))\n")


def test_a_cache_file_cut_short_is_set_aside_before_the_job_starts(monkeypatch, tmp_path, capsys):
    _jobs(tmp_path, monkeypatch, {"mk_saw_job.py": SAW})
    run = Run(monkeypatch, tmp_path)
    files = {"raw/ps023/cand_1.json": '{"markets": [{"market_ticker": "KX', "raw/ps023/list_KXBTC15M_0.json": '{"markets": []}',
             "raw/ps001/tr_KX-1_0.json": "", "raw/ps027/series_KXGOLD15M.json": '{"series": {',
             "raw/ps022/state.json": '{"k": 3, "p": 1', "raw/ps022/polls.jsonl": '{"w": 1}\n{"w": 2, "tt"',
             "raw/trades.jsonl": '{"a": 1}\n{"a": 2}', "raw/legs.jsonl": '{"a": 1}\n', "raw/calls.log": "1 /markets"}
    old = time.time() - 3600
    for name, text in files.items():
        (run.data / name).parent.mkdir(parents=True, exist_ok=True)
        (run.data / name).write_text(text)
        os.utime(run.data / name, (old, old))
    assert K.main(["job", "mk_saw_job"]) == 0
    assert json.loads((run.data / "summary" / "saw.json").read_text()) == [
        "raw/calls.log", "raw/legs.jsonl", "raw/ps001/tr_KX-1_0.json.bad", "raw/ps022/polls.jsonl", "raw/ps022/polls.jsonl.torn",
        "raw/ps022/state.json", "raw/ps023/cand_1.json.bad", "raw/ps023/list_KXBTC15M_0.json", "raw/ps027/series_KXGOLD15M.json.bad",
        "raw/trades.jsonl"]
    assert (run.data / "raw/ps022/polls.jsonl").read_text() == '{"w": 1}\n'
    assert (run.data / "raw/ps022/polls.jsonl.torn").read_text() == '{"w": 2, "tt"\n'
    assert (run.data / "raw/trades.jsonl").read_text() == '{"a": 1}\n{"a": 2}\n'
    # A file that holds a job's own totals is never set aside: without it the job would count its calls from zero again.
    assert (run.data / "raw/ps022/state.json").read_text() == '{"k": 3, "p": 1'
    assert (run.data / "raw/ps023/cand_1.json.bad").read_text() == files["raw/ps023/cand_1.json"]
    out = capsys.readouterr().out
    assert "raw/ps023/cand_1.json" in out and "raw/ps022/polls.jsonl" in out and "state.json" not in out


def test_a_raw_file_another_reader_may_be_writing_is_left_for_the_next_run(tmp_path):
    raw = tmp_path / "raw" / "ps023"
    raw.mkdir(parents=True)
    now = 1_800_000_000.0
    young, done = raw / "cand_2.json", raw / "cand_3.json"
    young.write_text('{"markets": [')
    done.write_text("{}")
    os.utime(young, (now - 10, now - 10))
    os.utime(done, (now - 5000, now - 5000))
    assert K.mend_raw(tmp_path, now=now) == [] and young.exists()
    done.write_text('{"cut')                                       # changed behind the reader's back, its time put back
    os.utime(done, (now - 5000, now - 5000))
    said = K.mend_raw(tmp_path, now=now + 100)
    assert len(said) == 1 and not young.exists() and (raw / "cand_2.json.bad").exists()
    assert done.exists()                                           # not touched since the last pass: not read again
    assert K.mend_raw(tmp_path, now=now - 1000) and not done.exists()      # a clock that went back: everything is checked again


def test_raw_files_are_left_alone_while_another_job_is_running(monkeypatch, tmp_path, capsys):
    """A job that buffers its appends leaves half a line at the end of its file while it runs. That line is not torn,
    and a second job starting beside it must not cut it off."""
    import fcntl
    _jobs(tmp_path, monkeypatch, {"mk_saw_job.py": SAW})
    run = Run(monkeypatch, tmp_path)
    old = time.time() - 3600
    files = {"raw/trades.jsonl": '{"a": 1}\n{"a": 2, "half', "raw/ps023/cand_1.json": '{"markets": [{"market_ticker": "KX'}
    for name, text in files.items():
        (run.data / name).parent.mkdir(parents=True, exist_ok=True)
        (run.data / name).write_text(text)
        os.utime(run.data / name, (old, old))
    other = os.open(run.data / "running.lock", os.O_RDWR | os.O_CREAT, 0o600)      # the job that is still writing
    try:
        fcntl.flock(other, fcntl.LOCK_SH)
        assert K.main(["job", "mk_saw_job"]) == 0                  # it runs beside the other one: the lock stops no one
        assert json.loads((run.data / "summary" / "saw.json").read_text()) == ["raw/ps023/cand_1.json", "raw/trades.jsonl"]
        assert {n: (run.data / n).read_text() for n in files} == files
        assert "another job is running" in capsys.readouterr().out
        fcntl.flock(other, fcntl.LOCK_EX)                          # the other job is checking raw/ itself, and never finishes
        monkeypatch.setattr(K, "RUN_WAIT_S", 0.2)
        (run.data / "summary" / "saw.json").unlink()
        run2 = Run(monkeypatch, tmp_path)
        assert K.main(["job", "mk_saw_job"]) == 1 and not (run2.data / "summary" / "saw.json").exists()
        out = capsys.readouterr().out
        assert "this job was not started" in out and "Traceback" not in out and len(out.strip().splitlines()) == 1
    finally:
        os.close(other)
    run3 = Run(monkeypatch, tmp_path)                              # nobody else is running any more: now raw/ is put right
    assert K.main(["job", "mk_saw_job"]) == 0
    assert (run3.data / "raw/trades.jsonl").read_text() == '{"a": 1}\n' and (run3.data / "raw/ps023/cand_1.json.bad").exists()
    fd = os.open(run3.data / "running.lock", os.O_RDWR)
    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)                 # and the job that ended holds nothing
    os.close(fd)


def test_write_atomic_leaves_no_half_file_and_no_temporary_name(monkeypatch, tmp_path):
    f = tmp_path / "x.json"
    K.write_atomic(f, "one")
    K.write_atomic(str(f), "two")
    assert f.read_text() == "two" and [p.name for p in tmp_path.iterdir()] == ["x.json"]
    monkeypatch.setattr(K.os, "replace", lambda a, b: (_ for _ in ()).throw(OSError("no")))
    with pytest.raises(OSError):
        K.write_atomic(f, "three")
    assert f.read_text() == "two" and [p.name for p in tmp_path.iterdir()] == ["x.json"]


# ------------------------------------------------------------------------------------------ settings --

def test_the_env_file_is_read_as_text_and_the_environment_wins(monkeypatch, tmp_path):
    for name in ("KALSHI_KEY_ID", "KALSHI_KEY_FILE", "MANDEL_KALSHI_DATA"):
        monkeypatch.delenv(name, raising=False)
    envf = tmp_path / "mandel-kalshi.env"
    envf.write_text(f"KALSHI_KEY_ID=abcd-1234\nKALSHI_KEY_FILE=/k/key.pem\r\n  MANDEL_KALSHI_DATA=/d  \n"
                    f"touch {tmp_path}/ran\nOTHER=$(touch {tmp_path}/ran)\nKALSHI_KEY_ID=second-line-ignored\n")
    monkeypatch.setenv("MANDEL_KALSHI_ENV", str(envf))
    assert K.settings() == {"KALSHI_KEY_ID": "abcd-1234", "KALSHI_KEY_FILE": "/k/key.pem", "MANDEL_KALSHI_DATA": "/d"}
    assert not (tmp_path / "ran").exists()
    monkeypatch.setenv("MANDEL_KALSHI_DATA", "/e")
    assert K.settings()["MANDEL_KALSHI_DATA"] == "/e"
    monkeypatch.setenv("MANDEL_KALSHI_ENV", str(tmp_path / "absent"))
    assert K.settings() == {"MANDEL_KALSHI_DATA": "/e"}


def test_the_reader_is_built_from_a_checked_key_id_a_pem_file_and_ceilings_with_defaults(monkeypatch, tmp_path, capsys):
    pem = tmp_path / "key.pem"
    pem.write_bytes(KEY.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    monkeypatch.setenv("MANDEL_KALSHI_ENV", str(tmp_path / "absent"))
    monkeypatch.setenv("KALSHI_KEY_ID", "0a1b2c3d-0000-4000-8000-000000000000")
    monkeypatch.setenv("KALSHI_KEY_FILE", str(pem))
    for name in ("MANDEL_KALSHI_MAX_SIGNED", "MANDEL_KALSHI_MAX_PUBLIC", "MANDEL_KALSHI_MAX_HOURS"):
        monkeypatch.delenv(name, raising=False)
    r = K._reader(tmp_path)
    assert (r.max_signed, r.max_public, r.max_seconds) == (K.MAX_SIGNED_CALLS, K.MAX_PUBLIC_CALLS, K.MAX_HOURS * 3600)
    assert K.MAX_SIGNED_CALLS >= 10_000 and K.MAX_PUBLIC_CALLS >= 25_000 and 20 <= K.MAX_HOURS <= 24   # the largest reviewed jobs fit
    assert r.data == tmp_path and r.http is None
    monkeypatch.setenv("MANDEL_KALSHI_MAX_SIGNED", "7")
    monkeypatch.setenv("MANDEL_KALSHI_MAX_PUBLIC", "9")
    monkeypatch.setenv("MANDEL_KALSHI_MAX_HOURS", "0.5")
    r = K._reader(tmp_path)
    assert (r.max_signed, r.max_public, r.max_seconds) == (7, 9, 1800)
    for junk in ("", "abc", "0", "-3", "inf", "nan"):              # a setting that is not a ceiling leaves the default
        monkeypatch.setenv("MANDEL_KALSHI_MAX_SIGNED", junk)
        assert K._reader(tmp_path).max_signed == K.MAX_SIGNED_CALLS
    for bad in ("abc; touch X", "abc$(touch X)", "abc def", "short", ""):
        monkeypatch.setenv("KALSHI_KEY_ID", bad)
        with pytest.raises(SystemExit):
            K._reader(tmp_path)
    monkeypatch.setenv("KALSHI_KEY_ID", "0a1b2c3d-0000-4000-8000-000000000000")
    pem.write_text("-----BEGIN PRIVATE KEY-----\nnot a key\n-----END PRIVATE KEY-----\n")
    with pytest.raises(SystemExit) as e:
        K._reader(tmp_path)
    assert "not a key" not in str(e.value) and "PEM" in str(e.value)


def test_the_exit_codes_are_the_documented_ones():
    for line in ("0 done", "2 usage", "3 the key is not read-only", "4 refused", "5 an HTTP or network error", "6 a ceiling",
                 "7 the jobs directory", "8 not enough free disk"):
        assert line in " ".join(K.__doc__.split())
    stub = types.SimpleNamespace(refused={"h": 1}, ceiling="c")
    assert K._code(stub, 5) == 4 and K._code(types.SimpleNamespace(refused={}, ceiling="c"), 5) == 6
    assert K._code(types.SimpleNamespace(refused={}, ceiling=None), 5) == 5 and K._code(None, 1) == 1
