"""One status bundle a day, no secrets, for a reader who is not on the server.

Collects what an operator otherwise pastes by hand: every book's open
positions and closed trades, each bot's report, and how long ago each
bot last wrote its state (a stopped bot shows as stale). Writes
<out>/status.md (readable) and <out>/status.json (positions and trades).
deploy/push_desk_status.sh pushes the bundle to the branch desk/status,
and refuses while the GitHub repo is public.

    python -m cryptobot.status_export --state state --out state/export

What is never in the bundle: .env, keys, the dashboard token, logs (the
desk logs the dashboard URL with its token). Every text section also
goes through scrub(), which blanks anything shaped like a key or token.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import io
import json
import re
import time
from pathlib import Path
from typing import Callable, Optional

# Files whose age says whether a bot is alive (relative to the state dir).
# Names ending in "(on trades)" write only when they trade, so their age
# is not a liveness check and is never flagged stale.
HEARTBEATS = {
    "bounce-short real book": "cryptobot_real_portfolio.json",
    "bounce-short paper book": "cryptobot_sim_portfolio.json",
    "execution log": "execution.jsonl",
    "order-book recorder": "books",
    "hype scanner": "hype",
    "IBIT option surface": "options",
    "day trading bot": "daytrade",
    "ORB pilot": "orb",
    "macro bot (on trades)": "macro_bot",
    "meme judge": "meme",
    "favourite bot": "favourite",
    "KXBTCD daily collector": "binaries_daily",
    "Kalshi hourly perp candles": "kalshi_hourly",
}

# Recorders whose forward tests count days of data: which days are on
# file, and the holes (runs of GAP_DAYS or more missing days).
COVERAGE = {
    "order-book recorder": "books",
    "hype scanner": "hype",
    "IBIT option surface": "options/ibit.jsonl",
    "meme judge": "meme/verdicts.jsonl",
    "day trading bot binaries": "daytrade/binaries.jsonl",
    "ORB pilot": "orb/sessions.jsonl",
}
GAP_DAYS = 4
_DAY = re.compile(r"\d{4}-\d{2}-\d{2}")
_ROW_DAY = re.compile(r'"(?:date|day)":\s*"(\d{4}-\d{2}-\d{2})|"(?:ts|t|time|at|entry_ts)":\s*(1\d{9}(?:\.\d+)?)')

_SECRET = [
    (re.compile(r"-----BEGIN[^-]*-----.*?-----END[^-]*-----", re.S), "[key removed]"),
    (re.compile(r"([?&](?:t|token)=)[^\s&\"']+"), r"\1[removed]"),
    (re.compile(r"(?i)((?:key|secret|token|password|pem|webhook)[\w-]*\s*[=:]\s*)\S+"), r"\1[removed]"),
    (re.compile(r"https://(?:discord(?:app)?\.com|hooks\.slack\.com)/\S+"), "[webhook removed]"),
    (re.compile(r"\b[A-Za-z0-9+/_-]{40,}={0,2}"), "[long token removed]"),
]


def scrub(text: str) -> str:
    for pat, rep in _SECRET:
        text = pat.sub(rep, text)
    return text


def newest_mtime(p: Path) -> Optional[float]:
    if not p.exists():
        return None
    if p.is_file():
        return p.stat().st_mtime
    ts = [f.stat().st_mtime for f in p.rglob("*") if f.is_file()]
    return max(ts) if ts else None


def heartbeats(state: Path, now: Optional[float] = None) -> list[dict]:
    now = now or time.time()
    out = []
    for name, rel in HEARTBEATS.items():
        m = newest_mtime(state / rel)
        out.append({"name": name, "path": rel, "age_h": None if m is None else round((now - m) / 3600, 1)})
    return out


def days_on_file(p: Path) -> set[str]:
    """UTC days with data: from day-named files (books/<T>/<day>.jsonl,
    hype/<day>.jsonl), else from each row's date or epoch timestamp."""
    if not p.exists():
        return set()
    files = [p] if p.is_file() else sorted(p.rglob("*.jsonl"))
    days: set[str] = set()
    for f in files:
        if _DAY.fullmatch(f.stem):
            days.add(f.stem)
            continue
        try:
            with f.open(errors="replace") as fh:
                for line in fh:
                    m = _ROW_DAY.search(line)
                    if m:
                        days.add(m.group(1) or dt.datetime.fromtimestamp(float(m.group(2)), dt.timezone.utc).date().isoformat())
        except OSError:
            continue
    return days


def holes(days: set[str], min_missing: int = GAP_DAYS) -> list[tuple[str, str, int]]:
    """(first missing day, last missing day, n) for each run of at least
    `min_missing` missing days between the first and last day on file."""
    ds = sorted(dt.date.fromisoformat(d) for d in days)
    out = []
    for a, b in zip(ds, ds[1:]):
        n = (b - a).days - 1
        if n >= min_missing:
            out.append(((a + dt.timedelta(days=1)).isoformat(), (b - dt.timedelta(days=1)).isoformat(), n))
    return out


def coverage(state: Path) -> list[dict]:
    out = []
    for name, rel in COVERAGE.items():
        d = days_on_file(state / rel)
        out.append({"name": name, "path": rel, "days": len(d), "first": min(d) if d else None,
                    "last": max(d) if d else None, "holes": holes(d)})
    return out


def book(state: Path, name: str) -> dict:
    p = state / f"cryptobot_{name}_portfolio.json"
    if not p.exists():
        return {"present": False}
    try:
        d = json.loads(p.read_text())
    except (OSError, ValueError):
        return {"present": True, "error": "unreadable"}
    keep_pos = ("symbol", "side", "entry_price", "size_usd", "qty", "opened_at", "stop_loss", "take_profit", "funding_usd")
    keep_closed = ("symbol", "side", "entry_price", "exit_price", "size_usd", "pnl_usd", "opened_at", "closed_at",
                   "exit_reason", "costs_usd", "funding_usd")
    closed = d.get("closed", [])
    return {"present": True, "realized_pnl": d.get("realized_pnl"), "total_costs": d.get("total_costs"),
            "positions": [{k: x.get(k) for k in keep_pos} for x in d.get("positions", [])],
            "closed": [{k: x.get(k) for k in keep_closed} for x in closed[-50:]], "n_closed": len(closed)}


def capture(fn: Callable[[], object]) -> str:
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            fn()
    except SystemExit:
        pass
    except Exception as e:          # noqa: BLE001 - one broken report never blocks the bundle
        buf.write(f"(report failed: {type(e).__name__}: {str(e)[:200]})\n")
    return buf.getvalue().rstrip()


def reports(state: Path) -> dict[str, str]:
    s = str(state)
    out: dict[str, str] = {}

    def add(title, modname, argv):
        def run():
            mod = __import__(f"cryptobot.{modname}", fromlist=["main"])
            mod.main(argv)
        out[title] = capture(run)

    def preflight():
        import sys
        from cryptobot import desk
        old, sys.argv = sys.argv, ["cryptobot.desk", "--state-dir", s, "--preflight"]
        try:
            desk.main()
        finally:
            sys.argv = old
    out["preflight (the real-money checklist)"] = capture(preflight)
    add("weekly review (bounce-short vs backtest, forward tests)", "review", ["--state", s])
    add("kalshi daily favourite", "favourite_bot", ["--state", s, "--report"])
    add("day trading bot (paper)", "daytrade_bot", ["--state", s, "--report"])
    add("ORB pilot (paper)", "orb_bot", ["--state", s, "--report"])
    add("macro bot", "macro_bot", ["--state", s, "--report"])
    add("order-book recorder", "book_recorder", ["--state", s, "--report"])
    add("research collectors", "vrp_collect", ["--state", s, "--report"])
    return out


def _fmt_ts(x) -> str:
    try:
        return dt.datetime.fromtimestamp(float(x), dt.timezone.utc).strftime("%Y-%m-%d %H:%M")
    except (TypeError, ValueError, OSError):
        return "?"


def render(state: Path, now: Optional[float] = None, reps: Optional[dict] = None) -> tuple[str, dict]:
    now = now or time.time()
    data = {"generated_at": dt.datetime.fromtimestamp(now, dt.timezone.utc).isoformat(timespec="seconds"),
            "books": {b: book(state, b) for b in ("real", "sim")}, "heartbeats": heartbeats(state, now),
            "coverage": coverage(state)}
    o = [f"# desk status {data['generated_at']}", ""]
    for b in ("real", "sim"):
        bk = data["books"][b]
        if not bk.get("present"):
            o.append(f"{b} book: none on file")
            continue
        o.append(f"{b} book: realised ${bk.get('realized_pnl') or 0:+,.2f}, {bk.get('n_closed', 0)} closed, "
                 f"{len(bk.get('positions', []))} open")
        for p in bk.get("positions", []):
            o.append(f"  OPEN {p['symbol']} {p['side']} ${p.get('size_usd') or 0:,.0f} at {p.get('entry_price')} since "
                     f"{_fmt_ts(p.get('opened_at'))} (stop {p.get('stop_loss')}, target {p.get('take_profit')})")
        for t in bk.get("closed", [])[-8:]:
            r = (t["pnl_usd"] / t["size_usd"]) if t.get("size_usd") else 0.0
            o.append(f"  closed {t['symbol']} {_fmt_ts(t.get('opened_at'))} -> {_fmt_ts(t.get('closed_at'))} "
                     f"{t.get('exit_reason')}: ${t.get('pnl_usd') or 0:+,.2f} ({r:+.1%})")
    o += ["", "## heartbeats (hours since each bot last wrote state; blank = never)"]
    for h in data["heartbeats"]:
        flag = "" if h["age_h"] is None or h["age_h"] < 26 or h["name"].endswith("(on trades)") else "  <- STALE"
        o.append(f"  {h['name']:<28} {'' if h['age_h'] is None else h['age_h']}{flag}")
    o += ["", f"## days on file (holes of {GAP_DAYS}+ missing days)"]
    for c in data["coverage"]:
        if not c["days"]:
            o.append(f"  {c['name']:<28} none")
            continue
        gap = "; ".join(f"HOLE {a} to {b} ({n} d)" for a, b, n in c["holes"]) or "no holes"
        o.append(f"  {c['name']:<28} {c['days']} days, {c['first']} to {c['last']}; {gap}")
    for title, txt in (reps if reps is not None else reports(state)).items():
        o += ["", f"## {title}", txt or "(nothing)"]
    return scrub("\n".join(o)) + "\n", data


def write(state: Path, out: Path, now: Optional[float] = None, reps: Optional[dict] = None) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    md, data = render(state, now, reps)
    (out / "status.md").write_text(md)
    (out / "status.json").write_text(scrub(json.dumps(data, indent=1)))
    return out / "status.md"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--state", type=Path, default=Path("state"))
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--print", action="store_true", help="also print status.md")
    a = ap.parse_args(argv)
    p = write(a.state, a.out or a.state / "export")
    if a.print:
        print(p.read_text())
    print(f"wrote {p}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
