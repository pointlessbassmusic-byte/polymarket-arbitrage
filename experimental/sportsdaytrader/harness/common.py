"""Shared public-read helpers for the sportsdaytrader harnesses.

Reads only. No keys, no order routes. Raw responses are cached under data/
(gitignored). A source that answers 401/403/429-with-block is left alone:
`get_json` raises and the harness records the source as refused.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import math
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
GAMMA = "https://gamma-api.polymarket.com"
CLOB = "https://clob.polymarket.com"
TRADES_V2 = "https://data-api.polymarket.com/v2/trades"
US_GATEWAY = "https://gateway.polymarket.us"
US_TAKER = 0.0695

# Gamma series ids, read from /sports on 2026-12-21.
SERIES = {"nba": 10345, "nfl": 12185, "nhl": 10346, "epl": 10188, "lal": 10193, "bun": 10194,
          "sea": 10203, "fl1": 10195, "ucl": 10204}
SOCCER = {"epl", "lal", "bun", "sea", "fl1", "ucl"}

_session = None
_gate = __import__("threading").Lock()
_last = {"t": 0.0}
MIN_GAP = 0.25          # seconds between requests to one rate-limited host (data-api)


def _throttle(url: str) -> None:
    if "data-api.polymarket.com" not in url:
        return
    with _gate:
        wait = _last["t"] + MIN_GAP - time.time()
        if wait > 0:
            time.sleep(wait)
        _last["t"] = time.time()


def session() -> requests.Session:
    global _session
    if _session is None:
        _session = requests.Session()
        _session.headers["User-Agent"] = "sportsdaytrader-research (public reads)"
    return _session


def _write_atomic(path: Path, data: bytes) -> None:
    """Write then rename, so a concurrent reader never sees a half-written cache file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{__import__('threading').get_ident()}.tmp")
    tmp.write_bytes(data)
    tmp.replace(path)


def get_json(url: str, params: dict | None = None, cache: str | None = None, tries: int = 7):
    """GET with a disk cache keyed by `cache` (None: no cache). Retries 5xx and
    429 with backoff; any other 4xx raises at once (a refusal is not retried)."""
    path = None
    if cache:
        h = hashlib.sha1(json.dumps([url, params], sort_keys=True).encode()).hexdigest()[:20]
        path = DATA / cache / f"{h}.json.gz"
        if path.exists():
            return json.loads(gzip.decompress(path.read_bytes()))
    for i in range(tries):
        _throttle(url)
        try:
            r = session().get(url, params=params, timeout=45)
        except requests.RequestException:
            if i == tries - 1:
                raise
            time.sleep(1.5 * (i + 1))
            continue
        if r.status_code in (429, 500, 502, 503, 504) and i < tries - 1:
            try:
                wait = float(r.headers.get("Retry-After", ""))
            except ValueError:
                wait = 5.0 * (i + 1)          # a rate limit is waited out, never worked around
            time.sleep(min(wait, 60.0))
            continue
        r.raise_for_status()
        body = r.json()
        if path:
            _write_atomic(path, gzip.compress(json.dumps(body).encode()))
        return body
    raise RuntimeError("unreachable")


def jlist(v) -> list:
    if isinstance(v, list):
        return v
    try:
        return json.loads(v) if v else []
    except (TypeError, ValueError):
        return []


def fee_rate(market: dict) -> float:
    """Main-CLOB taker rate from Gamma's feeSchedule; 0.05 when fees are on and
    Gamma is silent, 0 only when fees are off."""
    if market.get("feesEnabled") is False:
        return 0.0
    rate = (market.get("feeSchedule") or {}).get("rate")
    return float(rate) if rate is not None else 0.05


def taker_fee(p: float, rate: float) -> float:
    return rate * p * (1.0 - p)


def events(series_id: int, closed: bool, start_min: str | None = None, start_max: str | None = None,
           cache: str | None = None, page: int = 50, max_pages: int = 400) -> list[dict]:
    """All Gamma events of a series. Closed events are filtered on startTime here,
    client-side, because the server's date filters act on endDate."""
    out, offset = [], 0
    for _ in range(max_pages):
        params = {"series_id": series_id, "closed": str(closed).lower(), "limit": page, "offset": offset,
                  "order": "startTime", "ascending": "false"}
        rows = get_json(f"{GAMMA}/events", params, cache=cache)
        if not rows:
            break
        for e in rows:
            st = e.get("startTime") or ""
            if (start_min is None or st >= start_min) and (start_max is None or st < start_max):
                out.append(e)
        offset += page
        if start_min and all((e.get("startTime") or "9") < start_min for e in rows):
            break
        if len(rows) < page:
            break
    return out


def trades_back_to(condition_id: str, ts_floor: int, max_pages: int = 80, cache: str | None = "tape") -> tuple[list[dict], bool]:
    """A market's prints from the newest back to `ts_floor`, oldest first, and
    whether the walk reached the floor. v2 ignores end-time filters, so the
    newest-first cursor is walked; a walk that stops short says so."""
    path = None
    if cache:
        path = DATA / cache / f"{condition_id}_{ts_floor}.json.gz"
        if path.exists():
            d = json.loads(gzip.decompress(path.read_bytes()))
            return d["rows"], d["reached"]
    rows, cursor, reached = [], None, False
    for _ in range(max_pages):
        params = {"condition": condition_id, "limit": 1000}
        if cursor:
            params["cursor"] = cursor
        body = get_json(TRADES_V2, params)
        data = body.get("data") if isinstance(body, dict) else body
        if not data:
            reached = True
            break
        rows.extend(data)
        if int(data[-1].get("timestamp", 0)) < ts_floor:
            reached = True
            break
        cursor = (body.get("pagination") or {}).get("next_cursor")
        if not cursor:
            reached = True
            break
    keep = ("side", "token_id", "size", "price", "timestamp", "outcome_index")
    rows = [{k: t.get(k) for k in keep} for t in rows if int(t.get("timestamp", 0)) >= ts_floor]
    rows.sort(key=lambda t: int(t["timestamp"]))
    if path and reached:
        _write_atomic(path, gzip.compress(json.dumps({"rows": rows, "reached": reached}).encode()))
    return rows, reached


def iso_ts(s: str | None) -> int | None:
    if not s:
        return None
    from datetime import datetime, timezone
    s = s.strip().replace(" ", "T").replace("Z", "+00:00")
    if s.endswith("+00"):
        s += ":00"
    try:
        d = datetime.fromisoformat(s)
    except ValueError:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return int(d.timestamp())


def cluster_mean(values: list[float], clusters: list) -> dict:
    """Mean with a cluster-robust standard error (clusters = games)."""
    n = len(values)
    if n == 0:
        return {"n": 0, "g": 0, "mean": float("nan"), "se": float("nan"), "t": float("nan")}
    mean = sum(values) / n
    sums: dict = {}
    for v, c in zip(values, clusters):
        sums[c] = sums.get(c, 0.0) + (v - mean)
    g = len(sums)
    if g < 2:
        return {"n": n, "g": g, "mean": mean, "se": float("nan"), "t": float("nan")}
    var = (g / (g - 1)) * sum(s * s for s in sums.values()) / (n * n)
    se = math.sqrt(var)
    return {"n": n, "g": g, "mean": mean, "se": se, "t": mean / se if se > 0 else float("nan")}


def norm_sf(z: float) -> float:
    return 0.5 * math.erfc(z / math.sqrt(2.0))


def holm(pvals: dict) -> dict:
    """Holm step-down adjusted p-values for a family {key: p}."""
    items = sorted(((p, k) for k, p in pvals.items() if p == p), key=lambda x: x[0])
    m, out, running = len(items), {}, 0.0
    for i, (p, k) in enumerate(items):
        running = max(running, min(1.0, (m - i) * p))
        out[k] = running
    return out
