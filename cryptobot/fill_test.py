"""Fill test: a handful of REAL round trips of about $15 on Kalshi perps,
to hold the paper tournament's fill model against what the exchange
actually gives.

The tournament books a buy at the quoted ask, a sell at the quoted bid
and 4 bp a side. This buys a few contracts at the ask and sells them
straight back, on one market of each kind the tournament trades, and
prints quoted against filled, and the fee charged against the fee
assumed. It is a measurement, not a strategy: each round trip is
expected to lose the spread and the fees (a few cents).

Limits, all in code:
  - nothing is sent without --confirm REAL and an armed desk
  - one round trip per market, six markets, at most $20 a side
  - a market that is shut, quoted wider than 20 bp, or dearer than $20 a
    contract is skipped
  - every buy is followed at once by a reduce-only sell of what filled;
    if that sell does not fill after three wider tries the test STOPS
    and says which position is left
  - the bounce-short's coins (DOGE, kSHIB) are never touched

    python -m cryptobot.fill_test --state state                 # the plan, no orders
    python -m cryptobot.fill_test --state state --confirm REAL  # real orders
"""
from __future__ import annotations

import argparse
import asyncio
import json
import math
import time
import uuid
from pathlib import Path
from typing import Optional

MARKETS = ("KXBTCPERP", "KXSOLPERP", "KXGOLDPERP", "KXUS500PERP", "KXWTIFUTURE", "KXEURUSDPERP")   # crypto x2, metal, index, energy, currency
# (no stock: the first run, 2026-12-22, was refused on NVDA with stock_perps_application_required)
USD, MAX_USD = 15.0, 20.0
MAX_SPREAD = 0.0020
MODEL_FEE_SIDE = 0.0004                    # what the tournament assumed before this test first ran (its amendment f changed it)
BUY_THROUGH = 0.0010                       # the IOC buy may pay up to 10 bp over the quoted ask
SELL_THROUGH = (0.0010, 0.0030, 0.0100)    # the sell back: three tries, each wider
MIN_BALANCE = 10.0


def _f(x, d: float = 0.0) -> float:
    try:
        return float(x) if x not in (None, "") else d
    except (TypeError, ValueError):
        return d


def perps_available(bal: dict) -> float:
    """Dollars the perps account can trade with, read the way the desk's preflight reads it."""
    subs = bal.get("subaccount_balances") or []
    tot = lambda k: sum(_f(x.get(k)) for x in subs)        # noqa: E731
    return max(tot("available_balance"), tot("account_equity"), tot("cash_balance"), _f(bal.get("settled_funds")))


def plan_row(m: dict) -> dict:
    """What the test would do on one market object from GET /margin/markets/{ticker}."""
    bid, ask, tick = _f(m.get("bid")), _f(m.get("ask")), _f(m.get("tick_size"), 0.0001) or 0.0001
    row = {"ticker": m.get("ticker"), "bid": bid, "ask": ask, "tick": tick, "skip": None, "count": 0}
    if m.get("status") != "active" or bid <= 0 or ask < bid:
        row["skip"] = "shut or not quoted"
        return row
    spread = (ask - bid) / ((ask + bid) / 2)
    row["spread_bp"] = spread * 1e4
    if spread > MAX_SPREAD:
        row["skip"] = f"quoted {spread * 1e4:.0f} bp wide (the tournament skips over 20)"
    elif ask > MAX_USD:
        row["skip"] = f"one contract is ${ask:.2f}, over the ${MAX_USD:.0f} cap"
    else:
        row["count"] = max(1, int(USD // ask))
        row["usd"] = row["count"] * ask
    return row


def buy_limit(ask: float, tick: float) -> float:
    return math.ceil(ask * (1 + BUY_THROUGH) / tick - 1e-9) * tick


def sell_limit(bid: float, tick: float, through: float) -> float:
    return math.floor(bid * (1 - through) / tick + 1e-9) * tick


def model_fee(ticker: str) -> float:
    """The fee a side the tournament books on this market today."""
    from . import tournament as T
    coin = next((c for c, t in T.COINS.items() if t == ticker), "")
    return T.fee_side(coin) if coin else MODEL_FEE_SIDE


def measure(row: dict) -> dict:
    """Quoted against filled for one finished round trip. Positive slip = worse than the paper model."""
    mid = (row["bid"] + row["ask"]) / 2
    notional = row["filled"] * row["buy_px"]
    out = {"buy_slip_bp": (row["buy_px"] / row["ask"] - 1) * 1e4,
           "sell_slip_bp": (row["bid2"] / row["sell_px"] - 1) * 1e4,
           "fee_bp_side": (row["fees"] / 2) / notional * 1e4 if notional else 0.0,
           "model_cost_bp": ((row["ask"] - row["bid"]) / mid + 2 * model_fee(row["ticker"])) * 1e4,
           "real_cost_bp": ((row["buy_px"] - row["sell_px"]) / mid + row["fees"] / (row["filled"] * mid)) * 1e4,
           "usd_lost": row["filled"] * (row["buy_px"] - row["sell_px"]) + row["fees"]}
    out["gap_bp"] = out["real_cost_bp"] - out["model_cost_bp"]
    return out


class FillTest:
    def __init__(self, request, state_dir: Path, armed: bool, markets=MARKETS, sleep=asyncio.sleep):
        self.request = request                 # async (method, path, json=None, auth=True) -> dict
        self.dir = Path(state_dir) / "fill_test"
        self.armed = armed
        self.markets = tuple(markets)
        self.sleep = sleep

    async def quote(self, ticker: str) -> dict:
        d = await self.request("GET", f"/margin/markets/{ticker}", auth=False)
        return d.get("market") or d

    async def plan(self) -> list[dict]:
        rows = []
        for t in self.markets:
            try:
                rows.append(plan_row(await self.quote(t)))
            except Exception as exc:                       # noqa: BLE001
                rows.append({"ticker": t, "skip": f"quote failed: {exc}", "count": 0})
        return rows

    async def _ioc(self, ticker: str, side: str, count: float, price: float, reduce_only: bool) -> tuple[float, float, float]:
        body = {"ticker": ticker, "client_order_id": str(uuid.uuid4()), "side": side, "count": f"{count:g}", "price": f"{price:.4f}",
                "time_in_force": "immediate_or_cancel", "self_trade_prevention_type": "taker_at_cross", "reduce_only": reduce_only}
        d = await self.request("POST", "/margin/orders", json=body)
        filled = _f(d.get("fill_count"))
        return filled, _f(d.get("average_fill_price"), price), _f(d.get("average_fee_paid")) * filled

    async def run(self) -> tuple[list[dict], Optional[str]]:
        """(results, stop message). Sends real orders: the caller has checked the confirmation."""
        if not self.armed:
            return [], "the desk is not armed (./desk.sh arm): nothing sent"
        have = perps_available(await self.request("GET", "/margin/balance"))
        if have < MIN_BALANCE:
            msg = f"the perps balance reads ${have:.2f}, under the ${MIN_BALANCE:.0f} this needs: nothing sent."
            try:
                main = _f((await self.request("GET", "/portfolio/balance")).get("balance")) / 100.0
            except Exception:                              # noqa: BLE001
                main = 0.0
            if main >= MIN_BALANCE:
                msg += (f" Your main Kalshi balance holds ${main:.2f}: the money is there, not in perps. In the Kalshi app, "
                        "open Perps and transfer it into the perps balance, then run this again.")
            else:
                msg += " If you have just moved money in, run ./desk.sh check and send the GET /margin/balance line."
            return [], msg
        self.dir.mkdir(parents=True, exist_ok=True)
        results = []
        for t in self.markets:
            row = plan_row(await self.quote(t))
            if row["skip"]:
                results.append(row)
                continue
            try:
                filled, px, fee = await self._ioc(t, "bid", row["count"], buy_limit(row["ask"], row["tick"]), False)
            except Exception as exc:                       # noqa: BLE001 - the exchange's own words go to the report
                row["skip"] = f"buy refused: {exc}"
                results.append(row)
                continue
            if filled <= 0:
                row["skip"] = "the buy at the quoted ask (+10 bp) did not fill"
                results.append(row)
                continue
            row.update(filled=filled, buy_px=px, fees=fee, sold=0.0, sell_value=0.0)
            for through in SELL_THROUGH:
                q = plan_row(await self.quote(t))
                bid2 = q["bid"] or row["bid"]
                row.setdefault("bid2", bid2)
                try:
                    f2, px2, fee2 = await self._ioc(t, "ask", row["filled"] - row["sold"], sell_limit(bid2, row["tick"], through), True)
                except Exception as exc:                   # noqa: BLE001
                    row["sell_error"] = str(exc)
                    f2, px2, fee2 = 0.0, 0.0, 0.0
                row["sold"] += f2
                row["sell_value"] += f2 * px2
                row["fees"] += fee2
                if row["sold"] >= row["filled"] - 1e-9:
                    break
                await self.sleep(1.0)
            if row["sold"] < row["filled"] - 1e-9:
                left = row["filled"] - row["sold"]
                row["skip"] = "sell back incomplete"
                results.append(row)
                self._save(results)
                return results, (f"STOPPED: {left:g} contract(s) of {t} are still held (long). Close them in the Kalshi app "
                                 f"(Perps, {t}, Sell {left:g}) or run the test again later; no further orders were sent."
                                 + (f" Exchange said: {row['sell_error']}" if row.get("sell_error") else ""))
            row["sell_px"] = row["sell_value"] / row["sold"]
            row.update(measure(row))
            results.append(row)
            await self.sleep(0.5)
        self._save(results)
        return results, None

    def _save(self, results: list[dict]) -> None:
        with (self.dir / "results.jsonl").open("a") as fh:
            fh.write(json.dumps({"at": time.time(), "results": results}) + "\n")


def render_plan(rows: list[dict]) -> str:
    o = ["fill test plan: one real round trip per market, bought at the ask and sold straight back"]
    for r in rows:
        if r["skip"]:
            o.append(f"  {r['ticker']:14s} skipped: {r['skip']}")
        else:
            o.append(f"  {r['ticker']:14s} buy {r['count']} at about {r['ask']:.4f} (${r['usd']:.2f}), quoted {r['spread_bp']:.1f} bp wide; "
                     f"expected cost about ${r['usd'] * (r['spread_bp'] / 1e4 + 2 * model_fee(r['ticker'])):.3f}")
    live = [r for r in rows if not r["skip"]]
    o.append(f"  {len(live)} market(s) would trade; expected total cost about "
             f"${sum(r['usd'] * (r['spread_bp'] / 1e4 + 2 * model_fee(r['ticker'])) for r in live):.2f}")
    return "\n".join(o)


def render(results: list[dict], stop: Optional[str]) -> str:
    o = ["fill test: quoted against filled (positive = worse than the paper model)"]
    done = [r for r in results if "real_cost_bp" in r]
    for r in results:
        if "real_cost_bp" in r:
            o.append(f"  {r['ticker']:14s} {r['filled']:g} contracts: buy {r['buy_px']:.4f} vs ask {r['ask']:.4f} ({r['buy_slip_bp']:+.1f} bp), "
                     f"sell {r['sell_px']:.4f} vs bid {r['bid2']:.4f} ({r['sell_slip_bp']:+.1f} bp), fee {r['fee_bp_side']:.1f} bp a side (model {model_fee(r['ticker']) * 1e4:.1f}); "
                     f"round trip {r['real_cost_bp']:.1f} bp vs model {r['model_cost_bp']:.1f} ({r['gap_bp']:+.1f}); ${r['usd_lost']:.3f}")
        else:
            o.append(f"  {r['ticker']:14s} no result: {r['skip']}")
    if done:
        gap = sum(r["gap_bp"] for r in done) / len(done)
        o.append(f"  {len(done)} round trip(s): real cost {sum(r['real_cost_bp'] for r in done) / len(done):.1f} bp against the model's "
                 f"{sum(r['model_cost_bp'] for r in done) / len(done):.1f} bp ({gap:+.1f}); total spent ${sum(r['usd_lost'] for r in done):.2f}")
        o.append("  a gap within about 2 bp says the paper fills are fair at this size; a larger one says by how much to mark the scoreboard down")
    if stop:
        o.append(stop)
    return "\n".join(o)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--state", type=Path, default=Path("state"))
    ap.add_argument("--config", type=Path, default=Path("cryptobot_config.yaml"))
    ap.add_argument("--confirm", default="")
    a = ap.parse_args(argv)
    import yaml
    from .execution.kalshi_perps import KalshiExecConfig, KalshiPerpsExecutor
    cfg = yaml.safe_load(a.config.read_text()) if a.config.exists() else {}
    perp = cfg.get("perp", {})
    ex = KalshiPerpsExecutor(KalshiExecConfig(live=bool(perp.get("live", False)),
                                              base_url=str(perp.get("kalshi_base_url", KalshiExecConfig.base_url)), max_trade_usd=MAX_USD))

    async def request(method, path, json=None, auth=True):
        return await ex._request(method, path, json=json, auth=auth)

    async def go() -> int:
        ft = FillTest(request, a.state, ex.armed)
        try:
            if a.confirm != "REAL":
                print(render_plan(await ft.plan()))
                print("no orders sent. To run it for real: ./desk.sh filltest, then type REAL")
                return 0
            results, stop = await ft.run()
            print(render(results, stop) if results else stop)
            return 1 if stop else 0
        finally:
            await ex.close_client()
    return asyncio.run(go())


if __name__ == "__main__":
    raise SystemExit(main())
