"""
Kalshi daily rain markets at a fixed decision time (T-929).
===========================================================

Keyless public reads of api.elections.kalshi.com, at the house pace (one call a second, retries with backoff on 429):

  1. ``/markets?series_ticker=<S>&status=settled`` and ``/historical/markets?series_ticker=<S>`` for every daily KXRAIN*
     series (the list is passed in; it comes from ``/series?category=Climate and Weather``, frequency "daily").
  2. For each settled market with volume, one hourly-candle read covering the three hours that end at 12:00 station-local
     STANDARD time on the day before the market's date (the event ticker's YYMMDD). The candle used later is the last one
     whose end_period_ts is at or before the decision time, so nothing after the decision can enter.

Stored as ``kalshi-rain-daily-decision`` (local disk only, recipe in INDEX): one row per market, value = {series, ticker,
event_day, city, utc_offset_h, decision_ts, result, volume, candles[]}; observed_at = the decision time, available_at =
the decision time (a candle is known once its period has closed). Markets whose city has no known standard offset are
counted and left out, never guessed.
"""

from __future__ import annotations

import datetime as dt
import re

from mandel.data.fetch import KALSHI, Throttle
from mandel.data.options_misc import _get

STD_OFFSET_H = {
    "new york": -5, "nyc": -5, "houston": -6, "san diego": -8, "detroit": -5, "san francisco": -8, "washington": -5,
    "dc": -5, "austin": -6, "seattle": -8, "dallas": -6, "san antonio": -6, "tampa": -5, "miami": -5, "chicago": -6,
    "indianapolis": -5, "philadelphia": -5, "boston": -5, "new orleans": -6, "orlando": -5, "pittsburgh": -5,
    "milwaukee": -6, "coachella": -8, "indio": -8, "ontario": -8, "los angeles": -8, "la": -8, "las vegas": -8,
    "paris": 1, "college station": -6, "cleveland": -5, "atlanta": -5, "denver": -7, "phoenix": -7, "minneapolis": -6,
}


def city_of(title: str) -> str | None:
    m = re.search(r"\bin (.+?) on ", title or "", re.IGNORECASE)
    return m.group(1).strip().lower() if m else None


def offset_of(city: str | None) -> int | None:
    if not city:
        return None
    if city in STD_OFFSET_H:
        return STD_OFFSET_H[city]
    for k, v in sorted(STD_OFFSET_H.items(), key=lambda kv: -len(kv[0])):
        if re.search(rf"\b{re.escape(k)}\b", city):
            return v
    return None


def event_day(event_ticker: str) -> str | None:
    m = re.search(r"-(\d{2})([A-Z]{3})(\d{2})\b", event_ticker or "") or re.search(r"-(\d{2})(\d{2})(\d{2})\b", event_ticker or "")
    if not m:
        return None
    yy, mo, dd = m.groups()
    mons = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
    month = mons.index(mo) + 1 if mo.isalpha() else int(mo)
    try:
        return dt.date(2000 + int(yy), month, int(dd)).isoformat()
    except ValueError:
        return None


def decision_ts(day: str, offset_h: int) -> int:
    """12:00 station-local standard time on the day before ``day``, as a unix timestamp."""
    d = dt.date.fromisoformat(day) - dt.timedelta(days=1)
    return int(dt.datetime(d.year, d.month, d.day, 12, tzinfo=dt.timezone.utc).timestamp()) - offset_h * 3600


def _vol(m: dict) -> float:
    for k in ("volume_fp", "volume"):
        try:
            if m.get(k) is not None:
                return float(m[k])
        except (TypeError, ValueError):
            pass
    return 0.0


def _pages(client, th, path, params, key, max_pages=200):
    out, cursor = [], None
    for _ in range(max_pages):
        p = dict(params, **({"cursor": cursor} if cursor else {}))
        r, _info = _get(client, f"{KALSHI}{path}", th, params=p, retries=6, backoff=2.0)
        try:
            j = r.json() if r is not None else None
        except ValueError:
            j = None
        if not isinstance(j, dict) or key not in j:
            return out, False
        out += j.get(key) or []
        cursor = j.get("cursor")
        if not cursor or not j.get(key):
            return out, True
    return out, False


def fetch_rain_decisions(series: list[str], store=None, min_interval: float = 1.1, log=print, checkpoint: str | None = None) -> dict:
    """``checkpoint``: a local jsonl that keeps each finished series' rows, so a killed run resumes where it stopped."""
    import json
    import os

    import httpx

    from mandel.archive import Archive
    archive = store or Archive()
    th = Throttle(min_interval)
    rows, counts = [], {"markets": 0, "no_volume": 0, "no_city_offset": 0, "no_day": 0, "candle_fail": 0, "series_incomplete": []}
    cities_unknown: set = set()
    done: set = set()
    if checkpoint and os.path.exists(checkpoint):
        with open(checkpoint) as fh:
            for line in fh:
                rec = json.loads(line)
                done.add(rec["series"])
                rows += rec["rows"]
                for k, v in rec["counts"].items():
                    counts[k] = counts.get(k, 0) + v
    with httpx.Client(timeout=30, headers={"User-Agent": "mandel-research/1.0"}) as client:
        for s in series:
            if s in done:
                continue
            n_before = len(rows)
            before = {k: v for k, v in counts.items() if isinstance(v, int)}
            live, ok1 = _pages(client, th, "/markets", {"series_ticker": s, "status": "settled", "limit": 1000}, "markets")
            hist, ok2 = _pages(client, th, "/historical/markets", {"series_ticker": s, "limit": 1000}, "markets")
            if not (ok1 and ok2):
                counts["series_incomplete"].append(s)
            seen = {}
            for m in hist + live:
                seen[m["ticker"]] = m
            log(f"{s}: {len(seen)} settled markets")
            for m in seen.values():
                counts["markets"] += 1
                if _vol(m) <= 0:
                    counts["no_volume"] += 1
                    continue
                day = event_day(m.get("event_ticker", ""))
                if not day:
                    counts["no_day"] += 1
                    continue
                city = city_of(m.get("title", ""))
                off = offset_of(city)
                if off is None:
                    counts["no_city_offset"] += 1
                    cities_unknown.add(city)
                    continue
                dts = decision_ts(day, off)
                cut = 1761523200                              # historical cutoff 2026-10-27 (GET /historical/cutoff)
                settled = m.get("settlement_ts") or m.get("close_time") or ""
                hist_first = settled[:10] < "2026-10-27"
                paths = ([f"/historical/markets/{m['ticker']}/candlesticks", f"/series/{s}/markets/{m['ticker']}/candlesticks"]
                         if hist_first else [f"/series/{s}/markets/{m['ticker']}/candlesticks", f"/historical/markets/{m['ticker']}/candlesticks"])
                cs = None
                for path in paths:
                    r, _info = _get(client, f"{KALSHI}{path}", th, params={"start_ts": dts - 3 * 3600, "end_ts": dts, "period_interval": 60},
                                   retries=6, backoff=2.0)
                    try:
                        j = r.json() if r is not None else None
                    except ValueError:
                        j = None
                    if isinstance(j, dict) and j.get("candlesticks"):
                        cs = [k for k in j["candlesticks"] if k.get("end_period_ts") is not None and int(k["end_period_ts"]) <= dts]
                        break
                if cs is None:
                    counts["candle_fail"] += 1
                    cs = []
                iso = dt.datetime.fromtimestamp(dts, dt.timezone.utc).isoformat()
                rows.append({"source": "kalshi", "kind": "rain-decision", "key": m["ticker"], "observed_at": iso, "available_at": iso,
                             "value": {"series": s, "ticker": m["ticker"], "event_day": day, "city": city, "utc_offset_h": off,
                                       "decision_ts": dts, "result": m.get("result"), "volume": _vol(m), "close_time": m.get("close_time"),
                                       "candles": cs, "cut_note": cut}})
            if checkpoint:
                with open(checkpoint, "a") as fh:
                    fh.write(json.dumps({"series": s, "rows": rows[n_before:],
                                         "counts": {k: counts[k] - before.get(k, 0) for k in before}}) + "\n")
    counts["cities_unknown"] = sorted(c for c in cities_unknown if c)
    archive.store("kalshi-rain-daily-decision", "data", rows,
                  recipe=("mandel.data.kalshi_rain.fetch_rain_decisions(series) via api.elections.kalshi.com /markets?status=settled, "
                          "/historical/markets, and hourly candlesticks for the 3 h ending 12:00 station-local standard time the day "
                          "before each market's date (keyless)"),
                  tags=["kalshi", "weather", "rain", "T-929"], in_git=False,
                  schema="value = {series, ticker, event_day, city, utc_offset_h, decision_ts, result, volume, candles (raw hourly, end <= decision)}")
    return {"rows": len(rows), **counts}
