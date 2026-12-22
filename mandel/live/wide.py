"""
Widened asset sleeves (forward tests T-567 and T-568): more assets, holds up to 30 days, its own account and journal.
=====================================================================================================================

    python -m mandel.live.wide close    [--dry-run]   # runs at 12:46 and 15:46 ET; acts only 4-16 min before that day's close
    python -m mandel.live.wide options  [--dry-run]   # runs at 12:27 and 15:27 ET; acts only 15-45 min before that day's close
    python -m mandel.live.wide reconcile                # fills of the last 14 days the journal does not hold yet; exit 4 when a
                                                        # closing order ended unfilled with a day or less to the spread's expiry
    python -m mandel.live.wide status
    python -m mandel.live.wide verify                   # read-only: is the account short the spreads the state files name? exit 3 if not

  T-567  pre-holiday IWM: buy IWM at the close of the session before the last session ahead of a scheduled NYSE holiday,
         sell it at that pre-holiday session's close (T-349: +12.3 bps vs other days, 2000-2026, p 0.048; one-day hold).
         Early-close sessions (the day before Independence Day, Christmas Eve) are handled by the 12:46 run.
  T-576  IEF over the month's last session: bought at the close of the second-to-last session, sold at the last
         session's close (T-574: Treasury month-end extension, +10 bp 1990-2026 in IEF, decayed to ~0 since 2024).
  T-568  one defined-risk put credit spread per underlying on GLD, TLT and USO: the standard monthly expiry 30-45 days out,
         short strike the highest listed at or below 95% of spot, long strike WIDTH lower, closed at 50% of the credit or
         at 21 days to expiry (holds 9-24 days). Basis: each asset's implied variance exceeds its realised variance
         (T-50/T-244/T-271 gold, T-64 Treasuries, T-63/T-512 crude); the spread form is NOT backtested (forward only).
         ETF options are American and physically settled: exiting at 21 DTE keeps the short strike far from expiry.

Separate from T-559/T-560 in everything: its own capital (MANDEL_WIDE_CAPITAL, default 5,000), state directory
(MANDEL_WIDE_STATE), client-order prefix 'w-', KILL file, and Alpaca keys (a second paper account is recommended so the
two forward records do not share cash). Paper only, under the same live switch as mandel.live.alpaca. Never borrows:
the IWM slot is capped by cash plus what it already holds; a spread is opened only when its max loss fits its budget.

A spread in state whose short leg is no longer in the account is journaled 'spread.closed' when one of our closing
orders filled, 'spread.unfilled' when its opening order never filled (it expired at the mid or was rejected), and
'spread.gone' when it was held and no closing order of ours filled: it expired, was assigned or was closed by the
broker, typically while the box was down. That row carries the broker's activity rows on the two legs and no P&L; an
assigned ETF put leaves shares in the account that no sleeve here manages. When the broker cannot be asked, or its
answer contradicts the journal, the row is 'spread.unknown': the state file stays and nothing is planned for that
underlying that day (alpaca.spread_opening has the rules). A state file is kept, with the closing order's id, after a
closing order is SENT: a day limit order can end unfilled, and both closing orders of the first eight weeks did.

The closing order's price (sleeves.closing_columns, since 2026-12-22): the mid more than 10 days from expiry, halfway to
the quoted cost at 6 to 10 days, the quoted cost (short leg's ask minus long leg's bid) at 5 or fewer, never above the
spread's width. It is priced from the same leg quotes the 'spread.check' row records, so those columns are no longer
record-only: a leg that fails the quote test (sleeves.leg_quotes) means NO closing order that day, and legs quoted wider
together than a quarter of the spread's width keep the limit at the mid. The row says which ('no_order',
'step_skipped', 'cap_binds') and 'closing_price_rule' names the price used. Opening orders still go at the mid credit.

The options phase acts once per underlying and session, inside its window: a 'spread.plan' or 'spread.check' row for
(underlying, today) in the journal stops a second run, as the paper runner's does. The reconcile writes one
'spread.close_missed' row per closing order that ended unfilled while its spread is still held; that row is not a
decision and stops nothing.

Every journal row carries 'commit', the commit of the checkout the process runs from (sleeves.checkout_commit).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import traceback
import uuid
from dataclasses import dataclass
from datetime import date, datetime, time as dtime, timedelta
from pathlib import Path
from typing import Optional
from zoneinfo import ZoneInfo

from mandel.live import sleeves as S

ET = ZoneInfo("America/New_York")
STATE = Path(os.environ.get("MANDEL_WIDE_STATE") or (Path.home() / "mandel-wide-state"))
JOURNAL = STATE / "journal.jsonl"
KILL = STATE / "KILL"
CAPITAL = float(os.environ.get("MANDEL_WIDE_CAPITAL") or 5000)
PREHOL_SLOT = 0.40                                  # of CAPITAL
MONTHEND_SLOT = 0.30                                # T-576: IEF held over the month's last session
SPREADS = {"GLD": 5.0, "TLT": 2.0, "USO": 2.0}       # underlying -> width in points
SPREAD_BUDGET = 0.10                                # max loss per spread, of CAPITAL
CLOSE_WINDOW_MIN = (4, 16)                          # act only this many minutes before the session's close
OPTIONS_WINDOW_MIN = (15, 45)                       # the spreads: the paper runner's options window (runner.WINDOW_MIN)
# Journal rows that say the options phase decided for (underlying, day): a second run in the window does nothing for it.
DECIDED_KINDS = ("spread.plan", "spread.check", "spread.orphan")
VERIFY_MISMATCH = 3                                 # 'verify' exit status: the account is not the one this state describes
RECONCILE_DAYS = 14                                 # broker fills read this far back (deduped by the journal); with 3, one
                                                    # failed reconcile on a Friday or any longer outage dropped fills for good
CLOSE_MISSED_EXIT = S.CLOSE_MISSED_EXIT             # 'reconcile' exit status: a closing order ended unfilled, a day or less to expiry
COMMIT = S.checkout_commit()                        # read once, when the process starts: the code that writes this run's rows


# ------------------------------------------------------------------------------------------------ calendar --

def sessions_from(cal: list) -> dict:
    """{date: close time, or None} from Alpaca /v2/calendar rows: the parser the paper and live runners share
    (alpaca.session_closes). A row without a readable close maps to None, not to an assumed 16:00, and the close phase
    then sends nothing: on an early close a 15:46 'day' order would be queued for the next session."""
    from mandel.live.alpaca import session_closes
    return session_closes(cal)


def is_pre_holiday(day: date, sess: dict) -> bool:
    """``day`` is a session and a weekday between it and the next session is not a session (a scheduled holiday)."""
    if day not in sess:
        return False
    later = sorted(d for d in sess if d > day)
    if not later:
        return False
    d = day + timedelta(days=1)
    while d < later[0]:
        if d.weekday() < 5:
            return True
        d += timedelta(days=1)
    return False


def prehol_target(day: date, sess: dict) -> bool:
    """Hold IWM from ``day``'s close when the next session is a pre-holiday session."""
    later = sorted(d for d in sess if d > day)
    return bool(later) and is_pre_holiday(later[0], sess)


def monthend_target(day: date, sess: dict) -> bool:
    """Hold IEF from ``day``'s close when the next session is the last session of its month (T-576)."""
    later = sorted(d for d in sess if d > day)
    if not later:
        return False
    nxt = later[0]
    return not any(d > nxt and (d.year, d.month) == (nxt.year, nxt.month) for d in sess)


def in_close_window(now: datetime, close_t: Optional[dtime], window: tuple = CLOSE_WINDOW_MIN) -> bool:
    """``now`` is between window[1] and window[0] minutes before today's close. No close time: never."""
    if close_t is None:
        return False
    close_dt = now.replace(hour=close_t.hour, minute=close_t.minute, second=0, microsecond=0)
    mins = (close_dt - now).total_seconds() / 60
    return window[0] <= mins <= window[1]


# ------------------------------------------------------------------------------------------------- spreads --

@dataclass
class Plan:
    underlying: str
    expiry: date
    short_strike: float
    long_strike: float
    credit_mid: float
    max_loss: float


def plan_spread(underlying: str, today: date, spot: float, book: dict, budget: float) -> tuple:
    """T-560's selection with this underlying's width; ``book``: {expiry: {strike: (bid, ask)}}."""
    width = SPREADS[underlying]
    exp = S.monthly_expiry(today, book)
    if exp is None:
        return None, f"no monthly expiry {S.SPREAD_DTE[0]}-{S.SPREAD_DTE[1]} days out"
    puts = book[exp]
    shorts = [k for k in puts if k <= S.SPREAD_OTM * spot]
    if not shorts:
        return None, "no strike at or below 95% of spot"
    ks = max(shorts)
    kl = round(ks - width, 2)
    if kl not in puts:
        return None, f"long strike {kl} not listed"
    (sb, sa), (lb, la) = puts[ks], puts[kl]
    if sb <= 0 or sa < sb or la < lb or lb < 0:
        return None, f"no two-sided quotes on {ks}/{kl}"
    credit = round((sb + sa) / 2 - (lb + la) / 2, 2)
    if credit <= 0:
        return None, f"non-positive mid credit {credit}"
    max_loss = round((width - credit) * 100, 2)
    if max_loss > budget:
        return None, f"max loss ${max_loss} above the budget ${budget:.0f}"
    return Plan(underlying, exp, ks, kl, credit, max_loss), "open"


def quoted_sides(short_q, long_q, opening: bool) -> dict:
    """The quote columns of a 'spread.plan' or 'spread.check' row (sleeves.quoted_sides): the two legs' bid and ask as
    seen at the decision, their summed width, and the spread priced on the side a taker would get. Opening: the credit
    at the short leg's bid minus the long leg's ask. Closing: the debit at the short leg's ask minus the long leg's bid.
    The feed is Alpaca's indicative option feed. A missing, one-sided or crossed leg gives None, never a guess.

    On an OPENING row these are record columns for T-568's read (decision 2026-12-21): the opening order goes at the mid
    credit whatever they say. On a CLOSING row they are not record-only any more. Since 2026-12-22 the closing order is
    priced from the same legs through the same test (sleeves.leg_quotes): 'buyback_ask_side' is the quoted cost the
    limit steps toward, and legs that give None here get no closing order at all. So a change to that test changes
    orders, and loosening it is the owner's decision."""
    return S.quoted_sides(short_q, long_q, opening)


def _leg_quote(snapshots: dict, sym: str):
    return S.leg_quote(snapshots, sym)


# -------------------------------------------------------------------------------------------------- runner --

_DRY_ROWS: list = []                           # what this dry run has printed in place of journaling it (see _seen)


def _journal(kind: str, payload: dict, dry: bool) -> None:
    rec = {"ts": datetime.now(ET).isoformat(timespec="seconds"), "kind": kind, "dry_run": dry, "commit": COMMIT, **payload}
    if dry:
        _DRY_ROWS.append(json.loads(json.dumps({**rec, "dry_run": False}, default=str)))      # in the form the journal would hold
        print(json.dumps(rec, default=str, indent=1)); return
    STATE.mkdir(parents=True, exist_ok=True)
    with open(JOURNAL, "a") as f:
        f.write(json.dumps(rec, default=str) + "\n")


def _rows() -> list:
    """The journal's rows that are not dry runs, oldest first; a line that is not JSON, or has a damaged byte, is
    skipped. No journal yet is an empty list; one that exists and cannot be opened raises instead of looking empty (the
    reconcile would journal every fill again, and a held spread would look never opened)."""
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
    """The journal's rows and, in a dry run, the rows this run has printed so far in place of journaling them. Every
    decision of the options run that reads the journal reads this: until 2026-12-15 a dry run could not see its own
    earlier rows, so after printing 'spread.closed' or 'spread.gone' for a spread it went on to print a second, different
    end for it ('swept', or 'spread.unknown' and no plan) that the real run never writes. A preview that differs from the
    run it previews is worse than none."""
    return _rows() + (_DRY_ROWS if dry else [])


def _guard(phase: str) -> None:
    if KILL.exists():
        sys.exit(f"{phase}: KILL file present at {KILL}: no orders")


def _send(api, order: dict, dry: bool) -> None:
    if dry:
        print("DRY RUN, not sent:", json.dumps(order)); return
    try:
        res = api.submit(order)
        _journal("order.sent", {"order": order, "id": res.get("id"), "status": res.get("status")}, False)
    except Exception as e:
        _journal("order.rejected", {"order": order, "error": str(e)[:500]}, False)


def _calendar(api, today: date) -> dict:
    """{session: close time} around ``today``. An answer that is not a calendar raises (alpaca.sessions_around): read
    leniently, an empty body says "today is not a session" and both phases would do nothing, silently, on a session."""
    from mandel.live.alpaca import sessions_around
    return sessions_around(api.calendar((today - timedelta(days=10)).isoformat(), (today + timedelta(days=40)).isoformat()), today)


def _write_state(path: Path, st: dict) -> None:
    """Replace a state file in one step (write beside it, then rename): a torn file would read as no spread."""
    tmp = path.with_name("." + path.name + ".tmp")          # a dot name: the push scripts' spread*.json and *.json* globs skip it
    tmp.write_text(json.dumps(st))
    os.replace(tmp, path)


def phase_close(api, dry: bool, now: Optional[datetime] = None) -> None:
    _guard("close")
    from mandel.live.alpaca import auction_order
    now = now or datetime.now(ET)
    today = now.date()
    sess = _calendar(api, today)
    if today not in sess:
        print(f"{today} is not a session"); return
    if not dry and not sess[today]:
        # raised, not printed: main records it as 'phase.failed'. Printed, the day was simply absent from the journal.
        raise RuntimeError(f"/v2/calendar gave no close time for {today}: the window is unknown, nothing sent")
    if not dry and not in_close_window(now, sess[today]):
        print(f"outside the closing-auction window for a {sess[today]} close"); return
    acct = api.account()
    cash = float(acct.get("cash") or 0)
    held = {p["symbol"]: int(float(p["qty"])) for p in api.positions() if p["symbol"] in ("IWM", "IEF")}
    snap = api.stock_snapshots(["IWM", "IEF"])
    plan = {"IWM": (prehol_target(today, sess), PREHOL_SLOT), "IEF": (monthend_target(today, sess), MONTHEND_SLOT)}
    orders, budgets, prices = [], {}, {}
    free = cash + sum(held.get(s, 0) * snap[s]["latestTrade"]["p"] for s in held)   # never borrows across both slots
    for sym, (hold, slot) in plan.items():
        px = snap[sym]["latestTrade"]["p"]
        budget = min(CAPITAL * slot, free)
        want = S.shares_for(budget, px) if hold else 0
        free -= want * px
        delta = want - held.get(sym, 0)
        budgets[sym], prices[sym] = budget, px
        if delta:
            orders.append(auction_order(sym, abs(delta), "buy" if delta > 0 else "sell", "cls",
                                        f"w-cls-{sym}-{today}-{uuid.uuid4().hex[:6]}", not api.live))
    _journal("close.decision", {"day": today, "close_time": sess[today], "pre_holiday_next": plan["IWM"][0],
                                "month_end_next": plan["IEF"][0], "prices": prices, "budgets": budgets, "held": held,
                                "orders": orders}, dry)
    for o in orders:
        _send(api, o, dry)


def _book(api, underlying: str, today: date) -> tuple:
    lo, hi = S.SPREAD_DTE
    cons = api.option_contracts(underlying, "put", (today + timedelta(days=lo)).isoformat(),
                                (today + timedelta(days=hi)).isoformat())
    snaps = api.option_snapshots([c["symbol"] for c in cons])
    book, sym = {}, {}
    for c in cons:
        q = (snaps.get(c["symbol"]) or {}).get("latestQuote") or {}
        if "bp" in q and "ap" in q:
            e, k = date.fromisoformat(c["expiration_date"]), float(c["strike_price"])
            book.setdefault(e, {})[k] = (float(q["bp"]), float(q["ap"]))
            sym[(e, k)] = c["symbol"]
    return book, sym


def _unheld_spread(api, u: str, path: Path, st: dict, today: date, positions: list, dry: bool) -> bool:
    """The state file names a spread whose short leg is not in the account (the histories are told apart in
    alpaca.spread_closing and alpaca.spread_opening, the rules the paper runner uses). True: the state was set aside as
    closed, gone or unfilled and the caller plans again today. False: nothing may be planned for this underlying today
    (its opening order is still working, or the broker could not be asked or contradicts the journal: 'spread.pending'
    or 'spread.unknown', the state file stays)."""
    from mandel.live.alpaca import spread_closing, spread_end_seen, spread_gone_payload, spread_opening
    rows = _seen(dry)
    try:
        closed = spread_closing(rows, st, api)
        verdict, how = ("closed", None) if closed else spread_opening(rows, st, f"w-{u}-open-{st.get('opened')}", api)
    except Exception as e:                     # noqa: BLE001 - "could not ask" is journaled as that, for this underlying only
        _journal("spread.unknown", {"underlying": u, "day": today, "state": st, "error": f"{type(e).__name__}: {e}"[:300]}, dry)
        return False
    if verdict == "pending":
        _journal("spread.pending", {"underlying": u, "day": today, "state": st, "status": how}, dry)
        return False
    if verdict == "closed":
        _journal("spread.closed", {"underlying": u, "day": today, "state": st, "confirmed_by": closed[0], "closing_order": closed[1]}, dry)
    elif verdict == "held":
        # It WAS held and no closing order of ours filled: it expired, was assigned (these are American, physically
        # settled) or was closed by the broker while the box was down. Journaled with the broker's activity rows on the
        # two legs and no guessed P&L; recording it as 'unfilled' would erase a spread from the forward record.
        # Only when an END was seen (alpaca.spread_end_seen): otherwise this is one positions answer without the leg, the
        # state stays and nothing is planned beside a spread that may well be held.
        payload = spread_gone_payload(api, st, today, positions, how)
        seen = spread_end_seen(payload)
        if seen is None:
            _journal("spread.unknown", {"underlying": u, "day": today, "state": st,
                                        "error": (f"the account does not show the short leg {st['short']}, its expiry has not passed and the "
                                                  "broker's activities show no expiry, assignment, exercise or buy-back on it"
                                                  + (f" (they could not be read: {payload.get('error')})" if payload.get("activities") is None else "")
                                                  + ": not recorded as gone, the state is kept and nothing is planned")[:500]}, dry)
            return False
        _journal("spread.gone", {"underlying": u, **payload, "end_seen": seen}, dry)
        verdict = "gone"
    else:
        _journal("spread.unfilled", {"underlying": u, "day": today, "state": st}, dry)
    if not dry:
        path.rename(STATE / f"spread-{u}-{verdict}-{today}.json")
    return True


def _restorable(rows: list, u: str, legs: dict, today: date) -> tuple:
    """(state, opening client id) when the journal proves the option legs the account holds on ``u`` are one spread
    THIS sleeve opened and never closed; else (None, why not). Every condition must hold:

      * the account holds exactly two option positions on the root: short exactly 1 of one, long exactly 1 of the other;
      * the journal has an 'order.sent' opening order of this sleeve (w-<u>-open-<day>, quantity 1) that sold the short
        leg and bought the long one, and an 'order.fill' row shows that order filled;
      * no closing order of this sleeve for those two legs, sent on or after that day, shows filled in the journal, and
        no 'spread.closed' or 'spread.gone' row names that spread (the journal would then say "ended" and the account
        "held": not ours to settle);
      * the credit and expiry can be read from the journal (the newest 'spread.check' state for these legs and that open
        day, else that day's 'spread.plan'), and the expiry agrees with the OCC symbol.

    Why this exists: until 2026-12-10 the state file was set aside as closed the moment a closing order was SENT. The
    GLD 340/335 spread opened 2026-11-03 had its closing order of 2026-11-05 expire unfilled, so on 2026-12-10 the
    account still held it and no state named it; the next run would have planned a second GLD spread beside it and its
    expiry on 2026-12-18 would have been recorded nowhere."""
    from mandel.live.alpaca import filled_in_journal, occ_expiry
    from mandel.live.alpaca import order_legs as _order_legs
    if len(legs) != 2:
        return None, f"{len(legs)} option position(s) on {u}: one spread is exactly two"
    shorts, longs = [k for k, q in legs.items() if q == -1], [k for k, q in legs.items() if q == 1]
    if len(shorts) != 1 or len(longs) != 1:
        return None, f"not short exactly 1 and long exactly 1 on {u}"
    short, long_ = shorts[0], longs[0]
    sent = [r.get("order") or {} for r in rows if r.get("kind") == "order.sent"]
    opens = [str(o.get("client_order_id")) for o in sent
             if str(o.get("client_order_id") or "").startswith(f"w-{u}-open-") and str(o.get("qty")) == "1"
             and _order_legs(o) == ([short], [long_])]
    filled = sorted({c for c in opens if filled_in_journal(rows, c)})
    if not filled:
        return None, "the journal has no filled opening order of this sleeve for exactly these two legs"
    cid = filled[-1]                                     # the id ends in the ISO day: the newest sorts last
    opened = cid[len(f"w-{u}-open-"):]
    closing = [str(o.get("client_order_id")) for o in sent
               if str(o.get("client_order_id") or "").startswith(f"w-{u}-close-") and _order_legs(o) == ([long_], [short])
               and str(o.get("client_order_id"))[len(f"w-{u}-close-"):] >= opened]
    closing = list(dict.fromkeys(closing))
    done = [c for c in closing if filled_in_journal(rows, c)]
    if done:
        return None, f"the journal shows closing order {done[-1]} filled, and the account still holds both legs"
    # A spread the journal already records as ended is never brought back: the options run writes 'spread.closed' when
    # the BROKER shows a closing order filled that the reconcile has not journaled yet, and the two legs may still be in
    # the positions answer that same minute. Restored here, a second closing order would go out against them.
    if any(r.get("kind") in ("spread.closed", "spread.gone") and (r.get("state") or {}).get("short") == short
           and str((r.get("state") or {}).get("opened")) == opened for r in rows):
        return None, f"the journal records the spread opened by {cid} as ended (spread.closed or spread.gone), and the account still holds both legs"
    st = None
    for r in rows:                                       # oldest first: the last match is the newest
        got = r.get("state") or {}
        if r.get("kind") == "spread.check" and got.get("short") == short and got.get("long") == long_ and str(got.get("opened")) == opened:
            st = {k: got.get(k) for k in ("expiry", "short", "long", "credit", "opened")}
    if st is None:
        for r in rows:
            plan = r.get("plan") or {}
            if r.get("kind") == "spread.plan" and str(r.get("underlying")) == u and str(r.get("day")) == opened and plan:
                st = {"expiry": str(plan.get("expiry"))[:10], "short": short, "long": long_, "credit": plan.get("credit_mid"), "opened": opened}
    exp = occ_expiry(short)
    try:
        ok = st is not None and exp is not None and exp == occ_expiry(long_) and float(st["credit"]) > 0 and str(st["expiry"])[:10] == exp.isoformat()
    except (TypeError, ValueError, KeyError):
        ok = False
    if not ok:
        return None, f"the journal's rows for {cid} do not give a usable credit and expiry"
    return {**st, "expiry": exp.isoformat(), "closing": closing, "restored": today.isoformat()}, cid


def _unrecorded(rows: list, u: str, live: Optional[dict]) -> list:
    """[(state, opening client id)] for every spread of this sleeve on ``u`` that the journal shows OPENED and whose end
    it does not hold (alpaca.unrecorded_spreads, the rule the paper runner uses for XSP)."""
    from mandel.live.alpaca import unrecorded_spreads
    return unrecorded_spreads(rows, f"w-{u}-open-", f"w-{u}-close-", live, lambda r: str(r.get("underlying")) == u)


def _sweep_ended(api, u: str, live: Optional[dict], today: date, positions: list, dry: bool) -> None:
    """Journal the end of each spread _unrecorded finds whose expiry day has PASSED and whose short leg the account no
    longer lists (alpaca.sweep_ended_spreads). Sends nothing, plans nothing and never stops the run."""
    from mandel.live.alpaca import sweep_ended_spreads
    try:
        rows = _seen(dry)
        found = _unrecorded(rows, u, live)
    except Exception as e:                     # noqa: BLE001 - bookkeeping for the record; the run goes on
        print(f"{u}: the sweep for ended spreads failed ({type(e).__name__}: {e}); tried again next run")
        return
    sweep_ended_spreads(api, found, rows, today, positions, lambda kind, payload: _journal(kind, {"underlying": u, **payload}, dry), u)


def _unrecorded_settled(api, u: str, today: date, positions: list, dry: bool) -> bool:
    """Called when no state names a spread on ``u`` and the account shows no option position there, before a plan. True:
    plan. False: the journal shows a spread of this sleeve opened on ``u``, unexpired, with no end recorded and none to
    be seen at the broker: 'spread.unknown', nothing is planned (alpaca.unrecorded_spread_settled)."""
    from mandel.live.alpaca import unrecorded_spread_settled
    rows = _seen(dry)
    return unrecorded_spread_settled(api, _unrecorded(rows, u, None), rows, today, positions,
                                     lambda kind, payload: _journal(kind, {"underlying": u, **payload}, dry), u)


def _unnamed_legs(u: str, positions: list, rows: list, today: date, dry: bool) -> tuple:
    """No live state file names a spread on ``u``. Before anything is planned, look at the account: (state, True) when
    it holds a spread of this sleeve that the journal proves (see _restorable; journaled 'spread.restored', state file
    written, and the caller runs the normal exit check on it this same run); (None, True) when the root holds no option
    position and a new spread may be planned; (None, False) when it holds option positions that cannot be tied to one
    of this sleeve's orders, or whose size cannot be read: 'spread.orphan' or 'spread.unknown' is journaled and NOTHING
    is planned for this underlying. A person settles an orphan; the sleeve never opens a spread beside one."""
    from mandel.live.alpaca import option_legs
    legs = option_legs(positions, u)
    if legs is None:
        _journal("spread.unknown", {"underlying": u, "day": today, "state": None,
                                    "error": f"an option position on {u} has a quantity that cannot be read: nothing is planned"}, dry)
        return None, False
    if not legs:
        return None, True
    st, how = _restorable(rows, u, legs, today)
    if st is None:
        _journal("spread.orphan", {"underlying": u, "day": today, "legs": legs, "reason": how}, dry)
        return None, False
    _journal("spread.restored", {"underlying": u, "day": today, "state": st, "opening_order": how, "legs": legs}, dry)
    if not dry:
        STATE.mkdir(parents=True, exist_ok=True)
        _write_state(STATE / f"spread-{u}.json", st)
    return st, True


def phase_options(api, dry: bool, now: Optional[datetime] = None) -> None:
    _guard("options")
    from mandel.live.alpaca import account_positions, option_legs, spread_closing, spread_held, spread_order
    now = now or datetime.now(ET)
    today = now.date()
    sess = _calendar(api, today)
    if today not in sess:
        print(f"{today} is not a session"); return
    # The window hangs on the session's close, like the paper runner's options phase. Until 2026-12-10 this phase had
    # none: on an early close (13:00 on 2026-12-24) its one 15:27 run priced exits from post-close quotes and sent day
    # orders that Alpaca queues for the next session, writing state for a spread that did not exist yet.
    if not dry and not sess[today]:
        raise RuntimeError(f"/v2/calendar gave no close time for {today}: the window is unknown, nothing sent")
    if not dry and not in_close_window(now, sess[today], OPTIONS_WINDOW_MIN):
        print(f"outside the options window ({OPTIONS_WINDOW_MIN[1]} to {OPTIONS_WINDOW_MIN[0]} minutes before a {sess[today]} close): nothing to do"); return
    _DRY_ROWS.clear()
    done = {str(r.get("underlying")) for r in _rows() if r.get("kind") in DECIDED_KINDS and str(r.get("day")) == str(today)}
    positions = account_positions(api)         # not a list of positions raises: "no answer" must never read as "nothing held"
    for u in SPREADS:
        if not dry and u in done:              # the journal is what makes a second run in the window safe
            print(f"{u}: already decided for {today} (journal): nothing to do"); continue
        path = STATE / f"spread-{u}.json"
        # {} or [] in a file someone emptied by hand is no state: it must take the account look below, not skip it
        st = (json.loads(path.read_text()) if path.exists() else None) or None
        _sweep_ended(api, u, st, today, positions, dry)
        if st and option_legs(positions, u) is None:
            # Held or not cannot be told. Read as "not held", a held spread was journaled gone and its state set aside
            # before the quantity was noticed; the state stays and nothing is sent or planned here today.
            _journal("spread.unknown", {"underlying": u, "day": today, "state": st,
                                        "error": f"an option position on {u} has a quantity that cannot be read: the state is kept, nothing is sent"}, dry)
            continue
        if st and not spread_held(positions, st["short"]):
            if not _unheld_spread(api, u, path, st, today, positions, dry):
                continue
            st = None                        # set aside: look at the account before planning again today
        elif st and st.get("closing"):
            # The account still shows the short leg. If one of THIS spread's closing orders filled, it is closed whatever
            # the positions answer shows (a lagging read, or the same contract held by the account's other user): no
            # second closing order goes out against legs that are no longer ours. The state is set aside as closed and
            # what the account still shows goes through the look below ('spread.orphan': nothing planned beside it).
            try:
                closed = spread_closing(_seen(dry), st, api)
            except Exception as e:             # noqa: BLE001 - "could not ask": nothing is sent for this underlying today
                _journal("spread.unknown", {"underlying": u, "day": today, "state": st, "error": f"{type(e).__name__}: {e}"[:300]}, dry)
                continue
            if closed:
                row = {"underlying": u, "day": today, "state": st, "confirmed_by": closed[0], "closing_order": closed[1],
                       "legs_still_shown": {p.get("symbol"): p.get("qty") for p in positions if p.get("symbol") in (st["short"], st["long"])}}
                _journal("spread.closed", row, dry)
                if not dry:
                    path.rename(STATE / f"spread-{u}-closed-{today}.json")
                st = None
        if st is None:
            st, may_plan = _unnamed_legs(u, positions, _seen(dry), today, dry)
            if not may_plan or (st is None and not _unrecorded_settled(api, u, today, positions, dry)):
                continue
        if st and today > date.fromisoformat(st["expiry"]):
            # Its expiry has passed and the account still lists the leg: nothing can be bought back. No order is sent on
            # contracts that no longer trade; the run after the broker removes them records the end ('spread.gone').
            _journal("spread.check", {"underlying": u, "day": today, "state": st, "buyback_mid": None, "exit": None,
                                      "no_order": f"expired {st['expiry']} and still listed in the account: waiting for the broker to remove the legs"}, dry)
            continue
        if st:
            exp = date.fromisoformat(st["expiry"])
            sn = api.option_snapshots([st["short"], st["long"]])
            try:
                qs, ql = sn[st["short"]]["latestQuote"], sn[st["long"]]["latestQuote"]
                mid = round((qs["bp"] + qs["ap"]) / 2 - (ql["bp"] + ql["ap"]) / 2, 2)
            except (KeyError, TypeError):
                mid = None
            why = S.spread_exit(today, exp, st["credit"], mid)
            row = {"underlying": u, "day": today, "state": st, "buyback_mid": mid, "exit": why}
            short_q, long_q = _leg_quote(sn, st["short"]), _leg_quote(sn, st["long"])
            limit = None
            if why:
                # The exit rule fired: price the closing order from the two legs' quotes, or send none and say why
                # (sleeves.closing_columns). No order goes out unless BOTH legs pass the one quote test. Until
                # 2026-12-15 a leg with no quote sent the spread's full width (5.00 on GLD); until 2026-12-22 legs the
                # test rejected were still priced at their own mid (short 0.00 x 12.00: 5.00 again). 'buyback_mid' above
                # stays the raw figure the exit rule read. The check is made again next session.
                row.update(S.closing_columns(today, exp, short_q, long_q, abs(S.occ_strike(st["short"]) - S.occ_strike(st["long"]))))
                limit = row["closing_limit"]
            row.update(quoted_sides(short_q, long_q, opening=False))
            _journal("spread.check", row, dry)
            if limit is not None:
                cid = f"w-{u}-close-{today}"
                # never a debit when the two mids say the book would pay to close (a negative mid went out as its absolute value)
                _send(api, spread_order(st["short"], st["long"], 1, limit, False, cid), dry)
                if not dry:
                    # The state stays, with the closing order's id, until the account shows the spread gone: a day limit
                    # can end unfilled (USO 2026-10-30 and GLD 2026-11-05 both did, and each spread then sat in the
                    # account with no state file naming it). While the short leg is held, the next session checks again
                    # and sends a new closing order if the exit still holds (the id carries the day).
                    _write_state(path, {**st, "closing": [*(st.get("closing") or []), cid]})
            continue
        spot = api.stock_snapshots([u])[u]["latestTrade"]["p"]
        book, sym = _book(api, u, today)
        plan, why = plan_spread(u, today, spot, book, CAPITAL * SPREAD_BUDGET)
        prow = {"underlying": u, "day": today, "spot": spot, "plan": plan.__dict__ if plan else None, "reason": why}
        if plan:
            prow.update(quoted_sides(book[plan.expiry].get(plan.short_strike), book[plan.expiry].get(plan.long_strike), opening=True))
        _journal("spread.plan", prow, dry)
        if plan:
            s_sym, l_sym = sym[(plan.expiry, plan.short_strike)], sym[(plan.expiry, plan.long_strike)]
            _send(api, spread_order(s_sym, l_sym, 1, plan.credit_mid, True, f"w-{u}-open-{today}"), dry)
            if not dry:
                STATE.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps({"expiry": plan.expiry.isoformat(), "short": s_sym, "long": l_sym,
                                            "credit": plan.credit_mid, "opened": today.isoformat()}))


def _named_spreads() -> dict:
    """{underlying: the live state file's content, None when there is none, or the exception raised reading it}."""
    out: dict = {}
    for u in SPREADS:
        path = STATE / f"spread-{u}.json"
        try:
            out[u] = (json.loads(path.read_text()) if path.exists() else None) or None
        except Exception as e:                 # noqa: BLE001 - reported by the caller for this underlying; the others are still read
            out[u] = e
    return out


def phase_reconcile(api, now: Optional[datetime] = None) -> int:
    """Journal the fills of the last RECONCILE_DAYS that the journal does not hold yet. Then, from the journal and the
    state files alone (no further request), one 'spread.close_missed' row per closing order that ended unfilled while
    its spread is still held (sleeves.missed_closes). Returns the exit status: 0, or CLOSE_MISSED_EXIT when such a
    spread has a day or less to its expiry, so that the unit shows failed on the evening it matters. On 2026-12-15..18
    the GLD closing orders expired four evenings running and nothing but an 'order.fill ... expired' row said so."""
    from mandel.live.runner import reconcile_days          # after an outage the reach stretches to the journal's last order row
    now = now or datetime.now(ET)
    since = (now - timedelta(days=max(RECONCILE_DAYS, reconcile_days(_rows(), now)))).isoformat()
    fills = [o for o in api.orders("closed", after=since) if str(o.get("client_order_id", "")).startswith("w-")]
    # never journal the same fill twice: the reconcile runs daily over a 14-day window
    seen = {(str(r.get("client_order_id")), str(r.get("status"))) for r in _rows() if r.get("kind") == "order.fill"}
    new = [o for o in fills if (str(o.get("client_order_id")), str(o.get("status"))) not in seen]
    for o in new:
        _journal("order.fill", {k: o.get(k) for k in ("client_order_id", "symbol", "side", "qty", "filled_qty",
                                                      "filled_avg_price", "time_in_force", "status", "filled_at",
                                                      "order_class")}, False)
    print(f"{len(fills)} widened-sleeve orders reconciled ({len(new)} new)")
    return S.report_missed_closes(_named_spreads(), _rows(), now.astimezone(ET), lambda kind, payload: _journal(kind, payload, False))


def phase_status(api) -> None:
    a = api.account()
    print(json.dumps({"paper": not api.live, "equity": a.get("equity"), "cash": a.get("cash"), "capital": CAPITAL,
                      "positions": [(p["symbol"], p["qty"]) for p in api.positions()],
                      "spreads": {u: (json.loads((STATE / f"spread-{u}.json").read_text())
                                      if (STATE / f"spread-{u}.json").exists() else None) for u in SPREADS},
                      "kill": KILL.exists()}, indent=1))


def account_report(api, today: Optional[date] = None) -> tuple:
    """(mismatches, notes) between the account these keys open and what the state files and the journal say. Read-only;
    the capture installer runs it after restoring a rebuilt box's state and before enabling any timer.

    A MISMATCH stops the install (exit 3). It means "this may be another account", the one thing the options phase
    cannot repair, since its rows would stay in T-568's forward record:
      * a state file names an unexpired spread, its opening order FILLED (the journal, else the broker's record of the
        order), no closing order of ours filled, and the account is not short its short leg;
      * the journal checked a spread as held and this account has no such opening order (alpaca.OtherAccount);
      * nothing in the account anchors it (no state-named spread is held) and the broker has no filled order under the
        newest client id the journal saw filled.

    A NOTE is printed and the install goes on, because the next options run settles it from the journal alone:
      * a state file whose opening order ended unfilled, was refused or never reached the broker (a stale file: on
        2026-12-10 the GLD 335/330 and USO 132/130 files stopped the install this way, and the account was the right
        one), or is still working there;
      * a state file whose own closing order filled (the journal, else the broker);
      * a state file whose spread expires today and whose short leg the account no longer shows;
      * option positions on a sleeve underlying that no state file names (restored or flagged 'spread.orphan' there)."""
    from mandel.live.alpaca import (OtherAccount, account_positions, anchor_mismatch, option_legs, spread_closing, spread_held,
                                    spread_opening, spread_size_report, state_incomplete)
    today = today or datetime.now(ET).date()
    positions = account_positions(api)
    rows = _rows()
    bad, notes, anchored = [], [], False
    for u in SPREADS:
        path = STATE / f"spread-{u}.json"
        st = (json.loads(path.read_text()) if path.exists() else None) or None
        named = set()
        legs = option_legs(positions, u)
        broken = state_incomplete(f"spread-{u}.json", st) if st else None
        if broken:
            bad.append(broken)
            st = None                            # nothing below can read it; what the account holds on this root is still noted
        if st and date.fromisoformat(str(st["expiry"])[:10]) < today:
            # Past its expiry there is nothing to compare, and silence would read as "all recorded": the file still names
            # a spread, and no row records its end until the next options run writes one.
            notes.append(f"spread-{u}.json names {st['short']} / {st['long']}, which expired {st['expiry']}; the next options run "
                         f"records its end ('spread.gone', with the broker's activities) and sets the file aside")
        elif st and legs is None:
            pass                                 # held or not cannot be told (spread_held would raise): the note below says so
        elif st:
            what = f"spread-{u}.json names {st['short']} / {st['long']} (expiry {st['expiry']}, opened {st.get('opened')})"
            if spread_held(positions, st["short"]):
                anchored, named = True, {st["short"], st["long"]}
                wrong, odd = spread_size_report(positions, st, today)
                if wrong:
                    bad.append(f"{what}: {wrong}")
                if odd:
                    notes.append(f"{what}: {odd}")
            else:
                # Settled the way the options run settles it: the journal first, then the broker's own record of the
                # order (alpaca.spread_closing, alpaca.spread_opening). A broker that cannot be asked raises and the
                # check stops unverified. Until 2026-12-15 only the journal was read here, so a closing order that
                # filled an hour before the reconcile, or an opening POST lost to a timeout, read as "another account".
                try:
                    closed = spread_closing(rows, st, api)
                    verdict, how = ("closed", None) if closed else spread_opening(rows, st, f"w-{u}-open-{st.get('opened')}", api)
                except OtherAccount as e:
                    bad.append(f"{what}: {e}")
                    continue
                if verdict == "closed":
                    notes.append(f"{what}: its closing order {closed[1]} filled ({closed[0]}); the next options run records it closed")
                elif verdict == "unfilled":
                    notes.append(f"{what}: its opening order ended unfilled, was refused or never reached the broker, so this "
                                 f"spread never existed; the next options run sets the file aside")
                elif verdict == "pending":
                    notes.append(f"{what}: its opening order is still working at the broker ({how}); nothing is held yet")
                elif str(st["expiry"])[:10] == today.isoformat():
                    notes.append(f"{what}: it expires today and the account no longer shows its short leg; the next options run "
                                 f"records its end")
                else:
                    bad.append(f"{what}: its opening order FILLED ({how}) and the account is not short {st['short']}")
        if legs is None:
            notes.append(f"an option position on {u} has a quantity that cannot be read; the options run sends and plans nothing "
                         f"there ('spread.unknown') and keeps any state file")
        else:
            extra = {k: q for k, q in legs.items() if k not in named}
            if extra:
                notes.append(f"the account holds {extra} on {u} with no state file naming them; the next options run restores the "
                             f"spread from the journal or records 'spread.orphan' and plans nothing beside it")
        # These are American, physically settled puts: an assignment leaves 100 shares of the underlying, and no sleeve
        # on this account trades GLD, TLT or USO shares. Nothing here sells them; a person decides.
        shares = [p.get("qty") for p in positions if p.get("symbol") == u]
        if shares:
            notes.append(f"the account holds {shares[0]} share(s) of {u}, which no sleeve trades: left by an assignment? No record "
                         f"explains them and nothing here sells them")
    if not anchored:
        wrong = anchor_mismatch(rows, api, "w-")           # a broker that cannot be asked raises: the install stops, unverified
        if wrong:
            bad.append(wrong)
    return bad, notes


def account_mismatches(api, today: Optional[date] = None) -> list:
    return account_report(api, today)[0]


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
        print(f"verify: nothing in the account contradicts the state in {STATE} and its journal ({len(notes)} note(s))")
        return 0
    print(f"verify: the account these keys open does NOT hold what the state in {STATE} says:")
    for b in bad:
        print(f"  - {b}")
    print("Either these are the keys of another account, or the spread left it (closed by hand, assigned early, an account\n"
          "reset), or a line above names something a person must look at. Nothing was changed. With the timers running,\n"
          "the next options run would record the difference as fact.")
    return VERIFY_MISMATCH


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m mandel.live.wide")
    p.add_argument("phase", choices=["close", "options", "reconcile", "status", "verify"])
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--live", action="store_true", help="real money: also needs MANDEL_ALPACA_LIVE=I-UNDERSTAND")
    a = p.parse_args(argv)
    from mandel.live.alpaca import Alpaca
    api = Alpaca(live=a.live)
    run = {"close": lambda: phase_close(api, a.dry_run), "options": lambda: phase_options(api, a.dry_run),
           "reconcile": lambda: phase_reconcile(api), "status": lambda: phase_status(api),
           "verify": lambda: phase_verify(api)}[a.phase]
    if a.phase not in ("close", "options"):
        return run() or 0
    try:
        return run() or 0
    except Exception as e:                     # noqa: BLE001
        # An order phase that dies (the broker unreachable, a body in an unexpected shape, no close time in the
        # calendar) sent nothing further. Until 2026-12-15 it left a bare traceback and no row: the day was absent
        # from the journal, and an underlying decided before the failure looked like the whole run. One row, the
        # traceback, and a non-zero exit so systemd marks the unit failed, as the paper runner does. A KILL file
        # leaves through SystemExit and is not a failure. The rows written before the failure stand; a later run in
        # the window takes up the underlyings not yet decided.
        traceback.print_exc()
        try:
            _journal("phase.failed", {"phase": a.phase, "day": datetime.now(ET).date(), "error": f"{type(e).__name__}: {e}"[:300]}, a.dry_run)
        except Exception:                      # noqa: BLE001 - the journal itself may be what failed
            traceback.print_exc()
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
