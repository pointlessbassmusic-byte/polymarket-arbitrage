"""
Minimal Alpaca client for the paper sleeves. PAPER BY DEFAULT.
==============================================================

Keys come from the environment (ALPACA_API_KEY_ID, ALPACA_API_SECRET_KEY) and are never written anywhere. The live
endpoint is refused unless the caller passes live=True AND the environment carries MANDEL_ALPACA_LIVE=I-UNDERSTAND:
Mandel does not switch itself to real money (MANDEL.md section 6); the user does.

Endpoints used (docs.alpaca.markets): /v2/account, /v2/positions, /v2/calendar (each session's close in New York time,
early closes included), /v2/clock (the server's own time), /v2/orders (whole shares; auction orders, see below),
/v2/orders:by_client_order_id, /v2/account/activities (fills and the non-trade rows an option's expiration, assignment
or exercise leaves), order_class 'mleg' for the XSP spread (European, cash-settled index options; uncovered short legs
are rejected), /v2/options/contracts; market data /v2/stocks/snapshots and /v2/stocks/bars (IEX feed),
/v1beta1/options/snapshots (indicative feed).

Auction orders, as docs.alpaca.markets/docs/orders-at-alpaca states them (read 2026-12-10): "CLS orders submitted after
3:50pm but before 7:00pm ET will be rejected", "OPG orders submitted after 9:28am but before 7:00pm ET will be
rejected", after 7:00pm either is queued for the following day's auction, and "any unfilled orders after the
[open|close] will be cancelled". Two things the page does NOT settle, and the user must ask Alpaca before arming:
  * its table marks OPG and CLS for whole-share market orders "Yes*", footnote "Please contact the sales team for any
    TIF marked with a*": whether THIS live account accepts them is not something code can find out without an order;
  * it gives the cls cutoff only as the clock time 3:50pm and says nothing about early closes. The runner's window
    (10 minutes before the calendar's close, so 12:50 on a 13:00 close) is this code's reading, and its 12:40 and 12:45
    slots are before either reading of the cutoff.

The lower half of the file is what the two runners (runner.py, wide.py) share and must not disagree on: the calendar's
close times, Alpaca's timestamp format, and how a spread that is no longer held is told apart from one never opened.
"""

from __future__ import annotations

import os
import re
from datetime import date, datetime, time as dtime, timedelta
from typing import Any, Optional

import httpx

PAPER = "https://paper-api.alpaca.markets"
LIVE = "https://api.alpaca.markets"
DATA = "https://data.alpaca.markets"


class LiveRefused(RuntimeError):
    pass


class ApiError(RuntimeError):
    """An HTTP error status from Alpaca. ``status`` is what lets a caller tell "no such thing" (404) from "could not
    ask" (anything else); the text is the one line the client has always raised ("GET <url> -> 401: <body>"), which the
    live installer's key check matches."""

    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


class Alpaca:
    def __init__(self, live: bool = False, client: Optional[httpx.Client] = None, key: Optional[str] = None,
                 secret: Optional[str] = None, read_only: bool = False):
        """``read_only=True`` opens the live endpoint for reads only (account, positions, orders, market data: the dry
        runs and the reconcile before the user has typed the switch); ``submit`` then refuses. Placing a live order still
        needs both live=True and MANDEL_ALPACA_LIVE=I-UNDERSTAND in the environment."""
        armed = os.environ.get("MANDEL_ALPACA_LIVE") == "I-UNDERSTAND"
        if live and not armed and not read_only:
            raise LiveRefused("live trading needs live=True and MANDEL_ALPACA_LIVE=I-UNDERSTAND (the user's switch)")
        self.base = LIVE if live else PAPER
        self.live = live
        self.read_only = bool(read_only or (live and not armed))      # asked-for read-only stays read-only once armed
        key = key or os.environ.get("ALPACA_API_KEY_ID")
        secret = secret or os.environ.get("ALPACA_API_SECRET_KEY")
        if not key or not secret:
            raise RuntimeError("ALPACA_API_KEY_ID / ALPACA_API_SECRET_KEY are not set")
        self.h = {"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret}
        self.c = client or httpx.Client(timeout=20)

    def _req(self, method: str, url: str, **kw) -> Any:
        r = self.c.request(method, url, headers=self.h, **kw)
        if r.status_code >= 400:
            raise ApiError(r.status_code, f"{method} {url} -> {r.status_code}: {r.text[:300]}")
        return r.json() if r.content else None

    # trading
    def account(self) -> dict:
        return self._req("GET", f"{self.base}/v2/account")

    def positions(self) -> list[dict]:
        return self._req("GET", f"{self.base}/v2/positions")

    def calendar(self, start: str, end: str) -> list[dict]:
        """Sessions from ``start`` to ``end`` (inclusive): rows carry "date" and "open" / "close" as HH:MM in New York
        time, early closes taken into account (docs.alpaca.markets/us/reference/legacycalendar, read 2026-12-10)."""
        return self._req("GET", f"{self.base}/v2/calendar", params={"start": start, "end": end})

    def clock(self) -> dict:
        """Alpaca's own clock: {"timestamp", "is_open", "next_open", "next_close"}, RFC 3339 with an offset
        (docs.alpaca.markets/us/reference/legacyclock). The live runner refuses to act when the box disagrees with it."""
        return self._req("GET", f"{self.base}/v2/clock")

    def orders(self, status: str = "all", after: Optional[str] = None, limit: int = 500, max_pages: int = 40) -> list[dict]:
        """Orders submitted after ``after``, OLDEST first, every page. One page holds at most 500 orders and 'after' is
        exclusive on the submission time (docs.alpaca.markets/us/reference/getallorders-1), so the next page starts
        after the last order's submitted_at. A reconcile that reaches 14 days back on a paper account other pilots
        share must not be cut at the newest page: the orders dropped would be the old ones it came back for. (Only
        orders sharing the exact submission instant of a page's 500th order could fall between two pages.) A read
        that does not end within ``max_pages`` raises; it is never returned as if it were complete."""
        out: list[dict] = []
        ids: set = set()
        for _ in range(max_pages):
            p = {"status": status, "limit": limit, "nested": "true", "direction": "asc"}
            if after:
                p["after"] = after
            page = self._req("GET", f"{self.base}/v2/orders", params=p) or []
            new = [o for o in page if o.get("id") is None or o.get("id") not in ids]
            out += new
            ids.update(o.get("id") for o in new if o.get("id") is not None)
            nxt = page[-1].get("submitted_at") if page else None
            if len(page) < limit or not new or not nxt or nxt == after:
                return out
            after = nxt
        raise RuntimeError(f"more than {max_pages} pages of '{status}' orders: refusing to return a partial list")

    def order_by_client_id(self, client_order_id: str) -> dict:
        """The one order carrying this client order id (docs.alpaca.markets/us/reference/getorderbyclientorderid, which
        documents only the 200: an unknown id comes back as an error status and raises ApiError like any other; see
        order_or_none for how a 404 is read)."""
        return self._req("GET", f"{self.base}/v2/orders:by_client_order_id", params={"client_order_id": client_order_id})

    def activities(self, after: str, until: Optional[str] = None, page_size: int = 100, max_pages: int = 50) -> list[dict]:
        """Account activities created after ``after`` (YYYY-MM-DD or a timestamp), oldest first, every page: trade rows
        (activity_type FILL: symbol, side, qty, price, transaction_time) and non-trade rows (symbol, qty, net_amount,
        per_share_amount, date). Pages hold at most 100 rows and the next page's page_token is the id of the last row
        (docs.alpaca.markets/us/reference/getaccountactivities-2). No activity_types filter is sent: see
        OPTION_END_ACTIVITIES. A read that does not end within ``max_pages`` raises rather than return a partial list.
        On the paper venue non-trade rows appear the following day (docs.alpaca.markets/docs/options-trading)."""
        out: list[dict] = []
        token = None
        for _ in range(max_pages):
            p: dict = {"after": after, "direction": "asc", "page_size": page_size}
            if until:
                p["until"] = until
            if token:
                p["page_token"] = token
            page = self._req("GET", f"{self.base}/v2/account/activities", params=p) or []
            out += page
            if len(page) < page_size:
                return out
            token = page[-1].get("id")
            if not token:
                raise RuntimeError("an account-activities page ended on a row without an id: cannot page further")
        raise RuntimeError(f"more than {max_pages} pages of account activities since {after}: refusing a partial read")

    def submit(self, order: dict) -> dict:
        if self.read_only:
            raise LiveRefused("read-only live client: MANDEL_ALPACA_LIVE=I-UNDERSTAND is not set, no order placed")
        return self._req("POST", f"{self.base}/v2/orders", json=order)

    def option_contracts(self, underlying: str, kind: str, exp_gte: str, exp_lte: str) -> list[dict]:
        out, token = [], None
        while True:
            p = {"underlying_symbols": underlying, "type": kind, "expiration_date_gte": exp_gte,
                 "expiration_date_lte": exp_lte, "limit": 1000}
            if token:
                p["page_token"] = token
            d = self._req("GET", f"{self.base}/v2/options/contracts", params=p)
            out += d.get("option_contracts", [])
            token = d.get("next_page_token")
            if not token:
                return out

    # market data
    def stock_snapshots(self, symbols: list[str]) -> dict:
        return self._req("GET", f"{DATA}/v2/stocks/snapshots", params={"symbols": ",".join(symbols), "feed": "iex"})

    def daily_bars(self, symbols: list[str], start: str) -> dict:
        out: dict[str, list] = {}
        token = None
        while True:
            p = {"symbols": ",".join(symbols), "timeframe": "1Day", "start": start, "feed": "iex",
                 "adjustment": "all", "limit": 10000}
            if token:
                p["page_token"] = token
            d = self._req("GET", f"{DATA}/v2/stocks/bars", params=p)
            for s, bars in (d.get("bars") or {}).items():
                out.setdefault(s, []).extend(bars)
            token = d.get("next_page_token")
            if not token:
                return out

    def option_snapshots(self, symbols: list[str]) -> dict:
        out: dict[str, Any] = {}
        for i in range(0, len(symbols), 100):
            d = self._req("GET", f"{DATA}/v1beta1/options/snapshots",
                          params={"symbols": ",".join(symbols[i:i + 100]), "feed": "indicative"})
            out.update(d.get("snapshots") or {})
        return out


def auction_order(symbol: str, qty: int, side: str, when: str, client_id: str, paper: bool = False) -> dict:
    """Market-on-close ('cls') or market-on-open ('opg') order for whole shares.

    Alpaca's paper simulator does not run the auctions: a 'cls' order there is a market order at the close that can
    partially fill or expire (the first paper close, 2026-10-20, expired unfilled). On paper the order is therefore a
    plain 'day' market order sent at the decision time (15:44 ET for the close, pre-open for the open, so it executes
    at the open); the reconcile phase measures what that costs against the official close and open."""
    assert when in ("cls", "opg") and qty > 0 and side in ("buy", "sell")
    return {"symbol": symbol, "qty": str(qty), "side": side, "type": "market", "time_in_force": "day" if paper else when,
            "client_order_id": client_id}


def spread_held(positions: list[dict], short_sym: str) -> bool:
    """True when the account is SHORT the spread's short leg. The runners write a spread to state when its opening
    'mleg' order is SENT, but a day limit order at the mid can expire unfilled (3 of the first 4 paper opens did,
    2026-10-20); a spread whose short leg is not in the positions list was never opened, and a close order against it
    is rejected ('position intent mismatch').

    Short, not merely held: on 2026-11-12 the widened sleeve's GLD 335/330 opening order was rejected, and the account
    was LONG the 335 put as the long leg of the GLD 340/335 spread it still held. With "any quantity" that long leg made
    the rejected spread look held: 'spread.check' rows were written for it on 11-13 and 11-16, for a spread that never
    existed."""
    for p in positions:
        try:
            if p.get("symbol") == short_sym and float(p.get("qty") or 0) < 0:
                return True
        except (TypeError, ValueError):
            continue
    return False


def spread_order(short_sym: str, long_sym: str, qty: int, limit: float, opening: bool, client_id: str) -> dict:
    """Put credit spread as one 'mleg' limit order. Opening: sell the short, buy the long (limit = credit, entered as
    a negative net price per Alpaca's convention for credits). Closing: buy back the short, sell the long."""
    legs = ([{"symbol": short_sym, "ratio_qty": "1", "side": "sell", "position_intent": "sell_to_open"},
             {"symbol": long_sym, "ratio_qty": "1", "side": "buy", "position_intent": "buy_to_open"}] if opening else
            [{"symbol": short_sym, "ratio_qty": "1", "side": "buy", "position_intent": "buy_to_close"},
             {"symbol": long_sym, "ratio_qty": "1", "side": "sell", "position_intent": "sell_to_close"}])
    price = -abs(limit) if opening else abs(limit)
    return {"order_class": "mleg", "qty": str(qty), "type": "limit", "limit_price": f"{price:.2f}",
            "time_in_force": "day", "legs": legs, "client_order_id": client_id}


# ------------------------------------------------------------------- shared by the runners (runner.py, wide.py) --

def sessions_around(cal, around: date) -> dict:
    """session_closes(cal), after checking that ``cal`` can be an answer to "which days around ``around`` are sessions".
    Raises when it is not a non-empty list, when a row's "date" is absent or unreadable, or when the sessions do not
    reach both before and after ``around``. Why: both runners decide "today is not a session: nothing to do" from this
    answer and then exit 0 with nothing journaled. An empty body, an empty list or rows in another shape read exactly
    like a holiday, so the morning's sale would silently not happen for as long as the fault lasted; a holiday in a
    real answer still has sessions on both sides of it. A row that only lacks its close time is left to the caller
    (session_closes maps it to None and the close-side phases stop on it)."""
    if not isinstance(cal, list) or not cal:
        raise RuntimeError(f"/v2/calendar answered {type(cal).__name__} with {len(cal) if isinstance(cal, (list, dict, str)) else 0} "
                           f"row(s) around {around}: not a calendar, nothing placed")
    for c in cal:
        try:
            date.fromisoformat(str(c["date"])[:10])
        except (KeyError, TypeError, ValueError):
            raise RuntimeError(f"/v2/calendar row without a readable date around {around}: {str(c)[:120]}: nothing placed") from None
    out = session_closes(cal)
    if not (any(d < around for d in out) and any(d > around for d in out)):
        raise RuntimeError(f"/v2/calendar covers {min(out)} to {max(out)}, which does not reach both sides of {around}: "
                           "a cut-off answer, nothing placed")
    return out


def session_closes(cal: list) -> dict:
    """{session date: close time in New York, or None} from /v2/calendar rows. The close is what every close-side
    window hangs on (13:00 on an early close such as 2026-12-24). A row whose "close" is absent or unreadable maps to
    None, never to an assumed 16:00: the caller then places nothing, because acting at 15:40 on a 13:00 close sends an
    order Alpaca rejects (live 'cls') or queues for the next session (paper 'day')."""
    out: dict = {}
    for c in cal or []:
        try:
            day = date.fromisoformat(str(c["date"])[:10])
        except (KeyError, TypeError, ValueError):
            continue
        try:
            hh, mm = str(c.get("close")).split(":")[:2]
            out[day] = dtime(int(hh), int(mm))
        except (TypeError, ValueError):
            out[day] = None
    return out


_FRACTION = re.compile(r"\.(\d+)")


def parse_ts(ts: str) -> datetime:
    """An RFC 3339 timestamp as Alpaca serves it (up to nine fractional digits, 'Z' or an offset) as an aware datetime.
    Python 3.10's fromisoformat takes neither; a timestamp without an offset raises, it is never read as local time."""
    s = _FRACTION.sub(lambda m: "." + m.group(1)[:6].ljust(6, "0"), str(ts).strip().replace("Z", "+00:00"), count=1)
    d = datetime.fromisoformat(s)
    if d.tzinfo is None:
        raise ValueError(f"timestamp without an offset: {ts!r}")
    return d


# Non-trade activity types that end an option position. Alpaca's two pages disagree on the exercise code: the guide
# (docs.alpaca.markets/docs/account-activities) lists OPASN "Option assignment", OPEXP "Option expiration" and OPXRC
# "Option exercise"; the API reference's enum (docs.alpaca.markets/us/reference/getaccountactivities-2) has OPASN,
# OPEXP and OPEXC (with OPCA, OPCSH, OPTRD). Both read 2026-12-10. Because of that, activities are never filtered by
# type on the server (an unknown code could fail the call or silently drop the row): every activity since the open
# date is read and matched on the leg symbols here, and the type is journaled as Alpaca wrote it.
OPTION_END_ACTIVITIES = ("OPEXP", "OPASN", "OPEXC", "OPXRC")


def occ_root(symbol: str) -> str:
    """Underlying root of an OCC option symbol (XSP261120P00729000 -> XSP): the last 15 characters are date, side, strike."""
    return symbol[:-15] if len(symbol) > 15 else symbol


def occ_expiry(symbol: str) -> Optional[date]:
    """Expiration day in an OCC option symbol (GLD261218P00340000 -> 2026-12-18); None when the symbol is not one."""
    tail = symbol[-15:] if len(symbol) > 15 else ""
    try:
        return date(2000 + int(tail[0:2]), int(tail[2:4]), int(tail[4:6])) if tail[6:7] in ("C", "P") and tail[7:].isdigit() else None
    except ValueError:
        return None


def leg_activities(api, st: dict) -> list[dict]:
    """What the broker recorded on a spread's two legs since its open date: [{type, symbol, qty, price, net_amount,
    date}] (plus side on fills), oldest first. Kept: every activity on either leg symbol (the opening fills, a
    buy-back, an expiration, an assignment, an exercise), and option activities (type OP...) booked under the
    underlying's root. Raises when the broker cannot be read; the caller journals that instead of a guess."""
    opened = str(st["opened"])[:10]
    legs = {st["short"], st["long"]}
    root = occ_root(st["short"])
    out = []
    for a in api.activities(after=(date.fromisoformat(opened) - timedelta(days=1)).isoformat()):
        typ, sym = str(a.get("activity_type") or ""), a.get("symbol")
        when = str(a.get("date") or a.get("transaction_time") or a.get("created_at") or "")
        if when and when[:10] < opened:
            continue                                   # 'after' was set a day early: its bound is not documented as inclusive
        if sym in legs or (typ.startswith("OP") and sym == root):
            row = {"type": typ, "symbol": sym, "qty": a.get("qty"), "price": a.get("price", a.get("per_share_amount")),
                   "net_amount": a.get("net_amount"), "date": when or None}
            if a.get("side"):
                row["side"] = a["side"]
            out.append(row)
    return out


def order_or_none(api, client_order_id: str) -> Optional[dict]:
    """The broker's order with this client order id, or None when the broker answers 404: it has no such order. Every
    other failure raises: "could not ask" is never read as "no such order", because the callers act on the answer (a
    sale is sent again, a spread is recorded as never opened). The reference page documents only the 200
    (docs.alpaca.markets/us/reference/getorderbyclientorderid, read 2026-12-10), so 404 for an unknown id is the usual
    REST reading and unverified until the first real miss; if Alpaca answers an unknown id with another status this
    raises, and the caller then places nothing."""
    try:
        return api.order_by_client_id(client_order_id)
    except Exception as e:                     # noqa: BLE001 - only the 404 is an answer
        if getattr(e, "status", None) == 404:
            return None
        raise


ENDED_UNFILLED = ("expired", "canceled", "cancelled", "rejected")              # Alpaca's end states for an order that did not fill


def _order_filled(o: dict) -> bool:
    try:
        return o.get("status") == "filled" or float(o.get("filled_qty") or 0) > 0
    except (TypeError, ValueError):
        return False


_POST_STATUS = re.compile(r"^POST \S+ -> (\d{3})\b")


def post_refused(row: dict) -> bool:
    """True when an 'order.rejected' row proves the broker never created the order: its error text is the POST's own
    answer with a 4xx status ("POST <url> -> 422: {...}", the form Alpaca.submit raises). A refused POST created
    nothing, so the journal alone settles "never opened" and no lookup is needed (2026-11-12: Alpaca answered the GLD
    335/330 opening order 422 "position intent mismatch"; the lookup that followed leaned on an unverified "404 means no
    such order").

    NOT conclusive, and False: a row with no status in its text (a timeout or a reset: the order may have landed), a
    5xx, a 408/409/425/429, and a 4xx whose text names the client order id ("client_order_id must be unique" means an
    order with that id EXISTS). The caller then asks the broker as before."""
    text = str(row.get("error") or "")
    m = _POST_STATUS.match(text)
    if not m:
        return False
    status = int(m.group(1))
    if not 400 <= status < 500 or status in (408, 409, 425, 429):
        return False
    low = text.lower()
    return "client_order_id" not in low and "client order id" not in low


def _order_cid(row: dict) -> str:
    return str((row.get("order") or {}).get("client_order_id") or "")


def filled_in_journal(rows: list, cid: str) -> bool:
    return any(not r.get("dry_run") and r.get("kind") == "order.fill" and r.get("client_order_id") == cid and _order_filled(r) for r in rows)


def ended_unfilled_in_journal(rows: list, cid: str) -> bool:
    """The journal shows this order ended with nothing filled: a reconciled 'order.fill' row in an end state and no
    filled row, or nothing but refused POSTs (post_refused) with no 'order.sent' row for the id."""
    mine = [r for r in rows if not r.get("dry_run")]
    fills = [r for r in mine if r.get("kind") == "order.fill" and r.get("client_order_id") == cid]
    if any(_order_filled(r) for r in fills):
        return False
    if any(str(r.get("status")) in ENDED_UNFILLED for r in fills):
        return True
    rejected = [r for r in mine if r.get("kind") == "order.rejected" and _order_cid(r) == cid]
    sent = any(r.get("kind") == "order.sent" and _order_cid(r) == cid for r in mine)
    return bool(rejected) and not sent and all(post_refused(r) for r in rejected)


def opening_in_journal(rows: list, open_cid: str) -> Optional[str]:
    """What the journal alone says became of an opening order: "filled", "unfilled", or None when it does not settle it."""
    if filled_in_journal(rows, open_cid):
        return "filled"
    return "unfilled" if ended_unfilled_in_journal(rows, open_cid) else None


def account_positions(api) -> list:
    """The account's positions, or a raise. An answer that is not a list of positions (None from an empty 200 body, a
    dict from an error page) must never read as "no positions": the callers plan a new spread on an empty root."""
    p = api.positions()
    if not isinstance(p, list) or any(not isinstance(x, dict) for x in p):
        raise RuntimeError(f"the positions answer is not a list of positions ({type(p).__name__}): nothing is decided on it")
    return p


def option_legs(positions: list, root: str) -> Optional[dict]:
    """{OCC symbol: signed quantity} of the option positions whose root is EXACTLY ``root`` (GLD, not GLDM; a stock
    such as QQQ or SPYM is never an option leg). None when a matching position's quantity cannot be read: "could not
    tell" is never "none held". Used before a spread is planned: on 2026-12-10 the account held the GLD 340/335 spread
    of 2026-11-03 with no state file naming it, and the run would have planned a second GLD spread beside it."""
    out: dict = {}
    for p in positions:
        sym = str(p.get("symbol") or "")
        if occ_root(sym) != root or occ_expiry(sym) is None:
            continue
        try:
            q = float(p.get("qty"))
        except (TypeError, ValueError):
            return None
        if q:
            out[sym] = q
    return out


def spread_opening(rows: list, st: dict, open_cid: str, api=None) -> tuple:
    """What became of the opening order of the spread a state file names, when its short leg is not in the account:
    ("held", how), ("unfilled", None) or ("pending", the order's status). The state file is written when the opening
    order is SENT, so it proves nothing by itself. Evidence, in order:

      1. the journal's own 'order.fill' rows for the opening client id: a filled one is ("held", "order.fill"), one that
         ended expired, canceled or rejected is ("unfilled", None);
      1b. the journal's 'order.rejected' rows for it, when every one is a POST the broker refused with a 4xx and no
         'order.sent' row exists for the id (post_refused): ("unfilled", None) with no lookup. A refused POST created no
         order, so nothing can have filled;
      2. the broker's record of that order (the reconcile reaches 14 days back, so a spread opened just before a long
         outage may never have had its fill journaled): filled is ("held", "broker order"), ended unfilled is
         ("unfilled", None), still working is ("pending", status) and the caller leaves the state alone and plans
         nothing. A 404 means this account never had the order: ("unfilled", None).

    Two things raise, and the caller then journals a failure, keeps the state file and plans nothing:
      * the broker cannot be asked (a 503, a timeout). Before 2026-12-10 every lookup error read as "no evidence" and a
        held spread was journaled 'spread.unfilled' and a second one planned beside it;
      * the journal holds a 'spread.check' row for this spread (same short leg and open date, no 'order.rejected' for
        its opening order) and the broker answers 404. The journal saw it held and this account has no such order:
        these are the keys of another account. Recording 'spread.unfilled' or 'spread.gone' here would put a wrong row
        into the forward record for good.

    A 'spread.check' row alone is NOT evidence that a spread was held. The checks of 2026-10-21 and 10-22 in the paper
    journal and of 2026-11-13 and 11-16 in the widened one were written for spreads whose opening order had expired or
    been rejected (see spread_held). A client with no order lookup (a test fake) is judged on the journal's fills."""
    seen = opening_in_journal(rows, open_cid)          # fill rows first, then a POST the broker itself refused (post_refused)
    if seen == "filled":
        return "held", "order.fill"
    if seen == "unfilled":
        return "unfilled", None
    if getattr(api, "order_by_client_id", None) is None:
        return "unfilled", None
    o = order_or_none(api, open_cid)
    if o is not None:
        if _order_filled(o):
            return "held", "broker order"
        return ("unfilled", None) if str(o.get("status")) in ENDED_UNFILLED else ("pending", str(o.get("status")))
    rejected = any(not r.get("dry_run") and r.get("kind") == "order.rejected" and (r.get("order") or {}).get("client_order_id") == open_cid
                   for r in rows)
    checked = any(not r.get("dry_run") and r.get("kind") == "spread.check" and (r.get("state") or {}).get("short") == st.get("short")
                  and (r.get("state") or {}).get("opened") == st.get("opened") for r in rows)
    if checked and not rejected:
        raise RuntimeError(f"the journal has spread.check rows for {st.get('short')} opened {st.get('opened')}, and this account has no "
                           f"order {open_cid} (404): the keys of another account? The state file is kept and nothing is planned")
    return "unfilled", None


def spread_closing(rows: list, st: dict, api=None) -> Optional[tuple]:
    """(how, client id) when one of OUR closing orders for this spread filled, else None. The state file lists the
    closing orders sent for it under "closing" (kept since 2026-12-10: before that the state was set aside as closed the
    moment a closing order was SENT, and both closing orders in the widened record, USO 2026-10-30 and GLD 2026-11-05,
    expired unfilled with the spread still in the account and no state file naming it). Evidence: a filled 'order.fill'
    row for one of those ids, else the broker's record of it. A broker that cannot be asked raises (see order_or_none)."""
    ids = [str(c) for c in (st.get("closing") or [])]
    for cid in reversed(ids):
        if any(not r.get("dry_run") and r.get("kind") == "order.fill" and r.get("client_order_id") == cid and _order_filled(r) for r in rows):
            return "order.fill", cid
    if getattr(api, "order_by_client_id", None) is not None:
        for cid in reversed(ids):
            if ended_unfilled_in_journal(rows, cid):       # the reconcile already journaled its end (GLD 2026-11-05: expired, 0 filled)
                continue
            o = order_or_none(api, cid)
            if o is not None and _order_filled(o):
                return "broker order", cid
    return None


def spread_gone_payload(api, st: dict, today: date, positions: list, confirmed_by: str) -> dict:
    """The 'spread.gone' journal row for a spread that WAS held and whose short leg is no longer in the account: it
    expired, was assigned or exercised, or was closed by the broker, typically while the box was down. The row carries
    what the broker recorded on the two legs and nothing derived from it: no P&L is computed here. If the activities
    cannot be read the row says so (activities null, error) and the question stays open for a later read."""
    legs = (st["short"], st["long"])
    row = {"day": today, "today": today, "state": st, "past_expiry": today > date.fromisoformat(str(st["expiry"])[:10]),
           "confirmed_by": confirmed_by,
           "legs_held": {p.get("symbol"): p.get("qty") for p in positions if p.get("symbol") in legs}}
    try:
        row["activities"] = leg_activities(api, st)
    except Exception as e:                     # noqa: BLE001 - never guess what happened to a spread
        row["activities"] = None
        row["error"] = f"{type(e).__name__}: {e}"[:300]
    return row
