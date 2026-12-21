"""
Quote snapshots at the open and the close (Alpaca market data v2, SIP feed, the free plan), for T-920 and T-932.
================================================================================================================

Runs once on the paper box with the Alpaca keys already in /etc/mandel-paper.env (deploy/quotes/run.sh). The keys never
leave the box and raw quotes are never stored: each session is reduced at once to DERIVED rows, one per (session,
symbol), in basis points only, and those rows are the checkpoint and what is pushed:

  open_mid_bp     1e4 * log(first valid quote mid at or after 09:31:00 ET / Yahoo's open)       T-920's mid open
  open30_mid_bp   the same at 09:30:30 ET (the verifier's reported variant)
  close_mid_bp    1e4 * log(last valid quote mid before the close / Yahoo's close)
  open_spread_bp  1e4 * (ask - bid) / mid of the 09:31 quote                                      T-932's cost
  close_spread_bp the same for the last quote before the close
  open_lag_s      seconds from 09:31:00 to the quote used (a thin name can wait)

A valid quote has bid > 0 and ask > bid (locked and crossed quotes dropped, T-920's control). A ratio whose magnitude
is above SPLIT_BP is a split or a bad print, not a quote effect: the row keeps its spreads and drops the mid fields
(counted in the summary). The close is the calendar's close for the session (early closes included).

Requests: one multi-symbol call per anchor per session over a two-second window, then a per-symbol call for any name
with no valid quote in it. The free plan allows 200 calls a minute; MIN_INTERVAL keeps under it. Every finished session
is appended to the checkpoint, so a killed run resumes where it stopped.
"""

from __future__ import annotations

import json
import math
import os
import sys
import time
from collections.abc import Callable
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
DATA = "https://data.alpaca.markets"
# T-891 (miners and its sector placebo, SPY for beta), T-918 (volatility placebo), T-549 (QQQ, IWM)
SYMBOLS = ("GDX", "GDXJ", "SIL", "GLD", "SLV", "XLE", "XLU", "XLB", "EWZ", "TAN", "FXI", "SPY", "QQQ", "IWM")
START = date(2018, 1, 2)
SPLIT_BP = 2000.0
MIN_INTERVAL = 0.35
WINDOW_S = 2


def valid(q: dict) -> bool:
    try:
        return float(q["bp"]) > 0 and float(q["ap"]) > float(q["bp"])
    except (KeyError, TypeError, ValueError):
        return False


def mid(q: dict) -> float:
    return (float(q["bp"]) + float(q["ap"])) / 2


def spread_bp(q: dict) -> float:
    return 1e4 * (float(q["ap"]) - float(q["bp"])) / mid(q)


def _iso(dt: datetime) -> str:
    return dt.astimezone(ZoneInfo("UTC")).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def _ts(q: dict) -> datetime:
    t = str(q["t"]).replace("Z", "+00:00")
    if "." in t:                                          # nanoseconds: trim to microseconds for fromisoformat
        head, rest = t.split(".", 1)
        frac, tz = rest[:-6], rest[-6:]
        t = f"{head}.{frac[:6]}{tz}"
    return datetime.fromisoformat(t)


class Fetcher:
    """``get(url, params) -> dict`` is the only network seam (tests pass a fake)."""

    def __init__(self, get: Callable[[str, dict], dict], sleep: Callable[[float], None] = time.sleep,
                 min_interval: float = MIN_INTERVAL):
        self.get, self.sleep, self.min_interval, self._last, self.calls = get, sleep, min_interval, 0.0, 0

    def _call(self, url: str, params: dict) -> dict:
        wait = self.min_interval - (time.monotonic() - self._last)
        if wait > 0:
            self.sleep(wait)
        self._last = time.monotonic()
        self.calls += 1
        return self.get(url, params)

    def window(self, syms: list, start: datetime, end: datetime) -> dict:
        """{symbol: [quotes]} over [start, end), every page."""
        out: dict = {}
        token = None
        while True:
            p = {"symbols": ",".join(syms), "start": _iso(start), "end": _iso(end), "feed": "sip", "limit": 10000}
            if token:
                p["page_token"] = token
            d = self._call(f"{DATA}/v2/stocks/quotes", p) or {}
            for s, qs in (d.get("quotes") or {}).items():
                out.setdefault(s, []).extend(qs)
            token = d.get("next_page_token")
            if not token:
                return out

    def first_after(self, sym: str, at: datetime, limit: int = 50) -> dict | None:
        d = self._call(f"{DATA}/v2/stocks/{sym}/quotes",
                       {"start": _iso(at), "end": _iso(at + timedelta(minutes=5)), "feed": "sip", "limit": limit}) or {}
        return next((q for q in d.get("quotes") or [] if valid(q)), None)

    def last_before(self, sym: str, at: datetime, limit: int = 50) -> dict | None:
        d = self._call(f"{DATA}/v2/stocks/{sym}/quotes",
                       {"start": _iso(at - timedelta(minutes=5)), "end": _iso(at), "feed": "sip", "limit": limit,
                        "sort": "desc"}) or {}
        return next((q for q in d.get("quotes") or [] if valid(q)), None)

    def open_quotes(self, syms: list, at: datetime) -> dict:
        got = self.window(syms, at, at + timedelta(seconds=WINDOW_S))
        out = {s: next((q for q in sorted(got.get(s) or [], key=lambda q: str(q["t"])) if valid(q)), None) for s in syms}
        for s in [s for s, q in out.items() if q is None]:
            out[s] = self.first_after(s, at)
        return out

    def close_quotes(self, syms: list, close: datetime) -> dict:
        got = self.window(syms, close - timedelta(seconds=WINDOW_S), close)
        out = {s: next((q for q in sorted(got.get(s) or [], key=lambda q: str(q["t"]), reverse=True) if valid(q)), None)
               for s in syms}
        for s in [s for s, q in out.items() if q is None]:
            out[s] = self.last_before(s, close)
        return out


SPLIT_RATIOS = (2, 3, 4, 5, 6, 8, 10, 15, 20, 25)          # raw SIP quote vs split-adjusted print: whole-number splits
SPLIT_TOL_BP = 300.0


def _lbp(a: float, b: float) -> float | None:
    """1e4 * log(quote mid / print). Yahoo's prints are split-adjusted and SIP quotes are raw, so a gap past the guard is
    retried at each whole-number split ratio (forward or reverse) and kept only if it lands within SPLIT_TOL_BP."""
    if a <= 0 or b <= 0:
        return None
    v = 1e4 * math.log(a / b)
    if abs(v) <= SPLIT_BP:
        return round(v, 3)
    best = min((v - sgn * 1e4 * math.log(k) for k in SPLIT_RATIOS for sgn in (1, -1)), key=abs)
    return round(best, 3) if abs(best) <= SPLIT_TOL_BP else None


def session_rows(day: date, close_hm: str, f: Fetcher, prints: dict, syms=SYMBOLS) -> list:
    """Derived rows for one session. ``prints`` is {symbol: {YYYY-MM-DD: {open, close}}} (Yahoo)."""
    o31 = datetime(day.year, day.month, day.day, 9, 31, tzinfo=ET)
    o30 = o31 - timedelta(seconds=30)
    hh, mm = (int(x) for x in close_hm.split(":"))
    close = datetime(day.year, day.month, day.day, hh, mm, tzinfo=ET)
    q31, q30, qc = f.open_quotes(list(syms), o31), f.open_quotes(list(syms), o30), f.close_quotes(list(syms), close)
    rows = []
    for s in syms:
        p = (prints.get(s) or {}).get(day.isoformat()) or {}
        a, b, c = q31.get(s), q30.get(s), qc.get(s)
        r = {"d": day.isoformat(), "s": s,
             "open_spread_bp": round(spread_bp(a), 3) if a else None,
             "close_spread_bp": round(spread_bp(c), 3) if c else None,
             "open_lag_s": round((_ts(a) - o31).total_seconds(), 3) if a else None,
             "open_mid_bp": _lbp(mid(a), p["open"]) if a and p.get("open") else None,
             "open30_mid_bp": _lbp(mid(b), p["open"]) if b and p.get("open") else None,
             "close_mid_bp": _lbp(mid(c), p["close"]) if c and p.get("close") else None}
        rows.append(r)
    return rows


def summarise(rows: list, syms=SYMBOLS) -> dict:
    def stats(xs):
        xs = sorted(x for x in xs if x is not None)
        if not xs:
            return None
        return {"n": len(xs), "mean": round(sum(xs) / len(xs), 3), "median": round(xs[len(xs) // 2], 3)}
    out = {"rows": len(rows), "sessions": len({r["d"] for r in rows}), "by_symbol": {}}
    for s in syms:
        rs = [r for r in rows if r["s"] == s]
        out["by_symbol"][s] = {k: stats(r.get(k) for r in rs) for k in
                               ("open_spread_bp", "close_spread_bp", "open_mid_bp", "open30_mid_bp", "close_mid_bp")}
        out["by_symbol"][s]["no_open_quote"] = sum(r["open_spread_bp"] is None for r in rs)
        out["by_symbol"][s]["mid_dropped"] = sum(r["open_spread_bp"] is not None and r["open_mid_bp"] is None for r in rs)
    return out


def run(out_dir: Path, sessions: list, f: Fetcher, prints: dict, log=print) -> dict:
    """``sessions``: [(date, "HH:MM" close)]. Appends to out_dir/quote_rows.jsonl, skipping sessions already there."""
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "quote_rows.jsonl"
    done = set()
    if path.exists():
        done = {json.loads(line)["d"] for line in path.read_text().splitlines() if line.strip()}
    todo = [(d, c) for d, c in sessions if d.isoformat() not in done]
    log(f"{len(done)} session(s) already done, {len(todo)} to fetch")
    for i, (d, c) in enumerate(todo):
        rows = session_rows(d, c, f, prints)
        with path.open("a") as fh:
            fh.write("".join(json.dumps(r) + "\n" for r in rows))
        if i % 50 == 0:
            log(f"{d} done ({i + 1}/{len(todo)}, {f.calls} calls)")
    rows = [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    summ = summarise(rows)
    (out_dir / "quote_summary.json").write_text(json.dumps(summ, indent=1) + "\n")
    return summ


def early_close_days(y: int) -> set:
    """NYSE 13:00 closes: the day after Thanksgiving, 24 December and 3 July when they are weekdays (and sessions)."""
    tg = date(y, 11, 1) + timedelta(days=(3 - date(y, 11, 1).weekday()) % 7 + 21)
    out = {tg + timedelta(days=1)}
    for d in (date(y, 12, 24), date(y, 7, 3)):
        if d.weekday() < 5:
            out.add(d)
    return out


def fallback_sessions(spy_prints: dict, start: date, end: date) -> list:
    """(day, close 'HH:MM') for every SPY print day in [start, end]; early-close days get 13:00."""
    out = []
    for k in sorted(spy_prints):
        d = k if isinstance(k, date) else date.fromisoformat(str(k)[:10])
        if start <= d <= end:
            out.append((d, "13:00" if d in early_close_days(d.year) else "16:00"))
    return out


def main(argv=None) -> int:
    import httpx

    from mandel.live.alpaca import PAPER
    from mandel.live.prints import official_prints
    out = Path(argv[0] if argv else os.environ.get("MANDEL_QUOTES_OUT", str(Path.home() / "mandel-quotes-data")))
    h = {"APCA-API-KEY-ID": os.environ["ALPACA_API_KEY_ID"], "APCA-API-SECRET-KEY": os.environ["ALPACA_API_SECRET_KEY"]}
    c = httpx.Client(timeout=30)

    def get(url, params):
        for attempt in range(6):                          # GETs only: reads, safe to retry
            r = c.get(url, params=params, headers=h)
            if r.status_code == 429 or r.status_code >= 500:
                time.sleep(min(60, 2 ** attempt * 2)); continue
            if r.status_code >= 400:
                raise RuntimeError(f"GET {url} -> {r.status_code}: {r.text[:200]}")
            return r.json()
        raise RuntimeError(f"GET {url}: gave up after retries")
    yesterday = datetime.now(ET).date() - timedelta(days=1)
    prints = {}
    for attempt in range(6):                              # Yahoo answers 429 at times; SPY anchors the fallback calendar
        prints = official_prints(list(SYMBOLS), days=(yesterday - START).days + 10)
        if prints.get("SPY"):
            break
        time.sleep(20 * (attempt + 1))
    try:
        cal = get(f"{PAPER}/v2/calendar", {"start": START.isoformat(), "end": yesterday.isoformat()})
        sessions = [(date.fromisoformat(r["date"]), r["close"]) for r in cal]
    except Exception as ex:  # noqa: BLE001 (no calendar access: derive sessions from SPY prints)
        print(f"calendar unavailable ({str(ex)[:80]}); sessions from SPY daily prints", file=sys.stderr)
        sessions = fallback_sessions(prints.get("SPY") or {}, START, yesterday)
    shard = os.environ.get("MANDEL_QUOTES_SHARD")          # "k/n": every n-th session from k, for parallel runs
    if shard:
        k, n = (int(x) for x in shard.split("/"))
        sessions = [x for i, x in enumerate(sessions) if i % n == k]
    missing = [s for s in SYMBOLS if len(prints.get(s) or {}) < len(sessions) * 0.9]
    if missing:
        print(f"Yahoo returned short histories for {missing}: their mid fields will be sparse", file=sys.stderr)
    summ = run(out, sessions, Fetcher(get), prints)
    print(json.dumps({s: {k: v for k, v in d.items() if k in ("open_spread_bp", "close_spread_bp")}
                      for s, d in summ["by_symbol"].items()}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))


def store_bundle(dirs: list, archive=None) -> dict:
    """Merge the derived rows of one or more run folders into the out-of-git archive bundle ``alpaca-quote-rows``."""
    from mandel.archive import Archive
    archive = archive or Archive()
    seen, rows = set(), []
    now = datetime.now(ET).isoformat()
    for d in dirs:
        fp = Path(d) / "quote_rows.jsonl"
        if not fp.exists():
            continue
        with fp.open() as fh:
            for line in fh:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                key = (r["d"], r["s"])
                if key in seen:
                    continue
                seen.add(key)
                rows.append({"source": "alpaca-sip", "kind": "quote-row", "key": f"{r['d']}:{r['s']}", "observed_at": now,
                             "available_at": now, "value": r})
    rows.sort(key=lambda x: x["key"])
    archive.store("alpaca-quote-rows", "data", rows,
                  recipe=("mandel.data.alpaca_quotes (main, then store_bundle): Alpaca market-data v2 SIP quotes, first valid quote "
                          "at or after 09:31:00 and 09:30:30 ET and last valid quote before the close, reduced to bp rows against "
                          "Yahoo prints (split ratios recovered)"),
                  tags=["alpaca", "quotes", "T-920", "T-932", "T-955"], in_git=False,
                  schema="value = {d, s, open_spread_bp, close_spread_bp, open_lag_s, open_mid_bp, open30_mid_bp, close_mid_bp}")
    return {"rows": len(rows), "days": len({r["value"]["d"] for r in rows}), "symbols": len({r["value"]["s"] for r in rows})}
