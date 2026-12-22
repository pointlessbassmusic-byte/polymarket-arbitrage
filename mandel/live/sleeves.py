"""
Paper-trading sleeves (forward tests T-559 and T-560). Pure decision logic: no I/O, no broker.
==============================================================================================

One exception to "no I/O": checkout_commit reads the checkout's own .git files, once, so every journal row can name the
code that wrote it. Nothing here asks a broker anything or writes a file.

T-559, the calendar sleeve, combines four rules that Mandel's archive supports, each on its own capital slot:

  overnight  QQQM held from the close to the next open, every session (T-549: +3.4-3.6 bps a night net of 1 bp a
             side on QQQ/IWM, 1999-2026).
  ibs        SPYM bought at the close when the day's internal bar strength is below 0.2 and sold at the next close
             (T-332 on SPY, T-558 replication). Live, IBS is read from a 15:45 ET snapshot because closing-auction
             orders must be in by 15:50; the backtest read the official close, so the journal records both.
  tom        SPYM held over the return days -4..+3 of each month, i.e. from the close of the session before day -4
             to the close of day +3 (T-59: +6.3 bps a day).
  monthend   inside the tom slot, skip the last two return days (-2, -1) when SPY beat TLT month to date by more
             than 2 pp at the close of the session before day -3 (T-345's previous-close reading, -47.8 bps, both
             halves); re-enter at the close of day -1 for +1..+3.

SPYM (State Street's SPDR Portfolio S&P 500, ticker SPLG until 2025-10-31) and QQQM stand in for SPY and QQQ (the same indexes; whole-share closing-auction orders on a ~$1k account).

T-560, the put-spread sleeve, sells one defined-risk XSP put spread a month: the standard monthly expiry 30-45
days out, short strike the highest listed strike at or below 95% of spot, long strike WIDTH points lower, only
when SPY closed above its 10-month moving average at the last month-end (T-551's drawdown filter), closed at 50%
of the credit or at 21 days to expiry. This form is NOT backtested in the archive (the closest records are the
ATM putwrite index T-128/T-202 and the inconclusive quoted-exit test T-550); the forward test is its first test.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Iterable, Optional

IBS_CUT = 0.2
SPX_ETF = "SPYM"                # the S&P 500 leg (State Street renamed SPLG to SPYM on 2025-10-31; Alpaca rejects SPLG)
MONTHEND_GAP = 0.02            # SPY minus TLT month-to-date return, previous-close reading
TOM_DAYS_END = 4               # return days -4..-1
TOM_DAYS_START = 3             # return days +1..+3
SLOTS = {"overnight": 0.40, "ibs": 0.30, "tom": 0.30}
SPREAD_OTM = 0.95
SPREAD_WIDTH = 3.0             # XSP points; max loss (width - credit) x 100
SPREAD_DTE = (30, 45)
SPREAD_TAKE_PROFIT = 0.5       # close when the spread can be bought back for <= 50% of the credit
SPREAD_EXIT_DTE = 21
SPREAD_STEP_DTE = 10           # from 10 days to expiry the closing limit steps halfway from the mid to the quoted cost
SPREAD_CROSS_DTE = 5           # in expiry week it pays the quoted cost: the short leg's ask minus the long leg's bid
SPREAD_STEP_LEG_WIDTH = 0.25   # ... and it steps only while the two legs' bid-ask widths together are at most this share of the spread's width
CASH_SETTLED_MARGIN = 0.05     # a cash-settled spread (XSP) gets no closing order priced within this of its width
QUOTE_FEED = "indicative"      # every leg quote here is from Alpaca's indicative option feed
# closing_price_rule on a 'spread.check' row starts with exactly one of these: the price the order went at, or 'none'
# when no order was sent. The tracker splits T-560's and T-568's reads on this prefix (forward.amendment of 2026-12-22).
RULE_PREFIXES = ("mid", "halfway", "quoted cost", "none")
CLOSE_MISSED_DTE = 1           # a closing order that ended unfilled with this many days to expiry or fewer fails the reconcile unit
CLOSE_MISSED_EXIT = 4          # ... with this exit status, after the reconcile has done its other work (1 stays "could not run")
DAY_ORDER_DEAD = (16, 15)      # New York time: from here a day order of that session can no longer be working


# ----------------------------------------------------------------------------------------------- calendar --

def month_index(day: date, sessions: list[date]) -> tuple[int, int]:
    """(k_start, k_end) of a session in its month: k_start = 1 for the first session, k_end = -1 for the last."""
    same = [s for s in sessions if (s.year, s.month) == (day.year, day.month)]
    i = same.index(day)
    return i + 1, i - len(same)


def next_session(day: date, sessions: list[date]) -> date:
    later = [s for s in sessions if s > day]
    if not later:
        raise ValueError(f"no session after {day} in the calendar")
    return later[0]


def in_tom_window(day: date, sessions: list[date]) -> bool:
    """True when ``day``'s return (close of the previous session to the close of ``day``) is a turn-of-month day."""
    k_start, k_end = month_index(day, sessions)
    return k_end >= -TOM_DAYS_END or k_start <= TOM_DAYS_START


def monthend_skip(ret_day: date, sessions: list[date], spy_mtd: Optional[float], tlt_mtd: Optional[float]) -> bool:
    """T-345 overlay: skip return days -2 and -1 when SPY beat TLT month to date by > 2 pp. The month-to-date returns
    must be read at the close of the session before day -3 (the previous-close reading), which the caller supplies."""
    _, k_end = month_index(ret_day, sessions)
    if k_end not in (-2, -1) or spy_mtd is None or tlt_mtd is None:
        return False
    return spy_mtd - tlt_mtd > MONTHEND_GAP


def ibs(high: float, low: float, last: float) -> Optional[float]:
    if high is None or low is None or last is None or high <= low:
        return None
    return (last - low) / (high - low)


@dataclass
class CloseDecision:
    """What to hold from today's close: target dollars per symbol, and the reasons (journalled)."""
    day: date
    targets: dict[str, float]
    reasons: dict[str, str] = field(default_factory=dict)


def close_decision(day: date, sessions: list[date], capital: float, splg_bar: dict, spy_mtd: Optional[float],
                   tlt_mtd: Optional[float]) -> CloseDecision:
    """Targets for the holding from ``day``'s close. ``splg_bar`` is the 15:45 snapshot {high, low, last} of SPYM;
    ``spy_mtd`` / ``tlt_mtd`` are month-to-date returns at the PREVIOUS close (only used near month-end)."""
    nxt = next_session(day, sessions)
    reasons: dict[str, str] = {}
    targets = {"QQQM": capital * SLOTS["overnight"], SPX_ETF: 0.0}
    reasons["overnight"] = "hold QQQM close -> next open (every session)"
    x = ibs(splg_bar.get("high"), splg_bar.get("low"), splg_bar.get("last"))
    if x is not None and x < IBS_CUT:
        targets[SPX_ETF] += capital * SLOTS["ibs"]
        reasons["ibs"] = f"IBS {x:.3f} < {IBS_CUT} at the 15:45 snapshot: hold SPYM to the next close"
    else:
        reasons["ibs"] = f"IBS {x if x is None else round(x, 3)}: flat"
    if in_tom_window(nxt, sessions):
        if monthend_skip(nxt, sessions, spy_mtd, tlt_mtd):
            reasons["tom"] = (f"next session {nxt} is a turn-of-month day but SPY-TLT month to date "
                              f"{spy_mtd - tlt_mtd:+.4f} > {MONTHEND_GAP}: skip (T-345)")
        else:
            targets[SPX_ETF] += capital * SLOTS["tom"]
            reasons["tom"] = f"next session {nxt} is a turn-of-month return day: hold SPYM"
    else:
        reasons["tom"] = f"next session {nxt} outside the turn-of-month window: flat"
    return CloseDecision(day, targets, reasons)


def shares_for(target_usd: float, price: float) -> int:
    """Whole shares (closing/opening-auction orders take whole shares), rounded down."""
    if price <= 0:
        return 0
    return int(target_usd // price)


# --------------------------------------------------------------------------------------------- put spread --

def third_friday(y: int, m: int) -> date:
    d = date(y, m, 15)
    return d + timedelta(days=(4 - d.weekday()) % 7)


def monthly_expiry(today: date, expiries: Iterable[date]) -> Optional[date]:
    """The listed standard monthly expiry (third Friday, or the session before it) with DTE in SPREAD_DTE, nearest
    to the middle of the range."""
    lo, hi = SPREAD_DTE
    cands = []
    for e in expiries:
        tf = third_friday(e.year, e.month)
        if e in (tf, tf - timedelta(days=1)) and lo <= (e - today).days <= hi:
            cands.append(e)
    if not cands:
        return None
    mid = (lo + hi) / 2
    return min(cands, key=lambda e: abs((e - today).days - mid))


def trend_ok(month_end_closes: list[float]) -> Optional[bool]:
    """SPY above its 10-month simple moving average at the last month-end (closes oldest first, adjusted)."""
    if len(month_end_closes) < 10:
        return None
    last10 = month_end_closes[-10:]
    return month_end_closes[-1] > sum(last10) / 10


@dataclass
class SpreadPlan:
    expiry: date
    short_strike: float
    long_strike: float
    credit_mid: float
    max_loss: float          # dollars per spread
    reason: str


def plan_put_spread(today: date, spot: float, puts: dict[date, dict[float, tuple[float, float]]], risk_budget: float,
                    trend: Optional[bool]) -> tuple[Optional[SpreadPlan], str]:
    """``puts``: {expiry: {strike: (bid, ask)}}. Returns (plan or None, reason)."""
    if trend is not True:
        return None, f"trend filter {trend}: no new spread (SPY not above its 10-month SMA at the last month-end)"
    exp = monthly_expiry(today, puts)
    if exp is None:
        return None, f"no monthly expiry {SPREAD_DTE[0]}-{SPREAD_DTE[1]} days out"
    book = puts[exp]
    shorts = [k for k in book if k <= SPREAD_OTM * spot]
    if not shorts:
        return None, "no strike at or below 95% of spot"
    ks = max(shorts)
    kl = ks - SPREAD_WIDTH
    if kl not in book:
        return None, f"long strike {kl} not listed"
    (sb, sa), (lb, la) = book[ks], book[kl]
    if min(sb, sa, lb, la) < 0 or sb <= 0 or sa < sb or la < lb:
        return None, f"no two-sided quotes on {ks}/{kl}"
    credit = round((sb + sa) / 2 - (lb + la) / 2, 2)
    if credit <= 0:
        return None, f"non-positive mid credit {credit}"
    max_loss = round((SPREAD_WIDTH - credit) * 100, 2)
    if max_loss > risk_budget:
        return None, f"max loss ${max_loss} above the risk budget ${risk_budget}"
    return SpreadPlan(exp, ks, kl, credit, max_loss, f"{exp} {ks}/{kl} put spread, mid credit {credit}"), "open"


def spread_exit(today: date, expiry: date, credit: float, debit_to_close_mid: Optional[float]) -> Optional[str]:
    if (expiry - today).days <= SPREAD_EXIT_DTE:
        return f"{(expiry - today).days} days to expiry <= {SPREAD_EXIT_DTE}"
    if debit_to_close_mid is not None and debit_to_close_mid <= SPREAD_TAKE_PROFIT * credit:
        return f"buy-back mid {debit_to_close_mid} <= {SPREAD_TAKE_PROFIT:.0%} of the credit {credit}"
    return None


def occ_strike(sym: str) -> float:
    """Strike from an OCC option symbol (its last eight digits are the strike times 1000)."""
    return int(str(sym)[-8:]) / 1000.0


def leg_quote(snapshots, sym: str):
    """(bid, ask) of one option leg as the snapshot feed served it, or None when the feed has no quote for it."""
    snap = snapshots.get(sym) if isinstance(snapshots, dict) else None
    q = snap.get("latestQuote") if isinstance(snap, dict) else None
    return (q.get("bp"), q.get("ap")) if isinstance(q, dict) and q else None


def _is_price(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def leg_quotes(short_q, long_q) -> tuple:
    """The one test of "is this a quote" for a spread's two legs. Both option sleeves price every closing order through
    it, and the record columns (quoted_sides) use it too.

    ``short_q`` and ``long_q`` are (bid, ask) as the feed served them. Returns (((short bid, short ask), (long bid, long
    ask)), None) when both legs are quoted, else (None, why not) in a plain sentence. A leg is not quoted when it is
    missing, when its bid or ask is not a finite number, when its ask is zero or negative, when it is crossed (bid
    above ask), when the long leg's bid is negative, or when the short leg's bid is zero or negative.

    The last condition is the strict reading wide.quoted_sides has used since 2026-12-21. A short leg nobody bids for
    is how a far out-of-the-money spread looks in its last days (TLT 77/75, 2026-12-15..18), and it is also how a
    one-sided stub looks (0.00 x 12.00). The two cannot be told apart from one snapshot, so neither is priced. Whether a
    zero bid may count as a quote is the owner's decision: relaxing this test raises limits and adds orders."""
    legs = []
    for name, q in (("short", short_q), ("long", long_q)):
        try:
            bid, ask = q[0], q[1]
        except (TypeError, IndexError, KeyError):
            return None, f"the {name} leg has no quote"
        if not (_is_price(bid) and _is_price(ask)):
            return None, f"the {name} leg has no quote (bid {str(bid)[:12]}, ask {str(ask)[:12]})"
        bid, ask = float(bid), float(ask)
        if ask <= 0:
            return None, f"the {name} leg's ask is zero or negative ({bid:g} x {ask:g})"
        if bid > ask:
            return None, f"the {name} leg is crossed ({bid:g} x {ask:g})"
        if name == "short" and bid <= 0:
            return None, f"the short leg has no bid ({bid:g} x {ask:g})"
        if bid < 0:
            return None, f"the long leg's bid is negative ({bid:g} x {ask:g})"
        legs.append((bid, ask))
    return (legs[0], legs[1]), None


def quoted_sides(short_q, long_q, opening: bool) -> dict:
    """The two legs' bid and ask as seen at the decision, their summed bid-ask width, and the spread priced on the side a
    taker would get. Opening: the credit at the short leg's bid minus the long leg's ask. Closing: the debit at the
    short leg's ask minus the long leg's bid (the quoted cost). Legs that fail leg_quotes give None, never a guess."""
    col = "credit_bid_side" if opening else "buyback_ask_side"
    legs, _ = leg_quotes(short_q, long_q)
    if legs is None:
        return {"quotes": None, "quoted_width": None, col: None}
    (sb, sa), (lb, la) = legs
    return {"quotes": {"short": [sb, sa], "long": [lb, la], "feed": QUOTE_FEED}, "quoted_width": round((sa - sb) + (la - lb), 2),
            col: round(sb - la, 2) if opening else round(sa - lb, 2)}


def closing_price(today: date, expiry: date, mid: Optional[float], quoted_cost: Optional[float], width: float,
                  leg_widths: Optional[tuple] = None, cash_settled: bool = False) -> dict:
    """The closing columns of a 'spread.check' row: the limit of the closing order, or the reason none is sent.

    The user's instruction of 2026-12-22 (close spreads earlier in expiry week) set the steps. A day limit at the mid
    can sit unfilled for weeks: GLD 340/335 had closing orders at the mid on 2026-11-05 and on each of 2026-12-15..18,
    none filled, and on its expiry day the broker closed both legs itself for 5.22 on a 5.00-wide spread.
      * more than SPREAD_STEP_DTE days out: the mid;
      * SPREAD_STEP_DTE down to SPREAD_CROSS_DTE + 1 days: halfway between the mid and the quoted cost;
      * SPREAD_CROSS_DTE days or fewer (expiry week): the quoted cost, the short leg's ask minus the long leg's bid.
    Never above the spread's width, never below zero.

    The review of the same day added four things. None of them can raise a limit above what the steps alone gave:
      * the step is taken only while the two legs' bid-ask widths together are at most SPREAD_STEP_LEG_WIDTH of the
        spread's width (``leg_widths``; without them the sum is derived, since the quoted cost minus the mid is half of
        it). Wider than that the quoted cost is mostly the legs' own spread (short 0.05 x 4.80 priced a 5-wide spread
        at 4.80), so the limit stays at the mid and 'step_skipped' carries the widths;
      * 'cap_binds' says when the width cap left the limit under the price the step chose ('uncapped_price'): such an
        order is not expected to fill, and on an assignable spread's expiry day the broker then closes it itself;
      * a cash-settled spread (``cash_settled``, XSP) gets no order when the limit is within CASH_SETTLED_MARGIN of its
        width: settlement can never cost more than the width, so there is nothing left to buy. 'no_order' says so and
        'withheld_limit' keeps the price that was not sent;
      * 'closing_price_rule' names the price that was actually used. It starts with exactly one of RULE_PREFIXES: until
        this change it could say 'quoted cost' for a limit that was the mid.

    Keys: closing_limit (None when no order is to be sent), closing_price_rule, cap_binds, uncapped_price, quoted_cost,
    and where they apply step_skipped, withheld_limit, no_order."""
    out = {"closing_limit": None, "closing_price_rule": "none: no quote", "cap_binds": False, "uncapped_price": None,
           "quoted_cost": None if quoted_cost is None else round(quoted_cost, 2)}
    if mid is None:
        return out
    days = (expiry - today).days
    base = max(mid, 0.0)
    price, kind, notes, when = base, "mid", [], ""
    if days <= SPREAD_STEP_DTE:
        if quoted_cost is None:
            notes.append("no two-sided quote to step toward")
        else:
            together = round(2 * (quoted_cost - mid) if leg_widths is None else leg_widths[0] + leg_widths[1], 2)
            at_most = round(SPREAD_STEP_LEG_WIDTH * width, 2)
            if together > at_most:
                skipped = {} if leg_widths is None else {"short_leg_width": round(leg_widths[0], 2), "long_leg_width": round(leg_widths[1], 2)}
                out["step_skipped"] = {**skipped, "together": together, "at_most": at_most, "spread_width": width}
                notes.append(f"step skipped: the two legs are quoted {together:g} wide together, more than a quarter of the width {width:g}")
            else:
                cross = days <= SPREAD_CROSS_DTE
                # the arithmetic of 2026-12-22, unchanged: the average is taken from the mid itself, then floored at zero
                price = max(quoted_cost, base) if cross else max((mid + max(quoted_cost, mid)) / 2, 0.0)
                b, q, u = round(base, 2), round(quoted_cost, 2), round(price, 2)
                when = f", {days} days to expiry <= {SPREAD_CROSS_DTE if cross else SPREAD_STEP_DTE}"
                if cross and q >= b:
                    kind = "quoted cost"
                elif cross:
                    notes.append(f"the quoted cost {q:g} is lower")
                elif u <= b:
                    notes.append(f"halfway to the quoted cost {q:g} is not higher")
                elif u >= q:
                    kind = "quoted cost"
                    notes.append("halfway from the mid rounds to it")
                else:
                    kind = "halfway to the quoted cost"
    if kind == "mid" and mid < 0:
        notes.insert(0, "the mid is negative, so the limit is zero")
    limit = out["uncapped_price"] = round(price, 2)
    label = kind + (f" ({'; '.join(notes)})" if notes else "") + when
    if limit > width:
        limit, out["cap_binds"] = round(width, 2), True
        label += f"; capped at the width {width:g}"
    if cash_settled and round(width - limit, 2) <= CASH_SETTLED_MARGIN:
        out.update(closing_price_rule=f"none: {label} gives {limit:.2f}, within {CASH_SETTLED_MARGIN:.2f} of the width {width:g}",
                   withheld_limit=limit,
                   no_order=(f"the limit {limit:.2f} ({label}) is within {CASH_SETTLED_MARGIN:.2f} of the width {width:g}: cash settlement "
                             "cannot cost more than the width, so no closing order is sent; checked again next session"))
        return out
    out.update(closing_limit=limit, closing_price_rule=label)
    return out


def closing_limit(today: date, expiry: date, mid: Optional[float], ask_side: Optional[float], width: float) -> tuple:
    """(limit, how) from a mid and a quoted cost: closing_price in the two-number form it had on 2026-12-22. The runners
    call closing_columns, which starts from the leg quotes; this form is kept for callers that hold only the two numbers."""
    priced = closing_price(today, expiry, mid, ask_side, width)
    return priced["closing_limit"], priced["closing_price_rule"]


def closing_columns(today: date, expiry: date, short_q, long_q, width: float, cash_settled: bool = False) -> dict:
    """closing_price from the two legs' quotes as the feed served them, for a spread whose exit rule has fired.

    When the legs fail leg_quotes NO closing order is sent: 'closing_limit' is None, 'no_order' and 'quote_fault' say
    why, and the check is made again next session. Until 2026-12-22 a mid was computed from the very quotes the test had
    rejected and sent: short 0.00 x 12.00 gave 5.00 on a 5-wide spread, the full width, which the comment beside it said
    had ended on 2026-12-15; a leg quoted 0 x 0 was priced as worth nothing; a short leg nobody bid for sent four
    0.00 orders that could not fill (TLT 77/75)."""
    legs, fault = leg_quotes(short_q, long_q)
    if legs is None:
        return {"closing_limit": None, "closing_price_rule": f"none: {fault}", "cap_binds": False, "uncapped_price": None,
                "quoted_cost": None, "quote_fault": fault,
                "no_order": f"{fault}: no closing order is sent without a two-sided quote on both legs; checked again next session"}
    (sb, sa), (lb, la) = legs
    mid = round((sb + sa) / 2 - (lb + la) / 2, 2)
    return closing_price(today, expiry, mid, round(sa - lb, 2), width, (sa - sb, la - lb), cash_settled)


# ------------------------------------------------------------------------------ a closing order that was missed --

def _order_cid(row: dict) -> str:
    order = row.get("order")
    return str(order.get("client_order_id") or "") if isinstance(order, dict) else ""


def _close_ended_unfilled(rows: list, cid: str, now: datetime) -> Optional[str]:
    """Why the journal shows closing order ``cid`` ended with nothing filled, or None while it does not show that."""
    from mandel.live.alpaca import ENDED_UNFILLED, ended_unfilled_in_journal
    fills = [r for r in rows if r.get("kind") == "order.fill" and r.get("client_order_id") == cid]
    ends = [str(r.get("status")) for r in fills if str(r.get("status")) in ENDED_UNFILLED]
    if ends:
        return f"the closing order ended {ends[-1]} with nothing filled"
    rejected = [r for r in rows if r.get("kind") == "order.rejected" and _order_cid(r) == cid]
    if not rejected or fills or any(r.get("kind") == "order.sent" and _order_cid(r) == cid for r in rows):
        return None                            # accepted and no end reconciled yet, or nothing known: a later reconcile settles it
    error = " ".join(str(rejected[-1].get("error") or "no error text").split())[:160]
    if ended_unfilled_in_journal(rows, cid):
        return f"the broker refused the closing order ({error})"
    try:
        sent_on = date.fromisoformat(cid[-10:])                # the id ends in the day it was sent
    except ValueError:
        return None
    if sent_on > now.date() or (sent_on == now.date() and (now.hour, now.minute) < DAY_ORDER_DEAD):
        return None                            # the submit failed, yet the order may have landed and still be working
    return f"the closing order's submit failed ({error}) and no end of it was reconciled afterwards: it did not close the spread"


def missed_closes(rows: list, st: Optional[dict], now: datetime) -> tuple:
    """([payload of a new 'spread.close_missed' row, ...], urgent) for the spread a live state file names.

    One payload per closing order of that spread which ENDED UNFILLED while the spread is still held, once per closing
    id: the journal already holds the fact (an 'order.fill' row with status expired or canceled and nothing filled,
    written by the reconcile; a POST the broker refused; or a submit that failed with no end reconciled once its day was
    over), but until 2026-12-22 no row said "a spread due to be closed is still open" and nothing counted the days left.

    "Still held" is read from the state file and the journal alone, because the reconcile asks the broker for nothing
    more than it did before: the state file is still the live one, none of its closing orders shows filled, no row
    records the spread closed or gone, and its expiry has not passed. On the expiry day itself the legs may already be
    gone (expired, or closed out by the broker): the row then says the last closing order did not close it, which is
    what the owner needs to see that evening.

    ``urgent`` is True while such a spread has CLOSE_MISSED_DTE days or fewer to its expiry. It is a state, not an
    event: a second reconcile the same evening answers the same. ``now`` is New York time, the runners' clock. ``rows``
    are the journal's rows. A state that cannot be read raises, and the caller reports that."""
    from mandel.live.alpaca import filled_in_journal
    if not isinstance(st, dict) or not st.get("closing"):
        return [], False
    closing = list(dict.fromkeys(str(c) for c in st["closing"])) if isinstance(st["closing"], (list, tuple)) else [str(st["closing"])]
    expiry, short, long_ = date.fromisoformat(str(st["expiry"])[:10]), str(st["short"]), str(st["long"])
    today = now.date()
    mine = [r for r in rows if isinstance(r, dict) and not r.get("dry_run")]

    def names_it(r: dict) -> bool:
        got = r.get("state")
        return isinstance(got, dict) and got.get("short") == short and str(got.get("opened")) == str(st.get("opened"))
    if today > expiry or any(filled_in_journal(mine, c) for c in closing):
        return [], False                       # expired, or closed by one of our own orders: the options run records the end
    if any(r.get("kind") in ("spread.closed", "spread.gone") and names_it(r) for r in mine):
        return [], False
    days = (expiry - today).days
    known = {str(r.get("closing_id")) for r in mine if r.get("kind") == "spread.close_missed"}
    new, missed = [], False
    for cid in closing:
        reason = _close_ended_unfilled(mine, cid, now)
        if reason is None:
            continue
        missed = True
        if cid in known:
            continue
        orders = [r["order"] for r in mine if r.get("kind") in ("order.sent", "order.rejected") and _order_cid(r) == cid]
        try:
            limit = float(orders[-1].get("limit_price")) if orders else None
        except (TypeError, ValueError):
            limit = None
        rule = [r.get("closing_price_rule") for r in mine if r.get("kind") == "spread.check" and names_it(r) and str(r.get("day")) == cid[-10:]]
        new.append({"day": today, "expiry": expiry.isoformat(), "short": short, "long": long_, "days_to_expiry": days,
                    "closing_id": cid, "last_limit": limit, "reason": reason, "closing_price_rule": rule[-1] if rule else None})
    return new, missed and days <= CLOSE_MISSED_DTE


def report_missed_closes(named: dict, rows: list, now: datetime, journal) -> int:
    """The last step of a reconcile, after the fills (and prints) are journaled: one 'spread.close_missed' row per closing
    order missed_closes finds, through ``journal(kind, payload)``, and the reconcile's exit status.

    ``named`` is {underlying: the live state, None, or the exception raised reading its state file}. Returns 0;
    CLOSE_MISSED_EXIT when a spread with a missed close has CLOSE_MISSED_DTE days or fewer left, so the unit shows
    failed that evening; 1 when the check itself could not be made for an underlying and nothing more urgent was found.
    It sends nothing, asks the broker nothing, and is not a decision: the kind is in no decided-kind set, so the next
    options run acts as it would have."""
    code = 0
    for u, st in named.items():
        try:
            if isinstance(st, BaseException):
                raise st
            new, urgent = missed_closes(rows, st, now)
            for payload in new:
                journal("spread.close_missed", {"underlying": u, **payload})
                print(f"reconcile: {u}: closing order {payload['closing_id']} did not close the spread ({payload['reason']}); "
                      f"{payload['days_to_expiry']} day(s) to expiry")
        except Exception as e:                 # noqa: BLE001 - one underlying's unreadable state must not hide another's miss
            print(f"reconcile: {u}: the check for closing orders that ended unfilled could not be made ({type(e).__name__}: {str(e)[:200]})")
            code = max(code, 1)
            continue
        if urgent:
            print(f"reconcile: {u} {st.get('short')} / {st.get('long')} expires {st.get('expiry')} and its closing order(s) ended unfilled: "
                  f"the spread is still open as far as the journal shows. Exit status {CLOSE_MISSED_EXIT}, so the unit shows failed.")
            code = CLOSE_MISSED_EXIT
    return code


# -------------------------------------------------------------------------------------- the commit that is running --

_COMMIT = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")


def checkout_commit(root: Optional[Path] = None) -> Optional[str]:
    """The commit the checkout at ``root`` (default: the one this file is in) is at, read from its .git files, or None
    when it cannot be read. No subprocess and nothing an installer has to provide: a box is pinned by
    'git checkout --detach <pin>', which leaves the hash itself in .git/HEAD; a branch checkout is followed through its
    ref (loose, then packed), and a linked worktree through its 'gitdir:' file. It never raises: a journal row without a
    commit is better than no row."""
    try:
        top = Path(root) if root is not None else Path(__file__).resolve().parents[2]
        git = top / ".git"
        if git.is_file():
            text = git.read_text().strip()
            if not text.startswith("gitdir:"):
                return None
            git = (top / text[len("gitdir:"):].strip()).resolve()
        head = (git / "HEAD").read_text().strip()
        if not head.startswith("ref:"):
            return head if _COMMIT.fullmatch(head) else None
        ref = head[len("ref:"):].strip()
        if not ref.startswith("refs/") or ".." in ref.split("/"):
            return None
        common = git / "commondir"
        bases = [git, (git / common.read_text().strip()).resolve()] if common.is_file() else [git]
        for base in bases:
            if (base / ref).is_file():
                found = (base / ref).read_text().strip()
                return found if _COMMIT.fullmatch(found) else None
        for base in reversed(bases):
            if (base / "packed-refs").is_file():
                for line in (base / "packed-refs").read_text().splitlines():
                    parts = line.split()
                    if len(parts) == 2 and parts[1] == ref and _COMMIT.fullmatch(parts[0]):
                        return parts[0]
        return None
    except (OSError, ValueError):
        return None


def occ_symbol(root: str, expiry: date, kind: str, strike: float) -> str:
    """OCC option symbol, e.g. XSP261120P00740000."""
    return f"{root}{expiry:%y%m%d}{kind.upper()[0]}{int(round(strike * 1000)):08d}"
