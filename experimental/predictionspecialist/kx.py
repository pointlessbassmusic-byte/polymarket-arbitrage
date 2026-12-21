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
PACE = float(os.environ.get("PS_PACE", "1.0"))
_last = [0.0]
stats = {"calls": 0, "429": 0}


def g(path, params=None, pace=None, base=B):
    """GET JSON. 429 -> sleep 45 s, 90 s, 180 s, then 300 s each try. 404 -> None."""
    if params:
        path += "?" + urllib.parse.urlencode(params)
    pace = PACE if pace is None else pace
    for i in range(30):
        w = pace - (time.time() - _last[0])
        if w > 0:
            time.sleep(w)
        _last[0] = time.time()
        stats["calls"] += 1
        try:
            req = urllib.request.Request(base + path, headers={"User-Agent": "research-reader/1.0", "Accept": "application/json"})
            return json.load(urllib.request.urlopen(req, timeout=120))
        except urllib.error.HTTPError as e:
            if e.code == 429:
                stats["429"] += 1
                time.sleep(min(300, 45 * 2 ** i))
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
