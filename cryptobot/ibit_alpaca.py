"""IBIT's 30-day option surface from Alpaca's option trades: the
replacement for Cboe's free chain, which refuses automated requests.

One method for the daily row and for the missed days. For each trading
day it takes the last 30 minutes before that session's close (12:30 to
13:00 on an early close), the volume-weighted trade price of each IBIT
contract in that window, and per expiry:
  - the forward from put-call parity at the strikes nearest the close
    (so a small gap in time between the option trades and the share
    price cancels out),
  - Black-76 implied volatility for the at-the-money call and put,
    averaged, and for the out-of-the-money contracts nearest 25 delta,
then interpolates to 30 days in variance-time, as the Cboe rows did.
A day without expiries on both sides of 30 days gets no row.

Rows go to state/options/ibit_alpaca.jsonl. They join the test's own file
(ibit.jsonl) only if they agree with the Cboe rows on the days both have;
the rule is `accept`, written in the registry (btc-vrp-ladder-oos) before
any Alpaca price was read. Read-only data: there is no order path here.

    python -m cryptobot.ibit_alpaca --state state             # fetch what is missing, compare, join if accepted
    python -m cryptobot.ibit_alpaca --state state --status    # what is on file
"""
from __future__ import annotations

import argparse
import asyncio
import datetime as dt
import json
import logging
import math
import os
import statistics
from pathlib import Path
from typing import Optional

from .data.nasdaq import read_jsonl
from .vrp_collect import ET, interp_iv, parse_symbol, realised_vol

logger = logging.getLogger(__name__)

DATA, TRADE = "https://data.alpaca.markets", "https://paper-api.alpaca.markets"
KEY_ENV, SECRET_ENV = "CRYPTOBOT_ALPACA_DATA_KEY_ID", "CRYPTOBOT_ALPACA_DATA_SECRET_KEY"
FIRST_DAY = dt.date(2026, 10, 12)          # the out-of-sample test starts here; nothing earlier is fetched
WINDOW = dt.timedelta(minutes=30)
STRIKE_BAND, MIN_DTE, MAX_DTE = 0.25, 7, 75
GATE = 0.05
# The join rule, registered before any Alpaca price was read.
MIN_OVERLAP, MAX_MEAN_DIFF, MAX_DAY_DIFF, MIN_SHARE = 15, 0.010, 0.020, 0.90


# ------------------------------------------------------------------- maths

def _n(x: float) -> float:
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def black(f: float, k: float, sigma: float, t: float, right: str) -> float:
    s = sigma * math.sqrt(t)
    d1 = math.log(f / k) / s + s / 2
    c = f * _n(d1) - k * _n(d1 - s)
    return c if right == "C" else c - f + k


def implied(px: float, f: float, k: float, t: float, right: str) -> Optional[float]:
    """Volatility by bisection; None when the price is outside what any volatility gives."""
    if t <= 0 or px <= black(f, k, 0.01, t, right) or px >= black(f, k, 5.0, t, right):
        return None
    lo, hi = 0.01, 5.0
    for _ in range(60):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if black(f, k, m, t, right) < px else (lo, m)
    return (lo + hi) / 2


def delta(f: float, k: float, sigma: float, t: float, right: str) -> float:
    s = sigma * math.sqrt(t)
    c = _n(math.log(f / k) / s + s / 2)
    return c if right == "C" else c - 1


def expiry_point(px: dict, spot: float, days: int) -> Optional[dict]:
    """px: {(right, strike): price} of one expiry -> its at-the-money and 25-delta volatilities."""
    both = sorted((k for r, k in px if r == "C" and ("P", k) in px), key=lambda k: abs(k - spot))
    if not both or days <= 0:
        return None
    fwd = statistics.median(k + px[("C", k)] - px[("P", k)] for k in both[:5])
    atm = min(both, key=lambda k: abs(k - fwd))
    if abs(fwd / spot - 1) > 0.05 or abs(atm / fwd - 1) > 0.05:
        return None
    t = days / 365.0
    ivs = [implied(px[(r, atm)], fwd, atm, t, r) for r in ("C", "P")]
    if None in ivs:
        return None
    wing = {}
    for r in ("C", "P"):
        best = None
        for (right, k), p in px.items():
            if right != r or (k <= fwd if r == "C" else k >= fwd):
                continue
            iv = implied(p, fwd, k, t, r)
            gap = abs(abs(delta(fwd, k, iv, t, r)) - 0.25) if iv else 1.0
            if gap <= 0.08 and (best is None or gap < best[0]):
                best = (gap, iv)
        wing[r] = best[1] if best else None
    return {"days": days, "atm_iv": sum(ivs) / 2, "atm_strike": atm, "forward": fwd, "call25_iv": wing["C"], "put25_iv": wing["P"],
            "atm_spread": None, "n": len(px)}


def day_row(day: dt.date, prices: dict[str, float], closes: list[tuple[dt.date, float]]) -> Optional[dict]:
    """One row in the collector's format, or None when the day cannot be measured."""
    known = [c for d, c in closes if d <= day]
    spot = dict(closes).get(day)
    if not spot:
        return None
    by: dict[dt.date, dict] = {}
    for sym, p in prices.items():
        x = parse_symbol(sym)
        if x and p > 0:
            by.setdefault(x[0], {})[(x[1], x[2])] = p
    points = []
    for e in sorted(by):
        pt = expiry_point(by[e], spot, (e - day).days)
        if pt:
            points.append({"expiry": e.isoformat(), **pt})
    if not any(p["days"] <= 30 for p in points) or not any(p["days"] >= 30 for p in points):
        return None
    iv30, rv20, rv30 = interp_iv(points), realised_vol(known, 20), realised_vol(known, 30)
    prem = iv30 - rv20 if rv20 is not None else None
    return {"date": day.isoformat(), "source": "alpaca_trades", "spot": spot, "iv30_atm": iv30, "iv30_cboe": None,
            "put25_iv30": interp_iv(points, 30, "put25_iv"), "call25_iv30": interp_iv(points, 30, "call25_iv"),
            "rv20": rv20, "rv30": rv30, "iv_minus_rv20": prem, "gate_open": prem >= GATE if prem is not None else None,
            "expiries": points[:8], "n_options": sum(p["n"] for p in points)}


def accept(cboe: list[dict], alpaca: list[dict]) -> dict:
    """The registered join rule: on days both sources have, 15 or more of
    them, a mean difference within 1.0 volatility point and 90% of days
    within 2.0 points."""
    a = {r["date"]: r["iv30_atm"] for r in alpaca if r.get("iv30_atm")}
    ds = [a[r["date"]] - r["iv30_atm"] for r in cboe if r.get("source") != "alpaca_trades" and r.get("iv30_atm") and r["date"] in a]
    if len(ds) < MIN_OVERLAP:
        return {"ok": False, "n": len(ds), "why": f"{len(ds)} shared days, {MIN_OVERLAP} needed"}
    mean, share = statistics.fmean(ds), sum(abs(d) <= MAX_DAY_DIFF for d in ds) / len(ds)
    return {"ok": abs(mean) <= MAX_MEAN_DIFF and share >= MIN_SHARE, "n": len(ds), "mean": mean, "share": share,
            "why": f"{len(ds)} shared days, mean difference {mean * 100:+.2f} points (limit 1.0), {share:.0%} of days within 2.0 points (90% needed)"}


# ------------------------------------------------------------------- files

def paths(state: Path) -> dict[str, Path]:
    d = Path(state) / "options"
    return {"rows": d / "ibit.jsonl", "alpaca": d / "ibit_alpaca.jsonl", "closes": d / "ibit_closes.jsonl", "join": d / "ibit_join.json"}


def write_sorted(path: Path, rows: list[dict]) -> None:
    """Whole file, oldest first, replaced in one step so a reader never sees half of it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text("".join(json.dumps(r, default=str) + "\n" for r in sorted(rows, key=lambda r: r["date"])))
    tmp.replace(path)


def add_missing(path: Path, rows: list[dict]) -> int:
    """Add rows for days the file does not have; a day on file is never changed."""
    have = read_jsonl(path)
    seen = {r["date"] for r in have}
    new = [r for r in rows if r["date"] not in seen]
    if new:
        write_sorted(path, have + new)
    return len(new)


# ------------------------------------------------------------------- fetch

class IbitAlpaca:
    def __init__(self, state: Path, client, key: Optional[str] = None, secret: Optional[str] = None, now=None, sleep=asyncio.sleep):
        self.p = paths(state)
        self.c = client
        self.key = os.environ.get(KEY_ENV, "") if key is None else key
        self.secret = os.environ.get(SECRET_ENV, "") if secret is None else secret
        self.now = now or (lambda: dt.datetime.now(dt.timezone.utc))
        self.sleep = sleep

    @property
    def has_key(self) -> bool:
        return bool(self.key and self.secret)

    async def get(self, url: str, params: dict) -> dict | list:
        for attempt in range(7):
            r = await self.c.get(url, params=params, headers={"APCA-API-KEY-ID": self.key, "APCA-API-SECRET-KEY": self.secret})
            if r.status_code != 429:
                break
            await self.sleep(20)
        if r.status_code >= 400:
            raise RuntimeError(f"{url.split('/', 3)[-1]} -> {r.status_code}: {r.text[:160]}")
        await self.sleep(0.35)                              # under the free plan's 200 requests a minute
        return r.json()

    async def pages(self, url: str, params: dict):
        params = dict(params)
        while True:
            d = await self.get(url, params)
            yield d
            if not d.get("next_page_token"):
                return
            params["page_token"] = d["next_page_token"]

    async def sessions(self) -> list[tuple[dt.date, dt.datetime]]:
        """(day, close) of every finished session since FIRST_DAY whose last bars the free plan can serve."""
        now = self.now()
        cal = await self.get(f"{TRADE}/v2/calendar", {"start": FIRST_DAY.isoformat(), "end": now.astimezone(ET).date().isoformat()})
        out = []
        for r in cal:
            day = dt.date.fromisoformat(r["date"])
            close = dt.datetime.combine(day, dt.time.fromisoformat(r["close"]), ET)
            if day >= FIRST_DAY and now >= close + dt.timedelta(minutes=16):
                out.append((day, close))
        return out

    async def contracts(self, first: dt.date, last: dt.date) -> list[tuple[str, dt.date, float]]:
        out = {}
        for status in ("active", "inactive"):               # expired contracts are listed as inactive
            async for d in self.pages(f"{TRADE}/v2/options/contracts", {
                    "underlying_symbols": "IBIT", "status": status, "limit": 10000,
                    "expiration_date_gte": (first + dt.timedelta(days=MIN_DTE)).isoformat(),
                    "expiration_date_lte": (last + dt.timedelta(days=MAX_DTE)).isoformat()}):
                for c in d.get("option_contracts") or []:
                    x = parse_symbol(c["symbol"])
                    if x:                                   # a non-standard (adjusted) root does not parse and is left out
                        out[c["symbol"]] = (c["symbol"], x[0], x[2])
        return list(out.values())

    @staticmethod
    def pick(contracts: list, day: dt.date, spot: float) -> list[str]:
        """The two listed expiries each side of 30 days, strikes within 25% of the close."""
        live = [c for c in contracts if MIN_DTE <= (c[1] - day).days <= MAX_DTE and abs(c[2] / spot - 1) <= STRIKE_BAND]
        exps = sorted({c[1] for c in live})
        near = [e for e in exps if (e - day).days <= 30][-2:] + [e for e in exps if (e - day).days > 30][:2]
        return sorted(c[0] for c in live if c[1] in near)

    async def window_prices(self, symbols: list[str], close: dt.datetime) -> dict[str, float]:
        start = close - WINDOW
        iso = lambda t: t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")      # noqa: E731
        out = {}
        for i in range(0, len(symbols), 100):
            async for d in self.pages(f"{DATA}/v1beta1/options/bars", {
                    "symbols": ",".join(symbols[i:i + 100]), "timeframe": "30Min", "start": iso(start),
                    "end": iso(close - dt.timedelta(seconds=1)), "limit": 10000}):
                for sym, bars in (d.get("bars") or {}).items():
                    for b in bars:
                        if dt.datetime.fromisoformat(b["t"].replace("Z", "+00:00")) == start:
                            out[sym] = float(b.get("vw") or b["c"])
        return out

    async def fill_closes(self, days: list[dt.date]) -> list[tuple[dt.date, float]]:
        """IBIT's closes with every missing session added from Nasdaq, or realised volatility would jump across a gap."""
        have = {r["date"] for r in read_jsonl(self.p["closes"])}
        if any(d.isoformat() not in have for d in days):
            from .vrp_collect import NASDAQ_URL, UA, parse_nasdaq_closes
            r = await self.c.get(NASDAQ_URL.format(symbol="IBIT", start=(FIRST_DAY - dt.timedelta(days=90)).isoformat(),
                                                   end=self.now().astimezone(ET).date().isoformat()), headers=UA)
            if r.status_code >= 400:
                raise RuntimeError(f"nasdaq closes -> {r.status_code}")
            add_missing(self.p["closes"], [{"date": d.isoformat(), "close": c} for d, c in parse_nasdaq_closes(r.json())
                                           if d <= days[-1]])
        return sorted((dt.date.fromisoformat(r["date"]), float(r["close"])) for r in read_jsonl(self.p["closes"]))

    async def update(self) -> dict:
        """Measure every session not yet on file, then join the rows if the registered rule accepts the source."""
        if not self.has_key:
            raise RuntimeError("no data key: ./desk.sh datakey")
        sess = await self.sessions()
        have = {r["date"] for r in read_jsonl(self.p["alpaca"])}
        todo = [(d, c) for d, c in sess if d.isoformat() not in have]
        out = {"sessions": len(sess), "added": 0, "unmeasured": []}
        if todo:
            closes = await self.fill_closes([d for d, _ in sess])
            px = dict(closes)
            listed = await self.contracts(todo[0][0], todo[-1][0])
            rows = []
            for day, close in todo:
                row = None
                if px.get(day):
                    row = day_row(day, await self.window_prices(self.pick(listed, day, px[day]), close), closes)
                rows += [row] if row else []
                out["unmeasured"] += [] if row else [day.isoformat()]
            out["added"] = add_missing(self.p["alpaca"], rows)
        out.update(self.join())
        return out

    def join(self) -> dict:
        """Decided once, on the first comparison with enough shared days, and kept."""
        mine, theirs = read_jsonl(self.p["alpaca"]), read_jsonl(self.p["rows"])
        if self.p["join"].exists():
            verdict = json.loads(self.p["join"].read_text())
        else:
            verdict = accept(theirs, mine)
            if verdict["n"] >= MIN_OVERLAP:
                self.p["join"].write_text(json.dumps(verdict | {"decided": self.now().isoformat()}))
        joined = add_missing(self.p["rows"], mine) if verdict["ok"] else 0
        return {"accepted": verdict["ok"], "why": verdict["why"], "joined": joined}


# ------------------------------------------------------------------- stale data

def stale(state: Path, now: Optional[dt.datetime] = None) -> list[str]:
    """Daily collections that have stopped: IBIT rows more than two trading
    days behind, the every-day series more than two days behind. A file
    that was never started is not reported."""
    from .tournament import NYSE_CLOSED
    today = (now or dt.datetime.now(dt.timezone.utc)).astimezone(ET).date()
    d = Path(state)
    out = []
    for name, path, trading in (("IBIT options", d / "options" / "ibit.jsonl", True), ("BTC implied volatility", d / "options" / "dvol_btc.jsonl", False),
                                ("BTC daily closes", d / "options" / "btc_daily.jsonl", False)):
        rows = read_jsonl(path)
        if not rows:
            continue
        last = dt.date.fromisoformat(max(r["date"] for r in rows))
        gap = [last + dt.timedelta(days=i) for i in range(1, (today - last).days)]         # full days since, today not counted
        if trading:
            gap = [x for x in gap if x.weekday() < 5 and x.isoformat() not in NYSE_CLOSED]
        if len(gap) > 2:
            out.append(f"{name}: nothing since {last} ({len(gap)} {'trading ' if trading else ''}days missing)")
    return out


def status(state: Path) -> str:
    p = paths(state)
    rows, mine = read_jsonl(p["rows"]), read_jsonl(p["alpaca"])
    o = [f"IBIT rows used by the test: {len(rows)}" + (f", {rows[0]['date']} .. {rows[-1]['date']}, "
         f"{sum(r.get('source') == 'alpaca_trades' for r in rows)} from Alpaca" if rows else ""),
         f"Alpaca rows measured: {len(mine)}" + (f", {mine[0]['date']} .. {mine[-1]['date']}" if mine else "")]
    v = json.loads(p["join"].read_text()) if p["join"].exists() else accept(rows, mine)
    o.append(f"agreement with Cboe: {'ACCEPTED' if v['ok'] else 'not accepted'} ({v['why']})")
    o += [f"STOPPED: {s}" for s in stale(state)]
    return "\n".join(o)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--state", type=Path, default=Path("state"))
    ap.add_argument("--status", action="store_true")
    a = ap.parse_args(argv)
    if not a.status:
        import httpx

        async def go():
            async with httpx.AsyncClient(timeout=60, follow_redirects=True) as c:
                return await IbitAlpaca(a.state, c).update()
        try:
            r = asyncio.run(go())
        except Exception as exc:                            # noqa: BLE001 - the reason goes to the operator
            print(f"stopped: {exc}")
            return 1
        print(f"{r['sessions']} sessions, {r['added']} newly measured, {r['joined']} joined to the test's file"
              + (f"; could not measure {', '.join(r['unmeasured'])}" if r["unmeasured"] else ""))
    print(status(a.state))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
