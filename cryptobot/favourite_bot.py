"""Kalshi daily BTC favourite: shadow log now, a small real pilot only
after `kalshi-btc-daily-favourite-oos` reads CANDIDATE.

The registered rule (cryptobot.binary_horizons_study, daily class): on
KXBTCD contracts open about 25 hours (the 17:00 ET settlement), when 25%
of the contract's life is left, take every strike whose two-sided quote
has a spread of at most 5 cents and whose favourite side has a mid of
0.85-0.97, and buy that side at its ask, paying Kalshi's quadratic fee.

This bot does that live, every day, in one of two modes:

  shadow  (default) no orders. Logs each qualifying strike with the live
          ask, the spread and the size displayed at the ask, then the
          settlement, so the pilot's sizing is known before any money
          moves. Shadow rows are not part of the registered read.
  pilot   real immediate-or-cancel buys at the ask, equal dollars per
          strike, at most `daily_usd` a day. Refused unless ALL of:
          favourite.live true, CRYPTOBOT_ARM_LIVE=yes, the Kalshi key,
          the registry verdict of kalshi-btc-daily-favourite-oos is
          alive or adopted, the pilot's realised loss is under
          `max_loss_usd`, and fewer than `max_days` pilot days have
          settled. Any one missing -> shadow, with the reason logged.

    python -m cryptobot.favourite_bot --state state --report
    python -m cryptobot.favourite_bot --state state --check     # key, balance, what it would buy now (no order)

Files: state/favourite/decisions.jsonl (one row per strike per day:
mode, side, ask, spread, displayed size, contracts, fill) and
state/favourite/settled.jsonl (result and net per $ for each row).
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
import time
import uuid
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

import httpx

logger = logging.getLogger(__name__)

HYP_ID = "kalshi-btc-daily-favourite-oos"
SERIES = "KXBTCD"
TRADE_BASE = "https://api.elections.kalshi.com/trade-api/v2"
FRACTION = 0.25                      # of the contract's life left at the decision
FAV_LO, FAV_HI = 0.85, 0.97
MAX_SPREAD = 0.05
DAILY_SPAN = (20 * 3600, 30 * 3600)  # the daily class: open about 25 hours
FEE_RATE = 0.07
REGISTRY = Path(__file__).parent / "hypotheses.yaml"


@dataclass
class FavConfig:
    live: bool = False
    daily_usd: float = 25.0
    max_loss_usd: float = 100.0
    max_days: int = 30
    window_s: int = 900              # act within 15 minutes after the decision time
    poll_s: int = 60
    base_url: str = TRADE_BASE
    key_id_env: str = "CRYPTOBOT_KALSHI_KEY_ID"
    key_pem_env: str = "CRYPTOBOT_KALSHI_KEY_PEM"

    @classmethod
    def from_dict(cls, d: Optional[dict]) -> "FavConfig":
        d = d or {}
        return cls(**{k: d[k] for k in cls.__dataclass_fields__ if k in d})


def _f(v) -> Optional[float]:
    try:
        return float(v) if v not in (None, "") else None
    except (TypeError, ValueError):
        return None


def _ts(iso: str) -> float:
    return dt.datetime.fromisoformat(str(iso).replace("Z", "+00:00")).timestamp()


def fee_per_contract(p: float) -> float:
    """The study's fee (0.07 p (1 - p) a contract). Kalshi rounds the
    order's total up to the cent; the pilot records the fee it was charged."""
    return FEE_RATE * p * (1.0 - p)


def order_fee(p: float, n: int) -> float:
    return math.ceil(FEE_RATE * n * p * (1.0 - p) * 100 - 1e-9) / 100


def yes_quote(m: dict) -> Optional[tuple[float, float]]:
    """(yes_bid, yes_ask) in dollars from a /markets row, or None."""
    bid = _f(m.get("yes_bid_dollars"))
    ask = _f(m.get("yes_ask_dollars"))
    if bid is None and m.get("yes_bid") is not None:
        bid = _f(m.get("yes_bid")) / 100
    if ask is None and m.get("yes_ask") is not None:
        ask = _f(m.get("yes_ask")) / 100
    if bid is None or ask is None:
        return None
    return bid, ask


def favourite(bid: float, ask: float) -> Optional[tuple[str, float, float]]:
    """(side, price paid, mid of that side) under the registered rule."""
    if bid <= 0 or ask >= 1 or ask < bid or ask - bid > MAX_SPREAD + 1e-9:
        return None
    mid = (bid + ask) / 2
    if FAV_LO <= mid <= FAV_HI:
        return "yes", round(ask, 4), mid
    if FAV_LO <= 1 - mid <= FAV_HI:
        return "no", round(1 - bid, 4), 1 - mid
    return None


def decision_ts(m: dict) -> Optional[float]:
    try:
        o, c = _ts(m["open_time"]), _ts(m["close_time"])
    except (KeyError, ValueError):
        return None
    span = c - o
    if not (DAILY_SPAN[0] <= span < DAILY_SPAN[1]):
        return None
    return c - FRACTION * span


def pick(markets: list[dict], now: float, window_s: float) -> list[dict]:
    """Strikes due for a decision now: daily class, inside the window
    after their decision time, favourite under the rule."""
    out = []
    for m in markets:
        d = decision_ts(m)
        if d is None or not (d <= now < d + window_s):
            continue
        q = yes_quote(m)
        if q is None:
            continue
        fav = favourite(*q)
        if fav is None:
            continue
        side, price, mid = fav
        out.append({"ticker": m["ticker"], "event": m.get("event_ticker") or m["ticker"].rsplit("-", 1)[0],
                    "close_ts": _ts(m["close_time"]), "decision_ts": d, "side": side, "ask": price,
                    "side_mid": round(mid, 4), "spread": round(q[1] - q[0], 4)})
    return out


def plan(cands: list[dict], budget: float) -> list[int]:
    """Contracts per strike: equal dollars, whole contracts, never over budget."""
    if not cands:
        return []
    per = budget / len(cands)
    return [int(per // (c["ask"] + fee_per_contract(c["ask"]))) for c in cands]


def ask_depth(book: dict, side: str) -> Optional[float]:
    """Contracts displayed at the best ask of `side`. Kalshi's book lists
    bids only; the YES ask is the best NO bid and vice versa."""
    ob = book.get("orderbook") or book
    other = "no" if side == "yes" else "yes"
    levels = ob.get(f"{other}_dollars") or ob.get(other) or []
    best, qty = None, None
    for lv in levels:
        try:
            px, q = float(lv[0]), float(lv[1])
        except (TypeError, ValueError, IndexError):
            continue
        px = px / 100 if px > 1 else px
        if best is None or px > best:
            best, qty = px, q
    return qty


def registry_verdict(path: Path = REGISTRY, hyp: str = HYP_ID) -> Optional[str]:
    import yaml
    try:
        rows = yaml.safe_load(path.read_text()) or []
    except (OSError, ValueError):
        return None
    for r in rows:
        if isinstance(r, dict) and r.get("id") == hyp:
            return str(r.get("verdict"))
    return None


def read_jsonl(p: Path) -> list[dict]:
    if not p.exists():
        return []
    out = []
    for line in p.open():
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


class FavouriteBot:
    def __init__(self, state: Path, cfg: Optional[FavConfig] = None, client: Optional[httpx.AsyncClient] = None,
                 env: Optional[dict] = None, now=None, registry: Path = REGISTRY):
        self.cfg = cfg or FavConfig()
        self.dir = Path(state) / "favourite"
        self.dir.mkdir(parents=True, exist_ok=True)
        self._c = client or httpx.AsyncClient(timeout=20.0)
        self._owns = client is None
        self.env = env if env is not None else dict(os.environ)
        self.now = now or time.time
        self.registry = registry
        self._key_id = self.env.get(self.cfg.key_id_env, "")
        self._pem = self.env.get(self.cfg.key_pem_env, "").replace("\\n", "\n")

    async def close(self) -> None:
        if self._owns:
            await self._c.aclose()

    # -- io --------------------------------------------------------------------

    def _append(self, name: str, row: dict) -> None:
        with (self.dir / name).open("a") as f:
            f.write(json.dumps(row) + "\n")

    async def _get(self, path: str, params: Optional[dict] = None, auth: bool = False) -> dict:
        return await self._request("GET", path, params=params, auth=auth)

    async def _request(self, method: str, path: str, *, params=None, json_body=None, auth: bool = True) -> dict:
        from urllib.parse import urlparse
        base = self.cfg.base_url.rstrip("/")
        headers = {}
        if auth:
            from .execution.kalshi_perps import presign_text, sign
            ts = int(time.time() * 1000)
            headers = {"KALSHI-ACCESS-KEY": self._key_id, "KALSHI-ACCESS-TIMESTAMP": str(ts),
                       "KALSHI-ACCESS-SIGNATURE": sign(self._pem, presign_text(ts, method, urlparse(base).path + path)),
                       "Content-Type": "application/json"}
        for attempt in range(4):
            r = await self._c.request(method, base + path, params=params, json=json_body, headers=headers)
            if r.status_code == 429 and attempt < 3:
                await asyncio.sleep(2 ** attempt)
                continue
            if r.status_code >= 400:
                raise RuntimeError(f"kalshi {method} {path} -> {r.status_code}: {r.text[:300]}")
            return r.json() if r.content else {}
        return {}

    async def open_markets(self) -> list[dict]:
        out, cursor = [], None
        for _ in range(20):
            params = {"series_ticker": SERIES, "status": "open", "limit": 1000}
            if cursor:
                params["cursor"] = cursor
            d = await self._get("/markets", params)
            out += d.get("markets") or []
            cursor = d.get("cursor")
            if not cursor:
                break
        return out

    # -- gates -----------------------------------------------------------------

    def realised(self) -> tuple[float, int]:
        """Pilot P&L in dollars and settled pilot days."""
        rows = [r for r in read_jsonl(self.dir / "settled.jsonl") if r.get("mode") == "pilot" and r.get("filled")]
        return sum(r.get("pnl_usd", 0.0) for r in rows), len({r["event"] for r in rows})

    def live_gate(self) -> tuple[bool, str]:
        if not self.cfg.live:
            return False, "favourite.live is false"
        if self.env.get("CRYPTOBOT_ARM_LIVE", "").lower() != "yes":
            return False, "CRYPTOBOT_ARM_LIVE is not yes"
        if not (self._key_id and self._pem):
            return False, "no Kalshi key"
        v = registry_verdict(self.registry)
        if v not in ("alive", "adopted"):
            return False, f"registry verdict of {HYP_ID} is {v}, not alive/adopted"
        pnl, days = self.realised()
        if pnl <= -abs(self.cfg.max_loss_usd):
            return False, f"pilot loss ${-pnl:.2f} reached the ${self.cfg.max_loss_usd:.0f} limit"
        if days >= self.cfg.max_days:
            return False, f"pilot finished ({days} settled days)"
        return True, "pilot"

    # -- the day's decision -----------------------------------------------------

    def decided(self) -> set[str]:
        return {r["ticker"] for r in read_jsonl(self.dir / "decisions.jsonl")}

    async def step(self) -> int:
        now = self.now()
        done = self.decided()
        cands = [c for c in pick(await self.open_markets(), now, self.cfg.window_s) if c["ticker"] not in done]
        if not cands:
            return 0
        ok, why = self.live_gate()
        mode = "pilot" if ok else "shadow"
        sizes = plan(cands, self.cfg.daily_usd)
        for c, n in zip(cands, sizes):
            try:
                depth = ask_depth(await self._get(f"/markets/{c['ticker']}/orderbook"), c["side"])
            except Exception as e:      # noqa: BLE001 - depth is informational
                logger.debug("orderbook %s: %s", c["ticker"], e)
                depth = None
            row = c | {"ts": now, "mode": mode, "why": why, "contracts": n, "depth_at_ask": depth}
            if mode == "pilot" and n > 0:
                row |= await self._buy(c, n)
            self._append("decisions.jsonl", row)
        logger.info("favourite: %d strikes at the decision (%s: %s)", len(cands), mode, why)
        return len(cands)

    async def _buy(self, c: dict, n: int) -> dict:
        cents = int(round(c["ask"] * 100))
        body = {"ticker": c["ticker"], "client_order_id": str(uuid.uuid4()), "action": "buy", "side": c["side"],
                "count": n, "type": "limit", f"{c['side']}_price": cents, "time_in_force": "immediate_or_cancel"}
        try:
            d = await self._request("POST", "/portfolio/orders", json_body=body)
        except Exception as e:          # noqa: BLE001 - logged on the row, never retried blind
            return {"filled": 0, "error": str(e)[:200]}
        o = d.get("order") or d
        oid = o.get("order_id")
        filled, cost, fees = 0.0, 0.0, 0.0
        try:
            fl = (await self._request("GET", "/portfolio/fills", params={"order_id": oid})).get("fills") or []
        except Exception as e:          # noqa: BLE001
            logger.warning("fills for %s: %s", oid, e)
            fl = []
        for x in fl:
            k = _f(x.get("count_fp")) or _f(x.get("count")) or 0.0
            px = _f(x.get(f"{c['side']}_price_dollars"))
            if px is None:
                px = (_f(x.get(f"{c['side']}_price")) or 0.0) / 100
            filled += k
            cost += k * px
            fees += _f(x.get("fee_cost")) or 0.0
        if not fl:
            filled = _f(o.get("fill_count_fp")) or _f(o.get("fill_count")) or _f(o.get("taker_fill_count")) or 0.0
            cost = filled * c["ask"]
        return {"order_id": oid, "filled": filled, "fill_px": round(cost / filled, 4) if filled else None,
                "fee_usd": round(fees, 4) if fees else (order_fee(c["ask"], int(filled)) if filled else 0.0)}

    # -- settlement -------------------------------------------------------------

    async def settle(self) -> int:
        now = self.now()
        have = {r["ticker"] for r in read_jsonl(self.dir / "settled.jsonl")}
        n = 0
        for r in read_jsonl(self.dir / "decisions.jsonl"):
            if r["ticker"] in have or r["close_ts"] > now - 300:
                continue
            m = (await self._get(f"/markets/{r['ticker']}")).get("market") or {}
            res = m.get("result")
            if res not in ("yes", "no"):
                continue
            win = 1.0 if res == r["side"] else 0.0
            out = {"ticker": r["ticker"], "event": r["event"], "mode": r["mode"], "side": r["side"], "result": res,
                   "ask": r["ask"], "net_at_ask": (win - r["ask"] - fee_per_contract(r["ask"])) / r["ask"],
                   "close_ts": r["close_ts"], "filled": r.get("filled", 0)}
            if r.get("filled"):
                k, px = r["filled"], r["fill_px"]
                out["pnl_usd"] = k * (win - px) - (r.get("fee_usd") or 0.0)
                out["net_per_usd"] = out["pnl_usd"] / (k * px)
            self._append("settled.jsonl", out)
            have.add(r["ticker"])
            n += 1
        return n

    async def run_forever(self) -> None:
        logger.info("favourite bot on: %s (%s)", *reversed(self.live_gate()))
        while True:
            try:
                await self.step()
                await self.settle()
            except Exception as e:      # noqa: BLE001 - a bad poll never stops the desk
                logger.warning("favourite bot: %s", e)
            await asyncio.sleep(self.cfg.poll_s)

    async def check(self) -> list[str]:
        o = []
        ok, why = self.live_gate()
        o.append(f"mode now: {'PILOT (real orders)' if ok else 'shadow'} ({why})")
        if self._key_id and self._pem:
            try:
                b = await self._request("GET", "/portfolio/balance")
                bal = _f(b.get("balance_dollars"))
                bal = bal if bal is not None else (_f(b.get("balance")) or 0.0) / 100
                o.append(f"[ok] Kalshi key signs on {self.cfg.base_url}; event-contract balance ${bal:,.2f}")
            except Exception as e:      # noqa: BLE001
                o.append(f"[!!] Kalshi key on {self.cfg.base_url}: {str(e)[:160]}")
        else:
            o.append("[--] no Kalshi key in the environment")
        ms = await self.open_markets()
        daily = [m for m in ms if decision_ts(m) is not None]
        o.append(f"open {SERIES} markets {len(ms)}, daily class {len(daily)}")
        if daily:
            d = min(decision_ts(m) for m in daily)
            o.append(f"next decision {dt.datetime.fromtimestamp(d, dt.timezone.utc):%Y-%m-%d %H:%M} UTC")
            now_c = pick(daily, d, 1)
            o.append(f"at the current quotes {len(now_c)} strikes would qualify"
                     + (": " + ", ".join(f"{c['ticker']} {c['side']} @{c['ask']:.2f}" for c in now_c[:6]) if now_c else ""))
        return o


# ------------------------------------------------------------------ report

def _cluster_t(rows: list[dict], key: str) -> Optional[float]:
    by = defaultdict(list)
    for r in rows:
        by[r["event"]].append(r[key])
    means = [statistics.fmean(v) for v in by.values()]
    if len(means) < 3:
        return None
    sd = statistics.stdev(means)
    return statistics.fmean(means) / (sd / math.sqrt(len(means))) if sd > 0 else None


def report(state: Path) -> dict:
    d = Path(state) / "favourite"
    dec, st = read_jsonl(d / "decisions.jsonl"), read_jsonl(d / "settled.jsonl")
    out = {"decisions": len(dec), "settled": len(st)}
    for mode in ("shadow", "pilot"):
        rows = [r for r in st if r["mode"] == mode]
        if not rows:
            continue
        o = {"n": len(rows), "days": len({r["event"] for r in rows}),
             "net_at_ask": statistics.fmean(r["net_at_ask"] for r in rows),
             "hit": statistics.fmean(1.0 if r["result"] == r["side"] else 0.0 for r in rows),
             "t": _cluster_t(rows, "net_at_ask")}
        real = [r for r in rows if r.get("filled")]
        if real:
            o["pnl_usd"] = sum(r["pnl_usd"] for r in real)
            o["net_per_usd"] = sum(r["pnl_usd"] for r in real) / sum(r["filled"] * r["ask"] for r in real)
        out[mode] = o
    deps = [r["depth_at_ask"] for r in dec if r.get("depth_at_ask") is not None]
    if deps:
        out["depth_median"] = statistics.median(deps)
    pil = [r for r in dec if r.get("mode") == "pilot" and r.get("contracts")]
    if pil:
        out["fill_rate"] = sum(r.get("filled", 0) for r in pil) / sum(r["contracts"] for r in pil)
        gaps = [(r["fill_px"] - r["ask"]) * 100 for r in pil if r.get("fill_px")]
        if gaps:
            out["fill_gap_cents"] = statistics.fmean(gaps)
    return out


def render(r: dict) -> str:
    o = [f"kalshi daily favourite ({HYP_ID}): {r['decisions']} strike decisions, {r['settled']} settled"]
    for mode in ("shadow", "pilot"):
        x = r.get(mode)
        if not x:
            continue
        t = f", t {x['t']:+.1f}" if x.get("t") is not None else ""
        line = f"  {mode}: {x['n']} strikes over {x['days']} days, hit {x['hit']:.1%}, net at the ask {x['net_at_ask']:+.2%} per ${t}"
        if "pnl_usd" in x:
            line += f"; real P&L ${x['pnl_usd']:+.2f} ({x['net_per_usd']:+.2%} per $)"
        o.append(line)
    if "depth_median" in r:
        o.append(f"  median size displayed at the ask: {r['depth_median']:.0f} contracts")
    if "fill_rate" in r:
        o.append(f"  pilot fill rate {r['fill_rate']:.0%}" + (f", mean gap to the logged ask {r['fill_gap_cents']:+.2f} cents" if "fill_gap_cents" in r else ""))
    o.append("  shadow rows are not the registered read; the read is the 60-day study on settled candles")
    return "\n".join(o)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--state", type=Path, default=Path("state"))
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--config", type=Path, default=Path("cryptobot_config.yaml"))
    a = ap.parse_args(argv)
    if a.report:
        print(render(report(a.state)))
        return 0
    import yaml
    cfg = {}
    if a.config.exists():
        cfg = (yaml.safe_load(a.config.read_text()) or {}).get("favourite") or {}
    bot = FavouriteBot(a.state, FavConfig.from_dict(cfg))

    async def go():
        try:
            if a.check:
                print("\n".join(await bot.check()))
            else:
                await bot.run_forever()
        finally:
            await bot.close()
    asyncio.run(go())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
