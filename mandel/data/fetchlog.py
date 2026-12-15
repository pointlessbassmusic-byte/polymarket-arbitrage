"""
What a fetch step was refused, for the capture's run row.
=========================================================

A collector that is refused carries on: it returns no rows, the step ends rc 0 and its last three output lines say
nothing. On 2026-12-10 and 2026-12-11 the box was refused by Cboe (403) and Reddit (404) and both nightly rows read as
clean runs. The capture runs each step in its own process with ``MANDEL_FETCH_LOG`` naming a file; ``install`` then
writes one JSON line each for:

- ``{"installed": 1}``: the marker, first, so a reader can tell "noting, and nothing failed" from "never noting";
- ``{"host", "status"}``: every answer with a status of 400 or more, and ``{"host", "error"}``: every transport error,
  that an ``httpx.Client`` in that process sees;
- ``{"host", "ok": 1}``: the FIRST answer below 400 from each host (one line per host, not one per request: a nightly
  run makes thousands of successful requests);
- ``{"done": 1, "lost": n}``: the closing line, written when the process exits, with the number of notes that could
  not be written. A reader that finds no closing line, or one with ``lost`` above 0, has notes that may be incomplete.

Hosts and status codes only: no URL, no query, no header, no body. A status is noted against the host that ANSWERED
(the response's final URL, after any followed redirect); a transport error against the host that was asked. When a
followed redirect ends below 400, the host that was asked and every host that redirected are noted ``ok`` too: each of
them answered this client. ``read`` turns the file into the counts the run row carries.

A 403 or 404 is not always a refusal of this client: a CDN answers a file that does not exist the same way, and a
fetcher that probes for a file gets one on a clean run. So ``refused`` names a host only when it gave NO successful
answer in that step; ``http_failures`` lists every failure either way, each with ``also_ok``.

Nothing here changes a request, an answer or a retry, and nothing here raises: a note that cannot be written is lost,
the fetch goes on. Requests made without httpx (urllib, curl) are not seen; no nightly step makes any.
"""

from __future__ import annotations

import json
import os
from collections import Counter
from pathlib import Path

ENV = "MANDEL_FETCH_LOG"
REFUSED = (401, 403, 404, 451)             # the host's answer to this client is "no": honoured, never worked around
MARKER = "installed"
DONE = "done"
_installed = False
_lost = 0                                  # notes this process could not write


def _write(path: str, row: dict) -> bool:
    global _lost
    try:
        with open(path, "a") as f:
            f.write(json.dumps(row) + "\n")
        return True
    except Exception:                      # noqa: BLE001 - a lost note never stops a fetch
        _lost += 1
        return False


def _close(path: str, pid: int) -> None:
    """The closing line, at exit, from the process that installed (a forked child that reaches here writes nothing)."""
    try:
        if os.getpid() == pid:
            _write(path, {DONE: 1, "lost": _lost})
    except Exception:                      # noqa: BLE001
        pass


def _note(path: str, request, **what) -> None:
    """A transport error, against the host that was asked."""
    try:
        _write(path, {"host": str(request.url.host), **what})
    except Exception:                      # noqa: BLE001
        pass


def _ok_hosts(response, request, final: str) -> list:
    """The hosts an answer below 400 speaks for: the one that answered, and, when it came through followed redirects,
    the one that was asked and each one that redirected."""
    hosts = [final]
    try:
        if response.history:
            hosts += [str(request.url.host)] + [str(h.url.host) for h in response.history]
    except Exception:                      # noqa: BLE001
        pass
    return hosts


def _answer_host(response, request) -> str:
    """The host that answered: the response's final URL after any followed redirect, else the one asked."""
    try:
        return str(response.url.host)
    except Exception:                      # noqa: BLE001 - a response with no request attached
        return str(request.url.host)


def install() -> bool:
    """Start noting in this process when MANDEL_FETCH_LOG is set. True when installed by this call. The marker line is
    written first; when it cannot be written nothing is wrapped, and the reader finds no marker: "not known"."""
    global _installed
    path = os.environ.get(ENV)
    if not path or _installed:
        return False
    try:
        import httpx
        send = httpx.Client.send
        if not _write(path, {MARKER: 1}):
            return False
        answered: set = set()              # hosts whose first successful answer is already noted

        def noted(self, request, *args, **kwargs):
            try:
                r = send(self, request, *args, **kwargs)
            except Exception as e:
                _note(path, request, error=type(e).__name__)
                raise
            try:
                host = _answer_host(r, request)
                if r.status_code >= 400:
                    _write(path, {"host": host, "status": r.status_code})
                else:
                    for h in _ok_hosts(r, request, host):
                        if h not in answered:
                            answered.add(h)
                            _write(path, {"host": h, "ok": 1})
            except Exception:              # noqa: BLE001 - a lost note never stops a fetch
                pass
            return r

        httpx.Client.send = noted
        _installed = True
        import atexit
        atexit.register(_close, path, os.getpid())
        return True
    except Exception:                      # noqa: BLE001 - no httpx, or one this cannot wrap: the fetch runs unnoted
        return False


NO_FILE = "no notes file: the step did not start noting"
NO_MARKER = "notes without the install marker"
UNREADABLE = "the step's notes could not be read"
NOT_CLOSED = "no closing line: notes may be missing"
LOST = "notes could not be written"


def read(path) -> dict:
    """{"http_failures": [{"host", "status" or "error", "n", "also_ok"}, ...]} from a step's notes, most frequent first;
    ``also_ok`` says the same host also gave an answer below 400 in that step. An empty list when the step was noting
    and nothing failed. {"http_failures": None, "http_log_error": ...} when the file or its marker is missing or the
    notes cannot be read: "not known" must never read as "nothing was refused". Notes with no closing line (the
    process was killed, or the disk filled after the marker was written) or with lost notes are incomplete: the
    failures that were noted are still listed, with ``http_log_error``, and None when there are none. The error is
    the exception's class name and a fixed phrase, never a path: the row is pushed to a public branch."""
    try:
        p = Path(path)
        if not p.exists():
            return {"http_failures": None, "http_log_error": NO_FILE}
        counts: Counter = Counter()
        ok: set = set()
        marked, closed, lost = False, False, 0
        for line in p.read_text().splitlines():
            if not line.strip():
                continue
            r = json.loads(line)
            if MARKER in r:
                marked = True
            elif DONE in r:
                closed = True
                lost += int(r.get("lost") or 0)
            elif "ok" in r:
                ok.add(str(r.get("host")))
            else:
                counts[(str(r.get("host")), "status" if "status" in r else "error", r.get("status", r.get("error")))] += 1
        if not marked:
            return {"http_failures": None, "http_log_error": NO_MARKER}
        failures = [{"host": h, k: v, "n": n, "also_ok": h in ok}
                    for (h, k, v), n in sorted(counts.items(), key=lambda kv: (-kv[1], str(kv[0])))]
        if lost or not closed:
            return {"http_failures": failures or None, "http_log_error": f"{lost} {LOST}" if lost else NOT_CLOSED}
        return {"http_failures": failures}
    except Exception as e:                 # noqa: BLE001
        return {"http_failures": None, "http_log_error": f"{type(e).__name__}: {UNREADABLE}"}


def refused(steps: list) -> list:
    """["<host> <status>", ...] over a run's steps: the hosts that answered this client 401, 403, 404 or 451 and gave no
    successful answer in the same step. Steps whose notes are not known add nothing here, and steps whose notes are
    incomplete only what was noted: see ``refused_unknown``."""
    return sorted({f"{x.get('host')} {x.get('status')}" for s in steps for x in (s.get("http_failures") or [])
                   if x.get("status") in REFUSED and not x.get("also_ok")})


def refused_unknown(steps: list) -> list:
    """The names of the steps whose notes are not known (http_failures None or absent) or incomplete (http_log_error
    set): for those, ``refused`` may be missing hosts. An empty list when every step is known."""
    return [str(s.get("step")) for s in steps if s.get("http_failures") is None or s.get("http_log_error")]
