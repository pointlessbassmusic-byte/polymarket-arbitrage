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


class OtherAccount(RuntimeError):
    """The journal saw a spread held and this account has no such order: the keys of another account. Its own class so
    an account check can call it a mismatch while "the broker could not be asked" (any other raise) stops unverified."""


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

    def minute_bars(self, symbols: list[str], start: str, end: str) -> dict:
        """1-minute IEX bars per symbol between two RFC3339 stamps (bars are stamped by their OPEN minute)."""
        out: dict = {}
        token = None
        for _ in range(20):
            p = {"symbols": ",".join(symbols), "timeframe": "1Min", "start": start, "end": end, "feed": "iex", "limit": 10000}
            if token:
                p["page_token"] = token
            d = self._req("GET", f"{DATA}/v2/stocks/bars", params=p)
            for sym, bars in (d.get("bars") or {}).items():
                out.setdefault(sym, []).extend(bars)
            token = d.get("next_page_token")
            if not token:
                break
        return out

    def auction_prints(self, symbols: list[str], start: str, end: str) -> dict:
        """{symbol: {day: {open, close}}} from the exchanges' own crosses (prints.primary_auctions). ``end`` must be at
        least 15 minutes old: the free plan refuses newer SIP data."""
        from mandel.live.prints import primary_auctions
        out: dict = {}
        token = None
        for _ in range(20):
            p = {"symbols": ",".join(symbols), "start": start, "end": end, "feed": "sip", "limit": 1000}
            if token:
                p["page_token"] = token
            d = self._req("GET", f"{DATA}/v2/stocks/auctions", params=p)
            for sym, days in primary_auctions(d).items():
                for day, row in days.items():
                    out.setdefault(sym, {}).setdefault(day, {}).update(row)
            token = d.get("next_page_token")
            if not token:
                break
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
        if p.get("symbol") != short_sym:
            continue
        try:
            if float(p.get("qty")) < 0:
                return True
        except (TypeError, ValueError):
            # "Cannot tell" is never "not held": read as not held, a held spread was journaled 'spread.gone' and its state
            # set aside before anything noticed the quantity was unreadable. The sleeves look with option_legs first and
            # never get here on such a row; a caller that does stops.
            raise RuntimeError(f"the position in {short_sym} has a quantity that cannot be read ({p.get('qty')!r}): "
                               "held or not cannot be told, nothing is decided on it") from None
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


def post_refused(row: dict, cid: Optional[str] = None) -> bool:
    """True when an 'order.rejected' row proves the broker never created the order: its error text is the POST's own
    answer with a 4xx status ("POST <url> -> 422: {...}", the form Alpaca.submit raises). A refused POST created
    nothing, so the journal alone settles "never opened" and no lookup is needed (2026-11-12: Alpaca answered the GLD
    335/330 opening order 422 "position intent mismatch"; the lookup that followed leaned on an unverified "404 means no
    such order").

    NOT conclusive, and False: a row with no status in its text (a timeout or a reset: the order may have landed), a
    5xx, a 408/409/425/429, and a 4xx whose text names the client order id, by the words ("client_order_id must be
    unique") or by its value (``cid``), or calls the order a duplicate or already existing: each of those says an order
    with that id EXISTS. The caller then asks the broker as before."""
    text = str(row.get("error") or "")
    m = _POST_STATUS.match(text)
    if not m:
        return False
    status = int(m.group(1))
    if not 400 <= status < 500 or status in (408, 409, 425, 429):
        return False
    low = text.lower()
    if "client_order_id" in low or "client order id" in low or "duplicate" in low or "already exists" in low:
        return False
    return not (cid and len(str(cid)) >= 8 and str(cid).lower() in low)       # the sleeves' ids are 17+ characters; a one-letter id is in any text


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
    return bool(rejected) and not sent and all(post_refused(r, cid) for r in rejected)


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
    # A row with no symbol cannot be put under any underlying: skipped, the whole account read as holding nothing and a
    # held spread as gone. (A row whose symbol is readable and whose quantity is not is left to option_legs, which
    # answers "cannot tell" for that underlying alone.)
    if any(not isinstance(x.get("symbol"), str) or not x.get("symbol") for x in p):
        raise RuntimeError("the positions answer has a row with no symbol: nothing is decided on it")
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
        into the forward record for good. Raised as OtherAccount;
      * the journal holds an 'order.sent' row for the opening id (the broker accepted it and answered with an order
        id) and the broker answers 404 for it: the same conclusion, also OtherAccount. A 404 stays ("unfilled", None)
        only for an id the journal never saw accepted (a POST lost to a timeout or a 5xx that created nothing).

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
    if any(not r.get("dry_run") and r.get("kind") == "order.sent" and _order_cid(r) == open_cid for r in rows):
        # an 'order.sent' row is the broker's own acceptance of this id; an account that answers 404 for it is another one
        raise OtherAccount(f"the journal holds the broker's acceptance of {open_cid} (order.sent) and this account has no such order "
                           f"(404): the keys of another account, or an account that was reset? The state file is kept and nothing is planned; "
                           f"after a reset of the paper account, set the state file aside by hand (mandel/OPERATIONS.md)")
    if checked and not rejected:
        raise OtherAccount(f"the journal has spread.check rows for {st.get('short')} opened {st.get('opened')}, and this account has no "
                           f"order {open_cid} (404): the keys of another account? The state file is kept and nothing is planned")
    return "unfilled", None


def spread_closing(rows: list, st: dict, api=None) -> Optional[tuple]:
    """(how, client id) when one of OUR closing orders for this spread filled, else None. The state file lists the
    closing orders sent for it under "closing" (kept since 2026-12-10: before that the state was set aside as closed the
    moment a closing order was SENT, and both closing orders in the widened record, USO 2026-10-30 and GLD 2026-11-05,
    expired unfilled with the spread still in the account and no state file naming it). Evidence: a filled 'order.fill'
    row for one of those ids, else the broker's record of it. A broker that cannot be asked raises (see order_or_none).

    A 404 for a closing id the journal holds as ACCEPTED ('order.sent') raises OtherAccount, as spread_opening does for
    an opening id: read as "not filled", our own closing fill in the broker's activities then looked like someone
    else's buy-back and the spread was journaled 'spread.gone'."""
    ids = [str(c) for c in (st.get("closing") or [])]
    for cid in reversed(ids):
        if any(not r.get("dry_run") and r.get("kind") == "order.fill" and r.get("client_order_id") == cid and _order_filled(r) for r in rows):
            return "order.fill", cid
    if getattr(api, "order_by_client_id", None) is not None:
        for cid in reversed(ids):
            if ended_unfilled_in_journal(rows, cid):       # the reconcile already journaled its end (GLD 2026-11-05: expired, 0 filled)
                continue
            o = order_or_none(api, cid)
            if o is None and any(not r.get("dry_run") and r.get("kind") == "order.sent" and _order_cid(r) == cid for r in rows):
                raise OtherAccount(f"the journal holds the broker's acceptance of {cid} (order.sent) and this account has no such order "
                                   f"(404): the keys of another account, or an account that was reset? The state file is kept and nothing "
                                   f"is planned; after a reset of the paper account, set the state file aside by hand (mandel/OPERATIONS.md)")
            if o is not None and _order_filled(o):
                return "broker order", cid
    return None


def order_legs(order: dict) -> tuple:
    """(symbols sold, symbols bought) of a journaled multi-leg order."""
    legs = order.get("legs") or []
    return ([leg.get("symbol") for leg in legs if leg.get("side") == "sell"], [leg.get("symbol") for leg in legs if leg.get("side") == "buy"])


def unrecorded_spreads(rows: list, open_prefix: str, close_prefix: str, live: Optional[dict], is_plan=None) -> list:
    """[(state, opening client id)] for every spread a sleeve OPENED (a sent opening order under ``open_prefix`` for one
    short and one long leg, quantity 1, filled in the journal) whose end the journal does not hold: no 'spread.closed'
    or 'spread.gone' row names it, no closing order of ours for its legs (``close_prefix``) filled, and the live state
    ``live`` does not name it (the options run records the end of a named spread itself). Oldest first; the state
    carries the expiry read from the OCC symbol, the credit of that day's 'spread.plan' row (``is_plan`` picks the
    sleeve's own plan rows) and the closing orders sent for its legs.

    Why: until 2026-12-10 a state file was set aside the moment a closing order was SENT. USO 152/150 (opened
    2026-10-20) had its closing order of 2026-10-30 expire, sat in the account unnamed and expired on 2026-11-20 with
    the box off: a filled opening with no end anywhere in T-568's record. GLD 340/335 (opened 2026-11-03) sat unnamed
    the same way and goes the same way if no options run restores it before its expiry on 2026-12-18."""
    sent = [r.get("order") or {} for r in rows if r.get("kind") == "order.sent" and not r.get("dry_run")]
    ended = {((r.get("state") or {}).get("short"), str((r.get("state") or {}).get("opened")))
             for r in rows if r.get("kind") in ("spread.closed", "spread.gone")}
    out, seen = [], set()
    for o in sent:
        cid = str(o.get("client_order_id") or "")
        if not cid.startswith(open_prefix) or cid in seen or str(o.get("qty")) != "1" or not filled_in_journal(rows, cid):
            continue
        seen.add(cid)
        sells, buys = order_legs(o)
        if len(sells) != 1 or len(buys) != 1:
            continue
        short, long_, opened = sells[0], buys[0], cid[len(open_prefix):]
        exp = occ_expiry(str(short))
        if exp is None or exp != occ_expiry(str(long_)) or (short, opened) in ended:
            continue
        if live and live.get("short") == short and str(live.get("opened")) == opened:
            continue
        closing = list(dict.fromkeys(str(c.get("client_order_id")) for c in sent
                                     if str(c.get("client_order_id") or "").startswith(close_prefix) and order_legs(c) == ([long_], [short])
                                     and str(c.get("client_order_id"))[len(close_prefix):] >= opened))
        if any(filled_in_journal(rows, c) for c in closing):
            continue
        credit = next(((r.get("plan") or {}).get("credit_mid") for r in rows
                       if r.get("kind") == "spread.plan" and str(r.get("day")) == opened and r.get("plan") and (is_plan is None or is_plan(r))), None)
        out.append(({"expiry": exp.isoformat(), "short": short, "long": long_, "credit": credit, "opened": opened, "closing": closing}, cid))
    return out


SWEPT_ENDED = "no state file named this spread when it ended"
SWEPT_CLOSED = "no state file named this spread when it was closed"


def sweep_ended_spreads(api, found: list, rows: list, today: date, positions: list, journal, label: str) -> None:
    """For each spread of ``found`` (unrecorded_spreads) whose expiry day has PASSED and whose short leg the account no
    longer lists, journal its end once: 'spread.closed' when one of our own closing orders for it filled (asked of the
    broker when the journal does not say), else 'spread.gone' with the broker's activity rows. ``journal(kind,
    payload)`` is the sleeve's own writer. Sends nothing and plans nothing. A spread whose activities cannot be read is
    left for the next run: its end is recorded from the broker's record or not at all. Nothing here may stop the
    options run, so every failure is printed and the run goes on."""
    try:
        for st, cid in found:
            if date.fromisoformat(st["expiry"]) >= today:
                continue
            if spread_held(positions, st["short"]):
                continue                         # still listed after its expiry: the caller watches it until the broker removes it
            closed = spread_closing(rows, st, api)             # a closing order of OURS that filled is a close, not "gone"
            if closed:
                journal("spread.closed", {"day": today, "state": st, "confirmed_by": closed[0], "closing_order": closed[1],
                                          "opening_order": cid, "swept": SWEPT_CLOSED})
                continue
            payload = spread_gone_payload(api, st, today, positions, "order.fill")
            if payload.get("activities") is None:
                print(f"{label}: the end of the spread opened by {cid} is not recorded yet: the broker's activities could not be read "
                      f"({payload.get('error')}); tried again next run")
                continue
            journal("spread.gone", {**payload, "end_seen": spread_end_seen(payload), "opening_order": cid, "swept": SWEPT_ENDED})
    except Exception as e:                     # noqa: BLE001 - bookkeeping for the record; the run goes on
        print(f"{label}: the sweep for ended spreads failed ({type(e).__name__}: {e}); tried again next run")


def unrecorded_spread_settled(api, found: list, rows: list, today: date, positions: list, journal, label: str) -> bool:
    """Called when no state names a spread on ``label`` and the account shows no option position there, before a plan.
    True: plan. False: the journal shows a spread of this sleeve OPENED there and still unexpired (``found``, from
    unrecorded_spreads with no live state), nothing records its end, and the account does not show it. That is either
    an end nobody recorded or a positions answer that is incomplete:

      * one of our own closing orders for it filled (the broker is asked): 'spread.closed', and planning goes on;
      * the broker's activities show the end (spread_end_seen): 'spread.gone' is journaled and planning goes on;
      * they show none, or the broker cannot be asked: 'spread.unknown', and NOTHING is planned there today. A second
        spread is never opened beside one that may still be held (2026-11-11 and 11-12: two opening orders were sent
        beside the unnamed GLD 340/335; only the broker's refusal stopped them). It resolves by itself: the next run
        that sees the legs restores the spread or flags it, and past its expiry the sweep records its end."""
    for st, cid in found:
        if date.fromisoformat(st["expiry"]) < today:
            continue                             # ended by date: the sweep's to record, never a reason not to plan
        try:
            closed = spread_closing(rows, st, api)             # a closing order of OURS that filled is a close, not "gone"
        except Exception as e:                   # noqa: BLE001 - "could not ask": nothing is planned beside it today
            journal("spread.unknown", {"day": today, "state": st, "opening_order": cid, "error": f"{type(e).__name__}: {e}"[:300]})
            return False
        if closed:
            journal("spread.closed", {"day": today, "state": st, "confirmed_by": closed[0], "closing_order": closed[1],
                                      "opening_order": cid, "swept": SWEPT_CLOSED})
            continue
        payload = spread_gone_payload(api, st, today, positions, "order.fill")
        seen = spread_end_seen(payload)
        if seen is None:
            journal("spread.unknown", {"day": today, "state": st, "opening_order": cid,
                                       "error": (f"the journal shows {cid} filled and nothing records the end of that spread; the account "
                                                 f"shows no option position on {label} and the broker's activities show no end"
                                                 + (f" (they could not be read: {payload.get('error')})" if payload.get("activities") is None else "")
                                                 + ": nothing is planned beside a spread that may still be held")[:500]})
            return False
        journal("spread.gone", {**payload, "end_seen": seen, "opening_order": cid, "swept": SWEPT_ENDED})
    return True


def state_incomplete(name: str, st: dict) -> Optional[str]:
    """A line for the account checks when a state file lacks what every reader of it needs (short, long, expiry, and the
    credit the exit rule reads), else None. No sleeve writes such a file; one edited by hand read as a KeyError and a
    traceback, and the options run fails on it the same way ('phase.failed'), so the install stops until a person sets
    the file right or aside."""
    missing = [k for k in ("short", "long", "expiry") if not st.get(k)]
    if not missing:
        try:
            date.fromisoformat(str(st["expiry"])[:10])
        except ValueError:
            missing = ["expiry (not a date)"]
    try:
        float(st["credit"])
    except KeyError:
        missing.append("credit")
    except (TypeError, ValueError):
        missing.append("credit (not a number)")
    if missing:
        return (f"{name} is incomplete: it lacks {', '.join(missing)} (it holds {sorted(st)}). The options run cannot read it and "
                f"fails every day until a person sets it right or aside")
    return None


def anchor_mismatch(rows: list, api, prefix: str) -> Optional[str]:
    """The account checks call this when nothing the account HOLDS ties it to the journal (no state-named spread is
    held). It asks the broker for one order the journal saw filled under ``prefix``: the newest share order when there
    is one (the lookup by client order id is documented for those), else the newest of any kind. A mismatch text when
    this account has no such filled order, None when it has, when the journal has no filled order, or when the client
    cannot look orders up (a test fake). A broker that cannot be asked raises: unverified is not verified.

    Why the paper runner needs it too (review 2026-12-15): its notes for "expires today", "its closing order filled" and
    "its opening order ended unfilled" rest on the journal alone, so with no share lot open the keys of ANOTHER account
    passed the check."""
    if getattr(api, "order_by_client_id", None) is None:
        return None
    fills = [r for r in rows if not r.get("dry_run") and r.get("kind") == "order.fill" and _order_filled(r)
             and str(r.get("client_order_id") or "").startswith(prefix)]
    if not fills:
        return None
    shares = [r for r in fills if str(r.get("order_class") or "") != "mleg"]
    cid = str((shares or fills)[-1].get("client_order_id"))
    o = order_or_none(api, cid)
    if o is None or not _order_filled(o):
        return (f"no spread in state is held, and this account has no filled order {cid}, the newest "
                f"{'share order' if shares else 'one'} the journal saw filled: the keys of another account?")
    return None


def spread_size_report(positions: list, st: dict, today: Optional[date] = None) -> tuple:
    """(mismatch or None, note or None) for a spread whose short leg IS held, from the two quantities the account shows
    against the one spread (short 1, long 1) the state names. The account checks call this; nothing here sends or plans.

      * the long leg is missing, or not long: a STOP. The record says a defined-risk spread and the account holds a
        short put with nothing under it. Being short the state's own contract says this IS the right account, so the
        text says a person must look, not "another account". On the spread's expiry day (``today``) it is a NOTE: the
        broker may take the two legs off one at a time that evening, and the next options run records the end;
      * any other difference from -1 / +1 (two spreads where the state names one, or the same contracts held by the
        account's other user): a NOTE. More than the record says is not "another account".

    A quantity that cannot be read is a note: the options run journals 'spread.unknown' for it and sends nothing."""
    try:
        legs = {p.get("symbol"): float(p.get("qty")) for p in positions if p.get("symbol") in (st["short"], st["long"])}
    except (TypeError, ValueError):
        return None, f"a quantity on {st['short']} / {st['long']} cannot be read; the options run sends nothing on it"
    short, long_ = legs.get(st["short"], 0.0), legs.get(st["long"], 0.0)
    if long_ <= 0:
        text = (f"the account is short {st['short']} ({short:g}) and holds no long {st['long']} ({long_:g}): a short put with "
                f"nothing under it, where the state names a spread")
        if today is not None and str(st.get("expiry"))[:10] == today.isoformat():
            return None, text + ". It expires today: the broker may be taking the legs off one at a time; the next options run records its end"
        return text + ". The account is the right one (it is short the state's own contract); a person must look at it before the timers run", None
    if (short, long_) != (-1.0, 1.0):
        return None, f"the state names one spread and the account shows {short:g} {st['short']} and {long_:g} {st['long']}"
    return None, None


def spread_end_seen(row: dict) -> Optional[str]:
    """Why a 'spread.gone' row may be written for the payload ``row`` (spread_gone_payload), or None when nothing shows
    that the spread ended. An end is one of:

      * the broker's activities hold an expiration, an assignment or an exercise on one of the spread's two contracts.
        A row of those types booked under the underlying's root alone (the share side of an assignment, or another
        contract's) is kept in the record and is NOT an end: it cannot be tied to this spread, and the expiration of an
        older spread on the same root, dated after this one opened, would end this one in the record;
      * they hold a fill that BOUGHT the short leg after the open (a buy-back that was not one of our closing orders:
        by hand, or by the broker);
      * the expiry day has passed: the contracts no longer exist, so nothing can be held, whatever the activities say
        (whether the paper venue writes an expiration row for a spread that dies worthless is not documented).

    Without one of these, "the short leg is not in this positions answer" is not an end. Until 2026-12-15 it was
    journaled 'spread.gone' and a new spread could be planned the same run: one incomplete positions answer (a list
    with the stock rows only) would have opened a second spread beside each held one, the 2026-11-11 incident again."""
    short, long_ = (row.get("state") or {}).get("short"), (row.get("state") or {}).get("long")
    for a in row.get("activities") or []:
        typ = str(a.get("type") or "")
        if typ in OPTION_END_ACTIVITIES and a.get("symbol") in (short, long_):
            return f"{typ} on {a.get('symbol')} ({a.get('date')})"
        if a.get("symbol") == short and str(a.get("side") or "").lower().startswith("buy"):
            return f"a fill that bought back {short} ({a.get('date')})"
    if row.get("past_expiry"):
        return "the expiry day has passed"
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
