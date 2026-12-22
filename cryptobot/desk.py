"""The trading desk: both surviving strategies in one process.

Runs the bounce-short bot (`perp_bot`) and the funding-carry bot
(`carry_bot`) side by side, each sizing from its share of the bankroll
(`allocation:` in the config), behind one web server:

    /          combined view: each strategy's sim and real equity, and the total
    /bounce/   the bounce-short dashboard
    /carry/    the carry dashboard

One token guards every API route, including the mounted ones.

    python -m cryptobot.desk                     # paper trade both, dashboard on :8080
    python -m cryptobot.desk --preflight         # what real money needs, and what is missing

Both bots persist their books in --state-dir and restore them on start, so
a restart (or a container being replaced) loses nothing.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import secrets
import time
from pathlib import Path
from typing import Optional

from fastapi import Request     # module level: annotations here are resolved by name

logger = logging.getLogger(__name__)


# ------------------------------------------------------------------ summary

def summary(bots: dict) -> dict:
    """Equity per strategy and in total, for both books."""
    out = {"strategies": {}, "total": {}}
    for name, bot in bots.items():
        st = bot.state()
        row = {"mode": st["mode"], "real_unlocked": st["real_unlocked"]}
        for book in ("sim", "real"):
            b = st["books"][book]
            row[book] = {"start": b["starting_equity"], "equity": b["equity"],
                         "open": b["summary"]["open_positions"],
                         "trades": b["summary"]["trades"]}
            tot = out["total"].setdefault(book, {"start": 0.0, "equity": 0.0})
            tot["start"] += b["starting_equity"]
            tot["equity"] += b["equity"]
        out["strategies"][name] = row
    for book, tot in out["total"].items():
        tot["return_pct"] = (tot["equity"] / tot["start"] - 1.0) if tot["start"] else 0.0
    return out


def orb_state(state_dir: Optional[Path]) -> Optional[dict]:
    """The opening-range paper pilot's record, for the research card."""
    if not state_dir:
        return None
    try:
        from .orb_bot import report, sessions_file
        return report(state_dir) if sessions_file(state_dir).exists() else None
    except Exception:                                     # noqa: BLE001
        return None


def research_lines(state_dir: Optional[Path]) -> list[str]:
    """What the collectors hold, for the digest; empty when there is nothing."""
    if not state_dir:
        return []
    try:
        from .vrp_collect import status
        st = status(Path(state_dir))
    except Exception:                                 # noqa: BLE001
        return []
    out = []
    o = st.get("options") or {}
    if o.get("days"):
        iv, rv = o.get("iv30"), o.get("rv20")
        out.append(f"research: {o['symbol']} surface {o['days']} days"
                   + (f", IV30 {100 * iv:.1f}% vs RV20 {100 * rv:.1f}%" if iv is not None and rv is not None else "")
                   + f", gate {'open' if o.get('gate_open') else 'shut'} ({o['gate_open_days']}/{o['gated_days']} days open)")
    hourly = st.get("kalshi_hourly") or {}
    if hourly:
        out.append("research: Kalshi hourly " + ", ".join(f"{t} {h['rows']} bars" for t, h in hourly.items()))
    d = st.get("divergence_oos")
    if d and d.get("days_tracked"):
        q = d["qualifying"]
        out.append(f"research: divergence catch-up OOS {q['n']}/{d['target_days']} qualifying days"
                   + (f", mean next-24h {100 * q['mean']:+.2f}%" if q.get("mean") is not None else "")
                   + f", {d['verdict']}")
    try:
        from .book_recorder import status as book_status
        books = book_status(Path(state_dir))
    except Exception:                                 # noqa: BLE001
        books = {}
    if books:
        out.append("research: order books " + ", ".join(f"{t} {b['rows']} rows/{b['days']}d" for t, b in books.items()))
    try:
        from .daytrade_bot import report as dt_report
        dr = dt_report(Path(state_dir))
        if dr["trades"] or dr["open"]:
            out.append("research: day trading bot (paper) " + f"{dr['trades']} closed, {len(dr['open'])} open; "
                       + ", ".join(f"{v} {s['n']} trades {s['net_bp']:+.1f} bp" for v, s in dr["by_variant"].items()))
    except Exception:                                 # noqa: BLE001
        pass
    try:
        rs = Path(state_dir) / "review_status.txt"
        if rs.exists():
            out.append("review: real book " + rs.read_text().strip())
    except Exception:                                 # noqa: BLE001
        pass
    try:
        from .hype_scanner import status as hype_status
        hy = hype_status(Path(state_dir))
    except Exception:                                 # noqa: BLE001
        hy = {}
    if hy:
        out.append(f"research: hype scanner {hy['rows']} snapshots/{hy['days']}d, F&G {hy.get('fng')}, froth "
                   + ", ".join(f"{c} {f['score']:+.1f}" for c, f in list(hy['froth'].items())[:4]))
    try:
        from .macro_bot import report as macro_report, trades_file as macro_file
        mp = macro_report(state_dir) if macro_file(state_dir).exists() else None
    except Exception:                                 # noqa: BLE001
        mp = None
    if mp and mp.get("trades"):
        out.append(f"research: macro pilot {mp['closed']} closed of {mp['target']}"
                   + (f", mean {mp['mean_bp']:+.0f} bp" if mp.get("closed") else "") + (", one open" if mp.get("open") else "") + f"; {mp['verdict'][0]}")
    orb = orb_state(state_dir)
    if orb and orb.get("sessions"):
        v, why = orb["verdict"]
        out.append(f"research: ORB paper pilot {orb['traded']} traded of {orb['sessions']} sessions"
                   + (f", mean {orb['mean_r']:+.2f} R, net {100 * orb['net_pct']:+.1f}%" if orb.get("traded") else "")
                   + f"; {v}")
    return out


def digest(bots: dict, since: float, at: Optional[float] = None, state_dir: Optional[Path] = None) -> str:
    """One day in a few lines: equity and return per book, what closed
    since `since`, what is open, and the sim-vs-real gap (the execution
    cost the paper book does not pay). Safe to post anywhere."""
    import datetime as dt
    at = at if at is not None else time.time()
    day = dt.datetime.utcfromtimestamp(at).strftime("%Y-%m-%d")
    lines = [f"desk digest {day} UTC"]
    for name, bot in bots.items():
        st = bot.state()
        books = st["books"]
        for book in ("sim", "real"):
            b = books[book]
            if book == "real" and not st["real_unlocked"]:
                continue
            closed = [t for t in b["closed_trades"] if t["closed_at"] >= since]
            pnl = sum(t["pnl_usd"] for t in closed)
            flags = []
            if b.get("halted"):
                flags.append("HALTED")
            if b.get("drawdown", 0) >= 0.10:
                flags.append(f"drawdown {100 * b['drawdown']:.0f}%")
            lines.append(
                f"{name}/{book}: ${b['equity']:,.2f} ({100 * b['return_pct']:+.2f}% since start), "
                f"{len(closed)} closed today {pnl:+,.2f}, {b['summary']['open_positions']} open"
                + (f" [{'; '.join(flags)}]" if flags else ""))
            for t in closed:
                lines.append(f"    {t['symbol']} {t['exit_reason']} {t['pnl_usd']:+,.2f}")
        if st["real_unlocked"]:
            s_ret, r_ret = books["sim"]["return_pct"], books["real"]["return_pct"]
            lines.append(f"{name} sim-vs-real gap: {100 * (r_ret - s_ret):+.2f} pp")
        trl = track_record_line(books["sim"].get("closed_trades") or [])
        if trl:
            lines.append(f"{name} {trl}")
        log = getattr(bot, "execlog", None)
        if log is not None and log.enabled:
            from .execlog import digest_line
            ex = digest_line(log.path, since)
            if ex:
                lines.append(f"{name} {ex}")
        rc = st.get("reconcile")
        if rc and not rc.get("ok"):
            lines.append(f"{name} VENUE MISMATCH: venue-only {rc['venue_only']} "
                         f"book-only {rc['book_only']} size {rc['qty_mismatch']}")
    lines.extend(research_lines(state_dir))
    return "\n".join(lines)


def track_record_line(closed: list[dict], min_trades: int = 10) -> str:
    """How far the paper record is from proving anything: trades logged
    against the minimum track record (Bailey & López de Prado) needed to
    show the per-trade Sharpe is above zero at 95%."""
    from .stats import min_trl, psr
    rets = [t["pnl_usd"] / t["size_usd"] for t in closed if t.get("size_usd")]
    if len(rets) < min_trades:
        return f"track record: {len(rets)} trades (need {min_trades} before PSR means anything)"
    try:
        p = psr(rets, 0.0)
        need = min_trl(rets, 0.0, 0.05)
    except (ValueError, ZeroDivisionError, OverflowError):
        return ""
    need_s = f"{need:,.0f}" if need != float("inf") else "inf"
    return f"track record: {len(rets)} trades, PSR(SR>0)={p:.2f}, MinTRL={need_s} trades"


async def digest_loop(bots: dict, alerter, hour_utc: int = 0, minute_utc: int = 30,
                      state_dir: Optional[Path] = None) -> None:
    """Post the digest once a day, after the bounce-short's daily run."""
    import datetime as dt
    last = time.time()
    while True:
        now_dt = dt.datetime.now(dt.timezone.utc)
        nxt = now_dt.replace(hour=hour_utc, minute=minute_utc, second=0, microsecond=0)
        if nxt <= now_dt:
            nxt += dt.timedelta(days=1)
        await asyncio.sleep((nxt - now_dt).total_seconds())
        try:
            await alerter.send(digest(bots, since=last, state_dir=state_dir))
        except Exception as exc:                        # never let the digest kill the desk
            logger.warning("digest failed: %s", exc)
        last = time.time()


SUMMARY_PAGE = """<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Trading Desk</title><style>
:root{--bg:#fff;--fg:#1d1d1f;--mut:#6e6e73;--line:#e5e5ea;--up:#1a7f37;--dn:#c62828}
@media (prefers-color-scheme:dark){:root{--bg:#111;--fg:#f2f2f2;--mut:#9a9aa0;--line:#2a2a2e;--up:#4cc26b;--dn:#ff6b6b}}
body{background:var(--bg);color:var(--fg);font:15px/1.45 system-ui,sans-serif;margin:0;padding:24px 16px;max-width:860px;margin:auto}
h1{font-size:20px;margin:0 0 4px}p{color:var(--mut);margin:0 0 20px}
table{width:100%;border-collapse:collapse}th,td{text-align:right;padding:8px 6px;border-bottom:1px solid var(--line)}
th:first-child,td:first-child{text-align:left}th{color:var(--mut);font-weight:500;font-size:13px}
.up{color:var(--up)}.dn{color:var(--dn)}a{color:inherit}</style></head><body>
<h1>Trading desk</h1><p>Each strategy on its share of the bankroll.
Open <span id="links"></span></p>
<table><thead><tr><th>strategy</th><th>mode</th><th>sim equity</th><th>sim open</th>
<th>real equity</th><th>real open</th></tr></thead><tbody id="rows"></tbody></table>
<script>
const T=new URLSearchParams(location.search).get("t")||"";
const LINKS={bounce:"bounce-short",carry:"carry"};let linked=false;
const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const pct=(e,s)=>{if(!s)return"";const r=e/s-1;return ` <span class="${r>=0?"up":"dn"}">${r>=0?"+":""}${(100*r).toFixed(2)}%</span>`};
async function tick(){try{
 const r=await fetch("api/summary",{headers:{"x-dashboard-token":T}});const d=await r.json();
 if(!linked){linked=true;document.getElementById("links").innerHTML=Object.keys(d.strategies).map(n=>`<a href="${esc(n)}/${T?"?t="+encodeURIComponent(T):""}">${esc(LINKS[n]||n)}</a>`).join(" · ")}
 let h="";for(const [n,s] of Object.entries(d.strategies)){
  h+=`<tr><td>${esc(n)}</td><td>${esc(s.mode)}</td><td>$${s.sim.equity.toFixed(2)}${pct(s.sim.equity,s.sim.start)}</td><td>${s.sim.open}</td>`+
     `<td>$${s.real.equity.toFixed(2)}${pct(s.real.equity,s.real.start)}</td><td>${s.real.open}</td></tr>`}
 const t=d.total;h+=`<tr><th>total</th><th></th><th>$${t.sim.equity.toFixed(2)}${pct(t.sim.equity,t.sim.start)}</th><th></th>`+
     `<th>$${t.real.equity.toFixed(2)}${pct(t.real.equity,t.real.start)}</th><th></th></tr>`;
 document.getElementById("rows").innerHTML=h}catch(e){}}
tick();setInterval(tick,5000);
</script></body></html>"""


class Desk:
    """Bots + allocator + the state the dashboard shows."""

    def __init__(self, bots: dict, cfg: dict, state_dir: Optional[Path], alerter=None):
        from .allocator import FILE as ALLOC_FILE, Allocator, AllocatorConfig
        self.bots, self.cfg, self.state_dir, self.alerter = bots, cfg, state_dir, alerter
        akw = {k: v for k, v in (cfg.get("allocator") or {}).items() if k in AllocatorConfig.__dataclass_fields__}
        self.allocator = Allocator(AllocatorConfig(**akw),
                                   Path(state_dir) / ALLOC_FILE if state_dir else None)
        self.strategies = cfg.get("strategies") or {}
        self.last_capital: dict = {"total": 0.0, "by_bot": {}, "source": "config"}
        self.alerts: list[dict] = []
        self._registry_cache: tuple[float, list] = (-1.0, [])
        self._exec_cache: dict = {}            # path -> (ts, summary)
        from .exec_tuner import FILE as TUNE_FILE, ExecTuner, TunerConfig
        tkw = {k: v for k, v in (cfg.get("exec_tuner") or {}).items() if k in TunerConfig.__dataclass_fields__}
        self.tuner = ExecTuner(TunerConfig(**tkw), Path(state_dir) / TUNE_FILE if state_dir else None)
        self.tuning: dict = {}
        self._overdue_noted: set = set()
        self._research_cache: tuple[float, Optional[dict]] = (-1.0, None)

    def registry(self) -> list[dict]:
        """hypotheses.yaml, re-read only when its mtime changes."""
        from .hypotheses import PATH, load
        try:
            mtime = PATH.stat().st_mtime
        except OSError:
            return self._registry_cache[1]
        if mtime != self._registry_cache[0]:
            try:
                self._registry_cache = (mtime, load())
            except Exception as exc:
                logger.warning("registry unreadable: %s", exc)
        return self._registry_cache[1]

    def exec_summary(self, path, max_age_s: float = 60.0) -> Optional[dict]:
        from .execlog import load as load_log, summary as exec_summary
        ts, cached = self._exec_cache.get(str(path), (0.0, None))
        if time.time() - ts < max_age_s and cached is not None:
            return cached
        s = exec_summary(load_log(path), time.time() - 30 * 86400)
        self._exec_cache[str(path)] = (time.time(), s)
        return s

    def _note(self, text: str) -> None:
        self.alerts.append({"ts": time.time(), "text": text})
        self.alerts = self.alerts[-50:]
        if self.alerter is not None:
            self.alerter.fire(f"[desk] {text}")

    def verdict_of(self, name: str) -> tuple[str, str]:
        rid = (self.strategies.get(name) or {}).get("registry", "")
        for r in self.registry():
            if r["id"] == rid:
                return rid, r["verdict"]
        return rid, "inconclusive"

    async def real_capital(self, name: str, bot) -> tuple[float, str]:
        """What the venue says the real account holds; the book's own
        accounting when the venue cannot be asked."""
        st = bot.state()
        if st.get("real_unlocked") and hasattr(bot.executor, "balance"):
            try:
                bal = await bot.executor.balance()
                return float(bal.get("total_usd_balance") or 0.0), "venue"
            except (KeyboardInterrupt, SystemExit, asyncio.CancelledError):
                raise
            except BaseException as exc:          # SDK/crypto panics are BaseException
                logger.warning("%s balance unavailable: %s", name, exc)
        return float(st["books"]["real"]["equity"]), "book"

    async def allocation_cycle(self) -> dict:
        from .allocator import evidence_from_bot
        evidence, capital, sources = {}, {}, set()
        for name, bot in self.bots.items():
            scfg = dict(self.strategies.get(name) or {})
            rid, verdict = self.verdict_of(name)
            scfg["verdict"] = verdict
            ex = None
            log = getattr(bot, "execlog", None)
            if log is not None and log.enabled:
                ex = self.exec_summary(log.path)
            evidence[name] = evidence_from_bot(name, bot, scfg, ex,
                                               bankroll=float((self.cfg.get("risk") or {}).get("bankroll_usd", 0.0)))
            capital[name], src = await self.real_capital(name, bot)
            sources.add(src)
        total = sum(capital.values())
        self.last_capital = {"total": total, "by_bot": capital, "source": "+".join(sorted(sources)) or "config"}
        self.learn_execution()
        self.watchdog()
        d = self.allocator.decide(evidence)
        for name, bot in self.bots.items():
            w = d.weights.get(name, 0.0)
            usd = min(w * total, capital.get(name, 0.0)) if total > 0 else 0.0
            if hasattr(bot, "set_real_capital"):
                bot.set_real_capital(usd)
        if getattr(d, "changed", False):
            parts = ", ".join(f"{k} {100 * v:.0f}%" for k, v in d.weights.items()) or "nothing"
            self._note(f"allocation ({self.allocator.mode}): {parts}, cash {100 * d.cash:.0f}% of ${total:,.2f}")
        for name, why in d.killed.items():
            if not any(a["text"].startswith(f"KILL {name}") for a in self.alerts[-10:]):
                self._note(f"KILL {name}: {why}")
        return self.allocation_state()

    def learn_execution(self) -> None:
        """Tune each armed executor's IOC limit from its fill log."""
        for name, bot in self.bots.items():
            ex = getattr(bot, "executor", None)
            log = getattr(bot, "execlog", None)
            if ex is None or not hasattr(ex, "cfg") or not hasattr(ex.cfg, "max_slippage"):
                continue
            summ = self.exec_summary(log.path) if (log is not None and log.enabled) else None
            t = self.tuner.apply(name, ex, summ)
            self.tuning[name] = vars(t)
            if getattr(t, "changed", False):
                self._note(f"execution {name}: {t.reason}")

    def watchdog(self, overdue_s: float = 26 * 3600) -> None:
        """A bot whose daily run is overdue is a dead bot; say so once."""
        for name, bot in self.bots.items():
            last = float(getattr(bot, "last_daily_run", 0.0) or 0.0)
            started = float(getattr(bot, "started_at", time.time()))
            ref = last or started
            if time.time() - ref > overdue_s:
                if name not in self._overdue_noted:
                    self._overdue_noted.add(name)
                    self._note(f"WATCHDOG {name}: no daily run for {(time.time() - ref) / 3600:.0f}h")
            else:
                self._overdue_noted.discard(name)

    def health(self) -> dict:
        """Unauthenticated liveness for an uptime monitor: no balances, no secrets."""
        now_ts = time.time()
        runs = {n: (now_ts - float(getattr(b, "last_daily_run", 0.0) or getattr(b, "started_at", now_ts)))
                for n, b in self.bots.items()}
        return {"ok": all(age < 26 * 3600 for age in runs.values()),
                "daily_run_age_s": {n: int(a) for n, a in runs.items()}, "ts": int(now_ts)}

    def allocation_state(self) -> dict:
        a, d = self.allocator, self.allocator.last
        return {"mode": a.mode, "manual": a.manual, "config": vars(a.cfg),
                "weights": d.weights if d else {}, "cash": d.cash if d else 1.0,
                "reasons": d.reasons if d else {}, "killed": dict(a.killed),
                "posterior": d.posterior if d else {}, "ts": d.ts if d else 0.0,
                "history": a.history[-30:], "capital": self.last_capital}

    def state(self) -> dict:
        from .execlog import render as exec_render
        out = {"ts": time.time(), "allocation": self.allocation_state(), "strategies": {},
               "equity": {}, "execution": None, "execution_text": "", "tuning": self.tuning,
               "registry": [], "alerts": self.alerts[-20:]}
        for name, bot in self.bots.items():
            st = bot.state()
            rid, verdict = self.verdict_of(name)
            books = st["books"]
            out["strategies"][name] = {
                "title": {"bounce": "Bounce-short", "carry": "Funding carry"}.get(name, name),
                "venue": venue(self.cfg) if name == "bounce" else "hyperliquid+kraken",
                "mode": st["mode"], "real_unlocked": st["real_unlocked"],
                "real_locked_reason": st.get("real_locked_reason", ""),
                "registry_id": rid, "verdict": verdict,
                "evidence": self.strategies.get(name) or {},
                "capital": getattr(bot, "real_capital", None),
                "real": {k: books["real"].get(k) for k in ("equity", "starting_equity", "return_pct", "halted", "drawdown")}
                | {"open": books["real"]["summary"]["open_positions"], "trades": books["real"]["summary"]["trades"],
                   "realized": books["real"]["summary"]["realized_pnl"]},
                "sim": {k: books["sim"].get(k) for k in ("equity", "starting_equity", "return_pct", "halted", "drawdown")}
                | {"open": books["sim"]["summary"]["open_positions"], "trades": books["sim"]["summary"]["trades"],
                   "realized": books["sim"]["summary"]["realized_pnl"]},
                "track_record": track_record_line(books["sim"].get("closed_trades") or []),
                "reconcile": st.get("reconcile"),
                "positions": [dict(p, book=b) for b in ("real", "sim") for p in books[b].get("positions", [])],
                "decisions": st.get("decisions", [])[:8],
                "strategy": st.get("strategy", {}),
            }
            out["equity"][name] = st.get("equity_curve", [])
            log = getattr(bot, "execlog", None)
            if log is not None and log.enabled and out["execution"] is None:
                s = self.exec_summary(log.path)
                out["execution"], out["execution_text"] = s, exec_render(s)
        out["registry"] = [{"id": r["id"], "verdict": r["verdict"], "title": r["title"],
                            "result": str(r["result"])[:220], "dsr": r.get("dsr"), "psr": r.get("psr"),
                            "trials_run": r.get("trials_run")} for r in self.registry()]
        out["research"] = self.research()
        return out

    def research(self, max_age_s: float = 60.0) -> Optional[dict]:
        """Collector and out-of-sample tracker status, read from state."""
        if not self.state_dir:
            return None
        ts, cached = self._research_cache
        if cached is not None and time.time() - ts < max_age_s:
            return cached
        try:
            from .vrp_collect import status
            cached = status(Path(self.state_dir))
            cached["orb"] = orb_state(self.state_dir)
            try:
                from .macro_bot import report as macro_report, trades_file as macro_file
                cached["macro"] = macro_report(self.state_dir) if macro_file(self.state_dir).exists() else None
            except Exception:                         # noqa: BLE001
                cached["macro"] = None
            try:
                from .book_recorder import status as book_status
                cached["books"] = book_status(Path(self.state_dir))
            except Exception:                         # noqa: BLE001
                cached["books"] = {}
            try:
                from .hype_scanner import status as hype_status
                cached["hype"] = hype_status(Path(self.state_dir))
            except Exception:                         # noqa: BLE001
                cached["hype"] = {}
        except Exception as exc:                  # noqa: BLE001
            logger.warning("research status unavailable: %s", exc)
            cached = None
        self._research_cache = (time.time(), cached)
        return cached


async def allocation_loop(desk: Desk, every_s: int = 3600) -> None:
    while True:
        try:
            await desk.allocation_cycle()
        except Exception as exc:
            logger.exception("allocation cycle failed: %s", exc)
        await asyncio.sleep(every_s)


def dash_hosts(flags, env: dict) -> set[str]:
    """Hosts the dashboard answers to besides loopback: --allow-host flags
    and CRYPTOBOT_DASH_HOSTS (comma-separated; `./desk.sh remote` writes
    the Tailscale name there so one HTTPS address serves phone and desktop)."""
    out = {h.strip().lower() for h in (flags or []) if h.strip()}
    out |= {h.strip().lower() for h in (env.get("CRYPTOBOT_DASH_HOSTS") or "").split(",") if h.strip()}
    return out


def create_desk_app(bots: dict, token: Optional[str], extra_hosts: Optional[set] = None,
                    desk: Optional[Desk] = None):
    import secrets as _s
    from fastapi import FastAPI
    from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
    from .dashboard import LOOPBACK_HOSTS, create_app, gated_set_mode

    app = FastAPI(title="Trading Desk", docs_url=None, redoc_url=None)
    allowed = LOOPBACK_HOSTS | (extra_hosts or set())

    @app.middleware("http")
    async def guard(request: Request, call_next):
        host = (request.headers.get("host") or "").split(":")[0].lower()
        if host and host not in allowed:
            return JSONResponse({"error": "host not allowed"}, status_code=421)
        if token and request.url.path.startswith("/api/"):
            sent = request.headers.get("x-dashboard-token") or request.query_params.get("t") or ""
            if not _s.compare_digest(sent, token):
                return JSONResponse({"error": "bad or missing token"}, status_code=401)
        return await call_next(request)

    @app.get("/api/summary")
    async def api_summary() -> dict:
        return summary(bots)

    @app.get("/api/desk")
    async def api_desk() -> dict:
        return desk.state() if desk else {"error": "no desk"}

    @app.get("/health")
    async def health() -> dict:
        return desk.health() if desk else {"ok": True}

    @app.post("/api/allocation")
    async def api_allocation(request: Request):
        if desk is None:
            return JSONResponse({"error": "no desk"}, status_code=400)
        body = await request.json()
        mode = body.get("mode")
        if mode == "manual" or body.get("weights"):
            ok, why = desk.allocator.set_manual(body.get("weights") or {})
            if not ok:
                return JSONResponse({"error": why}, status_code=400)
        elif mode:
            ok, why = desk.allocator.set_mode(mode)
            if not ok:
                return JSONResponse({"error": why}, status_code=400)
        return await desk.allocation_cycle()

    @app.post("/api/resume")
    async def api_resume(request: Request):
        if desk is None:
            return JSONResponse({"error": "no desk"}, status_code=400)
        name = (await request.json()).get("strategy")
        bot = bots.get(name)
        if bot is None:
            return JSONResponse({"error": "unknown strategy"}, status_code=404)
        desk.allocator.resume(name, float(bot.state()["books"]["real"]["equity"]))
        desk._note(f"RESUME {name}: operator cleared the drawdown kill")
        return await desk.allocation_cycle()

    @app.post("/api/strategy_mode")
    async def api_strategy_mode(request: Request):
        body = await request.json()
        bot = bots.get(body.get("strategy"))
        if bot is None:
            return JSONResponse({"error": "unknown strategy"}, status_code=404)
        ok, why = await gated_set_mode(bot, body.get("mode", "sim"))
        if not ok:
            return JSONResponse({"error": why}, status_code=400)
        return {"ok": True, "mode": bot.mode}

    @app.get("/", response_class=HTMLResponse)
    async def index() -> str:
        from .desk_page import PAGE
        return PAGE if desk else SUMMARY_PAGE

    def slash_redirect(prefix: str):
        async def _slash(request: Request):
            q = f"?{request.url.query}" if request.url.query else ""
            return RedirectResponse(f"/{prefix}/{q}")
        return _slash

    for name, bot in bots.items():
        app.add_api_route(f"/{name}", slash_redirect(name), include_in_schema=False)
        app.mount(f"/{name}", create_app(bot, token=token, extra_hosts=extra_hosts))
    return app


# ---------------------------------------------------------------- preflight

def venue(cfg: dict) -> str:
    return cfg.get("perp", {}).get("venue", "hyperliquid")


def capital_plan(cfg: dict) -> dict:
    """Where the real bankroll has to sit, per venue, for both strategies
    at their configured sizes."""
    from .carry_bot import allocation
    carry = cfg.get("carry", {})
    perp = cfg.get("perp", {})
    bank = float(cfg.get("risk", {}).get("bankroll_usd", 1000))
    c_share, b_share = allocation(cfg, "carry"), allocation(cfg, "bounce_short")
    lev = float(carry.get("perp_leverage", 1.0))
    deployed = int(carry.get("top_n", 3)) * float(carry.get("slot_fraction", 0.30))
    carry_notional = c_share * bank * deployed / (1 + 1 / lev)
    if venue(cfg) == "coinbase":
        from .execution.coinbase_futures import US_COINS
        n_coins = len(perp.get("coins") or US_COINS)
        default_cap = 500.0
    elif venue(cfg) == "kalshi":
        from .execution.kalshi_perps import US_COINS as K_COINS
        n_coins = len(perp.get("coins") or K_COINS)
        default_cap = 500.0
    elif venue(cfg) == "kraken":
        from .execution.kraken_margin import US_COINS as KR_COINS
        n_coins = len(perp.get("coins") or KR_COINS)
        default_cap = 500.0
    else:
        n_coins = len(perp.get("coins") or range(18))
        default_cap = 50.0
    slot = b_share * bank / n_coins
    alloc = cfg.get("allocator") or {}
    floor = float(alloc.get("learning_floor", 0.5)) if alloc.get("mode", "auto") == "auto" else 1.0
    return {
        "bankroll": bank, "venue": venue(cfg),
        # what the allocator actually deploys per slot while learning
        "live_slot": slot * floor, "deploy_fraction": floor,
        "carry_capital": c_share * bank,
        "bounce_capital": b_share * bank,
        "bounce_slot": slot,
        # carry's spot leg, plus the bounce-short when it shorts on Kraken margin
        "kraken_usd": carry_notional + (b_share * bank if venue(cfg) == "kraken" else 0.0),
        "hyperliquid_usdc": carry_notional / lev + (b_share * bank if venue(cfg) == "hyperliquid" else 0.0),
        "coinbase_usd": b_share * bank if venue(cfg) == "coinbase" else 0.0,
        "kalshi_usd": b_share * bank if venue(cfg) == "kalshi" else 0.0,
        "max_trade_usd": float(perp.get("max_trade_usd", default_cap)),
        "largest_order": max(carry_notional / max(1, int(carry.get("top_n", 3))), slot),
    }


async def order_previews(env: dict, max_trade_usd: float) -> list[dict]:
    """With a Coinbase key present, ask the venue to price one contract of
    each coin without placing anything: proves the key, the futures
    account and each product's tradability end to end."""
    from .execution.coinbase_futures import CONTRACTS, CoinbaseExecConfig, CoinbaseFuturesExecutor
    ex = CoinbaseFuturesExecutor(CoinbaseExecConfig(max_trade_usd=max_trade_usd),
                                 key_name=env["CRYPTOBOT_COINBASE_KEY_NAME"],
                                 key_secret=env["CRYPTOBOT_COINBASE_KEY_SECRET"])
    out = []
    for coin in CONTRACTS:
        try:
            out.append(await ex.preview(coin))
        except Exception as exc:
            out.append({"coin": coin, "errs": [str(exc)], "tradable": False})
    return out


def preview_checks(previews: list[dict]) -> list[tuple[str, bool, str]]:
    checks = []
    for p in previews:
        ok = bool(p.get("tradable")) and not p.get("errs")
        why = "; ".join(str(e) for e in p.get("errs") or []) or f"status {p.get('status')}"
        detail = (f"1 contract = ${p.get('order_total', 0):,.2f}, fee ${p.get('commission', 0):.2f}, "
                  f"margin ${p.get('margin', 0):,.2f}") if ok else why
        checks.append((f"Coinbase will accept a {p['coin']} order", ok, detail))
    return checks


async def kalshi_contract_prices(cfg: dict, env: dict) -> dict:
    """Live dollar size per Kalshi contract, which markets are inactive,
    and (with a key) whether perps are enabled for the account."""
    from .data.kalshi_perps import KalshiMarketData
    from .execution.kalshi_perps import CONTRACTS, KalshiExecConfig, KalshiPerpsExecutor
    base = cfg.get("perp", {}).get("kalshi_base_url", KalshiExecConfig.base_url)
    md = KalshiMarketData(base_url=base)
    try:
        mids = await md.all_mids()
        active = set(await md.universe())
    finally:
        await md.close()
    out = {c: mids[c] * CONTRACTS[c].units_per_contract for c in CONTRACTS if c in mids}
    out["_inactive"] = [c for c in CONTRACTS if c not in active]
    out["_enabled"] = None
    if env.get("CRYPTOBOT_KALSHI_KEY_ID") and env.get("CRYPTOBOT_KALSHI_KEY_PEM"):
        ex = KalshiPerpsExecutor(KalshiExecConfig(base_url=base), key_id=env["CRYPTOBOT_KALSHI_KEY_ID"],
                                 key_pem=env["CRYPTOBOT_KALSHI_KEY_PEM"])
        try:
            out["_enabled"] = await ex.enabled()
        except Exception as exc:
            logger.warning("kalshi /margin/enabled failed: %s", exc)
            out["_enabled"] = False
        finally:
            await ex.close_client()
    return out


async def kraken_margin_prices(cfg: dict, env: dict) -> dict:
    """Kraken spot-margin preflight inputs: the dollar value of each
    coin's minimum order, the venue's cost at the configured tier, and
    (with a key) a validate-only short per coin."""
    from .data.kraken_margin import KrakenMarginData
    from .execution.kraken_margin import US_COINS as KR_COINS, KrakenMarginConfig, KrakenMarginExecutor
    from .perp_bot import kraken_costs
    perp = cfg.get("perp", {})
    coins = tuple(perp.get("coins") or KR_COINS)
    md = KrakenMarginData(coins=coins)
    ex = KrakenMarginExecutor(KrakenMarginConfig(max_trade_usd=float(perp.get("max_trade_usd", 500)),
                                                 leverage=int(perp.get("kraken_leverage", 2))),
                              key=env.get("CRYPTOBOT_KRAKEN_KEY", ""), secret=env.get("CRYPTOBOT_KRAKEN_SECRET", ""),
                              coins=coins)
    out: dict = {}
    try:
        mids = await md.all_mids()
        from .execution.kraken_margin import units
        for c in coins:
            if c in mids:
                info = await ex._pair_info(c)
                out[c] = info["ordermin"] * mids[c] / units(c)
        fee, fund = kraken_costs(perp)
        out["_costs"] = {"tier": int(perp.get("kraken_fee_tier", 1)), "fee": fee, "borrow_day": -fund}
        if ex.has_key:
            plan = capital_plan(cfg)
            out["_validate"] = [await ex.validate_short(c, max(plan["live_slot"], out.get(c, 0.0) * 1.05), mids[c])
                                for c in coins if c in mids]
    finally:
        await md.close()
        await ex.close_client()
    return out


async def contract_prices() -> dict:
    """Live dollar size of one Coinbase contract per coin, and the
    overnight short margin rate that decides how much of a slot it uses."""
    from .data.coinbase_futures import CoinbaseMarketData
    from .execution.coinbase_futures import CONTRACTS
    md = CoinbaseMarketData()
    try:
        mids = await md.all_mids()
        margins = await md.margin_rates()
    finally:
        await md.close()
    out = {c: mids[c] * CONTRACTS[c].units_per_contract for c in CONTRACTS if c in mids}
    out["_margin"] = margins
    return out


def preflight(cfg: dict, env: dict, balances: Optional[dict] = None,
              contract_usd: Optional[dict] = None) -> list[tuple[str, bool, str]]:
    """Checklist for real money. `balances` = {"kraken_usd": x,
    "hyperliquid_usdc": y, "coinbase_usd": z} when they could be read;
    `contract_usd` = live dollar size per Coinbase contract."""
    plan = capital_plan(cfg)
    perp, carry = cfg.get("perp", {}), cfg.get("carry", {})
    carry_on = plan["carry_capital"] > 0
    checks = [
        ("perp.live is true", bool(perp.get("live")), "set perp.live: true in the config"),
        ("CRYPTOBOT_ARM_LIVE=yes", env.get("CRYPTOBOT_ARM_LIVE", "").lower() == "yes",
         "export CRYPTOBOT_ARM_LIVE=yes"),
    ]
    if plan["venue"] == "kalshi":
        checks.append(("Kalshi API key id + private key PEM",
                       bool(env.get("CRYPTOBOT_KALSHI_KEY_ID") and env.get("CRYPTOBOT_KALSHI_KEY_PEM")),
                       "export CRYPTOBOT_KALSHI_KEY_ID / _KEY_PEM (Ed25519 or RSA key from "
                       "kalshi.com/account/profile; perps access is enabled per member)"))
    elif plan["venue"] == "kraken":
        checks.append(("Kraken API key + secret for spot margin",
                       bool(env.get("CRYPTOBOT_KRAKEN_KEY") and env.get("CRYPTOBOT_KRAKEN_SECRET")),
                       "export CRYPTOBOT_KRAKEN_KEY / _SECRET: query funds, query orders, create & modify "
                       "orders, NEVER withdrawal; US margin unlocked in Kraken Pro (Kraken Derivatives US)"))
    elif plan["venue"] == "coinbase":
        checks.append(("Coinbase CDP API key (ES256) name + secret",
                       bool(env.get("CRYPTOBOT_COINBASE_KEY_NAME") and env.get("CRYPTOBOT_COINBASE_KEY_SECRET")),
                       "export CRYPTOBOT_COINBASE_KEY_NAME / _SECRET: a CDP key with trade permission "
                       "only, ECDSA (not Ed25519), futures enabled on the account"))
    else:
        checks.append(("Hyperliquid wallet key",
                       bool(env.get(perp.get("private_key_env", "CRYPTOBOT_PRIVATE_KEY"))),
                       "export CRYPTOBOT_PRIVATE_KEY (a dedicated wallet, not your main one)"))
    if carry_on:
        checks += [
            ("carry.live is true", bool(carry.get("live")), "set carry.live: true (Kraken spot leg)"),
            ("Kraken API key + secret", bool(env.get("CRYPTOBOT_KRAKEN_KEY") and env.get("CRYPTOBOT_KRAKEN_SECRET")),
             "export CRYPTOBOT_KRAKEN_KEY / _SECRET (trade + query permissions, NO withdrawal)"),
        ]
    checks.append(("orders fit under max_trade_usd", plan["largest_order"] <= plan["max_trade_usd"],
                   f"largest planned order ${plan['largest_order']:.2f} > perp.max_trade_usd "
                   f"${plan['max_trade_usd']:.2f}: orders would be capped and positions undersized"))
    if plan["venue"] == "coinbase" and contract_usd:
        from .execution.coinbase_futures import effective_fee, CONTRACTS
        margins = contract_usd.get("_margin", {}) or {}
        sizes = {c: v for c, v in contract_usd.items() if c in CONTRACTS}
        # A slot must cover one contract's overnight short margin, not just its notional.
        need = {c: v * max(1.0, margins.get(c, 1.0)) for c, v in sizes.items()}
        worst_coin = max(need, key=need.get)
        worst = need[worst_coin]
        checks.append((f"each live slot (${plan['live_slot']:.0f} at {100 * plan['deploy_fraction']:.0f}% deployed) "
                       f"buys at least one contract after overnight margin",
                       plan["live_slot"] >= worst,
                       f"{worst_coin}: ${sizes[worst_coin]:,.0f} contract x {100 * margins.get(worst_coin, 1.0):.0f}% "
                       f"overnight short margin = ${worst:,.0f}; with {len(sizes)} coins the bounce-short needs at "
                       f"least ${worst * len(sizes) / max(1e-9, plan['bounce_capital'] / plan['bankroll']) / max(1e-9, plan['deploy_fraction']):,.0f}"))
        for c, v in sizes.items():
            fee = effective_fee(c, v / CONTRACTS[c].units_per_contract)
            checks.append((f"{c}: fee {100 * fee:.2f}%/side, overnight short margin {100 * margins.get(c, 0):.0f}%",
                           fee <= 0.0015,
                           f"the $0.20 per-contract floor on a ${v:,.0f} contract is {100 * fee:.2f}% per side; "
                           f"the rule's +2.76%/trade edge is measured at 0.20-0.30% round trip"))
    if plan["venue"] == "kalshi" and contract_usd:
        # Only the bounce-short's own coins: the contract table also lists
        # markets other strategies trade (US500, BTC), and their size says
        # nothing about whether this one can trade.
        from .execution.kalshi_perps import US_COINS as K_COINS
        coins = tuple(perp.get("coins") or K_COINS)
        sizes = {c: v for c, v in contract_usd.items() if c in coins}
        if sizes:
            worst_coin = max(sizes, key=sizes.get)
            checks.append((f"each live slot (${plan['live_slot']:.0f} at {100 * plan['deploy_fraction']:.0f}% deployed) "
                           f"buys at least one contract",
                           plan["live_slot"] >= sizes[worst_coin],
                           f"{worst_coin}: ${sizes[worst_coin]:,.2f} per contract"))
        inactive = contract_usd.get("_inactive") or []
        if inactive:
            checks.append((f"inactive Kalshi markets excluded: {', '.join(inactive)}", True, ""))
        if contract_usd.get("_enabled") is not None:
            checks.append(("Kalshi perps enabled for this account", bool(contract_usd["_enabled"]),
                           "GET /margin/enabled says no: perps access is rolled out per member; "
                           "ask Kalshi support or use the demo environment (perp.kalshi_base_url)"))
    if plan["venue"] == "kraken" and contract_usd:
        mins = {c: v for c, v in contract_usd.items() if not c.startswith("_")}
        if mins:
            worst_coin = max(mins, key=mins.get)
            checks.append((f"each live slot (${plan['live_slot']:.0f} at {100 * plan['deploy_fraction']:.0f}% deployed) "
                           f"clears Kraken's order minimum",
                           plan["live_slot"] >= mins[worst_coin],
                           f"{worst_coin}: minimum order ${mins[worst_coin]:,.2f}"))
        for v in contract_usd.get("_validate") or []:
            checks.append((f"Kraken accepts a margin short on {v['coin']} (validate only, nothing traded)", v["ok"],
                           v.get("error") or "unlock US margin in Kraken Pro; the pair may not be margin-eligible for US retail"))
        cost = contract_usd.get("_costs")
        if cost:
            checks.append((f"Kraken costs at tier {cost['tier']}: {100 * cost['fee']:.2f}%/side + "
                           f"{100 * cost['borrow_day']:.2f}%/day borrow keep the bounce-short positive",
                           False,
                           "replayed 2022-2026 on DOGE/PEPE/SHIB: -1.03%/trade at tier 1 and +0.37% at tier 12, "
                           "vs +1.92% on Kalshi (registry kraken-margin-venue). Use perp.venue: kalshi"))
    if balances is not None:
        needs = [("kraken_usd", plan["kraken_usd"]), ("hyperliquid_usdc", plan["hyperliquid_usdc"]),
                 ("coinbase_usd", plan["coinbase_usd"]), ("kalshi_usd", plan["kalshi_usd"])]
        for venue_key, need in needs:
            if need <= 0:
                continue
            have = balances.get(venue_key)
            checks.append((f"{venue_key} >= ${need:.2f}", have is not None and have >= need,
                           f"have ${have if have is not None else 0:.2f}, need ${need:.2f}"))
    return checks


async def read_balances(cfg: dict, env: dict) -> dict:
    """Best-effort live balances; a venue that cannot be read is omitted."""
    out = {}
    key = env.get(cfg.get("perp", {}).get("private_key_env", "CRYPTOBOT_PRIVATE_KEY"))
    if key:
        try:
            import httpx
            from eth_account import Account
            addr = Account.from_key(key).address
            async with httpx.AsyncClient(timeout=20) as c:
                r = await c.post("https://api.hyperliquid.xyz/info",
                                 json={"type": "clearinghouseState", "user": addr})
                out["hyperliquid_usdc"] = float(r.json()["marginSummary"]["accountValue"])
        except Exception as exc:
            logger.warning("hyperliquid balance unavailable: %s", exc)
    if env.get("CRYPTOBOT_COINBASE_KEY_NAME") and env.get("CRYPTOBOT_COINBASE_KEY_SECRET"):
        try:
            from .execution.coinbase_futures import CoinbaseExecConfig, CoinbaseFuturesExecutor
            ex = CoinbaseFuturesExecutor(CoinbaseExecConfig(),
                                         key_name=env["CRYPTOBOT_COINBASE_KEY_NAME"],
                                         key_secret=env["CRYPTOBOT_COINBASE_KEY_SECRET"])
            out["coinbase_usd"] = (await ex.balance())["total_usd_balance"]
        except Exception as exc:
            logger.warning("coinbase balance unavailable: %s", exc)
    if env.get("CRYPTOBOT_KALSHI_KEY_ID") and env.get("CRYPTOBOT_KALSHI_KEY_PEM"):
        try:
            from .execution.kalshi_perps import KalshiExecConfig, KalshiPerpsExecutor
            base = cfg.get("perp", {}).get("kalshi_base_url", KalshiExecConfig.base_url)
            ex = KalshiPerpsExecutor(KalshiExecConfig(base_url=base),
                                     key_id=env["CRYPTOBOT_KALSHI_KEY_ID"], key_pem=env["CRYPTOBOT_KALSHI_KEY_PEM"])
            try:
                out["kalshi_usd"] = (await ex.balance())["total_usd_balance"]
            finally:
                await ex.close_client()
        except Exception as exc:
            logger.warning("kalshi balance unavailable: %s", exc)
    if env.get("CRYPTOBOT_KRAKEN_KEY") and env.get("CRYPTOBOT_KRAKEN_SECRET"):
        try:
            from .execution.kraken_spot import KrakenSpotExecutor, SpotExecConfig
            ex = KrakenSpotExecutor(SpotExecConfig())
            ex._key, ex._secret = env["CRYPTOBOT_KRAKEN_KEY"], env["CRYPTOBOT_KRAKEN_SECRET"]
            bal = await ex.balance()
            out["kraken_usd"] = float(bal.get("ZUSD", 0.0)) + float(bal.get("USD", 0.0))
            if venue(cfg) == "kraken":           # margin collateral counts at equity, not just cash
                from .execution.kraken_margin import KrakenMarginConfig, KrakenMarginExecutor
                mx = KrakenMarginExecutor(KrakenMarginConfig(), client=ex._client,
                                          key=ex._key, secret=ex._secret)
                out["kraken_usd"] = (await mx.balance())["total_usd_balance"] or out["kraken_usd"]
            await ex.close()
        except Exception as exc:
            logger.warning("kraken balance unavailable: %s", exc)
    return out


def real_mode_now(cfg: dict, env: dict, state_dir: Path) -> bool:
    """Whether the running desk trades the bounce-short for real: the saved choice, and still armed."""
    try:
        want = json.loads((Path(state_dir) / "perp_mode.json").read_text()).get("mode")
    except (OSError, ValueError):
        return False
    return want == "real" and bool(cfg.get("perp", {}).get("live")) and env.get("CRYPTOBOT_ARM_LIVE", "").lower() == "yes"


async def real_gate(cfg: dict, env: dict) -> tuple[bool, str]:
    """May the bounce-short be switched to real? The preflight, enforced.
    Fails closed: a balance or price that cannot be read is a no. Asked only
    when switching to real, so it can never stand between an open position
    and its stop."""
    if venue(cfg) != "kalshi":
        return True, ""                      # the other venues keep the executor's own arming check
    from .execution.kalshi_perps import US_COINS as K_COINS
    coins = tuple(cfg.get("perp", {}).get("coins") or K_COINS)
    try:
        sizes = await kalshi_contract_prices(cfg, env)
    except Exception as exc:                 # noqa: BLE001
        return False, f"preflight could not read Kalshi's prices ({exc}); try again"
    missing = [c for c in coins if c not in sizes]
    if missing:
        return False, f"preflight: no Kalshi price for {', '.join(missing)}; try again"
    balances = await read_balances(cfg, env)
    if "kalshi_usd" not in balances:
        return False, "preflight could not read the perps balance; try again"
    bad = [f"{name} ({fix})" for name, ok, fix in preflight(cfg, env, balances, sizes) if not ok]
    return (not bad), ("preflight not passed: " + "; ".join(bad) if bad else "")


def render_preflight(cfg: dict, checks: list, real_now: bool = False) -> str:
    plan = capital_plan(cfg)
    out = [f"real bankroll ${plan['bankroll']:.2f}: carry ${plan['carry_capital']:.2f}, "
           f"bounce-short ${plan['bounce_capital']:.2f} on {plan['venue']}"]
    if plan["kraken_usd"] > 0:
        what = "carry spot leg" + (" + bounce-short margin collateral" if plan["venue"] == "kraken" else "")
        out.append(f"  fund Kraken with >= ${plan['kraken_usd']:.2f} USD ({what})")
    if plan["hyperliquid_usdc"] > 0:
        out.append(f"  fund Hyperliquid with >= ${plan['hyperliquid_usdc']:.2f} USDC")
    if plan["coinbase_usd"] > 0:
        out.append(f"  fund Coinbase with >= ${plan['coinbase_usd']:.2f} USD (swept to the futures account automatically)")
    if plan["kalshi_usd"] > 0:
        out.append(f"  fund Kalshi with >= ${plan['kalshi_usd']:.2f} USD (transfer to the perps balance)")
    out.append("")
    for name, ok, fix in checks:
        out.append(f"  [{'ok' if ok else '  '}] {name}" + ("" if ok else f"  -> {fix}"))
    ready = all(ok for _, ok, _ in checks)
    out.append("\nREADY for real money" if ready else "\nNOT ready: switching the bounce-short to real is refused until every box is ticked")
    if real_now:
        out.append("The bounce-short is in REAL mode now: its next signal sends real orders."
                   + ("" if ready else " It was switched on earlier; ./desk.sh paper stops new real trades."))
    return "\n".join(out)


# --------------------------------------------------------------------- main

def build(cfg: dict, state_dir: Path) -> dict:
    """Every strategy runs a paper book (the lab); the allocator decides
    which get real capital. Carry stays paper-only in the US: its real
    legs need Hyperliquid and Kraken keys that are never armed here, and
    the allocator gives an unarmed strategy nothing."""
    from . import carry_bot, perp_bot
    bots = {"bounce": perp_bot.build(cfg, state_dir)}
    if cfg.get("carry", {}).get("paper", True):
        bots["carry"] = carry_bot.build(cfg, state_dir)
    return bots


def attach_alerts(bots: dict):
    """The webhook alerter, hooked into every bot's journal."""
    from .alerts import Alerter
    alerter = Alerter()
    if alerter.enabled:
        for name, bot in bots.items():
            bot.journal.on_record.append(alerter.hook(name))
        logger.info("alerts on: real fills, exits, reconcile mismatches, halts")
    return alerter


async def clock_skew_s(url: str = "https://api.elections.kalshi.com/trade-api/v2/exchange/status", client=None) -> float:
    """This machine's clock minus the server's (from the HTTP Date header,
    1-second resolution; the request's round trip is split evenly)."""
    import email.utils
    import time
    import httpx
    c = client or httpx.AsyncClient(timeout=10)
    try:
        t0 = time.time()
        r = await c.get(url)
        t1 = time.time()
    finally:
        if client is None:
            await c.aclose()
    server = email.utils.parsedate_to_datetime(r.headers["date"]).timestamp()
    return (t0 + t1) / 2 - (server + 0.5)          # Date truncates to the second: its midpoint is +0.5 s


def skew_check(skew: float) -> tuple[str, bool, str]:
    return (f"server clock within 2 s of Kalshi's (off by {skew:+.1f} s)", abs(skew) <= 2.0,
            "sync the clock: timedatectl set-ntp true && systemctl restart systemd-timesyncd, then timedatectl "
            "(signed requests carry a timestamp, and the bots time bar closes and 09:35 sessions by this clock)")


async def _main(args) -> int:
    import yaml
    cfg = yaml.safe_load(args.config.read_text()) or {}
    if args.preflight:
        env = dict(os.environ)
        balances = await read_balances(cfg, env)
        sizes = None
        extra: list = []
        if venue(cfg) == "kalshi":
            try:
                sizes = await kalshi_contract_prices(cfg, env)
            except Exception as exc:
                logger.warning("kalshi contract prices unavailable: %s", exc)
        if venue(cfg) == "kraken":
            try:
                sizes = await kraken_margin_prices(cfg, env)
            except Exception as exc:
                logger.warning("kraken margin checks unavailable: %s", exc)
        if venue(cfg) == "coinbase":
            try:
                sizes = await contract_prices()
            except Exception as exc:
                logger.warning("contract prices unavailable: %s", exc)
            if env.get("CRYPTOBOT_COINBASE_KEY_NAME") and env.get("CRYPTOBOT_COINBASE_KEY_SECRET"):
                extra = preview_checks(await order_previews(
                    env, float(cfg.get("perp", {}).get("max_trade_usd", 500))))
        try:
            extra.append(skew_check(await clock_skew_s()))
        except Exception as exc:
            logger.warning("clock check unavailable: %s", exc)
        print(render_preflight(cfg, preflight(cfg, env, balances or None, sizes) + extra,
                               real_mode_now(cfg, env, args.state_dir)))
        return 0
    args.state_dir.mkdir(parents=True, exist_ok=True)
    bots = build(cfg, args.state_dir)
    if "bounce" in bots:
        bots["bounce"].real_gate = lambda: real_gate(cfg, dict(os.environ))
    alerter = attach_alerts(bots)
    if args.digest:
        print(digest(bots, since=time.time() - 86400, state_dir=args.state_dir))
        for b in bots.values():
            await b.close()
        await alerter.close()
        return 0
    token = args.token or os.environ.get("CRYPTOBOT_DASH_TOKEN") or secrets.token_urlsafe(16)
    import uvicorn
    desk = Desk(bots, cfg, args.state_dir, alerter)
    app = create_desk_app(bots, token, dash_hosts(args.allow_host, os.environ), desk=desk)
    shown = "localhost" if args.host in ("0.0.0.0", "127.0.0.1") else args.host
    logger.info("desk dashboard: http://%s:%d/?t=%s", shown, args.port, token)
    server = uvicorn.Server(uvicorn.Config(app, host=args.host, port=args.port, log_level="warning"))
    alerter.fire(f"desk up: {', '.join(bots)}; venue {venue(cfg)}; "
                 f"real {'ARMED' if any(getattr(b, 'real_armed', False) for b in bots.values()) else 'locked'}")
    tasks = [b.run_forever() for b in bots.values()] + [server.serve(), allocation_loop(desk)]
    coll = cfg.get("collectors") or {}
    if coll.get("enabled"):
        from .vrp_collect import collector_loop
        hh, mm = (str(coll.get("at_utc", "21:15")).split(":") + ["0"])[:2]
        tasks.append(collector_loop(args.state_dir, int(hh), int(mm)))
        logger.info("collectors on: IBIT option surface and Kalshi hourly candles daily at %s:%s UTC", hh, mm)
    ob = (coll.get("orderbook") or {}) if coll.get("enabled") else {}
    if ob.get("enabled"):
        from .book_recorder import DEFAULT_TICKERS, BookRecorder
        rec = BookRecorder(args.state_dir, tickers=tuple(ob.get("tickers") or DEFAULT_TICKERS),
                           interval_s=float(ob.get("interval_s", 15)))
        tasks.append(rec.run_forever())
        logger.info("order-book recorder on: %d tickers every %ss", len(rec.tickers), ob.get("interval_s", 15))
    hy = (coll.get("hype") or {}) if coll.get("enabled") else {}
    if hy.get("enabled"):
        from .hype_scanner import HypeScanner
        hs = HypeScanner(args.state_dir, interval_s=float(hy.get("interval_s", 3600)))
        tasks.append(hs.run_forever())
        logger.info("hype scanner on: %d coins every %ss", len(hs.tracked), hy.get("interval_s", 3600))
    macro_cfg = (cfg.get("brokers") or {}).get("alpaca", {}).get("macro") or {}
    if macro_cfg.get("enabled", True) and os.environ.get("CRYPTOBOT_ALPACA_KEY_ID") and os.environ.get("CRYPTOBOT_ALPACA_SECRET_KEY"):
        from .macro_bot import MacroBot
        mbot = MacroBot(args.state_dir, macro_cfg)
        tasks.append(mbot.run_forever())
        logger.info("macro paper pilot on %s: %s mode", mbot.symbol, mbot.mode)
    orb_cfg = (cfg.get("brokers") or {}).get("alpaca", {}).get("orb") or {}
    if orb_cfg.get("enabled", True) and os.environ.get("CRYPTOBOT_ALPACA_KEY_ID") and os.environ.get("CRYPTOBOT_ALPACA_SECRET_KEY"):
        from .orb_bot import OrbBot
        orb = OrbBot(args.state_dir, orb_cfg)
        tasks.append(orb.run_forever())
        logger.info("opening-range paper pilot on %s: %s mode", orb.symbol, orb.mode)
    if alerter.enabled:
        d = cfg.get("desk", {}).get("digest_utc", "00:30")
        hh, mm = (int(x) for x in str(d).split(":"))
        tasks.append(digest_loop(bots, alerter, hh, mm, state_dir=args.state_dir))
    if (cfg.get("meme_judge") or {}).get("enabled") and args.state_dir:
        from .meme_judge import MemeJudge
        tasks.append(MemeJudge(Path(args.state_dir)).run_forever())
        logger.info("meme judge on (PAPER ONLY): new solana/base pools, verdicts in state/meme")
    fav = cfg.get("favourite") or {}
    if fav.get("enabled") and args.state_dir:
        from .favourite_bot import FavConfig, FavouriteBot
        fbot = FavouriteBot(Path(args.state_dir), FavConfig.from_dict(fav))
        tasks.append(fbot.run_forever())
        logger.info("kalshi daily favourite on: %s", fbot.live_gate()[1])
    dtc = cfg.get("daytrade") or {}
    if dtc.get("enabled") and args.state_dir:
        from .daytrade_bot import DayTradeBot
        dbot = DayTradeBot(Path(args.state_dir), dtc)
        tasks.append(dbot.run_forever())
        logger.info("day trading bot on (PAPER ONLY): %s x %s", ",".join(dbot.assets), ",".join(dbot.variants))
    if args.state_dir:
        from .strategy_runner import build as build_runner
        runner = build_runner(cfg, Path(args.state_dir))
        if runner is not None:
            tasks.append(runner.run_forever(alerter))
            logger.info("strategy runner on: %s", ", ".join(f"{n} ({runner.stage(n)})" for n in runner.specs))
    if args.state_dir:
        from .tournament import build as build_tournament
        tour = build_tournament(cfg, Path(args.state_dir))
        if tour is not None:
            tasks.append(tour.run_forever(alerter))
            logger.info("paper tournament on (PAPER ONLY): %d variants", len(tour.book.roster()["active"]))
    if args.state_dir:
        from .review import review_loop
        tasks.append(review_loop(Path(args.state_dir), alerter))
        logger.info("weekly review on: Mondays 13:10 UTC through the alerter, warning check daily")
    try:
        await asyncio.gather(*tasks)
    finally:
        for b in bots.values():
            await b.close()
        await alerter.close()
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="carry + bounce-short trading desk")
    ap.add_argument("--config", type=Path, default=Path("cryptobot_config.yaml"))
    ap.add_argument("--state-dir", type=Path, default=Path("state"))
    ap.add_argument("--digest", action="store_true",
                    help="print today's digest from the saved books and exit")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--token", default=None, help="dashboard token (default: random, or $CRYPTOBOT_DASH_TOKEN)")
    ap.add_argument("--allow-host", action="append",
                    help="extra Host header to accept, e.g. your server's name (repeatable)")
    ap.add_argument("--preflight", action="store_true")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    return asyncio.run(_main(args))


if __name__ == "__main__":
    raise SystemExit(main())
