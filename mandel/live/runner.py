"""
Paper runner for the forward tests T-559 (calendar sleeve) and T-560 (XSP put spread), and the live arm T-744.
=================================================================================================================

    python -m mandel.live.runner close    [--dry-run]   # closing orders for tonight's holdings
    python -m mandel.live.runner open     [--dry-run]   # opening-auction sale of the overnight QQQM
    python -m mandel.live.runner options  [--dry-run]   # open or manage the XSP put spread (paper only)
    python -m mandel.live.runner reconcile              # after 16:15 ET: fills, and the official prints they are scored on;
                                                        # exit 4 when the XSP closing order ended unfilled a day or less from expiry
    python -m mandel.live.runner status
    python -m mandel.live.runner verify                 # read-only: does the account hold what the journal and state say? exit 3 if not

When a phase acts. Every close-side window hangs on that session's close as Alpaca's /v2/calendar gives it (13:00 on an
early close such as 2026-12-24), never on a fixed clock time:

    live  close    close-30min <= now <  close-10min   'cls' is rejected from 15:50 to 19:00 ET (Alpaca's page gives only that
                                                       clock time; 10 minutes before an early close is this code's reading)
    live  open     07:00 ET    <= now <  09:28 ET      'opg' is rejected from 09:28 to 19:00 ET
    paper close    close-30min <= now <= close-1min    'day' market orders: sent after the close they queue for the next session
    paper options  close-45min <= now <= close-15min

The timers fire each close-side phase twice a day (an early-close slot and the normal one). A run before today's window
prints one line and journals nothing. A run after it journals one 'phase.missed' row, unless today's decision is already
in the journal. Once a decision for (phase, today) is journaled no later run that day decides again: the journal is what
makes a phase idempotent. One thing a later run inside the window still does, on the live arm only: a SALE in today's
decision that the journal does not show reaching the broker (the submit failed, or the process died before it) is
looked up at the broker by its client order id and, when the broker has no such order, sent again
(_resend_unsent_sales). Buys are never sent twice. --dry-run skips all of this: it prints what would be sent, at any
hour, and never sends.

Paper account only unless the user sets the live switch (see mandel.live.alpaca). A file <state>/KILL stops every
order-placing phase.

Live arm (T-744, the minimum-size execution test of the calendar sleeve), ``--live``:
  * its own state directory (MANDEL_LIVE_STATE, journal + KILL + HALT), never the paper one;
  * FIXED size: MANDEL_LIVE_SHARES whole shares (default 1) per symbol whose rule fires, never a capital fraction, and
    never more than the account's cash (no borrowing);
  * true auction orders ('cls' and 'opg'), the thing the paper venue could not measure;
  * a marked-loss halt: once every closed round trip (the ones the tracker books apart as outage trips included: the
    halt is on money lost) plus the unrealised P&L of what is held lose more than MANDEL_LIVE_MAX_LOSS_USD (default 40)
    a HALT file is written. A HALT stops BUYS only, until the user removes the
    file: every sale a rule calls for still goes out, so a halt never strands a position. The options sleeve never
    runs live;
  * a clock check: an order phase places nothing when the box's clock is more than 30 seconds from Alpaca's
    (/v2/clock) or that clock cannot be read; an auction order sent at the wrong real time is rejected or queued for
    the next day's auction;
  * every order-placing phase journals a 'live.armed' row (the switch, the size, the halt) before it acts.
    import_linode mirrors armed and halted rows into the ledger as the BOX's report (actor "box"), never as a human
    act: only the user writes the switch, but the ledger did not witness that.

Every decision, order and fill is appended to <state>/journal.jsonl (and, off the box, summarised in the ledger as
'paper.decision'), so the forward tests are scored from records written before outcomes. An error that escapes an order
phase journals one 'phase.failed' row and the process exits non-zero. Every row carries 'commit', the commit of the
checkout the process runs from (sleeves.checkout_commit), so a row can be read against the code that wrote it.

The XSP closing order (paper only) is priced by sleeves.closing_columns from the two legs' quotes: the mid more than 10
days from expiry, halfway to the quoted cost at 6 to 10, the quoted cost at 5 or fewer, never above the width. The step
toward the quoted cost is taken only while the two legs are quoted at most a quarter of the width wide together;
otherwise the limit stays at the mid. No order goes out when a leg fails the quote test, and none when the limit is
within 0.05 of the width: XSP is cash settled, so letting it settle can never cost more than the width. The reconcile
writes one 'spread.close_missed' row per closing order that ended unfilled while the spread is still held; that row is
not a decision.
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback
import uuid
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Optional
from zoneinfo import ZoneInfo

from mandel._io import append_line
from mandel.ledger import Ledger, utcnow_iso
from mandel.live import sleeves as S
import os

from mandel.paths import MANDEL_ROOT

ET = ZoneInfo("America/New_York")
# On the Linode the journal lives outside the repository (MANDEL_PAPER_STATE) and the ledger is not touched
# (MANDEL_PAPER_LEDGER=0): one hash chain, one writer. The journal is imported into Mandel's ledger later.
STATE = Path(os.environ.get("MANDEL_PAPER_STATE") or (MANDEL_ROOT / "state" / "paper"))
USE_LEDGER = os.environ.get("MANDEL_PAPER_LEDGER", "1") != "0"
JOURNAL = STATE / "journal.jsonl"
KILL = STATE / "KILL"
SPREAD_STATE = STATE / "spread.json"
CAPITAL_SPLIT = {"calendar": 0.60, "spread_risk": 0.40}   # of the sleeve capital; the spread slot is its max-loss budget
# The sleeves trade a FIXED capital, not the account's equity: a paper account can be shared (the crypto child's QQQ and
# XLF pilots ran in the one this was installed on) and the forward test rehearses a small live account.
SLEEVE_CAPITAL = float(os.environ.get("MANDEL_PAPER_CAPITAL") or 5000)
LIVE_SHARES = max(1, int(os.environ.get("MANDEL_LIVE_SHARES") or 1))           # per symbol whose rule fires
LIVE_MAX_LOSS_USD = float(os.environ.get("MANDEL_LIVE_MAX_LOSS_USD") or 40)    # realised, cumulative; then HALT
HALT = STATE / "HALT"
CLOSE_MISSED_EXIT = S.CLOSE_MISSED_EXIT                                        # 'reconcile' exit status: a closing order ended unfilled, a day or less to expiry
COMMIT = S.checkout_commit()                                                   # read once, when the process starts: the code that writes this run's rows


def configure(live: bool) -> None:
    """Point the module at the live arm's own state (journal, KILL, HALT) when running --live. The paper state is never
    shared with real money: two journals, two kill files, two trackers rows (T-559 paper, T-744 live)."""
    global STATE, JOURNAL, KILL, SPREAD_STATE, HALT
    if live:
        STATE = Path(os.environ.get("MANDEL_LIVE_STATE") or (MANDEL_ROOT / "state" / "live"))
    JOURNAL, KILL, SPREAD_STATE, HALT = STATE / "journal.jsonl", STATE / "KILL", STATE / "spread.json", STATE / "HALT"


def sleeve_capital(equity: float) -> float:
    return min(SLEEVE_CAPITAL, equity)


def calendar_capital(equity: float, cash: float, own_value: float) -> float:
    """The calendar slot never borrows: capped by cash plus what it already holds (SPYM/QQQM at market)."""
    return max(0.0, min(sleeve_capital(equity) * CAPITAL_SPLIT["calendar"], cash + own_value))


_DRY_ROWS: list = []                           # what this dry run has printed in place of journaling it (see _seen)


def _journal(kind: str, payload: dict, dry: bool) -> None:
    rec = {"ts": utcnow_iso(), "kind": kind, "dry_run": dry, "commit": COMMIT, **payload}
    if dry:
        _DRY_ROWS.append(json.loads(json.dumps({**rec, "dry_run": False}, default=str)))      # in the form the journal would hold
        print(json.dumps(rec, default=str, indent=1))
        return
    STATE.mkdir(parents=True, exist_ok=True)
    append_line(JOURNAL, json.dumps(rec, default=str))
    if USE_LEDGER:
        summary = json.loads(json.dumps({k: payload[k] for k in list(payload)[:6]}, default=str))   # dates -> text
        Ledger().append("paper.decision", {"kind": kind, "summary": summary}, actor="mandel")


def _guard(phase: str) -> None:
    if KILL.exists():
        sys.exit(f"{phase}: KILL file present at {KILL}: no orders")


SLEEVE_SYMS = (S.SPX_ETF, "QQQM")
# T-931 (2026-12-21): the live extension to two rules the paper wide sleeve runs, one share each, opt-in by the user's
# own env line MANDEL_LIVE_WIDE=1 (default off, so the T-744 test and a small account are unchanged). IEF is held from
# the close before the month's last session to that session's close (T-576); IWM from the close before a pre-holiday
# session to that session's close (T-567). Both are bought and sold in the closing auction by the same loop, with the
# same one-share size, halt, cash and resting-order guards as SPYM. They come after QQQM and SPYM in the loop, so a
# small account's cash goes to the registered sleeve first.
WIDE_SYMS = ("IEF", "IWM")


def live_wide() -> bool:
    return os.environ.get("MANDEL_LIVE_WIDE") == "1"


# T-957 (2026-12-21): one share of GLD from every close to the next open, PAPER ONLY, opt-in by the env line
# MANDEL_PAPER_GLD_NIGHT=1 (default off, so an install that does not ask for it is unchanged). The live account never
# trades it: `sleeve_syms(True)` cannot return it. The wide sleeve holds GLD put spreads in the same paper account; an
# assignment there can put 100 GLD shares in the account, so this rule buys only when no GLD share is held, never
# sells at the close, and sells at most GLD_NIGHT_SHARES at the open. Shares it did not buy are left for a person.
GLD_NIGHT_SYM, GLD_NIGHT_SHARES = "GLD", 1


def paper_gld_night() -> bool:
    return os.environ.get("MANDEL_PAPER_GLD_NIGHT") == "1"


def sleeve_syms(live: bool) -> tuple:
    """The symbols the sleeve owns in this account: the T-744 pair, plus IEF and IWM on the live account when the user
    has opted in, or GLD on the paper account when T-957 is switched on. The paper account's IEF and IWM belong to the
    wide sleeve (mandel/live/wide.py), never to this one."""
    if live:
        return SLEEVE_SYMS + WIDE_SYMS if live_wide() else SLEEVE_SYMS
    return SLEEVE_SYMS + (GLD_NIGHT_SYM,) if paper_gld_night() else SLEEVE_SYMS


def wide_targets(today: date, cal: dict) -> tuple:
    """({IEF: 1.0 or 0.0, IWM: 1.0 or 0.0}, {symbol: reason}) for today's close: a positive target holds one share
    overnight to the next session's close."""
    from mandel.live import wide as W
    ief, iwm = W.monthend_target(today, cal), W.prehol_target(today, cal)
    return ({"IEF": 1.0 if ief else 0.0, "IWM": 1.0 if iwm else 0.0},
            {"IEF": "T-576: next session is the month's last" if ief else "T-576: not the night before month-end",
             "IWM": "T-567: next session is pre-holiday" if iwm else "T-567: next session is not pre-holiday"})
UNFILLED = ("expired", "canceled", "cancelled", "rejected")                    # Alpaca's end states for an unfilled auction order
# Acting windows as minutes before the session's close: (phase, live) -> (opens, shuts, shut inclusive). Alpaca rejects a
# 'cls' order "submitted after 3:50pm but before 7:00pm ET" and an 'opg' order "after 9:28am but before 7:00pm ET", and
# QUEUES either for the next day's auction after 19:00 (docs.alpaca.markets/docs/orders-at-alpaca, read 2026-12-10).
# The page states 3:50pm as a clock time and is silent on early closes: shutting the live close window 10 minutes
# before the calendar's close (12:50 on a 13:00 close) is this code's reading, earlier than either reading of the
# cutoff. A paper 'day' market order sent after the close is queued for the next session, which on 2026-12-24 (13:00
# close) would hold the shares through Monday.
WINDOW_MIN = {("close", True): (30, 10, False), ("close", False): (30, 1, True), ("options", False): (45, 15, True)}
OPG_WINDOW = ((7, 0), (9, 28))                                                 # live open, New York time, end exclusive
CLOCK_SKEW_MAX_S = 30                                                          # box clock vs Alpaca's /v2/clock, live order phases
RECONCILE_DAYS = 14                                                            # how far back fills are read from the broker
RECONCILE_MAX_DAYS = 120                                                       # ... and the most an outage can stretch that to


def reconcile_days(rows: list, now: datetime) -> int:
    """How far back the broker's closed orders are read. Normally RECONCILE_DAYS. After an outage that is not enough: an
    order sent just before the box stopped (the opening sale of 2026-11-17) filled at the broker and was never
    journaled, and 23 days later it is out of a 14-day reach for good. So the reach stretches to three days before the
    newest order row the journal holds, never past RECONCILE_MAX_DAYS. The dedupe by (client_order_id, status) keeps a
    long read from journaling anything twice."""
    from mandel.live.alpaca import parse_ts
    last = None
    for r in rows:
        if r.get("kind") in ("order.sent", "order.fill") and r.get("ts"):
            try:
                t = parse_ts(str(r["ts"]))
            except (ValueError, TypeError):
                continue
            last = t if last is None or t > last else last
    if last is None:
        return RECONCILE_DAYS
    return max(RECONCILE_DAYS, min(RECONCILE_MAX_DAYS, (now - last).days + 3))
PRINTS_FINAL_AFTER = (16, 15)                                                  # ET: before this, today's daily bar is not final
ORDER_PHASES = ("open", "close", "options")
# The journal rows that say a phase decided for a day: with one of these for (phase, today) no later run acts again.
DECISION_KINDS = {"close": ("close.decision",), "open": ("open.decision",),
                  "options": ("spread.plan", "spread.check", "spread.orphan")}


def _now() -> datetime:
    return datetime.now(ET)


def phase_window(phase: str, live: bool, now: datetime, close_t) -> Optional[tuple]:
    """(opens, shuts, shut_inclusive) for ``phase`` today, as New York datetimes, or None for the one phase without a
    window (the paper open: a pre-open 'day' order). Close-side windows are measured back from ``close_t``, today's
    close in /v2/calendar; with no close time the window is unknown and this raises, so nothing is placed."""
    def at(h: int, m: int) -> datetime:
        return now.replace(hour=h, minute=m, second=0, microsecond=0)
    if phase == "open":
        return (at(*OPG_WINDOW[0]), at(*OPG_WINDOW[1]), False) if live else None
    if close_t is None:
        raise RuntimeError(f"/v2/calendar gave no close time for {now.date()}: the {phase} window is unknown, nothing placed")
    opens, shuts, inclusive = WINDOW_MIN[(phase, live)]
    close = at(close_t.hour, close_t.minute)
    return close - timedelta(minutes=opens), close - timedelta(minutes=shuts), inclusive


def _gate(phase: str, live: bool, now: datetime, close_t, dry: bool) -> bool:
    """True when ``phase`` should act in this run. The timers fire each close-side phase at an early-close slot and at the
    normal slot, so on every day one of the two runs is outside the window:
      * before the window: one printed line, nothing journaled (the later slot will act);
      * a decision for (phase, today) already journaled: nothing journaled, nothing placed (a second run inside the
        window must not double the position; the run after an early close must not report a miss);
      * inside the window, undecided: act;
      * after the window, undecided: one 'phase.missed' row for the day, nothing placed.
    A dry run always passes: it sends nothing, and the installer's dry runs must show the real decision at any hour."""
    if dry:
        return True
    today = now.date()
    win = phase_window(phase, live, now, close_t)
    if win is not None and now < win[0]:
        print(f"{phase}: {now:%H:%M} ET is before today's window (opens {win[0]:%H:%M} ET): nothing to do")
        return False
    if any((str(today),) in _journaled(kind, ("day",)) for kind in DECISION_KINDS[phase]):
        print(f"{phase}: already decided for {today} (journal): nothing to do")
        return False
    if win is None:
        return True
    opens, shuts, inclusive = win
    if (now <= shuts) if inclusive else (now < shuts):
        return True
    label = f"{opens:%H:%M} <= now {'<=' if inclusive else '<'} {shuts:%H:%M} ET"
    if (phase, str(today)) not in _journaled("phase.missed", ("phase", "day")):
        _journal("phase.missed", {"phase": phase, "day": today, "window": label, "now": now.isoformat(timespec="seconds")}, False)
    print(f"{phase}: {now:%H:%M} ET is after today's window ({label}) and no decision was journaled: missed, nothing placed")
    return False


def _clock_skew(api) -> tuple:
    """(seconds between this box's clock and Alpaca's, None), or (None, why it could not be measured). The server's
    timestamp is compared with the local time just before and just after the call, whichever is nearer."""
    from mandel.live.alpaca import parse_ts
    try:
        before = _now()
        server = parse_ts(api.clock()["timestamp"])
        after = _now()
    except Exception as e:                     # noqa: BLE001 - an unreadable clock is itself the finding
        return None, f"{type(e).__name__}: {e}"[:200]
    if before <= server <= after:
        return 0.0, None
    return min(abs((server - before).total_seconds()), abs((server - after).total_seconds())), None


def realised_loss(journal_path: Path, api=None) -> float:
    """Cumulative realised P&L of EVERY closed round trip (negative = loss), the tracker's 'realised_pnl_usd'. Not its
    'pnl_usd': since 2026-12-10 that figure leaves out the trips the tracker books apart as outage trips (a share held
    because an open was missed, an opening sale went unfilled, the box was down), and those are the trips most likely
    to lose. The halt is on money that left the account, whichever trip lost it. With ``api`` the fills the reconcile
    has not journaled yet (today's, or everything since a failed reconcile) are folded in, so the 15:40 guard sees that
    morning's sale. Reads RECONCILE_DAYS back, like the reconcile."""
    from mandel.live import tracker as T
    rows = T._journal(journal_path)
    if api is not None:
        try:
            rows = _with_unjournaled_fills(rows, api)
        except Exception:                      # noqa: BLE001 - a failed read must not hide the journal's own figure
            pass
    return float(T.calendar_progress(rows).get("realised_pnl_usd") or 0.0)


def _with_unjournaled_fills(rows: list, api) -> list:
    """``rows`` plus an 'order.fill' row for every filled sleeve order the broker has closed in the last RECONCILE_DAYS
    that the journal does not hold yet: the reconcile writes fills at 16:20, so until then this morning's sale is only
    at the broker. Raises when the broker cannot be read; the caller decides what that means."""
    seen = {str(r.get("client_order_id")) for r in rows if r.get("kind") == "order.fill"}
    out = list(rows)
    for o in api.orders("closed", after=(_now() - timedelta(days=reconcile_days(rows, _now()))).isoformat()):
        cid = str(o.get("client_order_id", ""))
        if cid.startswith("m-") and cid not in seen and o.get("filled_avg_price"):
            out.append({"kind": "order.fill", **{k: o.get(k) for k in ("client_order_id", "symbol", "side", "qty", "filled_qty",
                                                                        "filled_avg_price", "status", "filled_at")}})
    return out


def _live_state(api) -> dict:
    """What a live order phase must know before it acts: sleeve shares held, resting m- orders, cash, blocked flags,
    unrealised P&L on the sleeve's positions."""
    positions = api.positions()
    syms = sleeve_syms(bool(getattr(api, "live", False)))
    held = {p["symbol"]: int(float(p["qty"])) for p in positions if p["symbol"] in syms}
    unreal = sum(float(p.get("unrealized_pl") or 0) for p in positions if p["symbol"] in syms)
    try:
        open_orders = [o for o in api.orders("open") if str(o.get("client_order_id", "")).startswith("m-")]
    except Exception:                          # noqa: BLE001 - treat an unreadable order book as busy: no new orders
        open_orders = [{"client_order_id": "unreadable"}]
    acct = api.account()
    return {"held": held, "unrealised": round(unreal, 2), "open_orders": [str(o.get("client_order_id")) for o in open_orders],
            "acct": acct, "blocked": bool(acct.get("trading_blocked") or acct.get("account_blocked"))}


def _live_guard(api, phase: str, dry: bool) -> dict:
    """Real money only. Never exits on a loss: a halt forbids BUYS and lets every sell through, so a position is never
    stranded (review 2026-11-04, item 1). Exits only when the account itself refuses to trade. Records the arming state
    before any order. Returns the live state with ``halted``; the paper arm gets {halted: False}."""
    if not getattr(api, "live", False):
        return {"halted": False}
    st = _live_state(api)
    if st["blocked"]:
        _journal("live.blocked", {"phase": phase, "trading_blocked": st["acct"].get("trading_blocked"),
                                  "account_blocked": st["acct"].get("account_blocked")}, dry)
        sys.exit(f"{phase}: the live account reports itself blocked: no orders")
    pnl = realised_loss(JOURNAL, api)
    marked = pnl + st["unrealised"]
    halted = HALT.exists()
    if not halted and marked < -LIVE_MAX_LOSS_USD:
        _journal("live.halted", {"phase": phase, "realised_pnl_usd": round(pnl, 2), "unrealised_pnl_usd": st["unrealised"],
                                 "marked_pnl_usd": round(marked, 2), "max_loss_usd": LIVE_MAX_LOSS_USD,
                                 "effect": "no further buys; held shares are still sold by their rule"}, dry)
        if not dry:
            STATE.mkdir(parents=True, exist_ok=True)
            HALT.write_text(f"marked {marked:.2f} < -{LIVE_MAX_LOSS_USD:.2f} at {utcnow_iso()}: buys stopped, sells continue\n")
        halted = True
    _journal("live.armed", {"phase": phase, "switch": os.environ.get("MANDEL_ALPACA_LIVE") == "I-UNDERSTAND",
                            "read_only": bool(getattr(api, "read_only", False)), "shares_per_symbol": LIVE_SHARES,
                            "max_loss_usd": LIVE_MAX_LOSS_USD, "wide": live_wide(), "realised_pnl_usd": round(pnl, 2), "unrealised_pnl_usd": st["unrealised"],
                            "halted": halted, "held": st["held"], "open_orders": st["open_orders"], "endpoint": api.base}, dry)
    return {**st, "halted": halted, "realised": pnl}


def _clock_problem(api) -> tuple:
    """(why the box's clock cannot be trusted for an auction order, or None; the measured skew in seconds, or None)."""
    skew, err = _clock_skew(api)
    why = (f"Alpaca's clock could not be read ({err}): the box's clock is unverified" if err is not None else
           f"the box's clock is {skew:.0f} s from Alpaca's (limit {CLOCK_SKEW_MAX_S} s)" if skew > CLOCK_SKEW_MAX_S else None)
    return why, skew


def _live_refuses(api, st: dict, phase: str, dry: bool) -> Optional[str]:
    """Reasons a live order phase places nothing this run although it is inside its window: the box's clock is more than
    CLOCK_SKEW_MAX_S from Alpaca's or Alpaca's cannot be read (a box back from an outage with an unsynchronised clock
    would send auction orders at the wrong real time: rejected, or after 19:00 queued for tomorrow's auction), a resting
    m- order (another order now would double the position), or a sleeve position above the fixed size (something
    outside the sleeve happened: the user decides). A dry run only reports the clock: it sends nothing either way."""
    clock, skew = _clock_problem(api)
    if dry:                                    # the installer's dry run is where the user sees this check work
        print(f"DRY RUN note: {clock}; a real run would place nothing" if clock else
              f"DRY RUN note: the box's clock is within {skew:.1f} s of Alpaca's (limit {CLOCK_SKEW_MAX_S} s)")
        clock = None
    if clock:
        why = f"{clock}: no auction order at an unverified time"
    elif st["open_orders"]:
        why = f"open sleeve order(s) {st['open_orders']}: a second order now would double the position"
    elif any(q > LIVE_SHARES for q in st["held"].values()):
        why = f"held {st['held']} exceeds {LIVE_SHARES} share(s) per symbol: not the sleeve's position, nothing touched"
    else:
        return None
    _journal("live.skipped", {"phase": phase, "reason": why, "clock_skew_s": skew}, dry)
    return why


def _calendar(api, around: date) -> dict:
    """{session date: close time in New York, or None} around ``around``: the sessions the rules count in, and the close
    each close-side window is measured from. An answer that is not a calendar (an empty body, an empty list, a row
    without a date, sessions on one side of ``around`` only) raises: read leniently it says "today is not a session",
    and both order phases would then exit 0 with nothing journaled while a held share went unsold."""
    from mandel.live.alpaca import sessions_around
    return sessions_around(api.calendar((around - timedelta(days=45)).isoformat(), (around + timedelta(days=75)).isoformat()), around)


def _mtd(bars: list[dict], before: date) -> Optional[float]:
    """Month-to-date return through the last close strictly before ``before`` (previous-close reading)."""
    rows = [(date.fromisoformat(b["t"][:10]), b["c"]) for b in bars]
    rows = [r for r in rows if r[0] < before]
    if not rows:
        return None
    last_day, last = rows[-1]
    prev_month = [c for d, c in rows if (d.year, d.month) < (last_day.year, last_day.month)]
    return last / prev_month[-1] - 1 if prev_month else None


def phase_close(api, dry: bool) -> None:
    _guard("close")
    now = _now()
    today = now.date()
    cal = _calendar(api, today)
    sessions = sorted(cal)
    if today not in cal:
        print("not a session"); return
    if api.live and not dry and _resend_unsent_sales(api, "close", now, cal[today]):
        return
    if not _gate("close", bool(api.live), now, cal[today], dry):
        return
    lv = _live_guard(api, "close", dry)
    if api.live and _live_refuses(api, lv, "close", dry):
        return
    acct = lv["acct"] if api.live else api.account()
    equity, cash = float(acct["equity"]), float(acct.get("cash") or 0)
    syms = sleeve_syms(bool(api.live))
    snap = api.stock_snapshots(list(syms))
    db = snap[S.SPX_ETF]["dailyBar"]
    bar = {"high": db["h"], "low": db["l"], "last": snap[S.SPX_ETF]["latestTrade"]["p"]}
    bars = api.daily_bars(["SPY", "TLT"], (today - timedelta(days=70)).isoformat())
    held = {p["symbol"]: int(float(p["qty"])) for p in api.positions() if p["symbol"] in syms}
    own_value = sum(q * snap[s]["latestTrade"]["p"] for s, q in held.items() if s in SLEEVE_SYMS)   # T-744's capital only
    capital = calendar_capital(equity, cash, own_value)
    dec = S.close_decision(today, sessions, capital, bar, _mtd(bars.get("SPY", []), today), _mtd(bars.get("TLT", []), today))
    targets, reasons = dict(dec.targets), dec.reasons
    wide_on = bool(api.live) and live_wide()
    gld_on = not api.live and paper_gld_night()
    if wide_on:                                            # live, opted in: T-931
        wt, wr = wide_targets(today, cal)
        targets.update(wt)
        reasons = {**reasons, **wr}
    if gld_on:                                             # paper, opted in: T-957 (a share count, not dollars)
        targets[GLD_NIGHT_SYM] = float(GLD_NIGHT_SHARES)
        reasons = {**reasons, GLD_NIGHT_SYM: "T-957: one share every night, sold at the next open"}
    orders = []
    skipped = {}
    spend = 0.0
    for sym, usd in targets.items():
        px = snap[sym]["latestTrade"]["p"]
        if api.live:                                       # T-744: fixed minimum size, never more than cash allows
            want = LIVE_SHARES if usd > 0 else 0
            if want > held.get(sym, 0) and lv["halted"]:
                skipped[sym] = "HALT: no new buys (held shares still sell by their rule)"
                want = held.get(sym, 0)
            elif want > held.get(sym, 0) and cash - spend < want * px * 1.01:
                skipped[sym] = f"cash does not cover {want} x {px:.2f}: no buy (never borrow)"   # no cash figure: the live journal is public
                want = held.get(sym, 0)
        elif sym == GLD_NIGHT_SYM:                         # T-957: buy only from flat; never sell GLD at the close
            if held.get(sym, 0):
                skipped[sym] = "GLD already held (an unsold share, or shares this rule did not buy): no order"
            want = held.get(sym, 0) or GLD_NIGHT_SHARES
        else:
            want = S.shares_for(usd, px)
        delta = want - held.get(sym, 0)
        if delta > 0:
            spend += delta * px
        if delta:
            orders.append(api_order(sym, delta, "cls", today, not api.live))
    # The live journal is pushed nightly to branch live/journal of a PUBLIC repository: it carries the sleeve's orders and
    # fills (one share each) and nothing about the account around them. Equity, cash and the capital derived from them
    # are journaled for the paper account only; the live figures stay on the box (`runner status --live`).
    pub = (lambda v: None) if api.live else (lambda v: v)
    _journal("close.decision", {"day": today, "equity": pub(equity), "cash": pub(cash), "sleeve_capital": SLEEVE_CAPITAL,
                                "capital": pub(capital), "snapshot_splg": bar, "live": bool(api.live),
                                "shares_per_symbol": LIVE_SHARES if api.live else None, "skipped": skipped or None,
                                "halted": lv["halted"] if api.live else None,
                                "targets": targets, "reasons": reasons, "held": held, "orders": orders,
                                "wide": wide_on, "gld_night": gld_on,
                                "close_time": cal[today]}, dry)
    for o in orders:
        _send(api, o, dry)


def _session_close(api, today: date) -> tuple:
    """(True, today's close time) on a trading session, (False, None) otherwise (one printed line)."""
    cal = _calendar(api, today)
    if today not in cal:
        print(f"{today} is not a trading session: nothing to do")
        return False, None
    return True, cal[today]


def phase_open(api, dry: bool) -> None:
    _guard("open")
    now = _now()
    today = now.date()
    session, close_t = _session_close(api, today)
    if not session or (api.live and not dry and _resend_unsent_sales(api, "open", now, close_t)):
        return
    if not _gate("open", bool(api.live), now, close_t, dry):
        return
    lv = _live_guard(api, "open", dry)
    if api.live and _live_refuses(api, lv, "open", dry):
        return
    held = lv["held"] if api.live else {p["symbol"]: int(float(p["qty"])) for p in api.positions()}
    q = held.get("QQQM", 0)                                # live: q <= LIVE_SHARES here, and a halt never stops this sale
    orders = [api_order("QQQM", -q, "opg", today, not api.live)] if q > 0 else []
    if not api.live and paper_gld_night() and _gld_night_bought(today):      # T-957: sell what last night's close bought
        g = min(held.get(GLD_NIGHT_SYM, 0), GLD_NIGHT_SHARES)
        if g > 0:
            orders.append(api_order(GLD_NIGHT_SYM, -g, "opg", today, True))
    _journal("open.decision", {"day": today, "held": held, "orders": orders, "live": bool(api.live),
                               "halted": lv["halted"] if api.live else None}, dry)
    for o in orders:
        _send(api, o, dry)


def _gld_night_bought(today: date) -> bool:
    """True when the journal holds a T-957 closing BUY of GLD on a day before ``today`` that is newer than the last
    T-957 opening sale: the open phase sells only a share this rule bought, never GLD that came from elsewhere."""
    last_buy = last_sell = ""
    for r in _rows():
        o = r.get("order") if r.get("kind") == "order.sent" else None
        if not isinstance(o, dict) or o.get("symbol") != GLD_NIGHT_SYM:
            continue
        cid = str(o.get("client_order_id", ""))
        if cid.startswith(f"m-cls-{GLD_NIGHT_SYM}-") and o.get("side") == "buy":
            last_buy = max(last_buy, cid[len(f"m-cls-{GLD_NIGHT_SYM}-"):][:10])
        elif cid.startswith(f"m-opg-{GLD_NIGHT_SYM}-") and o.get("side") == "sell":
            last_sell = max(last_sell, cid[len(f"m-opg-{GLD_NIGHT_SYM}-"):][:10])
    return bool(last_buy) and last_buy < str(today) and last_buy >= last_sell


def api_order(sym: str, delta: int, when: str, day: date, paper: bool = False) -> dict:
    from mandel.live.alpaca import auction_order
    return auction_order(sym, abs(delta), "buy" if delta > 0 else "sell", when, f"m-{when}-{sym}-{day}-{uuid.uuid4().hex[:6]}",
                         paper)


def _send(api, order: dict, dry: bool, retry: bool = False) -> None:
    if dry:
        print("DRY RUN, not sent:", json.dumps(order)); return
    extra = {"retry": True} if retry else {}
    try:
        res = api.submit(order)
        _journal("order.sent", {"order": order, "id": res.get("id"), "status": res.get("status"), **extra}, False)
    except Exception as e:  # journal the rejection; never retry blindly (the one retry there is: _resend_unsent_sales)
        _journal("order.rejected", {"order": order, "error": str(e)[:500], **extra}, False)


def _unsent_sales(phase: str, today: date) -> list[dict]:
    """The SELL orders in today's ``phase`` decision that the journal does not show reaching the broker: no 'order.sent',
    'order.found' or 'order.fill' row carries their client order id (and no 'order.unsent' row says the question was
    closed). An 'order.rejected' row does not account for an order: that is the failed submit itself."""
    rows = _rows()
    done = set()
    for r in rows:
        if r.get("kind") in ("order.sent", "order.found", "order.unsent") and isinstance(r.get("order"), dict):
            done.add(str(r["order"].get("client_order_id")))
        elif r.get("kind") == "order.fill":
            done.add(str(r.get("client_order_id")))
    return [o for r in rows if r.get("kind") in DECISION_KINDS[phase] and str(r.get("day")) == str(today)
            for o in (r.get("orders") or []) if isinstance(o, dict) and o.get("side") == "sell"
            and str(o.get("client_order_id")) not in done]


def _resend_unsent_sales(api, phase: str, now: datetime, close_t) -> bool:
    """Live arm only. True when today's decision holds a sale that did not reach the broker and this run is inside the
    phase's window: the run then deals with that sale and does nothing else.

    Why: the decision row is journaled BEFORE the orders go out, and it is what stops a second run from deciding again.
    Until 2026-12-10 it also stopped the retry slots from doing anything about a sale whose submit had failed (an HTTP
    500, a 429, a reset connection) or was never made (the process died in between): 08:50 and 09:10 printed 'already
    decided' and the QQQM share was held through the session; the same for an SPYM sale at 15:45.

    What it does, per unsent sale:
      * asks the broker for the order by its client order id. If the broker HAS it (the submit timed out but landed),
        one 'order.found' row and nothing is sent;
      * if the broker answers 404, sends the SAME order again (same client order id), after the checks a live order
        passes: the arming row, the clock, no open sleeve order ON THAT SYMBOL (the night's QQQM buy resting for the
        auction must not block the SPYM sale that failed beside it), not more than the sleeve's size held; and only
        while the account still holds the shares, else one 'order.unsent' row closes the question. The send journals
        'order.sent' or 'order.rejected' with retry: true;
      * if the broker cannot be asked, the error escapes: 'phase.failed', exit 1, nothing sent.

    Only sales. A sale of shares the account holds cannot double: Alpaca refuses an order for more shares than are
    available ("insufficient qty available for order", HTTP 403, which also counts shares reserved by an open order)
    and refuses a client order id that an active order already carries ("client_order_id must be unique", HTTP 422);
    both from alpaca.markets/learn/how-to-fix-common-trading-api-errors-at-alpaca, items 26 and 11, read 2026-12-10. A
    buy has only the second of those, on a page that says "likely", so a buy that did not go out is not sent again: the
    session goes without that purchase."""
    pending = _unsent_sales(phase, now.date())
    if not pending:
        return False
    opens, shuts, inclusive = phase_window(phase, True, now, close_t)
    if now < opens or not ((now <= shuts) if inclusive else (now < shuts)):
        return False                           # outside the window an auction order is rejected or queued: _gate reports the day
    from mandel.live.alpaca import order_or_none
    missing = []
    for o in pending:
        found = order_or_none(api, str(o.get("client_order_id")))
        if found is None:
            missing.append(o)
        else:
            _journal("order.found", {"order": o, "id": found.get("id"), "status": found.get("status"), "phase": phase}, False)
            print(f"{phase}: {o.get('client_order_id')} is at the broker ({found.get('status')}): not sent again")
    if not missing:
        return True
    lv = _live_guard(api, phase, False)
    clock, skew = _clock_problem(api)
    if clock:
        _journal("live.skipped", {"phase": phase, "reason": f"{clock}: no auction order at an unverified time", "clock_skew_s": skew}, False)
        return True
    for o in missing:
        sym = o.get("symbol")
        try:
            want = int(float(o.get("qty")))
        except (TypeError, ValueError):
            want = None
        held = lv["held"].get(sym, 0)
        busy = [c for c in lv["open_orders"] if c == "unreadable" or f"-{sym}-" in c]     # m-<cls|opg>-<SYM>-<day>-<hex>
        if want is None or want <= 0 or held < want:
            _journal("order.unsent", {"order": o, "phase": phase, "held": lv["held"],
                                      "reason": f"the account holds {held} {sym}: nothing to sell, not sent again"}, False)
        elif busy or held > LIVE_SHARES:       # not final: a later run inside the window looks again
            _journal("live.skipped", {"phase": phase, "clock_skew_s": skew, "reason": (
                f"open sleeve order(s) {busy} on {sym}: a second sale now could double it" if busy else
                f"held {lv['held']} exceeds {LIVE_SHARES} share(s) per symbol: not the sleeve's position, nothing touched")}, False)
        else:
            print(f"{phase}: {o.get('client_order_id')} never reached the broker (404): sending it again")
            _send(api, o, False, retry=True)
    return True


def _write_state(path: Path, st: dict) -> None:
    """Replace a state file in one step (write beside it, then rename): a torn spread.json would read as no spread."""
    tmp = path.with_name("." + path.name + ".tmp")          # a dot name: the push scripts' spread*.json and *.json* globs skip it
    tmp.write_text(json.dumps(st))
    os.replace(tmp, path)


def _unheld_spread(api, st: dict, today: date, positions: list, dry: bool) -> bool:
    """The state file names a spread whose short leg is not in the account. Four different histories end here and the
    forward record must not confuse them (the evidence rules are alpaca.spread_closing and alpaca.spread_opening):

      * one of OUR closing orders filled: 'spread.closed' (the state names the closing orders sent for it);
      * it was never held (its opening limit order expired at the mid or was rejected): 'spread.unfilled', as before;
      * it WAS held and no closing order of ours filled: it expired, was assigned or was closed by the broker while
        nobody was looking, typically during an outage: 'spread.gone' with the broker's own activity rows on the two
        legs, and no P&L is guessed;
      * its opening order is still working at the broker: 'spread.pending', the state stays and nothing is planned.

    In the first three the state file is set aside under a name that says which, and True is returned: the caller plans
    again today. False (pending) means stop. A broker that cannot be asked raises: the phase fails, the state stays.

    'spread.gone' is written only when an END was seen (alpaca.spread_end_seen: an expiration, assignment, exercise or
    buy-back in the broker's activities, or the expiry day has passed). Without one, a positions answer that merely
    lacks the leg is 'spread.unknown': the state stays, nothing is planned, and False is returned."""
    from mandel.live.alpaca import OtherAccount, spread_closing, spread_end_seen, spread_gone_payload, spread_opening
    rows = _seen(dry)
    try:
        closed = spread_closing(rows, st, api)
        verdict, how = ("closed", None) if closed else spread_opening(rows, st, f"m-xsp-open-{st.get('opened')}", api)
    except OtherAccount as e:
        # The broker answered, and has no order the journal holds as accepted: the keys of another account, or a paper
        # account that was reset. The state stays and nothing is planned until a person sets it right (OPERATIONS.md).
        _journal("spread.unknown", {"day": today, "state": st, "error": f"{type(e).__name__}: {e}"[:500]}, dry)
        return False
    if closed:
        _journal("spread.closed", {"day": today, "state": st, "confirmed_by": closed[0], "closing_order": closed[1]}, dry)
        tag = "closed"
    else:
        if verdict == "pending":
            _journal("spread.pending", {"day": today, "state": st, "status": how}, dry)
            return False
        if verdict == "held":
            payload = spread_gone_payload(api, st, today, positions, how)
            seen = spread_end_seen(payload)
            if seen is None:
                _journal("spread.unknown", {"day": today, "state": st,
                                            "error": (f"the account does not show the short leg {st['short']}, its expiry has not passed and the "
                                                      "broker's activities show no expiry, assignment, exercise or buy-back on it"
                                                      + (f" (they could not be read: {payload.get('error')})" if payload.get("activities") is None else "")
                                                      + ": not recorded as gone, the state is kept and nothing is planned")[:500]}, dry)
                return False
            _journal("spread.gone", {**payload, "end_seen": seen}, dry)
        else:
            _journal("spread.unfilled", {"day": today, "state": st}, dry)
        tag = "gone" if verdict == "held" else "unfilled"
    if not dry:
        SPREAD_STATE.rename(STATE / f"spread-{tag}-{today}.json")
    return True


def _unrecorded(rows: list, live: Optional[dict]) -> list:
    """[(state, opening client id)] for every XSP spread the journal shows OPENED and whose end it does not hold
    (alpaca.unrecorded_spreads, the rule the widened sleeve uses per underlying)."""
    from mandel.live.alpaca import unrecorded_spreads
    return unrecorded_spreads(rows, "m-xsp-open-", "m-xsp-close-", live)


def _sweep_ended(api, live: Optional[dict], today: date, positions: list, dry: bool) -> None:
    """Journal the end of each spread _unrecorded finds whose expiry day has PASSED and whose short leg the account no
    longer lists (alpaca.sweep_ended_spreads). Sends nothing, plans nothing and never stops the run. Until 2026-12-15
    the runner had no such rule: with spread.json lost, a held spread expired with no end row anywhere in T-560's record."""
    from mandel.live.alpaca import sweep_ended_spreads
    try:
        rows = _seen(dry)
        found = _unrecorded(rows, live)
    except Exception as e:                     # noqa: BLE001 - bookkeeping for the record; the run goes on
        print(f"XSP: the sweep for ended spreads failed ({type(e).__name__}: {e}); tried again next run")
        return
    sweep_ended_spreads(api, found, rows, today, positions, lambda kind, payload: _journal(kind, payload, dry), "XSP")


def _unrecorded_settled(api, today: date, positions: list, dry: bool) -> bool:
    """Called when no state names a spread and the account shows no option position on XSP, before a plan. True: plan.
    False: the journal shows a spread of this sleeve opened, unexpired, with no end recorded and none to be seen at the
    broker: 'spread.unknown', nothing is planned (alpaca.unrecorded_spread_settled). Until 2026-12-15 one positions
    answer without the option rows, on a day spread.json was missing, sent an opening order beside a held spread."""
    from mandel.live.alpaca import unrecorded_spread_settled
    rows = _seen(dry)
    return unrecorded_spread_settled(api, _unrecorded(rows, None), rows, today, positions,
                                     lambda kind, payload: _journal(kind, payload, dry), "XSP")


def _put_book(api, today: date) -> tuple[dict, dict]:
    lo, hi = S.SPREAD_DTE
    cons = api.option_contracts("XSP", "put", (today + timedelta(days=lo)).isoformat(), (today + timedelta(days=hi)).isoformat())
    syms = [c["symbol"] for c in cons]
    snaps = api.option_snapshots(syms)
    book: dict = {}
    sym_of: dict = {}
    for c in cons:
        q = (snaps.get(c["symbol"]) or {}).get("latestQuote") or {}
        if "bp" in q and "ap" in q:
            e = date.fromisoformat(c["expiration_date"]); k = float(c["strike_price"])
            book.setdefault(e, {})[k] = (float(q["bp"]), float(q["ap"]))
            sym_of[(e, k)] = c["symbol"]
    return book, sym_of


def phase_options(api, dry: bool) -> None:
    _guard("options")
    if getattr(api, "live", False):
        sys.exit("options: the XSP spread sleeve is paper-only (T-560); the live arm is the calendar sleeve alone (T-744)")
    from mandel.live.alpaca import OtherAccount, account_positions, option_legs, spread_closing, spread_held, spread_order
    now = _now()
    today = now.date()
    session, close_t = _session_close(api, today)
    if not session or not _gate("options", False, now, close_t, dry):
        return
    _DRY_ROWS.clear()
    # {} or [] in a file someone emptied by hand is no state: it must take the account look below, not skip it
    st = (json.loads(SPREAD_STATE.read_text()) if SPREAD_STATE.exists() else None) or None
    positions = account_positions(api)       # read with or without a state file; not a list of positions raises
    _sweep_ended(api, st, today, positions, dry)
    if st and option_legs(positions, "XSP") is None:
        # held or not cannot be told (spread_held would raise on the short leg itself): the state stays, nothing is sent
        _journal("spread.unknown", {"day": today, "state": st,
                                    "error": "an option position on XSP has a quantity that cannot be read: the state is kept, nothing is sent"}, dry)
        return
    if st and not spread_held(positions, st["short"]):
        if not _unheld_spread(api, st, today, positions, dry):
            return                           # its opening order is still working, or no end was seen: nothing is planned
        st = None                            # set aside: look at the account before planning again today
    elif st and st.get("closing"):
        # The account still shows the short leg. If one of THIS spread's closing orders filled, it is closed whatever the
        # positions answer shows (a lagging read, or the same contract held by the account's other user): no second
        # closing order goes out. The state is set aside as closed; what the account still shows is an orphan below.
        try:
            closed = spread_closing(_seen(dry), st, api)       # a broker that cannot be asked raises: the phase fails, nothing sent
        except OtherAccount as e:                              # it answered, and has no such order: nothing is sent, the state stays
            _journal("spread.unknown", {"day": today, "state": st, "error": f"{type(e).__name__}: {e}"[:500]}, dry)
            return
        if closed:
            _journal("spread.closed", {"day": today, "state": st, "confirmed_by": closed[0], "closing_order": closed[1],
                                       "legs_still_shown": {p.get("symbol"): p.get("qty") for p in positions
                                                            if p.get("symbol") in (st["short"], st["long"])}}, dry)
            if not dry:
                SPREAD_STATE.rename(STATE / f"spread-closed-{today}.json")
            st = None
    if st is None:
        # No live state names a spread. If the account holds option positions on XSP all the same (a state file lost or
        # set aside wrongly; the widened sleeve's GLD spread sat unnamed this way from 2026-11-05), plan nothing beside
        # them: 'spread.orphan', once a day, until a person settles it. Fail closed; nothing is rebuilt from here.
        legs = option_legs(positions, "XSP")
        if legs is None or legs:
            _journal("spread.orphan", {"day": today, "legs": legs,
                                       "reason": "option positions on XSP with no state file naming a spread: nothing is planned"
                                       if legs else "an option position on XSP has a quantity that cannot be read: nothing is planned"}, dry)
            return
        if not _unrecorded_settled(api, today, positions, dry):
            return                           # the journal shows a spread opened, unexpired, with no end on record: nothing is planned
    if st and today > date.fromisoformat(st["expiry"]):
        # Its expiry has passed and the account still lists the leg: no order is sent on contracts that no longer trade;
        # the run after the broker removes them records the end ('spread.gone').
        _journal("spread.check", {"day": today, "state": st, "buyback_mid": None, "exit": None,
                                  "no_order": f"expired {st['expiry']} and still listed in the account: waiting for the broker to remove the legs"}, dry)
        return
    if st:                                   # manage the open spread
        exp = date.fromisoformat(st["expiry"])
        snaps = api.option_snapshots([st["short"], st["long"]])
        try:
            qs, ql = snaps[st["short"]]["latestQuote"], snaps[st["long"]]["latestQuote"]
            mid = round((qs["bp"] + qs["ap"]) / 2 - (ql["bp"] + ql["ap"]) / 2, 2)
        except (KeyError, TypeError):
            mid = None
        why = S.spread_exit(today, exp, st["credit"], mid)
        row = {"day": today, "state": st, "buyback_mid": mid, "exit": why}
        short_q, long_q = S.leg_quote(snaps, st["short"]), S.leg_quote(snaps, st["long"])
        limit = None
        if why:
            # The exit rule fired: price the closing order from the two legs' quotes, or send none and say why
            # (sleeves.closing_columns, the wide sleeve's rule and quote test). Until 2026-12-15 a leg with no quote
            # sent the spread's full width; until 2026-12-22 this caller stepped toward the quoted cost on any two
            # positive asks (0.05 for a spread quoted worthless, 3.00 off a one-sided stub) and offered the full width
            # days before a cash settlement that cannot cost more. 'buyback_mid' above stays the raw figure the exit
            # rule read. The check is made again next session.
            row.update(S.closing_columns(today, exp, short_q, long_q, abs(S.occ_strike(st["short"]) - S.occ_strike(st["long"])),
                                         cash_settled=True))
            limit = row["closing_limit"]
        row.update(S.quoted_sides(short_q, long_q, opening=False))     # the legs as quoted, on every check (the wide row's columns)
        _journal("spread.check", row, dry)
        if limit is not None:
            cid = f"m-xsp-close-{today}"
            # never a debit when the two mids say the book would pay to close (a negative mid went out as its absolute value)
            _send(api, spread_order(st["short"], st["long"], 1, limit, False, cid), dry)
            if not dry:
                # The state stays, with the closing order's id, until the account shows the spread gone. A day limit
                # order can end unfilled (both closing orders in the widened record did); renamed 'closed' at the
                # send, the spread stayed in the account with no state naming it, a second one was planned beside it,
                # and its expiry would have been recorded nowhere. While the short leg is held the next session's run
                # checks it again and, if the exit still holds, sends a new closing order (the id carries the day).
                _write_state(SPREAD_STATE, {**st, "closing": [*(st.get("closing") or []), cid]})
        return
    bars = api.daily_bars(["SPY"], (today - timedelta(days=400)).isoformat()).get("SPY", [])
    month_end = {}
    for b in bars:
        d = date.fromisoformat(b["t"][:10])
        if (d.year, d.month) < (today.year, today.month):
            month_end[(d.year, d.month)] = b["c"]
    trend = S.trend_ok([month_end[k] for k in sorted(month_end)])
    spot = api.stock_snapshots(["SPY"])["SPY"]["latestTrade"]["p"]       # XSP = SPX/10 ~ SPY (index spot not served)
    equity = float(api.account()["equity"])
    book, sym_of = _put_book(api, today)
    plan, why = S.plan_put_spread(today, spot, book, sleeve_capital(equity) * CAPITAL_SPLIT["spread_risk"], trend)
    _journal("spread.plan", {"day": today, "spot_proxy_spy": spot, "trend_ok": trend, "plan": plan.__dict__ if plan else None,
                             "reason": why}, dry)
    if plan:
        s_sym, l_sym = sym_of[(plan.expiry, plan.short_strike)], sym_of[(plan.expiry, plan.long_strike)]
        _send(api, spread_order(s_sym, l_sym, 1, plan.credit_mid, True, f"m-xsp-open-{today}"), dry)
        if not dry:
            SPREAD_STATE.write_text(json.dumps({"expiry": plan.expiry.isoformat(), "short": s_sym, "long": l_sym,
                                                "credit": plan.credit_mid, "opened": today.isoformat()}))


def _rows() -> list[dict]:
    """The journal's rows that are not dry runs, oldest first. A line that is not JSON is skipped (the tracker reads the
    same way), and so is one with a damaged byte: a torn write must cost that line, not stop every later phase, the
    morning's sale included. No journal yet is an empty list; a journal that exists and cannot be opened raises, because
    the idempotence of every order phase rests on this read and an unreadable journal must not look like a clean day."""
    out = []
    try:
        text = JOURNAL.read_text(encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return out
    for line in text.splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if isinstance(r, dict) and not r.get("dry_run"):
            out.append(r)
    return out


def _seen(dry: bool) -> list:
    """The journal's rows and, in a dry run, the rows this run has printed so far in place of journaling them, so the
    preview of an options run decides from the same rows the real run would (the widened sleeve's rule)."""
    return _rows() + (_DRY_ROWS if dry else [])


def _journaled(kind: str, keys: tuple) -> set:
    """Rows of ``kind`` already in the journal, keyed by ``keys``: reconcile runs daily over a 14-day window and must not
    journal the same fill twice (the first three sessions did; the tracker also dedupes on read)."""
    return {tuple(str(r.get(k)) for k in keys) for r in _rows() if r.get("kind") == kind}


def _stock_fill(o: dict, prefix: str) -> bool:
    """A sleeve stock order that filled, in whole or in part (an order row from the broker or an 'order.fill' journal
    row). The spread's 'mleg' orders carry no symbol and have no daily print."""
    return bool((o.get("status") == "filled" or o.get("filled_avg_price")) and o.get("symbol") and o.get("order_class") != "mleg"
                and str(o.get("client_order_id", "")).startswith(prefix))


def _fill_days(o: dict) -> set:
    """The session(s) a filled order needs a print for: the day in its client id (m-<cls|opg>-<SYM>-<YYYY-MM-DD>-<hex>,
    the key the tracker looks the print up by) and the New York date it filled on. They differ only when an order was
    queued over a night."""
    from mandel.live.alpaca import parse_ts
    days = set()
    parts = str(o.get("client_order_id", "")).split("-")
    if len(parts) >= 7:
        try:
            days.add(date.fromisoformat("-".join(parts[3:6])).isoformat())
        except ValueError:
            pass
    try:
        days.add(parse_ts(o["filled_at"]).astimezone(ET).date().isoformat())
    except (KeyError, TypeError, ValueError):
        pass
    return days


def journal_official_prints(fills: list[dict], prefix: str, fetch=None, now: Optional[datetime] = None) -> int:
    """``print.official`` rows (Yahoo's official open and close, the prints the calendar rules are defined on, see
    mandel/live/prints.py), one per (symbol, day), never twice. Journaled: every day on which the symbol has a filled
    sleeve order, whether that fill is in the journal or in ``fills``, however old, as long as the fetch returns the
    day (the fetch reaches back to the oldest day still lacking a print); and, as before, the last four days returned
    for each symbol with a fill in ``fills``. Today's bar is left for a later run until PRINTS_FINAL_AFTER: during the
    session its "close" is only the last trade. A filled order more than one day old that still has no print after the
    fetch gets one ``print.official.missing`` row, so a hole in the registered statistic is on the record instead of
    silent; a later fetch that does return the day still journals the print. Returns print rows written."""
    from mandel.live.prints import official_prints
    now = (now or _now()).astimezone(ET)
    today = now.date()
    rows = _rows()
    need = {(o["symbol"], d) for o in [*(r for r in rows if r.get("kind") == "order.fill"), *fills] if _stock_fill(o, prefix)
            for d in _fill_days(o)}
    recent = {o["symbol"] for o in fills if _stock_fill(o, prefix)}
    seen = {(r.get("symbol"), str(r.get("day"))) for r in rows if r.get("kind") == "print.official"}
    lacking = need - seen
    syms = sorted(recent | {s for s, _ in lacking})
    if not syms:
        return 0
    oldest = min((d for _, d in lacking), default=None)
    span = 10 if oldest is None else min(750, max(10, (today - date.fromisoformat(oldest)).days + 5))   # calendar days >= sessions
    got = fetch(syms) if fetch else official_prints(syms, days=span)
    final_today = (now.hour, now.minute) >= PRINTS_FINAL_AFTER
    n = 0
    for sym in syms:
        by_day = got.get(sym) or {}
        want = set(sorted(by_day)[-4:]) if sym in recent else set()
        want |= {d for s, d in need if s == sym and d in by_day}
        for day in sorted(want):
            if (sym, day) in seen or day > today.isoformat() or (day == today.isoformat() and not final_today):
                continue
            _journal("print.official", {"day": day, "symbol": sym, "open": by_day[day]["open"], "close": by_day[day]["close"],
                                        "source": "yahoo"}, False)
            seen.add((sym, day))
            n += 1
    flagged = {(r.get("symbol"), str(r.get("day"))) for r in rows if r.get("kind") == "print.official.missing"}
    for sym, day in sorted(need - seen - flagged):
        if (today - date.fromisoformat(day)).days <= 1:
            continue                           # yesterday's and today's bars may simply not be published yet
        have = sorted(got.get(sym) or {})
        _journal("print.official.missing", {"day": day, "symbol": sym, "source": "yahoo",
                                            "returned": [have[0], have[-1]] if have else None,
                                            "reason": (f"the fetch returned {have[0]}..{have[-1]} without this day" if have else
                                                       "the fetch returned nothing for this symbol")}, False)
    return n


def journal_auction_prints(api, fills: list[dict], prefix: str, now: Optional[datetime] = None) -> int:
    """``print.auction`` rows: the listing exchange's own opening and closing cross for every day a sleeve order filled,
    beside Yahoo's ``print.official``. Yahoo's open is not always the cross (QQQM: over 5 bp away on 8 of 14 sessions in
    December 2026), so the live arms' fill gap is read against these. A day is written once both crosses are in."""
    if not hasattr(api, "auction_prints"):
        return 0
    now = now or _now()
    rows = _rows()
    need = {(o["symbol"], d) for o in [*(r for r in rows if r.get("kind") == "order.fill"), *fills] if _stock_fill(o, prefix)
            for d in _fill_days(o)} - {(r.get("symbol"), str(r.get("day"))) for r in rows if r.get("kind") == "print.auction"}
    if not need:
        return 0
    end = (now - timedelta(minutes=16)).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    got = api.auction_prints(sorted({s for s, _ in need}), min(d for _, d in need), end)
    n = 0
    for sym, day in sorted(need):
        row = (got.get(sym) or {}).get(day) or {}
        if "open" in row and "close" in row:
            _journal("print.auction", {"day": day, "symbol": sym, "open": row["open"], "close": row["close"], "source": "alpaca sip auctions"}, False)
            n += 1
    return n


def phase_reconcile(api) -> int:
    """Journal every sleeve order the broker has closed in the last RECONCILE_DAYS that the journal does not hold yet,
    then the official prints those fills are scored against. 14 days, not 3: with a 3-day reach one failed reconcile
    on a Friday, or any longer outage, dropped fills from the registered record for good. The dedupe by
    (client_order_id, status) is what makes the long reach safe to run daily.

    Last, on the paper arm and from the journal and spread.json alone (no further request): one 'spread.close_missed' row
    per XSP closing order that ended unfilled while the spread is still held (sleeves.missed_closes). Returns the exit
    status: 0, or CLOSE_MISSED_EXIT when that spread has a day or less to its expiry, so the unit shows failed on the
    evening it matters. Everything above is done by then. The live arm trades shares only and is never scanned."""
    since = (_now() - timedelta(days=reconcile_days(_rows(), _now()))).isoformat()
    fills = [o for o in api.orders("closed", after=since) if o.get("client_order_id", "").startswith("m-")]
    seen = _journaled("order.fill", ("client_order_id", "status"))
    new = [o for o in fills if (str(o.get("client_order_id")), str(o.get("status"))) not in seen]
    for o in new:
        _journal("order.fill", {k: o.get(k) for k in ("client_order_id", "symbol", "side", "qty", "filled_qty",
                                                      "filled_avg_price", "time_in_force", "status", "filled_at",
                                                      "order_class")}, False)
    try:
        n_prints = journal_official_prints(fills, "m-")
    except Exception as e:  # noqa: BLE001 - a Yahoo outage or odd body must not fail the reconcile
        n_prints = 0
        _journal("print.official.error", {"error": str(e)[:300]}, False)
    try:
        journal_auction_prints(api, fills, "m-")
    except Exception as e:  # noqa: BLE001 - as above: a data outage must not fail the reconcile
        _journal("print.auction.error", {"error": str(e)[:300]}, False)
    print(f"{len(fills)} Mandel orders reconciled ({len(new)} new), {n_prints} official prints journaled")
    if getattr(api, "live", False):
        return 0
    try:
        st = (json.loads(SPREAD_STATE.read_text()) if SPREAD_STATE.exists() else None) or None
    except Exception as e:                     # noqa: BLE001 - reported below as "the check could not be made", exit 1
        st = e
    return S.report_missed_closes({"XSP": st}, _rows(), _now(), lambda kind, payload: _journal(kind, payload, False))


VERIFY_MISMATCH = 3                                                            # 'verify' exit status: the account is not the one this state describes


def account_report(api) -> tuple:
    """(mismatches, notes). Where the account these keys open does not hold what this state directory says the sleeve holds: shares the
    journal's fills leave open (the tracker's FIFO book, after the lots it retires) and, before its expiry, the short
    leg of the spread in spread.json. Read-only. The installers run this after restoring a rebuilt box's state and
    before enabling any timer: with the keys of another account (two key pairs are typed minutes apart during a
    rebuild) every later run would journal the restored spread as gone, plan a new one and trade shares in the wrong
    account, and those rows would stay in the forward record. More than the journal says is not a mismatch (a shared
    paper account holds other pilots' positions). Fills the broker has and the 16:20 reconcile has not journaled yet are
    counted, so a re-run of an installer at midday does not read this morning's sale as a missing share.

    The spread is settled the way the options run settles it (alpaca.spread_closing, alpaca.spread_opening: the journal,
    then the broker's own record of the order), and what that run will set right by itself is a NOTE, not a mismatch:
    one of the spread's closing orders filled; its opening order ended unfilled, was refused or is still working; it
    expires today. Until 2026-12-15 any state whose short leg was not held stopped the paper installer from the moment
    a closing order filled until the next day's options run. A mismatch remains: the opening order FILLED, no closing
    order of ours did, and the account is not short the leg; or the journal checked the spread as held and this account
    has no such order (alpaca.OtherAccount). A broker that cannot be asked raises: unverified is not verified."""
    from mandel.live import tracker as T
    from mandel.live.alpaca import (OtherAccount, anchor_mismatch, option_legs, spread_closing, spread_held, spread_opening,
                                    spread_size_report, state_incomplete)
    positions = api.positions()
    qty: dict = {}
    for p in positions:
        try:
            qty[p.get("symbol")] = float(p.get("qty") or 0)
        except (TypeError, ValueError):
            continue
    rows = _rows()
    out = [f"the journal's fills leave {lots:g} {sym} open and the account holds {qty.get(sym, 0):g}"
           for sym, lots in sorted(T.open_lots(_with_unjournaled_fills(rows, api)).items()) if lots > qty.get(sym, 0)]
    notes = []
    st = (json.loads(SPREAD_STATE.read_text()) if SPREAD_STATE.exists() else None) or None
    today = _now().date()
    named: set = set()
    anchored = False
    broken = state_incomplete("spread.json", st) if st else None
    if broken:
        out.append(broken)
        st = None                              # nothing below can read it; what the account holds on XSP is still noted
    what = f"spread.json names {st['short']} / {st['long']} (expiry {st['expiry']}, opened {st.get('opened')})" if st else ""
    try:
        legs = option_legs(positions, "XSP")
    except Exception:                          # noqa: BLE001 - a positions answer this cannot read is the options run's to refuse
        legs = None
    if st and date.fromisoformat(str(st["expiry"])[:10]) < today:
        # Past its expiry there is nothing to compare, and silence would read as "all recorded".
        notes.append(f"spread.json names {st['short']} / {st['long']}, which expired {st['expiry']}; the next options run records "
                     f"its end ('spread.gone', with the broker's activities) and sets the file aside")
    elif st and legs is None:
        pass                                   # held or not cannot be told (spread_held would raise): the note below says so
    elif st and spread_held(positions, st["short"]):
        anchored, named = True, {st["short"], st["long"]}
        wrong, odd = spread_size_report(positions, st, today)
        if wrong:
            out.append(f"{what}: {wrong}")
        if odd:
            notes.append(f"{what}: {odd}")
    elif st:
        try:
            closed = spread_closing(rows, st, api)
            verdict, how = ("closed", None) if closed else spread_opening(rows, st, f"m-xsp-open-{st.get('opened')}", api)
        except OtherAccount as e:
            return out + [f"{what}: {e}"], notes
        if verdict == "closed":
            notes.append(f"{what}: its closing order {closed[1]} filled ({closed[0]}); the next options run records it closed")
        elif verdict == "unfilled":
            notes.append(f"{what}: its opening order ended unfilled, was refused or never reached the broker, so this spread "
                         f"never existed; the next options run sets the file aside")
        elif verdict == "pending":
            notes.append(f"{what}: its opening order is still working at the broker ({how}); nothing is held yet")
        elif str(st["expiry"])[:10] == today.isoformat():
            notes.append(f"{what}: it expires today and the account no longer shows its short leg; the next options run records its end")
        else:
            out.append(f"{what}: its opening order FILLED ({how}) and the account is not short {st['short']}")
    # XSP option positions that spread.json does not name: the options run journals 'spread.orphan' for them every day
    # and plans nothing. Until 2026-12-15 this check passed that state without a word.
    if legs is None:
        notes.append("an option position on XSP has a quantity that cannot be read; the options run sends and plans nothing there "
                     "('spread.unknown') and keeps any state file")
    else:
        extra = {k: q for k, q in legs.items() if k not in named}
        if extra:
            notes.append(f"the account holds {extra} on XSP with no state file naming them; the options run records 'spread.orphan' "
                         f"and plans nothing beside them until a person settles it")
    if not anchored:
        # Nothing the account HOLDS ties it to this journal (the share comparison above passes any account that holds
        # at least as much, and none at all when the journal leaves no lot open). Ask for one order the journal saw
        # filled. Until 2026-12-15 the notes above ("expires today", "its closing order filled", "ended unfilled")
        # rested on the journal alone and another account's keys passed. A broker that cannot be asked raises.
        wrong = anchor_mismatch(rows, api, "m-")
        if wrong:
            out.append(wrong)
    return out, notes


def account_mismatches(api) -> list[str]:
    return account_report(api)[0]


def phase_verify(api) -> int:
    """0: nothing contradicts the record. 3 (VERIFY_MISMATCH): something does, listed line by line. 1: the check could
    not be made (the broker unreachable, an answer in a shape nothing here reads): the traceback, then one plain line,
    because the installers print different advice for 1 and 3 and ACCEPT_ACCOUNT_MISMATCH cannot pass a check that did
    not run."""
    try:
        bad, notes = account_report(api)
    except Exception as e:                     # noqa: BLE001 - unverified is not verified, and it must say so in words
        traceback.print_exc()
        print(f"verify: the check could NOT be made ({type(e).__name__}: {str(e)[:300]}). Nothing was compared and nothing was "
              f"changed; this is not an account mismatch.")
        return 1
    for n in notes:
        print(f"verify: note: {n}")
    if not bad:
        print(f"verify: the account holds what the journal and the state in {STATE} say" + (f" ({len(notes)} note(s))" if notes else ""))
        return 0
    print(f"verify: the account these keys open does NOT hold what the state in {STATE} says:")
    for b in bad:
        print(f"  - {b}")
    print("Either these are the keys of another account, or the positions left it (sold by hand, an account reset, an early\n"
          "assignment), or a line above names something a person must look at. Nothing was changed. With the timers\n"
          "running, the next phases would record the difference as fact.")
    return VERIFY_MISMATCH


def phase_status(api) -> None:
    a = api.account()
    out = {"paper": not api.live, "equity": a.get("equity"), "cash": a.get("cash"),
           "positions": [(p["symbol"], p["qty"], p.get("unrealized_pl")) for p in api.positions()],
           "spread": json.loads(SPREAD_STATE.read_text()) if SPREAD_STATE.exists() else None,
           "kill": KILL.exists(), "state": str(STATE)}
    if api.live:
        out.update(live=True, armed=not getattr(api, "read_only", False), halt=HALT.exists(), shares_per_symbol=LIVE_SHARES,
                   max_loss_usd=LIVE_MAX_LOSS_USD, realised_pnl_usd=round(realised_loss(JOURNAL), 2),
                   account_blocked=bool(a.get("trading_blocked") or a.get("account_blocked")),
                   pattern_day_trader=a.get("pattern_day_trader"))
    print(json.dumps(out, indent=1))


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m mandel.live.runner")
    p.add_argument("phase", choices=["close", "open", "options", "reconcile", "status", "verify"])
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--live", action="store_true", help="real money: also needs MANDEL_ALPACA_LIVE=I-UNDERSTAND")
    a = p.parse_args(argv)
    configure(a.live)
    from mandel.live.alpaca import Alpaca, LiveRefused
    # reads and dry runs may open the live endpoint before the switch is typed; an order never can
    try:
        api = Alpaca(live=a.live, read_only=a.live and (a.dry_run or a.phase in ("reconcile", "status", "verify")))
    except LiveRefused as e:
        # the live timers run from install day; until the user writes the switch each order phase records that it
        # placed nothing and exits cleanly (the tracker shows 'installed, not armed')
        _journal("live.not_armed", {"phase": a.phase, "reason": str(e)}, a.dry_run)
        print(f"{a.phase}: not armed, nothing placed ({e})")
        return 0
    run = {"close": lambda: phase_close(api, a.dry_run), "open": lambda: phase_open(api, a.dry_run),
           "options": lambda: phase_options(api, a.dry_run), "reconcile": lambda: phase_reconcile(api),
           "status": lambda: phase_status(api), "verify": lambda: phase_verify(api)}[a.phase]
    if a.phase not in ORDER_PHASES:
        return run() or 0
    try:
        run()
    except Exception as e:                     # noqa: BLE001
        # An order phase that dies (the broker unreachable, a body in an unexpected shape, no close time in the
        # calendar) placed nothing further. Left as a bare traceback the day would simply be absent from the journal:
        # show the traceback, record one row, and exit non-zero so systemd marks the unit failed and the tracker can
        # count it. A KILL or a blocked account leaves through SystemExit and is not a failure.
        traceback.print_exc()
        try:
            _journal("phase.failed", {"phase": a.phase, "error": f"{type(e).__name__}: {e}"[:300]}, a.dry_run)
        except Exception:                      # noqa: BLE001 - the journal itself may be what failed
            traceback.print_exc()
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
