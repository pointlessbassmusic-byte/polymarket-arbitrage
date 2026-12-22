"""Multi-strategy runner: every strategy has its own stage, budget, ledger
and off-switch, and moves paper -> micro -> real by written gates.

Stages
  off     nothing
  paper   no orders; fills booked at the Kalshi mid plus the cost model
  micro   REAL orders at a small fixed size (default $40 a position)
  real    REAL orders at the strategy's full position size

Gates (checked when a stage is requested, and again before every order)
  -> micro  at least 20 closed paper trades with a positive mean net, the
            registry verdict not killed, and the desk armed
  -> real   at least 20 closed micro trades with a positive mean net
  any real stage falls back to paper by itself once its cumulative real
  P&L in that stage reaches minus max_loss_usd.

The bounce-short stays in cryptobot.perp_bot; this runner trades other
coins on the same Kalshi perps balance and keeps its own books in
state/strategies/.

First strategy, `majors-breakout` (registry: asset-tuned-entries-exits):
buy BTC, ETH, SOL or XRP when the daily close is in the top third of the
coin's own 20-day range positions; exit at the first daily close at or
beyond one sigma x sqrt(3) either way, or after 3 days. The signal is
computed by the study's own code on Coinbase daily closes.

    python -m cryptobot.strategy_runner --state state --report
    python -m cryptobot.strategy_runner --state state --stage majors-breakout paper
"""
from __future__ import annotations

import argparse
import asyncio
import datetime as dt
import json
import logging
import math
import statistics
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

import httpx

from . import asset_tuning_study as ATS

logger = logging.getLogger(__name__)
UTC = dt.timezone.utc
STAGES = ("off", "paper", "micro", "real")
REAL_STAGES = ("micro", "real")
GATE_TRADES = 20
PAPER_COST_SIDE = 0.0012      # 12 bp a side: the 10 bp fee Kalshi charged on real crypto fills (2026-12-22) plus about 2 bp of
                              # spread and slip; the study assumed 5 bp a side


@dataclass
class StrategySpec:
    name: str
    registry_id: str
    coins: tuple
    hold_days: int = 3
    target_sigma: float = 1.0
    stop_sigma: float = 1.0
    feature: str = "range_20"
    band: int = 2
    paper_usd: float = 250.0
    micro_usd: float = 40.0
    real_usd: float = 250.0
    micro_max_loss_usd: float = 60.0
    real_max_loss_usd: float = 250.0
    backtest_mean: float = 0.0054      # net per trade out of sample at the measured cost (+0.68% at the study's 10 bp round trip, less 14 bp)
    default_stage: str = "paper"

    def position_usd(self, stage: str) -> float:
        return {"paper": self.paper_usd, "micro": self.micro_usd, "real": self.real_usd}.get(stage, 0.0)

    def max_loss(self, stage: str) -> float:
        return {"micro": self.micro_max_loss_usd, "real": self.real_max_loss_usd}.get(stage, float("inf"))


DEFAULTS = {
    "majors-breakout": StrategySpec("majors-breakout", "asset-tuned-entries-exits", ("BTC", "ETH", "SOL", "XRP")),
}


def specs_from_config(cfg: dict) -> dict[str, StrategySpec]:
    out = {}
    for name, c in ((cfg.get("strategies") or {}).get("list") or {}).items():
        base = DEFAULTS.get(name)
        if base is None:
            logger.warning("strategy %s is not known to the runner; skipped", name)
            continue
        kw = {k: v for k, v in (c or {}).items() if k in StrategySpec.__dataclass_fields__ and k not in ("name", "registry_id")}
        if "coins" in kw:
            kw["coins"] = tuple(kw["coins"])
        out[name] = StrategySpec(**{**base.__dict__, **kw})
    return out


# ------------------------------------------------------------------ signal

def breakout_state(rows: list, spec: StrategySpec) -> Optional[dict]:
    """rows: [(date, close, volume)] of CLOSED daily candles, oldest first.
    The study's features and expanding bands, read at the last row."""
    rows = ATS.drop_frozen(list(rows))
    if len(rows) < ATS.MIN_PRIOR + 30:
        return None
    f = ATS.features(rows)
    band = ATS.expanding_bands(f[spec.feature])[-1]
    sigma = f["vol_20"][-1]
    if band < 0 or sigma is None:
        return None
    return {"day": rows[-1][0].isoformat(), "close": rows[-1][1], "band": band, "sigma": sigma,
            "signal": band == spec.band}


def exit_reason(pos: dict, day: str, close: float, spec: StrategySpec) -> Optional[str]:
    """The study's close-to-close barriers against the reference entry close."""
    if day <= pos["entry_day"]:
        return None
    scale = pos["sigma"] * math.sqrt(spec.hold_days)
    if close >= pos["ref_entry"] * (1 + spec.target_sigma * scale):
        return "target"
    if close <= pos["ref_entry"] * (1 - spec.stop_sigma * scale):
        return "stop"
    held = (dt.date.fromisoformat(day) - dt.date.fromisoformat(pos["entry_day"])).days
    return "time" if held >= spec.hold_days else None


# ------------------------------------------------------------------ ledger

class Ledger:
    def __init__(self, root: Path, name: str):
        self.dir = root / "strategies"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.pos_file = self.dir / f"{name}_positions.json"
        self.trades_file = self.dir / f"{name}_trades.jsonl"
        self.meta_file = self.dir / f"{name}_meta.json"

    def positions(self) -> dict:
        return json.loads(self.pos_file.read_text()) if self.pos_file.exists() else {}

    def save_positions(self, pos: dict) -> None:
        self.pos_file.write_text(json.dumps(pos, indent=1))

    def trades(self) -> list[dict]:
        if not self.trades_file.exists():
            return []
        return [json.loads(x) for x in self.trades_file.read_text().splitlines() if x.strip()]

    def add_trade(self, row: dict) -> None:
        with self.trades_file.open("a") as fh:
            fh.write(json.dumps(row) + "\n")

    def meta(self) -> dict:
        return json.loads(self.meta_file.read_text()) if self.meta_file.exists() else {}

    def save_meta(self, m: dict) -> None:
        self.meta_file.write_text(json.dumps(m, indent=1))


def stage_file(root: Path) -> Path:
    return root / "strategies" / "stages.json"


def read_stages(root: Path) -> dict:
    p = stage_file(root)
    return json.loads(p.read_text()) if p.exists() else {}


def write_stage(root: Path, name: str, stage: str) -> None:
    p = stage_file(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    s = read_stages(root)
    s[name] = {"stage": stage, "since": time.time()}
    p.write_text(json.dumps(s, indent=1))


def stage_stats(trades: list[dict], stage: str, since: float = 0.0) -> dict:
    ts = [t for t in trades if t["stage"] == stage and t.get("closed_at", 0) >= since]
    nets = [t["net_pct"] for t in ts]
    return {"n": len(ts), "mean": statistics.fmean(nets) if nets else 0.0, "usd": sum(t["pnl_usd"] for t in ts),
            "wins": sum(1 for x in nets if x > 0)}


def registry_verdict(registry_id: str) -> str:
    try:
        import yaml
        rows = yaml.safe_load((Path(__file__).parent / "hypotheses.yaml").read_text())
        rows = rows if isinstance(rows, list) else rows.get("hypotheses", [])
        return next((str(r.get("verdict")) for r in rows if r.get("id") == registry_id), "missing")
    except Exception as exc:        # the registry must never stop the runner
        return f"unreadable ({exc})"


def gate(spec: StrategySpec, trades: list[dict], want: str, armed: bool) -> tuple[bool, str]:
    """May this strategy run at stage `want`?"""
    if want in ("off", "paper"):
        return True, "ok"
    verdict = registry_verdict(spec.registry_id)
    if verdict == "killed":
        return False, f"registry verdict of {spec.registry_id} is killed"
    if not armed:
        return False, "the desk is not armed (./desk.sh arm, a Kalshi key and a funded perps balance)"
    prior = "paper" if want == "micro" else "micro"
    st = stage_stats(trades, prior)
    if st["n"] < GATE_TRADES:
        return False, f"{st['n']} of {GATE_TRADES} closed {prior} trades"
    if st["mean"] <= 0:
        return False, f"{prior} mean net is {st['mean']:+.2%} a trade over {st['n']} trades"
    return True, f"{prior}: {st['n']} trades at {st['mean']:+.2%}"


# ------------------------------------------------------------------ runner

class StrategyRunner:
    def __init__(self, state_dir: Path, specs: dict[str, StrategySpec], *, executor=None, market=None,
                 history=None, at_utc: tuple = (0, 12)):
        self.root = Path(state_dir)
        self.specs = specs
        self.executor = executor
        self.market = market
        self._history = history or self._coinbase_history
        self.at_utc = at_utc
        self.ledgers = {n: Ledger(self.root, n) for n in specs}
        self.retry = False            # an exit order did not fill: run the step again soon

    # -- plumbing ---------------------------------------------------------

    @property
    def armed(self) -> bool:
        return bool(self.executor is not None and getattr(self.executor, "armed", False))

    def stage(self, name: str) -> str:
        s = read_stages(self.root).get(name)
        return s["stage"] if s else self.specs[name].default_stage

    def stage_since(self, name: str) -> float:
        s = read_stages(self.root).get(name)
        return float(s["since"]) if s else 0.0

    async def _coinbase_history(self, coin: str) -> list:
        """Closed daily candles [(date, close, volume)], cached on disk and
        topped up with the last 300 days on each call."""
        cache = self.root / "strategies" / "history" / f"{coin}.json"
        cache.parent.mkdir(parents=True, exist_ok=True)
        rows = {d: (c, v) for d, c, v in (json.loads(cache.read_text()) if cache.exists() else [])}
        today = dt.datetime.now(UTC).date()
        async with httpx.AsyncClient(timeout=30) as c:
            if not rows:
                start = dt.date.fromisoformat(ATS.START)
                while start < today:
                    end = min(start + dt.timedelta(days=299), today)
                    r = await c.get(f"https://api.exchange.coinbase.com/products/{coin}-USD/candles",
                                    params={"granularity": 86400, "start": f"{start}T00:00:00Z", "end": f"{end}T00:00:00Z"})
                    r.raise_for_status()
                    for ts, _lo, _hi, _op, close, vol in r.json():
                        rows[dt.datetime.fromtimestamp(ts, UTC).date().isoformat()] = (float(close), float(vol))
                    start = end + dt.timedelta(days=1)
                    await asyncio.sleep(0.35)
            else:
                r = await c.get(f"https://api.exchange.coinbase.com/products/{coin}-USD/candles", params={"granularity": 86400})
                r.raise_for_status()
                for ts, _lo, _hi, _op, close, vol in r.json():
                    rows[dt.datetime.fromtimestamp(ts, UTC).date().isoformat()] = (float(close), float(vol))
        rows.pop(today.isoformat(), None)                    # today's candle is still forming
        out = sorted(rows.items())
        cache.write_text(json.dumps([[d, c, v] for d, (c, v) in out]))
        return [(dt.date.fromisoformat(d), c, v) for d, (c, v) in out if c > 0]

    # -- one daily step ---------------------------------------------------

    async def step(self, name: str) -> list[str]:
        """Evaluate one strategy on the last closed daily candle: exits
        first, then entries. Safe to call again for the same day."""
        spec, led = self.specs[name], self.ledgers[name]
        stage = self.stage(name)
        notes: list[str] = []
        if stage == "off":
            return notes
        if stage in REAL_STAGES:
            ok, why = gate(spec, led.trades(), stage, self.armed)
            lost = -stage_stats(led.trades(), stage, self.stage_since(name))["usd"]
            if ok and lost >= spec.max_loss(stage):
                ok, why = False, f"{stage} loss ${lost:.2f} reached its ${spec.max_loss(stage):.0f} limit"
            if not ok:
                write_stage(self.root, name, "paper")
                notes.append(f"{name}: {stage} -> paper ({why})")
                logger.warning("strategy %s: %s -> paper (%s)", name, stage, why)
                stage = "paper"
        mids = await self.market.all_mids() if self.market is not None else {}
        positions = led.positions()
        meta = led.meta()
        for coin in spec.coins:
            try:
                rows = await self._history(coin)
            except Exception as exc:
                notes.append(f"{name} {coin}: history failed ({exc})")
                continue
            st = breakout_state(rows, spec)
            if st is None:
                continue
            if meta.get(coin) == st["day"]:
                continue                                    # this close is already handled
            pos = positions.get(coin)
            exited = False
            if pos is not None:
                why = exit_reason(pos, st["day"], st["close"], spec)
                if why is not None:
                    done = await self._close(name, coin, pos, mids.get(coin), st, why)
                    if done is None:
                        notes.append(f"{name} {coin}: exit ({why}) not filled; retried in 5 minutes")
                        self.retry = True
                        continue
                    notes.append(done)
                    positions.pop(coin)
                    pos, exited = None, True
            # one position at a time; like the study, no new entry on the exit close itself
            if pos is None and not exited and st["signal"]:
                opened = await self._open(name, coin, stage, mids.get(coin), st)
                if opened:
                    positions[coin] = opened
                    notes.append(f"{name} {coin}: {opened['stage']} long ${opened['usd']:.0f} at {opened['entry']:.6g} "
                                 f"(close {st['close']:.6g} in the top third of its 20-day range)")
            meta[coin] = st["day"]
            led.save_positions(positions)
            led.save_meta(meta)
        return notes

    async def _open(self, name: str, coin: str, stage: str, mid: Optional[float], st: dict) -> Optional[dict]:
        spec = self.specs[name]
        if not mid or mid <= 0:
            logger.warning("strategy %s: no Kalshi mid for %s; entry skipped", name, coin)
            return None
        usd = spec.position_usd(stage)
        base = {"coin": coin, "entry_day": st["day"], "ref_entry": st["close"], "sigma": st["sigma"],
                "opened_at": time.time(), "mid_at_entry": mid}
        if stage in REAL_STAGES:
            try:
                fill = await self.executor.open_long(coin, usd, mid)
            except Exception as exc:
                logger.warning("strategy %s: real long %s failed: %s", name, coin, exc)
                return None
            if fill.dry_run:
                return None
            logger.info("strategy %s: real long %s qty %s at %s", name, coin, fill.qty, fill.price)
            return {**base, "stage": stage, "qty": fill.qty, "entry": fill.price, "usd": fill.qty * fill.price,
                    "fee_usd": fill.fee_usd or 0.0, "order_id": fill.order_id}
        entry = mid * (1 + PAPER_COST_SIDE)
        return {**base, "stage": "paper", "qty": usd / entry, "entry": entry, "usd": usd, "fee_usd": 0.0}

    async def _close(self, name: str, coin: str, pos: dict, mid: Optional[float], st: dict, why: str) -> Optional[str]:
        led = self.ledgers[name]
        if not mid or mid <= 0:
            return None
        fee = pos.get("fee_usd", 0.0)
        if pos["stage"] in REAL_STAGES:
            try:
                fill = await self.executor.close_long(coin, pos["qty"], mid)
            except Exception as exc:
                logger.warning("strategy %s: real close %s failed: %s", name, coin, exc)
                return None
            if fill.dry_run:
                return None
            exit_px, fee = fill.price, fee + (fill.fee_usd or 0.0)
        else:
            exit_px = mid * (1 - PAPER_COST_SIDE)
        pnl = pos["qty"] * (exit_px - pos["entry"]) - fee
        row = {"coin": coin, "stage": pos["stage"], "entry_day": pos["entry_day"], "exit_day": st["day"], "why": why,
               "entry": pos["entry"], "exit": exit_px, "qty": pos["qty"], "usd": pos["usd"], "pnl_usd": pnl,
               "net_pct": pnl / pos["usd"] if pos["usd"] else 0.0, "fee_usd": fee,
               "ref_entry": pos["ref_entry"], "ref_exit": st["close"],
               "mid_at_entry": pos.get("mid_at_entry"), "mid_at_exit": mid, "closed_at": time.time()}
        led.add_trade(row)
        logger.info("strategy %s: closed %s %s (%s) %+.2f%% $%+.2f", name, pos["stage"], coin, why, row["net_pct"] * 100, pnl)
        return f"{name} {coin}: closed {pos['stage']} ({why}) {row['net_pct']:+.2%}, ${pnl:+.2f}"

    # -- loop ---------------------------------------------------------------

    def _due(self, last_day: Optional[str], at: Optional[dt.datetime] = None) -> bool:
        t = at or dt.datetime.now(UTC)
        return (t.hour, t.minute) >= self.at_utc and last_day != t.date().isoformat()

    async def run_forever(self, alerter=None) -> None:
        logger.info("strategy runner up: %s", ", ".join(f"{n} ({self.stage(n)})" for n in self.specs) or "no strategies")
        last: Optional[str] = None
        first = True
        while True:
            try:
                if first or self.retry or self._due(last):
                    self.retry = False
                    for name in self.specs:
                        for note in await self.step(name):
                            logger.info(note)
                            if alerter is not None and getattr(alerter, "enabled", False):
                                alerter.fire(note)
                    if not first or self._due(None):
                        last = dt.datetime.now(UTC).date().isoformat()
                    first = False
            except Exception:
                logger.exception("strategy runner step failed")
            await asyncio.sleep(300)


# ------------------------------------------------------------------ report

def report(state_dir: Path, specs: Optional[dict] = None, armed: bool = False) -> str:
    specs = specs or DEFAULTS
    root = Path(state_dir)
    stages = read_stages(root)
    o = ["strategies (cryptobot.strategy_runner; paper -> micro -> real by the written gates)"]
    for name, spec in specs.items():
        led = Ledger(root, name)
        trades, pos = led.trades(), led.positions()
        stage = (stages.get(name) or {}).get("stage", spec.default_stage)
        o.append(f"  {name}: stage {stage}; registry {spec.registry_id} = {registry_verdict(spec.registry_id)}; "
                 f"backtest {spec.backtest_mean:+.2%} a trade")
        for s in ("paper", "micro", "real"):
            st = stage_stats(trades, s)
            if st["n"]:
                o.append(f"    {s:5s} {st['n']:3d} closed: mean {st['mean']:+.2%} a trade, {st['wins']} winners, ${st['usd']:+.2f}")
        if not trades:
            o.append("    no closed trades yet")
        for coin, p in pos.items():
            o.append(f"    open {p['stage']} {coin}: ${p['usd']:.0f} from {p['entry_day']} at {p['entry']:.6g}")
        nxt = {"paper": "micro", "micro": "real"}.get(stage)
        if nxt:
            ok, why = gate(spec, trades, nxt, armed=True)
            o.append(f"    next stage {nxt}: {'READY' if ok else 'not yet'} ({why})"
                     + (f" -> ./desk.sh strategy {name} {nxt}" if ok else ""))
    return "\n".join(o)


def build(cfg: dict, state_dir: Path) -> Optional[StrategyRunner]:
    scfg = cfg.get("strategies") or {}
    if not scfg.get("enabled"):
        return None
    specs = specs_from_config(cfg)
    if not specs:
        return None
    from .data.kalshi_perps import KalshiMarketData
    from .execution.kalshi_perps import KalshiExecConfig, KalshiPerpsExecutor
    perp = cfg.get("perp", {})
    executor = KalshiPerpsExecutor(KalshiExecConfig(
        live=bool(perp.get("live", False)),
        base_url=str(perp.get("kalshi_base_url", KalshiExecConfig.base_url)),
        max_trade_usd=float(scfg.get("max_trade_usd", 300)),
        max_slippage=float(perp.get("max_slippage", 0.005))))
    return StrategyRunner(state_dir, specs, executor=executor, market=KalshiMarketData())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--state", type=Path, default=Path("state"))
    ap.add_argument("--config", type=Path, default=Path("cryptobot_config.yaml"))
    ap.add_argument("--report", action="store_true")
    ap.add_argument("--stage", nargs=2, metavar=("NAME", "STAGE"))
    ap.add_argument("--once", action="store_true", help="run one daily step now (paper unless the stage file says otherwise)")
    a = ap.parse_args(argv)
    import yaml
    cfg = yaml.safe_load(a.config.read_text()) if a.config.exists() else {}
    specs = specs_from_config(cfg) or DEFAULTS
    if a.stage:
        name, stage = a.stage
        if name not in specs or stage not in STAGES:
            print(f"usage: --stage <{'|'.join(specs)}> <{'|'.join(STAGES)}>")
            return 1
        runner = build(cfg, a.state)
        armed = bool(runner and runner.armed)
        ok, why = gate(specs[name], Ledger(a.state, name).trades(), stage, armed)
        if not ok:
            print(f"refused: {name} cannot go to {stage}: {why}")
            return 1
        write_stage(a.state, name, stage)
        print(f"{name}: stage {stage} ({why}). Takes effect at the next daily step (00:12 UTC); "
              "open positions finish at the stage they were opened in.")
        return 0
    if a.once:
        runner = build({**cfg, "strategies": {**(cfg.get("strategies") or {}), "enabled": True,
                                              "list": (cfg.get("strategies") or {}).get("list") or {n: {} for n in DEFAULTS}}}, a.state)
        async def go():
            for name in runner.specs:
                for note in await runner.step(name):
                    print(note)
        asyncio.run(go())
    print(report(a.state, specs))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
