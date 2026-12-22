"""T-958: the FOMC pairs PAPER arm. Paper only; this module refuses a live client.

Five long-short ETF pairs (Guide's T-858 basket plus XLY-XLP, as tested), equal dollars a leg, opened at the close of
the session before a scheduled FOMC decision day and closed at the close of the decision day. No signal, no stop, no
beta hedge. It needs its OWN paper account: the calendar sleeve holds a GLD share every night (T-957) and the crypto
desk's pilots share that account, and a short leg there would net against someone else's long. So it reads its keys
from its own env file and keeps its own state and journal.

    python -m mandel.live.pairs close [--dry-run]     # every session, 4-16 minutes before the close
    python -m mandel.live.pairs reconcile             # after the close: fills
    python -m mandel.live.pairs status

Order of sends on an entry: the SHORT leg first. If the broker rejects it (no borrow), the long leg is not sent and
the pair sits out that meeting, journalled. An exit closes only what the state file names, never more than the
account holds, and never flips a position.

Every run of 'close' or 'reconcile' ends with one 'pairs.heartbeat' row (the phase, the day and what the run did),
whatever it did: before 2026-12-22 a weekend, a holiday, a run outside the window, a second run, a KILL file and a
reconcile with nothing new all wrote nothing, so in the pushed journal a box that had stopped looked like a quiet week.
A run that fails, is stopped by the KILL file or cannot open the broker client writes the row too, and exits as it did
before. A weekday with no heartbeat is now a day on which no run reached its end: the box was off, the timer did not
fire, or the process was killed. Every row carries 'commit', the commit of the checkout the process runs from.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import traceback
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from mandel.live.sleeves import checkout_commit

ET = ZoneInfo("America/New_York")
STATE = Path(os.environ.get("MANDEL_PAIRS_STATE") or (Path.home() / "mandel-pairs-state"))
JOURNAL = STATE / "journal.jsonl"
KILL = STATE / "KILL"
HELD = STATE / "pairs.json"
COMMIT = checkout_commit()     # read once, when the process starts: the code that writes this run's rows
LEG_USD = float(os.environ.get("MANDEL_PAIRS_LEG_USD") or 300)
PAIRS = (("EFA", "SPY"), ("SLV", "GLD"), ("SPHB", "SPLV"), ("XLK", "XLU"), ("XLY", "XLP"))     # (long, short); the last is a separate column
BASKET = PAIRS[:4]
# Scheduled decision days from the Federal Reserve's published calendar (archive bundle fomc-meetings; a test pins
# this list to it). Add the next year's days when the Fed publishes them; unscheduled meetings are never added.
DECISION_DAYS = frozenset(date.fromisoformat(d) for d in (
    "2027-01-27", "2027-03-17", "2027-04-28", "2027-06-09", "2027-07-28", "2027-09-15", "2027-10-27", "2027-11-17"))


def action(today: date, sessions: list, held: bool) -> str:
    """'exit' on a decision day with pairs held; 'enter' when the NEXT session is a decision day and nothing is held;
    'stale' when pairs are held on any other day (an exit was missed: close them); otherwise 'none'."""
    nxt = next((s for s in sorted(sessions) if s > today), None)
    if held:
        return "exit" if today in DECISION_DAYS else ("hold" if nxt in DECISION_DAYS else "stale")
    return "enter" if nxt in DECISION_DAYS else "none"


def leg_shares(px: float) -> int:
    return max(1, int(LEG_USD // px)) if px and px > 0 else 0


def plan_entry(prices: dict, positions: dict) -> tuple:
    """([(long_sym, long_qty, short_sym, short_qty)], {pair: reason skipped}). A pair is skipped when either leg has no
    price, or the account already holds either symbol (this arm never nets against a position it did not open)."""
    plan, skipped = [], {}
    for lo, sh in PAIRS:
        if positions.get(lo) or positions.get(sh):
            skipped[f"{lo}-{sh}"] = "the account already holds a leg's symbol"; continue
        ql, qs = leg_shares(prices.get(lo) or 0), leg_shares(prices.get(sh) or 0)
        if not ql or not qs:
            skipped[f"{lo}-{sh}"] = "no price for a leg"; continue
        plan.append((lo, ql, sh, qs))
    return plan, skipped


def plan_exit(legs: dict, positions: dict) -> list:
    """[(symbol, side, qty)] closing each leg the state names, capped by what the account holds on the same side."""
    out = []
    for sym, q in legs.items():
        pos = positions.get(sym, 0)
        if q > 0 and pos > 0:
            out.append((sym, "sell", min(q, pos)))
        elif q < 0 and pos < 0:
            out.append((sym, "buy", min(-q, -pos)))
    return out


def _order(sym: str, qty: int, side: str, day: date) -> dict:
    return {"symbol": sym, "qty": str(qty), "side": side, "type": "market", "time_in_force": "day",
            "client_order_id": f"p-cls-{sym}-{day}-{uuid.uuid4().hex[:6]}"}


def _journal(kind: str, payload: dict, dry: bool) -> None:
    rec = {"ts": datetime.now(ET).isoformat(timespec="seconds"), "kind": kind, "dry_run": dry, "commit": COMMIT, **payload}
    if dry:
        print(json.dumps(rec, default=str, indent=1)); return
    STATE.mkdir(parents=True, exist_ok=True)
    with open(JOURNAL, "a") as f:
        f.write(json.dumps(rec, default=str) + "\n")


def _rows() -> list:
    try:
        text = JOURNAL.read_text(encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return []
    out = []
    for line in text.splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if isinstance(r, dict) and not r.get("dry_run"):
            out.append(r)
    return out


def _send(api, order: dict, dry: bool) -> bool:
    """True when the broker accepted the order (or this is a dry run). Never retried."""
    if dry:
        print("DRY RUN, not sent:", json.dumps(order)); return True
    try:
        res = api.submit(order)
        _journal("order.sent", {"order": order, "id": res.get("id"), "status": res.get("status")}, False)
        return True
    except Exception as e:  # noqa: BLE001 - journal the rejection; the caller decides what the pair does
        _journal("order.rejected", {"order": order, "error": str(e)[:500]}, False)
        return False


def _held() -> dict:
    try:
        st = json.loads(HELD.read_text())
        return st if isinstance(st, dict) and st.get("legs") else {}
    except FileNotFoundError:
        return {}


def _write_held(st: dict) -> None:
    STATE.mkdir(parents=True, exist_ok=True)
    tmp = HELD.with_name(".pairs.json.tmp")
    tmp.write_text(json.dumps(st))
    os.replace(tmp, HELD)


def phase_close(api, dry: bool, now: datetime | None = None) -> str:
    """Decide and send today's closing orders. Returns one short line saying what the run did, for the heartbeat row."""
    from mandel.live.alpaca import sessions_around
    from mandel.live.wide import in_close_window
    if getattr(api, "live", False):
        sys.exit("pairs: paper only (T-958); a live client is refused")
    if KILL.exists():
        sys.exit(f"close: KILL file present at {KILL}: no orders")
    now = now or datetime.now(ET)
    today = now.date()
    cal = sessions_around(api.calendar((today - timedelta(days=10)).isoformat(), (today + timedelta(days=40)).isoformat()), today)
    if today not in cal:
        print("not a session"); return "not a session: nothing to do"
    if not dry and not in_close_window(now, cal[today]):
        print("outside the close window: nothing sent"); return "outside the close window: nothing sent"
    if not dry and any(r.get("kind") == "pairs.decision" and str(r.get("day")) == str(today) for r in _rows()):
        print("already decided today"); return "already decided today: nothing more sent"
    st = _held()
    act = action(today, list(cal), bool(st))
    positions = {p["symbol"]: int(float(p["qty"])) for p in api.positions()}
    if act in ("exit", "stale"):
        closes = plan_exit({k: int(v) for k, v in st["legs"].items()}, positions)
        orders = [_order(sym, qty, side, today) for sym, side, qty in closes]
        _journal("pairs.decision", {"day": today, "action": act, "entry_day": st.get("entry_day"), "legs": st["legs"],
                                    "held": {s: positions.get(s, 0) for s in st["legs"]}, "orders": orders}, dry)
        for o in orders:
            _send(api, o, dry)
        if not dry:
            HELD.unlink(missing_ok=True)
        return f"decided {act}: {len(orders)} closing order(s)"
    if act == "enter":
        syms = sorted({s for pr in PAIRS for s in pr})
        snap = api.stock_snapshots(syms)
        prices = {s: float(((snap.get(s) or {}).get("latestTrade") or {}).get("p") or 0) for s in syms}
        plan, skipped = plan_entry(prices, positions)
        _journal("pairs.decision", {"day": today, "action": "enter", "leg_usd": LEG_USD, "prices": prices,
                                    "plan": [list(x) for x in plan], "skipped": skipped or None}, dry)
        legs = {}
        for lo, ql, sh, qs in plan:
            if not _send(api, _order(sh, qs, "sell", today), dry):          # the short first: no borrow, no pair
                if not dry:
                    _journal("pairs.void", {"day": today, "pair": f"{lo}-{sh}", "reason": "the short leg was rejected"}, False)
                continue
            legs[sh] = -qs
            if _send(api, _order(lo, ql, "buy", today), dry):
                legs[lo] = ql
            elif not dry:
                _journal("pairs.void", {"day": today, "pair": f"{lo}-{sh}", "reason": "the long leg was rejected; the short leg is closed at the exit"}, False)
        if legs and not dry:
            _write_held({"entry_day": str(today), "legs": legs})
        return f"decided enter: {len(plan)} pair(s) planned, {len(legs)} leg(s) accepted"
    _journal("pairs.decision", {"day": today, "action": act, "legs": st.get("legs")}, dry)
    return f"decided {act}: no order"


MARK_HHMM = (14, 0)        # the scheduled statement time; a record-only column (decision recorded 2026-12-21)


def mark_1400(api, day: date) -> dict:
    """Each leg's last IEX 1-minute bar that CLOSED at or before 14:00 ET on ``day`` (bars are stamped by their open
    minute, so the newest bar used is the one stamped 13:59). A symbol with no bar in the last ten minutes is None."""
    end = datetime(day.year, day.month, day.day, MARK_HHMM[0], MARK_HHMM[1], tzinfo=ET)
    syms = sorted({s for pr in PAIRS for s in pr})
    bars = api.minute_bars(syms, (end - timedelta(minutes=10)).isoformat(), (end - timedelta(seconds=1)).isoformat())
    out = {}
    for s in syms:
        ok = [b for b in bars.get(s) or [] if str(b.get("t", "")) and datetime.fromisoformat(str(b["t"]).replace("Z", "+00:00")) < end - timedelta(seconds=59)]
        out[s] = {"p": float(ok[-1]["c"]), "t": ok[-1]["t"]} if ok else None
    return out


def phase_mark(api, now: datetime) -> None:
    """Journal the 14:00 ET marks once on a decision day. Record only: it never touches an order, and a failed read is
    one row, never a retry storm and never a later backfill."""
    today = now.date()
    if today not in DECISION_DAYS or (now.hour, now.minute) < MARK_HHMM:
        return
    if any(r.get("kind") in ("pairs.mark1400", "mark.failed") and str(r.get("day")) == str(today) for r in _rows()):
        return
    try:
        _journal("pairs.mark1400", {"day": today, "feed": "iex", "marks": mark_1400(api, today)}, False)
    except Exception as e:  # noqa: BLE001 - the mark is a column; reconcile goes on
        _journal("mark.failed", {"day": today, "error": f"{type(e).__name__}: {e}"[:300]}, False)


def phase_reconcile(api, now: datetime | None = None) -> str:
    """Journal the 14:00 marks (decision days) and the fills not yet journaled. Returns the line it prints, for the
    heartbeat row."""
    now = now or datetime.now(ET)
    phase_mark(api, now)
    fills = [o for o in api.orders("closed", after=(now - timedelta(days=14)).isoformat())
             if str(o.get("client_order_id", "")).startswith("p-")]
    seen = {(str(r.get("client_order_id")), str(r.get("status"))) for r in _rows() if r.get("kind") == "order.fill"}
    new = [o for o in fills if (str(o.get("client_order_id")), str(o.get("status"))) not in seen]
    for o in new:
        _journal("order.fill", {k: o.get(k) for k in ("client_order_id", "symbol", "side", "qty", "filled_qty",
                                                      "filled_avg_price", "status", "filled_at")}, False)
    done = f"{len(fills)} pairs orders reconciled ({len(new)} new)"
    print(done)
    return done


def _heartbeat(phase: str, outcome: str, dry: bool) -> None:
    """One 'pairs.heartbeat' row for this run: the phase, the day and what the run did. It sends nothing and decides
    nothing. A dry run prints it like every other row. If the journal itself cannot be written the traceback is shown
    and the run's own exit status stands."""
    try:
        text = " ".join(str(outcome).replace(str(STATE), "<state>").split())[:200]      # the journal is pushed: no local path in it
        _journal("pairs.heartbeat", {"phase": phase, "day": datetime.now(ET).date(), "outcome": text}, dry)
    except Exception:  # noqa: BLE001 - the heartbeat must never change what the run did or how it exits
        traceback.print_exc()


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m mandel.live.pairs")
    p.add_argument("phase", choices=["close", "reconcile", "status"])
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args(argv)
    from mandel.live.alpaca import Alpaca
    if a.phase == "status":
        Alpaca(live=False)                     # as before: status needs the keys set, asks the broker nothing and writes no row
        print(json.dumps({"paper": True, "held": _held(), "kill": KILL.exists(), "state": str(STATE),
                          "next_decision_day": min((str(d) for d in DECISION_DAYS if d >= datetime.now(ET).date()), default=None)}, indent=1))
        return 0
    outcome = "the run did not finish"
    try:
        # The client is opened inside the run: a box whose keys are gone exits exactly as it did (the error, non-zero),
        # and the heartbeat below says that it ran and why it stopped.
        api = Alpaca(live=False)
        if a.phase == "reconcile":
            outcome = phase_reconcile(api)
            return 0
        try:
            outcome = phase_close(api, a.dry_run)
            return 0
        except Exception as e:  # noqa: BLE001 - one row, the traceback, a non-zero exit
            traceback.print_exc()
            outcome = f"failed: {type(e).__name__}: {e}"
            try:
                _journal("phase.failed", {"phase": "close", "day": datetime.now(ET).date(), "error": f"{type(e).__name__}: {e}"[:300]}, a.dry_run)
            except Exception:  # noqa: BLE001
                traceback.print_exc()
            return 1
    except SystemExit:
        # the user's stop, not a failure: the exit goes on as before, and the row says the box ran and was stopped
        outcome = "KILL file present: no orders" if KILL.exists() else "stopped before any order"
        raise
    except Exception as e:  # noqa: BLE001 - the reconcile fails as it did before (traceback, non-zero exit); the row says so
        outcome = f"failed: {type(e).__name__}: {e}"
        raise
    finally:
        _heartbeat(a.phase, outcome, a.dry_run)


if __name__ == "__main__":
    raise SystemExit(main())
