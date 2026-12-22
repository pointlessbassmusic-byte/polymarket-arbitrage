"""
A signed, READ-ONLY Kalshi reader for the box (2026-12-22).

Why it lives on the box: Kalshi signs every request with a private key at send time, which a cloud session's fixed
header secret cannot do, and the keyless budget from the cloud is one call every minute or two for the whole desk.

What it can do: HTTP GET, nothing else. There is no code path here that sends another method, and `verify` refuses a
key that carries any write scope, so even a mistake elsewhere cannot place, cancel or move anything with it.

    python -m mandel.live.kalshi_read verify            # the key signs, and it is read-only
    python -m mandel.live.kalshi_read probe             # which data the key reaches; writes a summary with no account data
    python -m mandel.live.kalshi_read get /markets status=open limit=5 --out markets.json
    python -m mandel.live.kalshi_read job some.reviewed.module     # runs its job(reader, out_dir)

Environment (from /etc/mandel-kalshi.env, mode 600): KALSHI_KEY_ID, KALSHI_KEY_FILE (a PEM file, mode 600).
Raw responses stay in MANDEL_KALSHI_DATA/raw on the box; only MANDEL_KALSHI_DATA/summary is pushed (kalshi/status).
A 429 stops the run: no retry.
"""

from __future__ import annotations

import base64
import json
import os
import sys
import time
from pathlib import Path
from typing import Optional

BASE = "https://api.elections.kalshi.com"
PREFIX = "/trade-api/v2"
PUBLIC_HOSTS = ("gateway.polymarket.us",)      # keyless second-venue reads a job may make; nothing else
MIN_INTERVAL_S = 0.5               # two calls a second at most: a tenth of the Basic tier's read budget


class Refused(RuntimeError):
    """The venue said no (401, 403, 429). The run stops; nothing is retried."""


class WriteScope(RuntimeError):
    """The key can do more than read. It is not used."""


def load_key(path: str):
    from cryptography.hazmat.primitives import serialization
    return serialization.load_pem_private_key(Path(path).read_bytes(), password=None)


def sign(key, ts_ms: str, method: str, path: str) -> str:
    """Base64 signature over timestamp + method + path, the path without its query string (Kalshi's rule)."""
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.asymmetric import ed25519, padding, rsa
    msg = (ts_ms + method + path.split("?")[0]).encode()
    if isinstance(key, ed25519.Ed25519PrivateKey):
        sig = key.sign(msg)
    elif isinstance(key, rsa.RSAPrivateKey):
        sig = key.sign(msg, padding.PSS(mgf=padding.MGF1(hashes.SHA256()), salt_length=padding.PSS.DIGEST_LENGTH), hashes.SHA256())
    else:
        raise ValueError("the key is neither Ed25519 nor RSA")
    return base64.b64encode(sig).decode()


def write_scopes(keys: list, key_id: str) -> list:
    """The write scopes of THIS key in a GET /api_keys answer. Raises when the key is not in the list: a key whose
    scopes cannot be read is treated as unsafe."""
    for k in keys:
        if k.get("api_key_id") == key_id:
            if "scopes" not in k:
                raise WriteScope("the venue did not say which scopes this key has")
            return sorted(s for s in k["scopes"] if str(s).startswith("write"))
    raise WriteScope("this key is not in the account's key list")


class Reader:
    def __init__(self, key_id: str, key, http=None, clock=time.time, sleep=time.sleep):
        self.key_id, self.key, self.clock, self.sleep = key_id, key, clock, sleep
        self.http = http
        self.calls, self._last = 0, 0.0
        self.public_http, self.public_calls, self._last_public = None, 0, 0.0   # a separate client: never the signed one

    def get(self, path: str, params: Optional[dict] = None) -> dict:
        """One signed GET under /trade-api/v2. Any other method does not exist here."""
        if not path.startswith("/"):
            raise ValueError("path must start with /")
        full = PREFIX + path
        wait = self._last + MIN_INTERVAL_S - self.clock()
        if wait > 0:
            self.sleep(wait)
        ts = str(int(self.clock() * 1000))
        headers = {"KALSHI-ACCESS-KEY": self.key_id, "KALSHI-ACCESS-TIMESTAMP": ts,
                   "KALSHI-ACCESS-SIGNATURE": sign(self.key, ts, "GET", full), "Accept": "application/json"}
        if self.http is None:
            import httpx
            self.http = httpx.Client(timeout=30)
        r = self.http.get(BASE + full, params=params or None, headers=headers)
        self._last, self.calls = self.clock(), self.calls + 1
        if r.status_code in (401, 403, 429):
            raise Refused(f"{r.status_code} on GET {path}: stopped, not retried")
        r.raise_for_status()
        return r.json()

    def public_get(self, url: str, params: Optional[dict] = None) -> dict:
        """One KEYLESS GET to an allowlisted public host, for a job that must read a second venue in the same second.
        It carries no Kalshi header and no credential of any kind; at most one call a second; a refusal stops the run."""
        from urllib.parse import urlsplit
        u = urlsplit(url)
        if u.scheme != "https" or u.hostname not in PUBLIC_HOSTS:
            raise ValueError(f"host not allowed for a public read: {u.hostname}")
        wait = self._last_public + 1.0 - self.clock()
        if wait > 0:
            self.sleep(wait)
        if self.public_http is None:
            import httpx
            self.public_http = httpx.Client(timeout=20, headers={"User-Agent": "research-reader", "Accept": "application/json"})
        r = self.public_http.get(url, params=params or None)
        self._last_public, self.public_calls = self.clock(), self.public_calls + 1
        if r.status_code in (401, 403, 429):
            raise Refused(f"{r.status_code} on public GET {u.hostname}{u.path}: stopped, not retried")
        r.raise_for_status()
        return r.json()

    def verify(self) -> list:
        """The scopes of this key. Raises WriteScope when any of them writes."""
        keys = self.get("/api_keys").get("api_keys", [])
        bad = write_scopes(keys, self.key_id)
        if bad:
            raise WriteScope(f"this key can write ({', '.join(bad)}). Delete it at kalshi.com and make one with the read scope only")
        return sorted(next(k["scopes"] for k in keys if k.get("api_key_id") == self.key_id))


PROBES = (("/exchange/status", None), ("/series/KXBTC15M", None), ("/markets", {"limit": 1, "status": "open"}),
          ("/markets/trades", {"limit": 1}), ("/events/multivariate", {"limit": 1}), ("/historical/cutoff", None))


def probe(reader: Reader) -> dict:
    """Which public data the key reaches, with nothing about the account in the summary."""
    out = {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "endpoints": {}}
    for path, params in PROBES:
        try:
            body = reader.get(path, params)
            out["endpoints"][path] = {"ok": True, "keys": sorted(body)[:12] if isinstance(body, dict) else None}
        except Refused as e:
            out["endpoints"][path] = {"ok": False, "why": str(e)}
            if "429" in str(e):
                break
        except Exception as e:  # noqa: BLE001 - a probe reports, it does not judge
            out["endpoints"][path] = {"ok": False, "why": type(e).__name__ + ": " + str(e)[:120]}
    out["calls"] = reader.calls
    return out


def _reader() -> Reader:
    kid, kf = os.environ.get("KALSHI_KEY_ID", ""), os.environ.get("KALSHI_KEY_FILE", "")
    if not kid or not kf:
        raise SystemExit("KALSHI_KEY_ID and KALSHI_KEY_FILE are not set (see deploy/kalshi/install.sh)")
    return Reader(kid, load_key(kf))


def main(argv: Optional[list] = None) -> int:
    a = list(sys.argv[1:] if argv is None else argv)
    cmd = a[0] if a else ""
    data = Path(os.environ.get("MANDEL_KALSHI_DATA", str(Path.home() / "mandel-kalshi-data")))
    try:
        r = _reader()
        scopes = r.verify()                                   # every command starts here: a writing key is never used
        if cmd == "verify":
            print(f"verify: ok. The key signs and is read-only (scopes: {', '.join(scopes)})")
            return 0
        if cmd == "probe":
            s = probe(r)
            (data / "summary").mkdir(parents=True, exist_ok=True)
            (data / "summary" / "probe.json").write_text(json.dumps(s, indent=1))
            for p, v in s["endpoints"].items():
                print(f"probe: {p}: {'ok' if v['ok'] else v['why']}")
            return 0
        if cmd == "get" and len(a) >= 2:
            out = a[a.index("--out") + 1] if "--out" in a else None
            params = dict(x.split("=", 1) for x in a[2:] if "=" in x and not x.startswith("--"))
            body = r.get(a[1], params)
            if out:
                (data / "raw").mkdir(parents=True, exist_ok=True)
                (data / "raw" / Path(out).name).write_text(json.dumps(body))
                print(f"get: wrote raw/{Path(out).name} ({len(json.dumps(body))} bytes); it stays on this box")
            else:
                print(json.dumps(body)[:2000])
            return 0
        if cmd == "job" and len(a) == 2:
            # A reviewed research job: `job(reader, out_dir)` in a module Mandel read at the pinned commit. It gets the
            # reader (GET only) and the data directory, nothing else; only out_dir/summary is ever pushed.
            import importlib
            (data / "raw").mkdir(parents=True, exist_ok=True)
            (data / "summary").mkdir(parents=True, exist_ok=True)
            importlib.import_module(a[1]).job(r, data)
            print(f"job {a[1]}: done, {r.calls} calls")
            return 0
    except WriteScope as e:
        print(f"REFUSED: {e}")
        return 3
    except Refused as e:
        print(f"stopped: {e}")
        return 4
    print(__doc__)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
