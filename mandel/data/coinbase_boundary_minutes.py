"""
Coinbase boundary minutes: for every quarter-hour boundary T (UTC), the one-minute candle that ENDS at T.
=========================================================================================================

Why. The 15-minute crypto Up/Down windows on Polymarket US and Kalshi settle on the mean of a reference index over the
last 60 seconds before a quarter-hour boundary. T-983 asks how much of the streak reversal measured on minute CLOSES
(T-965) is left when the same windows are scored on a 60-second average, with (open + high + low + close) / 4 of the
minute that ends at the boundary standing in for that mean. Only that one minute of each quarter hour is needed, so only
that minute is kept: about 35,000 rows a coin and year instead of 525,600.

Source. Coinbase Exchange public candles, keyless:
``GET https://api.exchange.coinbase.com/products/<PID>/candles?granularity=60&start=<ISO>&end=<ISO>``, at most 300
candles a request, newest first. A candle is ``[time, low, high, open, close, volume]`` and ``time`` is the bar's START,
so the minute that ends at boundary T is the candle stamped T - 60 (minutes 14, 29, 44 and 59 of each hour). A minute
with no trade is absent from the answer and stays absent here: nothing is filled forward.

A coin-month whose whole one-minute bundle (``coinbase-1m-<PID>-<YYYY-MM>``, tagged complete) is already on this
machine is cut from that bundle with no request; it came from the same endpoint. Those bundles carry a flat row with
volume 0 for each minute that had no trade; such rows are dropped, which gives back exactly what the API answers
(checked on 2026-12-01 .. 2026-12-20 for the five coins: the same boundary minutes and the same prices).

Rules for the source, fixed in code:
  * at most ``MAX_RATE`` = 3 requests a second, one connection, one request at a time;
  * 401 or 403 is a refusal: the run stops and writes ``REFUSED.json`` into the download directory, and every later run
    that finds the marker exits before its first request. Nothing removes the marker but a person;
  * 429 ends the run at once, with no retry inside it;
  * a 5xx, an answer that is not JSON, or a transport error is asked again at most twice (after 5 s and 20 s), then the
    run ends; any other status ends the run.
The run is resumable: each finished coin-month is one file ``<download dir>/<PID>/<YYYY-MM>.json`` written whole and
then renamed, and a month whose file exists is never asked for again. One run a download directory: a second run that
finds ``RUNNING.lock`` held exits before its first request, so two runs can never add up to more than the pace.

Bundle. ``coinbase-boundary-minutes-2023-2026``, local disk only (Coinbase's terms grant no redistribution right and
the repository is public). Rows of kind ``bar1m`` have the shape of the ``coinbase-1m-*`` family:
``{source, kind, key (product id), observed_at (bar start), available_at (bar start + 60 s = the boundary),
value: {symbol, t (bar START, unix s), open, high, low, close, volume}}``. Rows of kind ``coverage``, one a coin-month,
say what was asked and what came back (``value: {symbol, month, first_s, end_s, requests, minutes_returned,
boundary_expected, boundary_kept, from}``), so a reader can tell a month with no market (XRP-USD has no candle before
2023-07-13 20:57 UTC; the other four trade from the first day of the sample) from a month that was never fetched. With ``--store`` the bundle is written again, merged over what is already
stored, whenever a coin-year completes (not more often than every five minutes, and once more when the run ends).

Run from the repository root, in Python's isolated mode because the run reads files it downloaded:

    python3 -I -c "import sys; sys.path.insert(0, '.'); from mandel.data.coinbase_boundary_minutes import main; \
sys.exit(main(sys.argv[1:]))" --out <download dir> --store

The sample is fixed here and not an option: minutes that open in [2023-01-01 00:00, 2026-12-22 00:00) UTC, the whole
UTC days before the day T-983 was registered.
"""

from __future__ import annotations

import argparse
import fcntl
import json
import math
import os
import sys
import time
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Callable, Iterable, Optional

import httpx

CB = "https://api.exchange.coinbase.com"
COINS = ("BTC-USD", "ETH-USD", "SOL-USD", "XRP-USD", "DOGE-USD")
BUNDLE = "coinbase-boundary-minutes-2023-2026"
FIRST_DAY, END_DAY = "2023-01-01", "2026-12-22"          # minutes opening in [FIRST_DAY 00:00, END_DAY 00:00) UTC
YEARS = (2026, 2025, 2024, 2023)                         # newest first: a cut-short run still holds whole recent years
PAGE = 300                                               # candles a request
MAX_RATE = 3.0                                           # requests a second, never exceeded
RETRY_WAITS = (5.0, 20.0)                                # a 5xx or transport error: asked again twice, then the run ends
STORE_EVERY_S = 300.0
UA = {"User-Agent": "research-candle-reader/1.0"}
UTC = timezone.utc
SCHEMA = ("kind bar1m: value = {symbol, t (bar START, unix s; the minute ENDS at t + 60, a quarter-hour boundary), open, high, low, "
          "close, volume (base currency)}; only minutes 14, 29, 44 and 59 of each hour; a minute with no trade is absent; "
          "observed_at = bar start; available_at = bar start + 60 s. kind coverage: one a coin-month, value = {symbol, month, "
          "first_s, end_s (exclusive), requests, minutes_returned, boundary_expected, boundary_kept, from}")
RECIPE = (f"GET {CB}/products/<PID>/candles?granularity=60&start=<ISO>&end=<ISO> in windows of 300 minutes for "
          f"{', '.join(COINS)} over {FIRST_DAY} .. {END_DAY} (exclusive, UTC), keeping only the candle stamped 60 s before each "
          "quarter-hour boundary; months whose whole coinbase-1m-<PID>-<YYYY-MM> bundle was on disk were cut from it. Via "
          "mandel.data.coinbase_boundary_minutes (--out <download dir> --store). Licence: Coinbase Exchange public market data, "
          "no redistribution right; the repo is public, so the bundle is local disk only (in_git=False); rebuild it from this recipe.")


class Refused(Exception):
    """401 or 403: the source said no. Final."""


class RateLimited(Exception):
    """429: this run is over."""


class Unreachable(Exception):
    """The source did not give a usable answer after the allowed retries, or gave an unexpected status."""


# ================================================================================================ pure helpers ==

def _ts(day: str) -> int:
    return int(datetime.fromisoformat(day[:10]).replace(tzinfo=UTC).timestamp())


def _iso_z(ts: float) -> str:
    return datetime.fromtimestamp(ts, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _iso(ts: float) -> str:
    return datetime.fromtimestamp(ts, UTC).isoformat()


def is_boundary_minute(t: int) -> bool:
    """True when the one-minute bar that STARTS at ``t`` ends on a quarter-hour boundary."""
    return int(t) % 60 == 0 and (int(t) + 60) % 900 == 0


def month_spans(year: int, first_s: Optional[int] = None, end_s: Optional[int] = None) -> list[tuple[str, int, int]]:
    """[(YYYY-MM, first minute start, end exclusive)] for the months of ``year`` inside the fixed sample."""
    lo = _ts(FIRST_DAY) if first_s is None else first_s
    hi = _ts(END_DAY) if end_s is None else end_s
    out = []
    for m in range(1, 13):
        a = _ts(date(year, m, 1).isoformat())
        b = _ts(date(year + (m == 12), m % 12 + 1, 1).isoformat())
        a, b = max(a, lo), min(b, hi)
        if a < b:
            out.append((f"{year:04d}-{m:02d}", a, b))
    return out


def pages(a: int, b: int, page: int = PAGE) -> list[tuple[int, int]]:
    """Requests covering the minutes that start in [a, b): (first bar start, last bar start), both inclusive."""
    out, t = [], a
    while t < b:
        e = min(t + (page - 1) * 60, b - 60)
        out.append((t, e))
        t = e + 60
    return out


def boundary_expected(a: int, b: int) -> int:
    """How many boundary minutes start in [a, b)."""
    first = a + (840 - a % 900) % 900
    return 0 if first >= b else (b - 60 - first) // 900 + 1


def clean_candle(c) -> Optional[list]:
    """[t, low, high, open, close, volume] as numbers, or None when the candle is malformed or impossible."""
    if not isinstance(c, (list, tuple)) or len(c) < 6:
        return None
    try:
        t = int(c[0])
        lo, hi, op, cl, vol = (float(x) for x in c[1:6])
    except (TypeError, ValueError):
        return None
    if not all(math.isfinite(x) for x in (lo, hi, op, cl, vol)) or min(lo, hi, op, cl) <= 0 or vol < 0:
        return None
    if lo > min(op, cl) + 1e-12 or hi < max(op, cl) - 1e-12 or t % 60:
        return None
    return [t, lo, hi, op, cl, vol]


def keep_boundary(candles: Iterable, lo: int, hi: int) -> tuple[dict, int, int]:
    """One page's answer -> ({bar start: candle} for boundary minutes, minutes seen, malformed). Only bars that start in
    [lo, hi] count: the API can answer outside the range asked."""
    kept, seen, bad = {}, set(), 0
    for c in candles:
        k = clean_candle(c)
        if k is None:
            bad += 1
            continue
        if not lo <= k[0] <= hi or k[5] <= 0:            # outside the page, or a bar with no volume: not a traded minute
            continue
        seen.add(k[0])
        if is_boundary_minute(k[0]):
            kept[k[0]] = k
    return kept, len(seen), bad


def bar_row(coin: str, c: list) -> dict:
    t = int(c[0])
    return {"source": "coinbase", "kind": "bar1m", "key": coin, "observed_at": _iso(t), "available_at": _iso(t + 60),
            "value": {"symbol": coin, "t": t, "open": float(c[3]), "high": float(c[2]), "low": float(c[1]),
                      "close": float(c[4]), "volume": float(c[5])}}


def coverage_row(rec: dict) -> dict:
    return {"source": "coinbase", "kind": "coverage", "key": rec["coin"], "observed_at": _iso(rec["first_s"]),
            "available_at": rec["fetched_at"],
            "value": {"symbol": rec["coin"], "month": rec["month"], "first_s": rec["first_s"], "end_s": rec["end_s"],
                      "requests": rec["requests"], "minutes_returned": rec["minutes_returned"],
                      "boundary_expected": boundary_expected(rec["first_s"], rec["end_s"]),
                      "boundary_kept": len(rec["candles"]), "from": rec["from"]}}


def month_rows(rec: dict) -> list[dict]:
    """The bundle rows of one coin-month record: its coverage row, then its bars in time order."""
    return [coverage_row(rec)] + [bar_row(rec["coin"], c) for c in sorted(rec["candles"])]


def _row_key(r: dict) -> tuple:
    v = r.get("value") or {}
    if r.get("kind") == "coverage":
        return (r.get("key"), "coverage", v.get("month"))
    return (r.get("key"), "bar1m", int(v.get("t") or 0))


def merge_rows(stored: Iterable[dict], fresh: Iterable[dict]) -> list[dict]:
    """Stored rows with the fresh ones laid over them, one row a (coin, minute) and a (coin, month). A coin-month in
    ``fresh`` replaces the stored bars of that coin-month, so a refetched month cannot leave old bars behind."""
    fresh = list(fresh)
    redo = {(r["key"], r["value"]["month"]) for r in fresh if r.get("kind") == "coverage"}
    out = {}
    for r in stored:
        if r.get("kind") == "bar1m":
            ym = datetime.fromtimestamp(int(r["value"]["t"]), UTC).strftime("%Y-%m")
            if (r.get("key"), ym) in redo:
                continue
        out[_row_key(r)] = r
    for r in fresh:
        out[_row_key(r)] = r
    order = {c: i for i, c in enumerate(COINS)}
    return sorted(out.values(), key=lambda r: (order.get(r.get("key"), 99), str(r.get("key")), 0 if r.get("kind") == "coverage" else 1,
                                               str((r.get("value") or {}).get("month") or ""), int((r.get("value") or {}).get("t") or 0)))


def coin_years_complete(rows_or_keys: Iterable) -> list[str]:
    """['BTC-USD-2025', ...] for which every month of the year inside the sample has a coverage entry. Takes bundle rows
    or (coin, month) pairs."""
    have = set()
    for r in rows_or_keys:
        if isinstance(r, dict):
            if r.get("kind") == "coverage":
                have.add((r["key"], r["value"]["month"]))
        else:
            have.add(tuple(r))
    out = []
    for coin in sorted({c for c, _ in have}):
        for y in sorted({int(m[:4]) for c, m in have if c == coin}):
            if all((coin, ym) in have for ym, _, _ in month_spans(y)):
                out.append(f"{coin}-{y}")
    return out


# ===================================================================================================== requests ==

class Pace:
    """At most ``rate`` request starts a second."""

    def __init__(self, rate: float = MAX_RATE, clock: Callable[[], float] = time.monotonic, sleep: Callable[[float], None] = time.sleep):
        self.gap = 1.0 / min(float(rate), MAX_RATE)
        self._clock, self._sleep, self._last = clock, sleep, None

    def wait(self) -> None:
        if self._last is not None:
            d = self.gap - (self._clock() - self._last)
            if d > 0:
                self._sleep(d)
        self._last = self._clock()


def get_page(client, coin: str, start_s: int, end_s: int, pace: Pace, sleep: Callable[[float], None] = time.sleep) -> list:
    """One page of candles. Raises Refused (401, 403), RateLimited (429) or Unreachable."""
    last = "no answer"
    for attempt in range(len(RETRY_WAITS) + 1):
        pace.wait()
        try:
            r = client.get(f"{CB}/products/{coin}/candles", params={"granularity": 60, "start": _iso_z(start_s), "end": _iso_z(end_s)})
        except (httpx.HTTPError, OSError) as e:          # timeout, reset, proxy or TLS failure: not an answer
            last = type(e).__name__
        else:
            code = r.status_code
            if code in (401, 403):
                raise Refused(f"HTTP {code} for {coin} {_iso_z(start_s)}")
            if code == 429:
                raise RateLimited(f"HTTP 429 for {coin} {_iso_z(start_s)}")
            if code == 200:
                try:
                    j = r.json()
                except ValueError:
                    j = None
                if isinstance(j, list):
                    return j
                last = "HTTP 200 but not a JSON list"
            elif 500 <= code < 600:
                last = f"HTTP {code}"
            else:
                raise Unreachable(f"HTTP {code} for {coin} {_iso_z(start_s)}: {r.text[:160]}")
        if attempt < len(RETRY_WAITS):
            sleep(RETRY_WAITS[attempt])
    raise Unreachable(f"{last} for {coin} {_iso_z(start_s)} after {len(RETRY_WAITS) + 1} tries")


def fetch_month(client, coin: str, ym: str, a: int, b: int, pace: Pace, budget: Optional[list] = None,
                sleep: Callable[[float], None] = time.sleep) -> Optional[dict]:
    """Every page of one coin-month. Returns the month record, or None when the request budget ran out part-way (nothing
    of a part-fetched month is kept)."""
    kept, minutes, bad, reqs = {}, 0, 0, 0
    for s, e in pages(a, b):
        if budget is not None:
            if budget[0] <= 0:
                return None
            budget[0] -= 1
        k, seen, nb = keep_boundary(get_page(client, coin, s, e, pace, sleep), s, e)
        reqs += 1
        kept.update(k)
        minutes += seen
        bad += nb
    return {"coin": coin, "month": ym, "first_s": a, "end_s": b, "requests": reqs, "minutes_returned": minutes, "malformed": bad,
            "from": "api", "fetched_at": _iso(time.time()), "candles": [kept[t] for t in sorted(kept)]}


def month_from_minutes(coin: str, ym: str, a: int, b: int, minute_rows: Iterable[dict], source: str) -> dict:
    """The month record cut from rows of a whole one-minute bundle (``coinbase-1m-<PID>-<YYYY-MM>``). The bundles stored
    on 2026-12-21 hold a flat row with volume 0 for every minute that had no trade (the last close carried forward);
    the API itself leaves such a minute out, so a row with no volume is dropped here and counted in ``filled_dropped``."""
    kept, seen, filled = {}, set(), 0
    for r in minute_rows:
        v = r.get("value") or {}
        k = clean_candle([v.get("t"), v.get("low"), v.get("high"), v.get("open"), v.get("close"), v.get("volume")])
        if k is None or not a <= k[0] < b:
            continue
        if k[5] <= 0:
            filled += 1
            continue
        seen.add(k[0])
        if is_boundary_minute(k[0]):
            kept[k[0]] = k
    return {"coin": coin, "month": ym, "first_s": a, "end_s": b, "requests": 0, "minutes_returned": len(seen), "malformed": 0,
            "filled_dropped": filled, "from": source, "fetched_at": _iso(time.time()), "candles": [kept[t] for t in sorted(kept)]}


# ======================================================================================================= the run ==

def _write_whole(path: Path, obj: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, separators=(",", ":"))
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def _read_months(out: Path, coins: Iterable[str]) -> list[dict]:
    recs = []
    for coin in coins:
        for p in sorted((out / coin).glob("????-??.json")):
            with open(p, encoding="utf-8") as f:
                recs.append(json.load(f))
    return recs


def _whole_bundle(archive, coin: str, ym: str):
    """Rows of the complete one-minute bundle of this coin-month when it is on this machine, else None."""
    name = f"coinbase-1m-{coin}-{ym}"
    try:
        if "complete" not in (archive.get(name).tags or []):
            return None
        return name, list(archive.load(name))
    except (KeyError, FileNotFoundError, OSError, ValueError):
        return None


def store_bundle(archive, out: Path, coins: Iterable[str] = COINS, log: Callable[[str], None] = print):
    """Write the bundle: every coin-month file in the download directory laid over the rows already stored."""
    fresh = [row for rec in _read_months(out, coins) for row in month_rows(rec)]
    try:
        archive.get(BUNDLE)
        stored = list(archive.load(BUNDLE))
    except (KeyError, FileNotFoundError, OSError, ValueError):
        stored = []
    rows = merge_rows(stored, fresh)
    done = coin_years_complete(rows)
    whole = len(done) == len(COINS) * len(YEARS)
    tags = ["coinbase", "prices", "1m", "boundary", "history", "crypto", "complete" if whole else "partial",
            f"span:{FIRST_DAY}..{_iso(_ts(END_DAY) - 60)[:10]}"] + [f"has:{d}" for d in done]
    e = archive.store(BUNDLE, kind="data", rows=rows, recipe=RECIPE, tags=tags, schema=SCHEMA, in_git=False)
    log(f"stored {BUNDLE}: {e.rows} rows, {e.bytes} bytes, {len(done)} of {len(COINS) * len(YEARS)} coin-years complete")
    return e


def run(out_dir, coins: Iterable[str] = COINS, years: Iterable[int] = YEARS, rate: float = MAX_RATE, store: bool = False,
        archive=None, client=None, max_requests: Optional[int] = None, log: Callable[[str], None] = print,
        sleep: Callable[[float], None] = time.sleep, use_bundles: bool = True) -> dict:
    """Fetch every coin-month not yet in ``out_dir``. ``archive`` is needed for ``store`` and for cutting months from
    stored one-minute bundles; without it every month is requested."""
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    coins, years = list(coins), list(years)
    marker = out / "REFUSED.json"
    if marker.exists():
        log("the source refused an earlier run (REFUSED.json): no request is made")
        return {"status": "refused earlier", "requests": 0}
    lock = open(out / "RUNNING.lock", "a+")                  # one run a download directory: two would double the pace
    try:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        lock.close()
        log("another run is using this download directory: no request is made")
        return {"status": "another run holds the directory", "requests": 0}
    if archive is None and store:
        from mandel.archive import Archive
        archive = Archive()
    own = client is None
    if own:
        client = httpx.Client(headers=UA, timeout=60, follow_redirects=False)
    pace, budget = Pace(rate, sleep=sleep), ([int(max_requests)] if max_requests is not None else None)
    rep = {"status": "complete", "requests": 0, "months_fetched": 0, "months_cut_from_bundles": 0, "months_already_on_disk": 0}
    last_store, pending = None, False

    def maybe_store(final: bool = False) -> None:
        nonlocal last_store, pending
        if not store or not pending:
            return
        if not final and last_store is not None and time.monotonic() - last_store < STORE_EVERY_S:
            return
        store_bundle(archive, out, COINS, log)
        last_store, pending = time.monotonic(), False

    try:
        if store:                                        # coin-years finished by an earlier run but not yet in the bundle
            try:
                have = set(archive.get(BUNDLE).tags or [])
            except KeyError:
                have = set()
            on_disk = coin_years_complete((r["coin"], r["month"]) for r in _read_months(out, COINS))
            pending = any(f"has:{d}" not in have for d in on_disk)
        for year in years:
            for coin in coins:
                worked = False
                for ym, a, b in month_spans(year):
                    path = out / coin / f"{ym}.json"
                    if path.exists():
                        rep["months_already_on_disk"] += 1
                        continue
                    whole = _whole_bundle(archive, coin, ym) if (archive is not None and use_bundles) else None
                    if whole is not None:
                        rec = month_from_minutes(coin, ym, a, b, whole[1], whole[0])
                        rep["months_cut_from_bundles"] += 1
                    else:
                        rec = fetch_month(client, coin, ym, a, b, pace, budget, sleep)
                        if rec is None:
                            rep["status"] = "request budget used up"
                            return rep
                        rep["requests"] += rec["requests"]
                        rep["months_fetched"] += 1
                    _write_whole(path, rec)
                    worked = True
                    log(f"{coin} {ym}: {len(rec['candles'])} of {boundary_expected(a, b)} boundary minutes, "
                        f"{rec['minutes_returned']} minutes returned, {rec['requests']} requests ({rec['from']})")
                if worked:
                    pending = True
                    maybe_store()
        return rep
    except Refused as e:
        _write_whole(marker, {"refused": str(e), "at": _iso(time.time()), "rule": "401 or 403 is final: no retry, no other route"})
        rep["status"] = f"refused: {e}"
        return rep
    except RateLimited as e:
        rep["status"] = f"rate limited, run ended: {e}"
        return rep
    except Unreachable as e:
        rep["status"] = f"stopped: {e}"
        return rep
    finally:
        try:
            maybe_store(final=True)
        finally:
            if own:
                client.close()
            lock.close()
            log(json.dumps(rep))


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Coinbase one-minute candles, only the minute that ends at each quarter-hour boundary")
    ap.add_argument("--out", required=True, help="download directory (one JSON file a coin-month; resumable)")
    ap.add_argument("--coins", default=",".join(COINS))
    ap.add_argument("--years", default=",".join(str(y) for y in YEARS))
    ap.add_argument("--rate", type=float, default=MAX_RATE, help=f"requests a second, capped at {MAX_RATE:g}")
    ap.add_argument("--max-requests", type=int, default=None)
    ap.add_argument("--store", action="store_true", help=f"merge finished coin-years into the local-only bundle {BUNDLE}")
    ap.add_argument("--no-bundles", action="store_true", help="never cut a month from a stored one-minute bundle")
    a = ap.parse_args(argv)
    coins = [c for c in a.coins.split(",") if c]
    bad = [c for c in coins if c not in COINS]
    if bad:
        ap.error(f"not one of the five coins: {bad}")
    archive = None
    if a.store or not a.no_bundles:
        from mandel.archive import Archive
        archive = Archive()

    def log(msg: str) -> None:
        print(f"{_iso(time.time())[:19]}Z {msg}", flush=True)
    rep = run(a.out, coins, [int(y) for y in a.years.split(",") if y], a.rate, a.store, archive, max_requests=a.max_requests, log=log,
              use_bundles=not a.no_bundles)
    return 0 if rep["status"] == "complete" else 2


if __name__ == "__main__":
    sys.exit(main())
