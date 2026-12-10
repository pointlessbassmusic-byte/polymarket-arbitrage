"""Kalshi perpetuals market data (no key needed).

Daily candles, mids and funding for the bot, seeded with cached
Hyperliquid history for the tercile fit (Kalshi's perps only trade
since June 2026). Prices are per CONTRACT on Kalshi and divided by the
contract's units so the bot sees the same per-coin price units it was
validated on. Funding is exchanged every 8 hours; the bot accrues hourly,
so the current estimate is returned as an hourly-equivalent rate.
"""
from __future__ import annotations

import logging
import pickle
import time
from pathlib import Path
from typing import Optional

import httpx

from ..execution.kalshi_perps import BASE, CONTRACTS
from .geckoterminal import Candle

logger = logging.getLogger(__name__)

DAY = 86400
FUNDING_PERIOD_H = 8.0

# A mid is only a price when both sides of the book are there and close
# together. On 2026-10-29 from about 07:00 to 09:00 UTC the DOGE perp had
# no ask; the listing's fallback number put the mid near 4.6e12 dollars,
# the paper short was "stopped out" at it and booked a loss of 5.5e15. The
# same mid drives the real book's stops and its close orders.
MAX_SPREAD = 0.02        # DOGE and SHIB trade 5-10 bp wide; 2% is a broken book
MAX_JUMP = 0.25          # a mid this far from the last accepted one ...
CONFIRM = 3              # ... is used only after this many readings in a row agree


def book_mid(m: dict) -> Optional[float]:
    """Contract mid from a /margin/markets row, or None when the book is
    one-sided, crossed or too wide to be a price. Never the 'price' field."""
    try:
        bid, ask = float(m.get("bid") or 0), float(m.get("ask") or 0)
    except (TypeError, ValueError):
        return None
    if bid <= 0 or ask <= 0 or ask < bid:
        return None
    mid = (bid + ask) / 2
    return mid if (ask - bid) / mid <= MAX_SPREAD else None


class KalshiMarketData:
    def __init__(self, history_seed: Optional[Path] = None,
                 client: Optional[httpx.AsyncClient] = None, base_url: str = BASE):
        self._c = client or httpx.AsyncClient(timeout=25)
        self._owns = client is None
        self.base = base_url.rstrip("/")
        self._seed: dict[str, list[Candle]] = {}
        self.seed_loaded = False
        if history_seed:
            if Path(history_seed).exists():
                pools = pickle.loads(Path(history_seed).read_bytes())
                for _, (meta, cs) in pools.items():
                    if meta.symbol in CONTRACTS:
                        self._seed[meta.symbol] = list(cs)
                self.seed_loaded = bool(self._seed)
            if not self.seed_loaded:
                logger.warning("history seed %s missing or empty: terciles would be fit on Kalshi's "
                               "own candles only (since June 2026). Build it: python -m "
                               "cryptobot.data.coinbase_futures --seed %s", history_seed, history_seed)
        self._markets: tuple[float, dict] = (0.0, {})
        self._last_mid: dict[str, float] = {}
        self._pending: dict[str, tuple[float, int]] = {}

    async def close(self) -> None:
        if self._owns:
            await self._c.aclose()

    async def _get(self, path: str, params: Optional[dict] = None) -> dict:
        r = await self._c.get(self.base + path, params=params)
        r.raise_for_status()
        return r.json()

    async def markets(self, max_age_s: float = 10.0) -> dict:
        ts, cached = self._markets
        if cached and time.time() - ts < max_age_s:
            return cached
        d = await self._get("/margin/markets", {"limit": 200})
        by = {m["ticker"]: m for m in d.get("markets", [])}
        self._markets = (time.time(), by)
        return by

    async def universe(self) -> list[str]:
        by = await self.markets()
        return [coin for coin, c in CONTRACTS.items()
                if (by.get(c.ticker) or {}).get("status") == "active"]

    async def candles(self, coin: str, interval: str = "1d", **_) -> list[Candle]:
        c = CONTRACTS[coin]
        end = int(time.time())
        d = await self._get(f"/margin/markets/{c.ticker}/candlesticks",
                            {"start_ts": end - 400 * DAY, "end_ts": end, "period_interval": 1440})
        out: list[Candle] = []
        u = c.units_per_contract
        for row in d.get("candlesticks", []):
            p = row.get("price") or {}
            close = float(p.get("close") or 0) / u
            if close <= 0:
                continue
            end_ts = float(row.get("end_period_ts") or 0)
            out.append(Candle(ts=end_ts - DAY, open=float(p.get("open") or 0) / u,
                              high=float(p.get("high") or 0) / u, low=float(p.get("low") or 0) / u,
                              close=close,
                              volume_usd=float(row.get("volume_notional_value_dollars") or 0)))
        out.sort(key=lambda x: x.ts)
        first = out[0].ts if out else float("inf")
        return [x for x in self._seed.get(coin, []) if x.ts < first] + out

    async def all_mids(self) -> dict[str, float]:
        by = await self.markets()
        out = {}
        for coin, c in CONTRACTS.items():
            m = by.get(c.ticker)
            if not m or m.get("status") != "active":
                continue
            px = book_mid(m)
            if px is None:
                logger.warning("%s: no usable book (bid %s, ask %s); no mid this round",
                               coin, m.get("bid"), m.get("ask"))
                continue
            px /= c.units_per_contract
            if self._accept(coin, px):
                out[coin] = px
        return out

    def _accept(self, coin: str, px: float) -> bool:
        """A jump of more than MAX_JUMP from the last accepted mid counts
        only once CONFIRM readings in a row agree on the new level."""
        last = self._last_mid.get(coin)
        if last is None or abs(px / last - 1) <= MAX_JUMP:
            self._last_mid[coin] = px
            self._pending.pop(coin, None)
            return True
        prev = self._pending.get(coin)
        n = prev[1] + 1 if prev and abs(px / prev[0] - 1) <= MAX_SPREAD * 2 else 1
        self._pending[coin] = (px, n)
        if n >= CONFIRM:
            logger.warning("%s: mid moved %.0f%% and held for %d readings; accepted", coin, 100 * (px / last - 1), n)
            self._last_mid[coin] = px
            self._pending.pop(coin, None)
            return True
        logger.warning("%s: mid %.6g is %.0f%% from the last %.6g; held back (%d of %d)",
                       coin, px, 100 * (px / last - 1), last, n, CONFIRM)
        return False

    async def funding_rates(self) -> dict[str, float]:
        """Hourly-equivalent funding per coin (positive = longs pay)."""
        out = {}
        for coin, c in CONTRACTS.items():
            try:
                d = await self._get("/margin/funding_rates/estimate", {"ticker": c.ticker})
            except Exception as exc:                   # inactive market, or not listed yet
                logger.debug("funding estimate for %s unavailable: %s", coin, exc)
                continue
            try:
                out[coin] = float(d.get("funding_rate") or 0.0) / FUNDING_PERIOD_H
            except (TypeError, ValueError):
                continue
        return out

    async def funding_history(self, coin: str, limit: int = 500) -> list[tuple[float, float]]:
        """(ts, rate per 8h period) oldest first."""
        c = CONTRACTS[coin]
        d = await self._get("/margin/funding_rates/historical", {"ticker": c.ticker, "limit": limit})
        rows = []
        import datetime as dt
        for r in d.get("funding_rates", []):
            try:
                ts = dt.datetime.fromisoformat(r["funding_time"].replace("Z", "+00:00")).timestamp()
                rows.append((ts, float(r.get("funding_rate") or 0.0)))
            except (KeyError, ValueError, TypeError):
                continue
        return sorted(rows)

    async def margin_rates(self) -> dict[str, float]:
        """No intraday/overnight switch on Kalshi; nothing to cap by."""
        return {}
