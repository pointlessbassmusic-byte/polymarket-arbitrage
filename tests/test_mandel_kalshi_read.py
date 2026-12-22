import base64
import inspect

import pytest
from cryptography.hazmat.primitives.asymmetric import ed25519, padding, rsa
from cryptography.hazmat.primitives import hashes

from mandel.live import kalshi_read as K


class Resp:
    def __init__(self, code, body):
        self.status_code, self._b = code, body

    def json(self):
        return self._b

    def raise_for_status(self):
        assert self.status_code < 400


class Http:
    def __init__(self, answers):
        self.answers, self.seen = list(answers), []

    def get(self, url, params=None, headers=None):
        self.seen.append((url, params, headers))
        return self.answers.pop(0)


def _reader(answers, key=None):
    t = [1000.0]
    return Reader_(answers, key, t)


def Reader_(answers, key, t):
    http = Http(answers)
    r = K.Reader("kid", key or ed25519.Ed25519PrivateKey.generate(), http=http, clock=lambda: t[0], sleep=lambda s: t.__setitem__(0, t[0] + s))
    return r, http, t


def test_the_signature_covers_timestamp_method_and_the_path_without_its_query():
    key = ed25519.Ed25519PrivateKey.generate()
    sig = base64.b64decode(K.sign(key, "123", "GET", "/trade-api/v2/markets?limit=5"))
    key.public_key().verify(sig, b"123GET/trade-api/v2/markets")
    rk = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    rk.public_key().verify(base64.b64decode(K.sign(rk, "123", "GET", "/x")), b"123GET/x",
                           padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.DIGEST_LENGTH), hashes.SHA256())


def test_a_key_with_any_write_scope_is_refused_and_an_unlisted_key_too():
    ok = [{"api_key_id": "kid", "scopes": ["read"]}, {"api_key_id": "other", "scopes": ["read", "write"]}]
    r, _, _ = _reader([Resp(200, {"api_keys": ok})])
    assert r.verify() == ["read"]
    for scopes in (["read", "write"], ["read", "write::trade"], ["write::transfer"]):
        r, _, _ = _reader([Resp(200, {"api_keys": [{"api_key_id": "kid", "scopes": scopes}]})])
        with pytest.raises(K.WriteScope):
            r.verify()
    for keys in ([], [{"api_key_id": "kid"}]):
        r, _, _ = _reader([Resp(200, {"api_keys": keys})])
        with pytest.raises(K.WriteScope):
            r.verify()


def test_a_refusal_stops_and_is_not_retried_and_calls_are_spaced():
    r, http, t = _reader([Resp(200, {}), Resp(429, {}), Resp(200, {})])
    r.get("/exchange/status")
    with pytest.raises(K.Refused):
        r.get("/markets", {"limit": 1})
    assert len(http.seen) == 2 and t[0] == 1000.0 + K.MIN_INTERVAL_S
    assert http.seen[1][0] == "https://api.elections.kalshi.com/trade-api/v2/markets" and http.seen[1][2]["KALSHI-ACCESS-KEY"] == "kid"


def test_the_module_can_only_send_get():
    src = inspect.getsource(K)
    for word in (".post(", ".put(", ".delete(", ".patch(", ".request("):
        assert word not in src


def test_every_command_checks_the_scopes_first(monkeypatch, tmp_path, capsys):
    r, http, _ = _reader([Resp(200, {"api_keys": [{"api_key_id": "kid", "scopes": ["read", "write"]}]})])
    monkeypatch.setattr(K, "_reader", lambda: r)
    monkeypatch.setenv("MANDEL_KALSHI_DATA", str(tmp_path))
    assert K.main(["get", "/markets"]) == 3 and len(http.seen) == 1
    assert "REFUSED" in capsys.readouterr().out


def test_a_job_gets_the_reader_and_the_data_directory_after_the_scope_check(monkeypatch, tmp_path):
    import sys
    import types
    seen = {}
    mod = types.ModuleType("fake_job")
    mod.job = lambda reader, out: seen.update(calls=reader.calls, out=out)
    monkeypatch.setitem(sys.modules, "fake_job", mod)
    r, http, _ = _reader([Resp(200, {"api_keys": [{"api_key_id": "kid", "scopes": ["read"]}]})])
    monkeypatch.setattr(K, "_reader", lambda: r)
    monkeypatch.setenv("MANDEL_KALSHI_DATA", str(tmp_path))
    assert K.main(["job", "fake_job"]) == 0
    assert seen == {"calls": 1, "out": tmp_path} and (tmp_path / "summary").is_dir()


def test_a_public_read_goes_only_to_an_allowlisted_host_and_carries_no_key():
    r, http, _ = _reader([])
    pub = Http([Resp(200, {"ok": 1}), Resp(429, {})])
    r.public_http = pub
    assert r.public_get("https://gateway.polymarket.us/v1/markets/x/book") == {"ok": 1}
    assert pub.seen[0][2] is None and http.seen == []                       # no headers passed, the signed client untouched
    with pytest.raises(K.Refused):
        r.public_get("https://gateway.polymarket.us/v1/markets/x/book")
    for bad in ("https://api.elections.kalshi.com/trade-api/v2/portfolio/orders", "http://gateway.polymarket.us/x", "https://example.com/"):
        with pytest.raises(ValueError):
            r.public_get(bad)
