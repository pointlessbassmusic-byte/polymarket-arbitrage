"""
A signed, READ-ONLY Kalshi reader for the server (2026-12-22).

Why it lives on the server: Kalshi signs every request with a private key at send time, which a cloud session's fixed
header secret cannot do, and the keyless budget from the cloud is one call every minute or two for the whole desk.

What it can do: HTTP GET, nothing else. There is no code path here that sends another method, and `verify` refuses a
key that is not read-only, so even a mistake elsewhere cannot place, cancel or move anything with it.

    python -m mandel.live.kalshi_read verify            # the key signs, and it is read-only
    python -m mandel.live.kalshi_read probe             # which data the key reaches; writes a summary with no account data
    python -m mandel.live.kalshi_read get /markets status=open limit=5 --out markets.json
    python -m mandel.live.kalshi_read job ps023_job     # job(reader, out_dir) of a reviewed file in the jobs directory
    python -m mandel.live.kalshi_read check-jobs        # the jobs directory against the approved list: no key, no request

What it holds itself to:
  1. Routes. Only the public market-data routes in ROUTES are signed. An account route, a route that is not on the
     list and a path with `..`, `//`, `%`, a backslash, `?`, `#` or a blank are refused before anything is signed or
     sent. The one account route, GET /api_keys, is read by the scope check alone.
  2. Scopes. Every command that uses the key first reads the key's scopes. Read-only means a list in which every
     element is `read` or starts with `read::`. Anything else stops the command with exit 3.
  3. Pacing. Two signed calls a second at most and one public call a second at most, for every reader process on the
     server together: each host has one stamp file in the data directory, taken under a lock, written before a request
     leaves and again when it has ended, on the monotonic clock.
  4. Refusal. After a 401, 403 or 429 nothing more goes to that host from this process, the command ends with exit 4
     even when a job caught the error, and a stamp file keeps work for that host from starting again until the next
     UTC day. Deleting the stamp file starts it sooner.
  5. Nothing is sent twice. A timeout, a reset, a 5xx, a 404 or an answer that is not JSON is reported once, and it
     ends a job that does not handle it with one line and exit 5.
  6. Ceilings. One process sends at most MAX_SIGNED_CALLS signed and MAX_PUBLIC_CALLS public requests and runs for at
     most MAX_HOURS hours. A ceiling is not an Exception, so a job's `except Exception` cannot swallow it.
  7. Jobs. A job is one reviewed file in the jobs directory. Nothing there runs unless every file in the directory is
     on the approved list (deploy/kalshi/approved_jobs.sha256) with approved contents. The directory is added to the
     END of the import path, after the scope check, so no file in it can stand in for a library. A job is handed a
     small object with get, public_get, calls, public_calls and write_atomic, and the KALSHI_* variables are removed
     from the environment first. That is a tripwire against a careless job, not a sandbox: a job runs in this process
     as this user, and the review of the file is what keeps it honest.
  8. Files. Raw answers stay in the data directory's raw/ and only summary/ is pushed (branch kalshi/status). No job
     starts with less than 2 GB free. Before a job starts, a cache file under raw/ (a name that begins list_, cand_,
     tr_ or series_) that is not complete JSON is set aside so that the job fetches it again, and a cut-short last
     line of a .jsonl file is moved into a .torn file beside it. Nothing else under raw/ is changed, and nothing at
     all while another job is running on the same data directory, because its files are not at rest.

Exit codes: 0 done. 1 an error in a job or in this module (one line). 2 usage. 3 the key is not read-only. 4 refused by
a venue. 5 an HTTP or network error, not retried. 6 a ceiling. 7 the jobs directory does not match the approved list.
8 not enough free disk.

Settings: KALSHI_KEY_ID and KALSHI_KEY_FILE (a PEM file, mode 600), from the environment or else from
/etc/mandel-kalshi.env, which is read as text and never run. MANDEL_KALSHI_DATA is the data directory and
MANDEL_KALSHI_JOBS the jobs directory. MANDEL_KALSHI_MAX_SIGNED, MANDEL_KALSHI_MAX_PUBLIC and MANDEL_KALSHI_MAX_HOURS
set the ceilings.
"""

from __future__ import annotations

import base64
import contextlib
import hashlib
import importlib
import importlib.machinery
import importlib.util
import json
import math
import os
import re
import shutil
import signal
import stat
import sys
import tempfile
import threading
import time
import traceback
from pathlib import Path
from typing import Optional
from urllib.parse import urlsplit

try:
    import fcntl                       # the shared pacing gate is a file lock, and the server is Linux
except ImportError:                    # pragma: no cover - without it the reader refuses to run with a data directory
    fcntl = None

BASE = "https://api.elections.kalshi.com"
HOST = "api.elections.kalshi.com"
PREFIX = "/trade-api/v2"
PUBLIC_HOSTS = ("gateway.polymarket.us",)      # keyless second-venue reads a job may make; nothing else
MIN_INTERVAL_S = 0.5               # two signed calls a second at most: a tenth of the Basic tier's read budget
PUBLIC_INTERVAL_S = 1.0            # one public call a second at most
MAX_SIGNED_CALLS = 10_100          # one process: the largest reviewed job stops itself at 10,000, plus the scope check
MAX_PUBLIC_CALLS = 25_100          # one process: the largest reviewed job stops itself at 25,000
MAX_HOURS = 21.0                   # one process: the longest reviewed job stops itself after 20 hours
LATE_CALLS = 3                     # calls a job may still try on a host that refused, before the process is stopped
GATE_WAIT_S = 60.0                 # how long a reader waits for another reader to hand over a host's pacing stamp
GATE_POLL_S = 0.05
RUN_WAIT_S = 600.0                 # how long a job waits for another job to finish checking raw/ before it gives up
MIN_FREE_BYTES = 2 * 1024 ** 3     # no job starts with less free disk than this under the data directory
SETTLE_S = 60                      # a raw file younger than this may still be being written by another reader
TAIL_BYTES = 4 * 1024 ** 2         # the longest last line of a .jsonl file that is looked at
CACHE_PREFIXES = ("list_", "cand_", "tr_", "series_")    # raw files the reviewed jobs fetch again when they are absent
ENV_FILE = "/etc/mandel-kalshi.env"
APPROVED_JOBS = Path(__file__).resolve().parents[2] / "deploy" / "kalshi" / "approved_jobs.sha256"

# The public market-data routes this reader signs: the ones the probe and the reviewed jobs use. A segment that names a
# series or a market starts with a letter or a digit, so it can never be `..`. A new route is one reviewed line here.
_SEG = r"[A-Za-z0-9][A-Za-z0-9._-]*"
ROUTES = tuple(re.compile(p) for p in (
    r"/exchange/status",
    r"/series/" + _SEG,
    r"/events/multivariate",
    r"/markets",
    r"/markets/trades",
    r"/markets/candlesticks",
    r"/markets/" + _SEG + r"/orderbook",
    r"/milestones",
    r"/historical/cutoff",
    r"/historical/markets",
    r"/historical/markets/" + _SEG + r"/candlesticks",
))
_NEVER_IN_A_PATH = ("..", "//", "%", "\\", "?", "#")
_KEY_ID = re.compile(r"[A-Za-z0-9-]{8,64}")
_JOB_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_FILE_NAME = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]*")
_APPROVED_LINE = re.compile(r"([0-9a-f]{64}) [ *](\S(?:.*\S)?)")


class Refused(RuntimeError):
    """The venue said no (401, 403, 429). The run stops; nothing is retried."""

    def __init__(self, message: str, status: Optional[int] = None, host: Optional[str] = None):
        super().__init__(message)
        self.status, self.host = status, host


class WriteScope(RuntimeError):
    """The key is not read-only, or its scopes cannot be read. It is not used."""


class HttpError(Exception):
    """A request ended without a usable answer and without a refusal: a timeout, a reset, a 5xx, a 404, a redirect, a
    body that is not JSON. It was sent once and this module does not send it again."""


class Ceiling(BaseException):
    """This process reached a ceiling of its own: signed calls, public calls or hours. It is not an Exception, so that
    a job's `except Exception` cannot swallow it and carry on."""


def _now() -> float:
    return time.time()


def _free_bytes(path) -> int:
    return shutil.disk_usage(path).free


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


def check_path(path) -> str:
    """The path, when it is one of the public market-data routes in ROUTES. Raises ValueError for anything else, before
    anything is signed: an account route, a route that is not on the list, or a path that a client or a server could
    read as a different one."""
    if not isinstance(path, str) or not path.startswith("/"):
        raise ValueError("path must start with /")
    if any(x in path for x in _NEVER_IN_A_PATH) or any(c <= " " or c > "~" for c in path):
        raise ValueError(f"not a path this reader signs ('..', '//', '%', a backslash, '?', '#' or a blank in it): {path[:80]!r}")
    if not any(r.fullmatch(path) for r in ROUTES):
        raise ValueError(f"not a route this reader signs (public market data only, see ROUTES): {path[:80]!r}")
    return path


def check_public_url(url) -> tuple:
    """(host, the URL rebuilt from its checked parts) for a keyless read. Raises ValueError unless it is https to a host
    in PUBLIC_HOSTS on the default port, with no user or password in it. The rebuilt URL is what is sent, so the check
    and the client cannot read one string two ways."""
    refuse = ValueError("not allowed for a public read: https, a host in PUBLIC_HOSTS, no user, no port, a plain path")
    if not isinstance(url, str) or "\\" in url or any(c <= " " or c > "~" for c in url):
        raise refuse
    try:
        u = urlsplit(url)
        port = u.port
    except ValueError:
        raise refuse from None
    path = u.path or "/"
    if (u.scheme != "https" or u.hostname not in PUBLIC_HOSTS or u.username is not None or u.password is not None
            or port not in (None, 443) or u.fragment or ".." in path or "//" in path or "%" in path):
        raise refuse
    return u.hostname, f"https://{u.hostname}{path}" + (f"?{u.query}" if u.query else "")


def key_scopes(keys, key_id: str):
    """What a GET /api_keys answer says the scopes of THIS key are. Raises when the key is not in the list or carries
    no scopes field: a key whose scopes cannot be read is treated as unsafe."""
    for k in keys if isinstance(keys, list) else []:
        if isinstance(k, dict) and k.get("api_key_id") == key_id:
            if "scopes" not in k:
                raise WriteScope("the venue did not say which scopes this key has")
            return k["scopes"]
    raise WriteScope("this key is not in the account's key list")


def scopes_seen(scopes) -> str:
    """The scope names as the venue gave them, cut down to something safe to print."""
    items = scopes if isinstance(scopes, list) else [scopes]
    return ", ".join(re.sub(r"[^A-Za-z0-9_:.*-]", "?", str(s))[:40] for s in items[:12]) or "none"


def not_read_only(scopes) -> Optional[str]:
    """Why these scopes are not read-only, or None when they are. Read-only means a list of strings, not empty, in which
    every element is exactly `read` or starts with `read::`. Anything else fails: another name, another case, a string
    in place of the list, an empty list."""
    if not isinstance(scopes, list):
        return f"the venue gave this key's scopes as {type(scopes).__name__}, not as a list (scopes seen: {scopes_seen(scopes)})"
    if not scopes:
        return "the venue lists no scope for this key (scopes seen: none)"
    bad = [s for s in scopes if not (isinstance(s, str) and (s == "read" or s.startswith("read::")))]
    if not bad:
        return None
    remedy = "Delete it at kalshi.com and make one with the read scope only"
    if any(isinstance(s, str) and s.strip().lower().startswith("write") for s in bad):
        return f"this key can write (scopes seen: {scopes_seen(scopes)}). {remedy}"
    return (f"this key has a scope this reader does not know (scopes seen: {scopes_seen(scopes)}). Only read and "
            f"read::name are accepted. {remedy}")


def write_atomic(path, text: str) -> None:
    """Write a whole file or leave the old one as it was: a temporary name beside it, flushed and synced, then renamed
    over it. The temporary name starts with a dot and ends in .tmp, so the status push never takes it for a summary."""
    path = Path(path)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, path)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(tmp)
        raise


def refusal_file(data, host: str) -> Path:
    return Path(data) / f"refused.{host}.stamp"


def refused_today(data, host: str, now: Optional[float] = None) -> Optional[str]:
    """One line about a refusal this host gave earlier in the current UTC day, or None. The stamp file holds the host,
    the status and the time, and nothing about the key. Deleting it lets work for that host start again at once."""
    f = refusal_file(data, host)
    try:
        text, mtime = f.read_text(), f.stat().st_mtime
    except OSError:
        return None
    today = time.strftime("%Y-%m-%d", time.gmtime(_now() if now is None else now))
    try:
        row = json.loads(text)
        at, status = str(row["at"]), row.get("status")
    except (ValueError, KeyError, TypeError, AttributeError):   # a stamp that cannot be read counts for the day it was written
        at, status = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(mtime)), "a refusal"
    if at[:10] != today:
        return None
    return (f"{host} refused a request earlier today ({status} at {at}); nothing is sent to it again before 00:00 UTC "
            f"unless {f.name} in the data directory is deleted")


class Reader:
    """The reader itself. A job is never handed this object: see job_reader."""

    def __init__(self, key_id: str, key, http=None, clock=time.time, sleep=time.sleep, mono=time.monotonic, data=None,
                 max_signed: int = MAX_SIGNED_CALLS, max_public: int = MAX_PUBLIC_CALLS,
                 max_seconds: float = MAX_HOURS * 3600):
        if data is not None and fcntl is None:
            raise RuntimeError("no file lock on this platform, so the pacing cannot be shared: the reader runs on the server only")
        self.key_id, self.key, self.clock, self.sleep, self.mono = key_id, key, clock, sleep, mono
        self.http, self.public_http = http, None                # two clients: the public one never carries a signed header
        self.data = Path(data) if data is not None else None    # where the shared stamps live; None keeps them in memory
        self.calls = self.public_calls = self.http_errors = 0   # calls count requests that left, answered or not
        self.max_signed, self.max_public, self.max_seconds = max_signed, max_public, max_seconds
        self.refused: dict = {}                                 # host -> the refusal: nothing more goes to that host
        self.ceiling: Optional[str] = None                      # why this process sends nothing more at all
        self.started = mono()
        self._last: dict = {}
        self._asked: set = set()
        self._late = 0

    # ---- what must hold before a request leaves

    def _allow(self, host: str, sent: int, limit: int, kind: str) -> None:
        """Raise unless one more request may go to this host: no ceiling reached, and no refusal from this host in this
        process or, by the stamp file, earlier in this UTC day."""
        if self.ceiling:
            raise Ceiling(self.ceiling)
        if self.data is not None and host not in self._asked:
            self._asked.add(host)
            why = refused_today(self.data, host, self.clock())
            if why and host not in self.refused:
                self.refused[host] = Refused(why, host=host)
                raise self.refused[host]
        if host in self.refused:
            self._late += 1
            if self._late > LATE_CALLS:
                self.ceiling = f"a job kept calling {host} after it refused: stopped"
                raise Ceiling(self.ceiling)
            first = self.refused[host]
            raise Refused(f"{first} (nothing more is sent to {host} by this process)", status=first.status, host=host)
        if sent >= limit:
            self.ceiling = f"{limit} {kind} calls in one process is the ceiling: stopped"
        elif self.mono() - self.started > self.max_seconds:
            self.ceiling = f"{self.max_seconds / 3600:g} hours in one process is the ceiling: stopped"
        if self.ceiling:
            raise Ceiling(self.ceiling)

    @contextlib.contextmanager
    def _gate(self, host: str):
        """This host's pacing stamp, locked: one file per host in the data directory, shared by every reader process on
        the server. Without a data directory (the tests) the gate is this object's own memory."""
        if self.data is None:
            yield None
            return
        fd = os.open(str(self.data / f"pace.{host}.stamp"), os.O_RDWR | os.O_CREAT, 0o600)
        try:
            # Another reader holds the lock for one interval at most. A wait far longer than that means it was stopped
            # while holding it (Ctrl-Z in a terminal), and waiting without end would hang the nightly run in silence.
            deadline = self.mono() + GATE_WAIT_S
            while True:
                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    if self.mono() >= deadline:
                        raise RuntimeError(f"the pacing stamp of {host} was not free within {GATE_WAIT_S:g} s (a stopped reader "
                                           "holds it?): nothing was sent") from None
                    self.sleep(GATE_POLL_S)
            yield fd
        finally:
            os.close(fd)                                        # closing the descriptor releases the lock

    def _mark(self, host: str, fd) -> None:
        now = self.mono()
        self._last[host] = now
        if fd is not None:
            os.ftruncate(fd, 0)
            os.pwrite(fd, repr(now).encode(), 0)

    def _pace(self, host: str, interval: float) -> None:
        """Wait for this host's turn, then stamp the turn as taken, all under the lock, so a second process waits behind
        this one. The clock is the monotonic one, which is the same for every process on the server and does not move
        when the wall clock is corrected. It starts again at a restart, so a stamp from before one can look like the
        future: the wait is never longer than the interval."""
        with self._gate(host) as fd:
            last = self._last.get(host, float("-inf"))
            if fd is not None:
                with contextlib.suppress(ValueError):
                    shared = float(os.pread(fd, 64, 0).decode("ascii", "replace") or "nan")
                    if math.isfinite(shared):
                        last = max(last, shared)
            wait = min(last + interval - self.mono(), interval)
            if wait > 0:
                self.sleep(wait)
            self._mark(host, fd)

    def _ended(self, host: str) -> None:
        """Stamp again when the request has ended, answered or not, so the next one is spaced from its end. It never
        raises: the request is over, and its answer or its error is what the caller must see."""
        try:
            with self._gate(host) as fd:
                self._mark(host, fd)
        except (OSError, RuntimeError):
            self._last[host] = self.mono()

    def _answer(self, r, host: str, what: str) -> dict:
        code = r.status_code
        if code in (401, 403, 429):
            e = Refused(f"{code} on {what}: stopped, not retried", status=code, host=host)
            self.refused.setdefault(host, e)
            if self.data is not None:
                at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(self.clock()))
                with contextlib.suppress(OSError):              # the stop above holds in this process either way
                    write_atomic(refusal_file(self.data, host), json.dumps({"host": host, "status": code, "at": at}) + "\n")
            raise e
        if not 200 <= code < 300:
            self.http_errors += 1
            raise HttpError(f"{code} on {what}: not retried")
        try:
            return r.json()
        except ValueError as e:
            self.http_errors += 1
            raise HttpError(f"an answer that is not JSON on {what}: not retried") from e

    # ---- the two reads

    def get(self, path: str, params: Optional[dict] = None) -> dict:
        """One signed GET of a public market-data route under /trade-api/v2. Any other method does not exist here, and
        any other route is refused before anything is signed or sent."""
        return self._signed(check_path(path), params)

    def _api_keys(self) -> dict:
        """GET /api_keys, the one account route this reader signs, for the scope check alone. A job cannot reach it."""
        return self._signed("/api_keys", None)

    def _signed(self, path: str, params: Optional[dict]) -> dict:
        if params is not None and not isinstance(params, dict):
            raise TypeError("params must be a dict or None")
        self._allow(HOST, self.calls, self.max_signed, "signed")
        full = PREFIX + path
        self._pace(HOST, MIN_INTERVAL_S)
        ts = str(int(self.clock() * 1000))                      # the wall clock, read after the wait: the venue checks it
        headers = {"KALSHI-ACCESS-KEY": self.key_id, "KALSHI-ACCESS-TIMESTAMP": ts,
                   "KALSHI-ACCESS-SIGNATURE": sign(self.key, ts, "GET", full), "Accept": "application/json"}
        if self.http is None:
            import httpx
            self.http = httpx.Client(timeout=30, follow_redirects=False)
        self.calls += 1
        try:
            r = self.http.get(BASE + full, params=params or None, headers=headers)
        except Exception as e:                                  # a timeout, a reset, a closed connection: reported once, never sent again
            self.http_errors += 1
            raise HttpError(f"{type(e).__name__} on GET {path}: not retried") from e
        finally:
            self._ended(HOST)
        return self._answer(r, HOST, f"GET {path}")

    def public_get(self, url: str, params: Optional[dict] = None) -> dict:
        """One KEYLESS GET to an allowlisted public host, for a job that must read a second venue in the same second.
        It carries no Kalshi header and no credential of any kind; at most one call a second; a refusal stops the run."""
        host, clean = check_public_url(url)
        if params is not None and not isinstance(params, dict):
            raise TypeError("params must be a dict or None")
        self._allow(host, self.public_calls, self.max_public, "public")
        self._pace(host, PUBLIC_INTERVAL_S)
        if self.public_http is None:
            import httpx
            self.public_http = httpx.Client(timeout=20, follow_redirects=False,
                                            headers={"User-Agent": "research-reader", "Accept": "application/json"})
        self.public_calls += 1
        what = f"public GET {clean.split('?')[0][len('https://'):]}"
        try:
            r = self.public_http.get(clean, params=params or None)
        except Exception as e:                                  # reported once, never sent again
            self.http_errors += 1
            raise HttpError(f"{type(e).__name__} on {what}: not retried") from e
        finally:
            self._ended(host)
        return self._answer(r, host, what)

    def verify(self) -> list:
        """The scopes of this key. Raises WriteScope unless the key is read-only."""
        body = self._api_keys()
        scopes = key_scopes(body.get("api_keys") if isinstance(body, dict) else None, self.key_id)
        why = not_read_only(scopes)
        if why:
            raise WriteScope(why)
        return sorted(scopes)


def job_reader(reader: Reader):
    """What a job is handed in place of the Reader: get, public_get, the two call counts and write_atomic, and nothing
    else. It has no key, no key id, no HTTP client, no clock and no pacing switch, and it takes no new attribute. This
    is a tripwire for a careless job, not a sandbox: the job still runs in the reader's process as the reader's user."""

    class JobReader:
        __slots__ = ()
        calls = property(lambda self: reader.calls)
        public_calls = property(lambda self: reader.public_calls)

        @staticmethod
        def get(path, params=None):
            return reader.get(path, params)

        @staticmethod
        def public_get(url, params=None):
            return reader.public_get(url, params)

        write_atomic = staticmethod(write_atomic)

    return JobReader()


PROBES = (("/exchange/status", None), ("/series/KXBTC15M", None), ("/markets", {"limit": 1, "status": "open"}),
          ("/markets/trades", {"limit": 1}), ("/events/multivariate", {"limit": 1}), ("/historical/cutoff", None))


def probe(reader: Reader) -> dict:
    """Which public data the key reaches, with nothing about the account in the summary. A refusal ends it: the
    endpoints after it are not asked."""
    out = {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "endpoints": {}}
    stopped = False
    for path, params in PROBES:
        if stopped:
            out["endpoints"][path] = {"ok": False, "why": "not asked: stopped at a refusal"}
            continue
        try:
            body = reader.get(path, params)
            out["endpoints"][path] = {"ok": True, "keys": sorted(body)[:12] if isinstance(body, dict) else None}
        except Refused as e:
            out["endpoints"][path] = {"ok": False, "why": str(e)}
            stopped = True
        except HttpError as e:                                  # a probe reports, it does not judge
            out["endpoints"][path] = {"ok": False, "why": str(e)}
    out["calls"] = reader.calls
    return out


# ---- the jobs directory

def approved(manifest) -> dict:
    """{file name: the sha256 values approved for it} from the approved list, which is in sha256sum format: the hash,
    two spaces, the file's name as it is saved in the jobs directory. A line that starts with # is a comment. A name
    may be listed more than once, when a corrected file replaced an approved one and either may still be on the server.
    Raises ValueError on any other line: a list with one bad line approves nothing."""
    out: dict = {}
    for n, ln in enumerate(Path(manifest).read_text().splitlines(), 1):
        if not ln.strip() or ln.lstrip().startswith("#"):
            continue
        m = _APPROVED_LINE.fullmatch(ln)
        name = m.group(2) if m else ""
        if not m or name.startswith("/") or "\\" in name or ".." in name.split("/"):
            raise ValueError(f"line {n} is not '<sha256>  <file name>'")
        out.setdefault(name, set()).add(m.group(1))
    return out


def _sha256(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def jobs_problems(jobs, manifest=None) -> list:
    """Why nothing in the jobs directory may run: one line for each file that is not on the approved list, differs from
    the approved contents, or is not a plain file. Empty when the whole directory matches. Every file counts, in every
    subdirectory, except nightly.txt at the top (the list of modules the nightly runs) and bytecode caches, which the
    reader neither reads nor writes."""
    jobs = Path(jobs)
    try:
        want = approved(APPROVED_JOBS if manifest is None else manifest)
    except (OSError, ValueError) as e:
        return [f"the approved list deploy/kalshi/approved_jobs.sha256 cannot be used ({type(e).__name__}: {str(e)[:120]})"]
    if not jobs.is_dir():
        return [f"there is no jobs directory at {jobs}"]
    out = []
    for root, dirs, files in os.walk(jobs):
        here = Path(root).relative_to(jobs)
        for d in sorted(dirs):
            if (Path(root) / d).is_symlink():
                out.append(f"{(here / d).as_posix()}: a symbolic link (approved: none, found: a link)")
        dirs[:] = sorted(d for d in dirs if not (Path(root) / d).is_symlink())
        for name in sorted(files):
            p, rel = Path(root) / name, (here / name).as_posix()
            if rel == "nightly.txt" or (here.name == "__pycache__" and name.endswith(".pyc")):
                continue
            listed = " or ".join(sorted(want.get(rel, ()))) or "none"
            if p.is_symlink() or not p.is_file():
                out.append(f"{rel}: a symbolic link or not a plain file (approved: {listed}, found: not a plain file)")
                continue
            got = _sha256(p)
            if rel not in want:
                out.append(f"{rel}: not on the approved list (approved: none, found: {got})")
            elif got not in want[rel]:
                out.append(f"{rel}: differs from the approved file (approved: {listed}, found: {got})")
    return out


def name_problems(jobs, name: str) -> list:
    """Why a module in the jobs directory could be mistaken for another one: its name is a standard-library name, or a
    module of that name can already be imported from somewhere else. The jobs directory goes at the end of the import
    path, so the other module would win and the job would run against code nobody reviewed for it."""
    jobs = Path(jobs)
    elsewhere = [p for p in sys.path if not _same_dir(p, jobs)]
    out = []
    for stem in sorted({name} | {f.stem for f in jobs.glob("*.py")}):
        if stem in sys.stdlib_module_names:
            out.append(f"{stem}.py: a file in the jobs directory may not have the name of a standard-library module")
        elif importlib.machinery.PathFinder.find_spec(stem, elsewhere) is not None:
            out.append(f"{stem}.py: another module named {stem} is already on the import path")
    return out


def _same_dir(a, b) -> bool:
    try:
        return Path(a or ".").resolve() == Path(b).resolve()
    except (OSError, TypeError, ValueError):
        return False


def _under(file, directory: Path) -> bool:
    try:
        return bool(file) and directory.resolve() in Path(file).resolve().parents
    except (OSError, TypeError, ValueError):
        return False


def _jobs_dir() -> Path:
    return Path(os.environ.get("MANDEL_KALSHI_JOBS") or Path.home() / "mandel-kalshi-jobs")


def _mend_tail(p: Path) -> Optional[str]:
    """A .jsonl file whose last line has no newline: when that line is whole JSON the newline is added, otherwise the
    line is moved into <name>.torn beside the file and cut off. Returns what was done, or None."""
    with open(p, "rb+") as f:
        size = f.seek(0, os.SEEK_END)
        start = max(0, size - TAIL_BYTES)
        f.seek(start)
        tail = f.read()
        if not tail or tail.endswith(b"\n"):
            return None
        cut = tail.rfind(b"\n") + 1
        if cut == 0 and start > 0:
            return "its last line is too long to check: left as it is"
        last = tail[cut:]
        try:
            json.loads(last.decode("utf-8"))
        except ValueError:
            with open(str(p) + ".torn", "ab") as side:
                side.write(last + b"\n")
            f.truncate(start + cut)
            return f"moved a cut-short last line into {p.name}.torn"
        f.seek(0, os.SEEK_END)
        f.write(b"\n")
        return "added the newline its last line lacked"


def mend_raw(data, now: Optional[float] = None) -> list:
    """Set right what an interrupted write left under raw/, so that a job which resumes from its cache does resume. A
    cache file (CACHE_PREFIXES) that is not complete JSON is renamed to <name>.bad, and the job fetches it again within
    its own call bound. A .jsonl file gets its last line mended (_mend_tail). Any other file is left alone: it may hold
    a job's own totals, and starting those from zero is not this module's call. A file younger than SETTLE_S is left
    for the next run, because another reader may be writing it, and a file not touched since the last pass is not read
    again. Returns one line for each file changed."""
    data = Path(data)
    now = time.time() if now is None else now
    marker = data / "mended.stamp"
    try:
        since = float(marker.read_text())
    except (OSError, ValueError):
        since = 0.0
    if not since <= now:                                        # the clock went back, or the marker is not a time
        since = 0.0
    said, whole = [], True
    for root, dirs, files in os.walk(data / "raw"):
        dirs.sort()
        for name in sorted(files):
            p = Path(root) / name
            try:
                st = p.lstat()
                if not stat.S_ISREG(st.st_mode) or st.st_mtime > now - SETTLE_S or st.st_mtime < since - SETTLE_S - 5:
                    continue
                rel = p.relative_to(data).as_posix()
                if name.endswith(".json") and name.startswith(CACHE_PREFIXES):
                    try:
                        json.loads(p.read_text(encoding="utf-8"))
                    except ValueError:
                        os.replace(p, p.with_name(name + ".bad"))
                        said.append(f"set aside {rel} as {name}.bad: not complete JSON, so it is fetched again")
                elif name.endswith(".jsonl"):
                    did = _mend_tail(p)
                    if did:
                        said.append(f"{rel}: {did}")
            except OSError as e:
                whole = False
                said.append(f"could not check {name} under raw/ ({type(e).__name__})")
    if whole:
        with contextlib.suppress(OSError):
            write_atomic(marker, repr(now))
    return said


@contextlib.contextmanager
def _beside_other_jobs(data: Path):
    """The lock a job process holds on the data directory for as long as it runs. It is shared, so any number of jobs
    run side by side; it stops no one. Its one use: raw/ is mended (mend_raw) only by a job that found no other job
    running. A .jsonl file that a running job is still appending to can end in half a line that is not torn at all,
    and cutting that off would break the running job's record. Yields the lines mend_raw returned, or None when
    another job was running and raw/ was left as it is."""
    fd = os.open(str(Path(data) / "running.lock"), os.O_RDWR | os.O_CREAT, 0o600)
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            said = mend_raw(data)                               # nobody else is writing under raw/
        except BlockingIOError:
            said = None
        deadline = time.monotonic() + RUN_WAIT_S                # from here on other jobs may run beside this one
        while True:
            try:
                fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
                break
            except BlockingIOError:                             # another job is mending raw/ at this moment: seconds
                if time.monotonic() >= deadline:
                    raise RuntimeError(f"another job has been checking raw/ for more than {RUN_WAIT_S:g} s (a stopped "
                                       "reader?): this job was not started") from None
                time.sleep(GATE_POLL_S)
        yield said
    finally:
        os.close(fd)                                            # closing the descriptor releases the lock


# ---- the command line

def settings() -> dict:
    """KALSHI_KEY_ID, KALSHI_KEY_FILE and MANDEL_KALSHI_DATA: from the environment, else from the env file the installer
    wrote. The file is read as text, one NAME=value line at a time, and is never run."""
    out: dict = {}
    try:
        lines = Path(os.environ.get("MANDEL_KALSHI_ENV") or ENV_FILE).read_text().splitlines()
    except OSError:
        lines = []
    names = ("KALSHI_KEY_ID", "KALSHI_KEY_FILE", "MANDEL_KALSHI_DATA")
    for ln in lines:
        name, eq, value = ln.strip().partition("=")
        if eq and name in names:
            out.setdefault(name, value.strip())
    for name in names:
        if os.environ.get(name):
            out[name] = os.environ[name]
    return out


def _limit(name: str, default: float) -> float:
    """A ceiling from the environment. A value that is not a number above zero leaves the default in place."""
    try:
        v = float(os.environ.get(name, ""))
    except ValueError:
        return default
    return v if 0 < v < float("inf") else default


def _reader(data: Path) -> Reader:
    s = settings()
    kid, kf = s.get("KALSHI_KEY_ID", ""), s.get("KALSHI_KEY_FILE", "")
    if not kid or not kf:
        raise SystemExit("KALSHI_KEY_ID and KALSHI_KEY_FILE are not set, here or in the env file (see deploy/kalshi/install.sh)")
    if not _KEY_ID.fullmatch(kid):
        raise SystemExit("KALSHI_KEY_ID is not a key id: 8 to 64 letters, digits and hyphens")
    try:
        key = load_key(kf)
    except Exception as e:  # noqa: BLE001 - the library's own message is not repeated: only what kind of failure it was
        raise SystemExit(f"the key file could not be loaded as a PEM private key without a passphrase ({type(e).__name__})") from None
    return Reader(kid, key, data=data, max_signed=int(_limit("MANDEL_KALSHI_MAX_SIGNED", MAX_SIGNED_CALLS)),
                  max_public=int(_limit("MANDEL_KALSHI_MAX_PUBLIC", MAX_PUBLIC_CALLS)),
                  max_seconds=_limit("MANDEL_KALSHI_MAX_HOURS", MAX_HOURS) * 3600)


def _check_jobs(jobs: Path) -> int:
    problems = jobs_problems(jobs)
    for p in problems:
        print(f"not approved: {p}")
    if problems:
        print(f"check-jobs: {len(problems)} file(s) in {jobs} do not match the approved list, so nothing from it is run")
        return 7
    print("check-jobs: every file in the jobs directory is on the approved list with approved contents")
    return 0


def _get_args(a: list):
    """(path, params, name of the file under raw/ or None) of a get command, or one line saying why it is not one."""
    rest, out, params = a[2:], None, {}
    if "--out" in rest:
        i = rest.index("--out")
        if i + 1 >= len(rest) or not _FILE_NAME.fullmatch(rest[i + 1]):
            return "get: --out takes a plain file name (letters, digits, _ . -); the file is written under raw/"
        out, rest = rest[i + 1], rest[:i] + rest[i + 2:]
    for x in rest:
        if "=" not in x or x.startswith("-"):
            return f"get: not a name=value pair: {x[:40]!r}"
        k, v = x.split("=", 1)
        params[k] = v
    try:
        check_path(a[1])
    except ValueError as e:
        return f"get: {e}"
    return a[1], params, out


def _job_may_start(name: str, jobs: Path, data: Path) -> int:
    """0 when the job may start, else the exit code, having said why. Nothing here needs the key or sends anything."""
    if not _JOB_NAME.fullmatch(name):
        print("not started: a job is named by one module name, the name of a reviewed file in the jobs directory without .py")
        return 7
    if any(_same_dir(p, jobs) for p in sys.path):
        print("not started: the jobs directory is on the import path (PYTHONPATH, or the working directory). Run the "
              "reader from the checkout without PYTHONPATH: it adds the jobs directory itself, after the scope check "
              "and behind every library")
        return 7
    problems = jobs_problems(jobs)
    if not problems and not (jobs / f"{name}.py").is_file():
        problems = [f"{name}.py: no such file in the jobs directory"]
    problems = problems or name_problems(jobs, name)
    for p in problems:
        print(f"not approved: {p}")
    if problems:
        print(f"not started: {len(problems)} file(s) in {jobs} do not match the approved list, so nothing from it is run")
        return 7
    free = _free_bytes(data)
    if free < MIN_FREE_BYTES:
        print(f"not started: {free // 2 ** 20} MB free under the data directory, and a job needs {MIN_FREE_BYTES // 2 ** 20} MB. "
              "Free some space (the raw/ files of a test that has its verdict can go) and run it again")
        return 8
    return 0


def _run_job(name: str, jobs: Path, r: Reader, data: Path) -> None:
    """Import one reviewed file from the jobs directory and call its job(reader, out_dir). The job gets the small
    object from job_reader and the data directory, nothing else; only out_dir/summary is ever pushed."""
    for k in [k for k in os.environ if k.startswith("KALSHI_")]:
        del os.environ[k]                                       # the key is loaded: a job has no use for where it came from
    cache = tempfile.mkdtemp(prefix="mandel-kalshi-")
    before = (sys.dont_write_bytecode, sys.pycache_prefix, list(sys.path))
    sys.dont_write_bytecode, sys.pycache_prefix = True, cache   # bytecode beside the job files is neither read nor written
    sys.path.append(str(jobs))                                  # at the END: the standard library and the venv always win
    importlib.invalidate_caches()
    armed = hasattr(signal, "setitimer") and threading.current_thread() is threading.main_thread()
    if armed:
        def late(signum, frame):                                # the hours ceiling, for a job that has stopped calling
            r.ceiling = r.ceiling or f"{r.max_seconds / 3600:g} hours in one process is the ceiling: stopped"
            raise Ceiling(r.ceiling)
        old_handler = signal.signal(signal.SIGALRM, late)
        old_timer = signal.setitimer(signal.ITIMER_REAL, max(r.max_seconds - (r.mono() - r.started), 0.001))
    try:
        spec = importlib.util.spec_from_file_location(name, jobs / f"{name}.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
        mod.job(job_reader(r), data)
    finally:
        if armed:
            signal.setitimer(signal.ITIMER_REAL, *old_timer)
            signal.signal(signal.SIGALRM, old_handler)
        sys.dont_write_bytecode, sys.pycache_prefix = before[0], before[1]
        sys.path[:] = before[2]
        for k, m in list(sys.modules.items()):
            if _under(getattr(m, "__file__", None), jobs):
                del sys.modules[k]
        shutil.rmtree(cache, ignore_errors=True)


def _code(r: Optional[Reader], otherwise: int) -> int:
    """The exit code when something other than a refusal ended the command: a refusal or a ceiling met on the way still
    decides it, so a job that caught one cannot turn it into another code."""
    if r is not None and r.refused:
        return 4
    if r is not None and r.ceiling:
        return 6
    return otherwise


def main(argv: Optional[list] = None) -> int:
    a = list(sys.argv[1:] if argv is None else argv)
    cmd = a[0] if a else ""
    if cmd == "check-jobs" and len(a) == 1:
        return _check_jobs(_jobs_dir())
    if not (cmd in ("verify", "probe") and len(a) == 1 or cmd == "get" and len(a) >= 2 or cmd == "job" and len(a) == 2):
        print(__doc__)
        return 2
    get = _get_args(a) if cmd == "get" else None
    if isinstance(get, str):
        print(get)
        return 2
    r = None
    try:
        data = Path(settings().get("MANDEL_KALSHI_DATA") or Path.home() / "mandel-kalshi-data")
        data.mkdir(parents=True, exist_ok=True)
        jobs = _jobs_dir()
        if cmd == "job":
            code = _job_may_start(a[1], jobs, data)             # before the key is read
            if code:
                return code
        why = refused_today(data, HOST, _now())
        if why:
            print(f"stopped: {why}")
            return 4
        r = _reader(data)
        scopes = r.verify()                                     # every command starts here: a writing key is never used
        if cmd == "verify":
            print(f"verify: ok. The key signs and is read-only (scopes: {', '.join(scopes)})")
            return 0
        if cmd == "probe":
            s = probe(r)
            (data / "summary").mkdir(parents=True, exist_ok=True)
            write_atomic(data / "summary" / "probe.json", json.dumps(s, indent=1))
            for p, v in s["endpoints"].items():
                print(f"probe: {p}: {'ok' if v['ok'] else v['why']}")
            return _code(r, 0)
        if cmd == "get":
            path, params, out = get
            body = r.get(path, params)
            if out:
                (data / "raw").mkdir(parents=True, exist_ok=True)
                write_atomic(data / "raw" / out, json.dumps(body))
                print(f"get: wrote raw/{out} ({len(json.dumps(body))} bytes); it stays on this server")
            else:
                print(json.dumps(body)[:2000])
            return 0
        (data / "raw").mkdir(parents=True, exist_ok=True)
        (data / "summary").mkdir(parents=True, exist_ok=True)
        ended = False
        with _beside_other_jobs(data) as mended:
            if mended is None:
                print(f"job {a[1]}: another job is running on this data directory, so raw/ was not checked for cut-short files")
            for line in mended or ():
                print(f"job {a[1]}: {line}")
            try:
                _run_job(a[1], jobs, r, data)
            except SystemExit as e:                             # a job does not choose the exit code of the reader
                print(f"stopped: job {a[1]} ended the process itself (exit {e.code})")
                ended = True
        if r.refused or r.ceiling:                              # the job caught it; the command still says so
            print(f"stopped: {next(iter(r.refused.values())) if r.refused else r.ceiling}")
            return _code(r, 1)
        if ended:
            return 1
        errors = f", {r.http_errors} ended in an error and were not sent again" if r.http_errors else ""
        print(f"job {a[1]}: done, {r.calls} signed and {r.public_calls} public calls{errors}")
        return 0
    except WriteScope as e:
        print(f"REFUSED: {e}")
        return 3
    except Refused as e:
        print(f"stopped: {e}")
        return 4
    except Ceiling as e:
        print(f"stopped: {e}")
        return _code(r, 6)
    except HttpError as e:
        print(f"stopped: {e}")
        return _code(r, 5)
    except Exception as e:  # noqa: BLE001 - one line and a code of its own: never a traceback, never exit 0
        at = traceback.extract_tb(e.__traceback__)[-1]
        first = (str(e).splitlines() or [""])[0][:200]
        print(f"stopped: {type(e).__name__}: {first} (at {Path(at.filename).name}:{at.lineno})")
        return _code(r, 1)


if __name__ == "__main__":
    raise SystemExit(main())
