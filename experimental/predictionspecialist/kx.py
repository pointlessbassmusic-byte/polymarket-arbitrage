"""Keyless, read-only Kalshi public-API helper for the prediction specialist.

Gentle by design: one request at a time, a fixed pace, and a long backoff on 429.
No auth, no order endpoints. Raw output goes to $PS_DATA_DIR (outside git).
"""
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

B = "https://api.elections.kalshi.com/trade-api/v2"
DATA = Path(os.environ.get("PS_DATA_DIR", "ps_data"))
PACE = float(os.environ.get("PS_PACE", "8.0"))
PMIN, PMAX = 10.0, 90.0
_clean = [0]
_last = [0.0]
stats = {"calls": 0, "429": 0}


def g(path, params=None, base=B):
    """GET JSON at an adaptive pace (starts at 8 s a call; x1.5 after any 429, x0.85 after 25 clean calls).
    429 -> also sleep 30 s, 60 s, 90 s, then 120 s each try (lockouts measured 2026-12-21 were short;
    a longer exponential wait only idled). 404 -> None."""
    if params:
        path += "?" + urllib.parse.urlencode(params)
    global PACE
    for i in range(60):
        w = PACE - (time.time() - _last[0])
        if w > 0:
            time.sleep(w)
        _last[0] = time.time()
        stats["calls"] += 1
        try:
            req = urllib.request.Request(base + path, headers={"User-Agent": "research-reader/1.0", "Accept": "application/json"})
            out = json.load(urllib.request.urlopen(req, timeout=120))
            _clean[0] += 1
            if _clean[0] >= 25:  # a long clean run: speed up a little
                PACE, _clean[0] = max(PMIN, PACE * 0.85), 0
            return out
        except urllib.error.HTTPError as e:
            if e.code == 429:
                stats["429"] += 1
                PACE, _clean[0] = min(PMAX, PACE * 1.25), 0  # slow down for good, then back off
                time.sleep(min(120, 30 * (i + 1)))
                continue
            if e.code == 404:
                return None
            if e.code >= 500:
                time.sleep(min(120, 10 * (i + 1)))
                continue
            raise
        except Exception:
            time.sleep(min(120, 5 * (i + 1)))
    raise RuntimeError("gave up " + path)


def paged(path, params, key, max_pages=10_000):
    cur, n = None, 0
    while True:
        j = g(path, dict(params, **({"cursor": cur} if cur else {}))) or {}
        rows = j.get(key) or []
        yield from rows
        cur = j.get("cursor")
        n += 1
        if not cur or not rows or n >= max_pages:
            return
