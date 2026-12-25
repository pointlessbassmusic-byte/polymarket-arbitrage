"""
Paper-strategy tracker: one row per paper, live or forward test, Mandel's and the children's.
==============================================================================================

    python -m mandel.live.tracker [--journal PATH] [--out DIR]

Writes ``strategies.json`` (one row per test, the dashboard's table) and appends today's progress to
``history.jsonl`` (one row per test per day, the dashboard's progress chart). Sources, read-only:

  * Mandel's forward tests from the theory registry (status, decision rule) plus what each one counts:
    the paper journal for T-559 / T-560 and the live journal for T-744 (sessions, fills, fill gap vs the official
    prints, the share of auction orders filled, realised P&L over the round trips the rules asked for; and, apart,
    what went wrong: unfilled orders, sessions nobody decided, missed and failed phases, outage trips),
    archived option-chain capture days for T-541 / T-542, event days since registration for T-543;
  * the children's tests from ``state/children/forward_tests.json`` (their own figures, unverified).

The two option-spread tests (T-560, T-568) count every spread that has ended, however it ended, with the broker's own
figures (``ended_spreads``, ledger seq 7839). ``account_check.json`` lists, by symbol and side only, each holding of the
paper account that no journal row explains.

The journal defaults to MANDEL_PAPER_STATE/journal.jsonl; point --journal at a copy of the Linode's journal.
"""

from __future__ import annotations

import argparse
import gzip
import json
import os
import re
from collections.abc import Mapping
from datetime import date, timedelta
from pathlib import Path
from typing import Optional

from mandel.live import nyse
from mandel.paths import MANDEL_ROOT

OUT = MANDEL_ROOT / "state" / "tracker"
CHILD_TESTS = MANDEL_ROOT / "state" / "children" / "forward_tests.json"
ARCHIVE_INDEX = MANDEL_ROOT / "archive" / "INDEX.json"
LINODE_CAPTURE = MANDEL_ROOT / "state" / "linode" / "capture_status"      # the capture box's pushed records (import_linode)

# Mandel's own forward tests: what each counts toward its decision point.
MANDEL_TESTS = {
    "T-559": {"strategy": "Calendar sleeve (overnight QQQM, IBS, turn of month)", "venue": "Alpaca paper", "mode": "paper",
              "unit": "sessions", "n_target": 60, "decision": "fill gap <= 1.5 bp/side at 60 sessions; return at 250"},
    "T-560": {"strategy": "XSP put credit spread, trend-filtered", "venue": "Alpaca paper", "mode": "paper",
              "unit": "monthly cycles", "n_target": 12, "decision": "mean P&L per spread > 0 after 12 cycles"},
    "T-542": {"strategy": "SPX put-call parity band", "venue": "Cboe delayed chains", "mode": "forward",
              "unit": "capture days", "n_target": 20, "decision": ">= 16 of the first 20 days below 2%"},
    "T-541": {"strategy": "VIX call spreads at captured mids", "venue": "Cboe delayed chains", "mode": "forward",
              "unit": "settled spreads", "n_target": 200, "decision": "upper CI < 0 with a stress month"},
    "T-543": {"strategy": "BTC event-day straddle (FOMC, CPI)", "venue": "Deribit DVOL (model)", "mode": "forward",
              "unit": "event days", "n_target": 30, "decision": "event-day minus other-day P&L < 0, CI excludes 0"},
    "T-565": {"strategy": "Shadow: HMM regime filter for putwriting", "venue": "record only (Linode)", "mode": "forward",
              "unit": "month-end decisions", "n_target": 36, "decision": "drawdown -30% vs always-PUT, Sharpe cost <= 0.05"},
    "T-566": {"strategy": "Shadow: HMM volatility scaling of QQQM overnight", "venue": "record only (Linode)", "mode": "forward",
              "unit": "weighted nights", "n_target": 200, "decision": "Sharpe gain lower bound > 0 on T-559's fills"},
    "T-573": {"strategy": "Shadow: EWMA volatility scaling of QQQM overnight", "venue": "record only (Linode)", "mode": "forward",
              "unit": "weighted nights", "n_target": 200, "decision": "Sharpe gain lower bound > 0 on T-559's fills"},
    "T-576": {"strategy": "IEF over the month's last session (Treasury month-end)", "venue": "Alpaca paper", "mode": "paper",
              "unit": "month-end holds", "n_target": 24, "decision": "fills <= 1.5 bp at 10; mean net > 0 at 24"},
    "T-567": {"strategy": "Pre-holiday IWM (1-day hold)", "venue": "Alpaca paper", "mode": "paper",
              "unit": "holiday events", "n_target": 27, "decision": "fills <= 1.5 bp at 10 events; mean net > 0 at 27"},
    "T-568": {"strategy": "GLD / TLT / USO put spreads (9-24 day holds)", "venue": "Alpaca paper", "mode": "paper",
              "unit": "closed spreads", "n_target": 36, "decision": "mean P&L per spread > 0, no loss beyond max"},
    "T-957": {"strategy": "GLD overnight: 1 share, every close to the next open", "venue": "Alpaca paper", "mode": "paper",
              "unit": "nights with a fill", "n_target": 60,
              "decision": "fill gap <= 1.5 bp/side at 60 nights; mean night > 0 and above GLD's day at 500"},
    "T-959": {"strategy": "Shadow: two-session hold on the sleeve's weak-close (IBS) signals, record only", "venue": "none (shadow)",
              "mode": "paper", "unit": "signals scored", "n_target": 60,
              "decision": "mean net > 0, t >= 2 and above the one-session hold on the same signals at 60"},
    "T-963": {"strategy": "Shadow: weak-close entry (IBS < 0.30), exit at the first strong close (IBS > 0.5, max 5 sessions), record only",
              "venue": "none (shadow)", "mode": "paper", "unit": "entries scored", "n_target": 60,
              "decision": "mean net > 0, t >= 2 and above a one-session hold from the same entries at 60"},
    "T-958": {"strategy": "FOMC pairs: 5 long-short ETF pairs, close before to close of each decision day", "venue": "Alpaca paper (own account)",
              "mode": "paper", "unit": "decision days", "n_target": 24,
              "decision": "fills <= 1.5 bp at 8 meetings; basket mean > 0 with t >= 2 at 24; XLY-XLP at 16"},
    "T-744": {"strategy": "Calendar sleeve LIVE execution test (1 share QQQM / SPYM, auction orders)", "venue": "Alpaca live",
              "mode": "live", "unit": "sessions with a fill", "n_target": 60,
              "decision": "fill gap <= 1.5 bp/side, upper95 <= 2.5 bp, >= 95% of auction orders filled at 60 sessions; P&L reported only"},
    "T-931": {"strategy": "LIVE extension: 1 share IEF at month-end, 1 share IWM pre-holiday (opt-in)", "venue": "Alpaca live",
              "mode": "live", "unit": "auction fills", "n_target": 20,
              "decision": "fill gap <= 1.5 bp/side, upper95 <= 2.5 bp, >= 95% filled at 20 fills; P&L reported only"},
}
REGISTERED = {"T-541": "2026-10-15", "T-542": "2026-10-14", "T-543": "2026-10-15", "T-559": "2026-10-20", "T-560": "2026-10-20",
              "T-565": "2026-10-20", "T-566": "2026-10-20", "T-567": "2026-10-20", "T-568": "2026-10-20", "T-573": "2026-10-20", "T-576": "2026-10-20",
              "T-744": "2026-11-03", "T-931": "2026-12-21", "T-957": "2026-12-21", "T-958": "2026-12-21", "T-959": "2026-12-21", "T-963": "2026-12-21"}
IBS2_SHADOW_FROM = "2026-12-22"   # T-959: forward only, the session after its registration
IBS2_COST_BP = 2.0
QE_SHADOW_FROM = "2026-12-30"     # the session before the first forward quarter end (2026-12-31)
LIVE_JOURNAL = MANDEL_ROOT / "state" / "linode" / "live_journal" / "journal.jsonl"      # branch live/journal (import_linode)
PAIRS_JOURNAL = MANDEL_ROOT / "state" / "linode" / "pairs_journal" / "journal.jsonl"    # branch pairs/journal, once it is pushed


def _registry() -> dict:
    # Read the file directly: mandel.experiments.run imports numpy, which the paper box does not install.
    path = MANDEL_ROOT / "theories" / "registry.json"
    th = (json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}).get("theories", [])
    return {t.get("id"): t for t in th} if isinstance(th, list) else th


def _journal(path: Path) -> list[dict]:
    """The journal's rows that are not dry runs, oldest first. A line that is not JSON, or not a JSON object, is skipped,
    and a damaged byte costs that line only, as in the runner's own reader (runner._rows): the live loss guard reads the
    journal through this function before every order phase, and one torn write must not stop the morning's sale. No
    journal is an empty list; a journal that exists and cannot be opened still raises."""
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if isinstance(r, dict) and not r.get("dry_run"):
            out.append(r)
    return out


def _bundles() -> dict:
    try:
        return json.loads(ARCHIVE_INDEX.read_text())["bundles"]
    except (OSError, ValueError, KeyError):
        return {}


def _rows_of(bundles: dict, name: str) -> list[dict]:
    b = bundles.get(name)
    if not b:
        return []
    p = MANDEL_ROOT.parent / b["path"]
    if not p.exists():
        return []
    with gzip.open(p, "rt") as f:
        return [json.loads(line) for line in f]


def _order_id_parts(cid) -> tuple:
    """(when, day) of a sleeve order id m-<cls|opg>-<SYM>-<YYYY-MM-DD>-<hex>: 'cls' or 'opg', and the session the order
    was decided on. A part the id does not carry is None (hand-made ids such as m-cls-QQQM-1)."""
    p = str(cid or "").split("-")
    when = p[1] if len(p) > 2 and p[1] in ("cls", "opg") else None
    try:
        day = date.fromisoformat("-".join(p[3:6])).isoformat() if len(p) >= 7 else None
    except ValueError:
        day = None
    return when, day


def fill_day(fill: dict) -> Optional[str]:
    """The session a filled order belongs to: the day in its client id, else the New York date it filled on."""
    return _order_id_parts(fill.get("client_order_id"))[1] or nyse.ny_date(fill.get("filled_at"))


def decided_days(journal: list[dict]) -> set:
    """The sessions with a close decision that was not a dry run: the days the close phase is known to have run on."""
    return {str(r.get("day")) for r in journal if r.get("kind") == "close.decision" and not r.get("dry_run")}


def decisions(journal: list[dict]) -> dict:
    """{session: the targets of its close decision} over the close decisions that were not dry runs. The targets are what
    the rule asked for that night ({"QQQM": 1200.0, "SPYM": 0}: dollars, 0 = flat); a decision without readable targets
    maps to {} and so asks for nothing."""
    return {str(r.get("day")): (r.get("targets") if isinstance(r.get("targets"), dict) else {})
            for r in journal if r.get("kind") == "close.decision" and not r.get("dry_run")}


def sessions_undecided(decided: set) -> Optional[int]:
    """NYSE sessions between the first and the last close decision that have none: closes on which the sleeve placed
    nothing because nothing decided. This is the count that does not depend on the box having been up to write a row: a
    'phase.missed' row needs a run after the window (on a normal day no timer fires there), and a box that was down wrote
    nothing at all. The silence after the last decision is not counted here (the box-silence alert reads the pushes).
    None when the offline calendar does not cover the span."""
    days = []
    for d in decided:
        try:
            days.append(date.fromisoformat(d))
        except ValueError:
            continue
    if not days:
        return 0
    try:
        return sum(1 for d in nyse.sessions_between(min(days), max(days)) if d.isoformat() not in decided)
    except LookupError:
        return None


def outage_reason(symbol: str, buy: dict, sell: dict, decided) -> Optional[str]:
    """None when the closed round trip ``buy`` -> ``sell`` (two order.fill rows) is the holding its rule asks for, else
    one sentence saying why it is not. Such a trip is an OUTAGE trip and is booked apart from the test's P&L.

    Why this exists: the paper box last ran on 2026-11-16 and stopped holding the 4 QQQM and 10 SPYM it bought at that
    close. The next sale closes a holding of weeks that no rule asked for, and FIFO would book it as one night of the
    overnight rule.

      QQQM (overnight rule)        NORMAL only if the exit is an opening order ('opg') on the next NYSE session after
                                   the entry day.
      anything else, i.e. SPYM     NORMAL only if the exit is a closing order ('cls') and every session strictly between
      (IBS, turn of month: held    entry and exit has a close decision in the journal whose target for the symbol is
      close to close, chained)     above zero: the rule was asked on each of those days and said hold.

    ``decided`` is tracker.decisions(journal): {session: that close decision's targets}. A decision that targeted zero
    asked to be flat: if the share was still there the next day, its closing sale went unfilled or was refused, and the
    extra night is not the rule's (until 2026-12-10 any decision on the day counted as "hold", whatever it said). A
    plain set of days is accepted and says nothing about targets, so no day in it shows a hold.

    Everything else is an outage trip. That includes holdings that an outage did not cause but no rule asked for either:
    an exit whose auction order went unfilled so the shares rode another night, an order whose fill is dated on another
    day than its id (queued over a night), a fill with no day at all, and a day the offline calendar (mandel/live/nyse.py)
    does not cover. NORMAL has to be shown; it is never assumed."""
    days = []
    for leg, r in (("entry", buy), ("exit", sell)):
        id_day, at = _order_id_parts(r.get("client_order_id"))[1], nyse.ny_date(r.get("filled_at"))
        if id_day and at and id_day != at:
            return f"the {leg} order of {id_day} filled on {at}: not that session's order"
        if not (id_day or at):
            return f"the {leg} fill carries no day"
        days.append(date.fromisoformat(id_day or at))
    entry, exit_ = days
    when = _order_id_parts(sell.get("client_order_id"))[0]
    try:
        if symbol == "QQQM":
            if when != "opg":
                return f"sold by {'a closing order' if when == 'cls' else 'an order of unknown kind'} on {exit_}: the overnight rule sells at the next open"
            nxt = nyse.next_session(entry)
            return None if exit_ == nxt else f"sold at the open of {exit_}, not of {nxt}, the session after the entry on {entry}"
        if when != "cls":
            return f"sold by {'an opening order' if when == 'opg' else 'an order of unknown kind'} on {exit_}: the rule sells at a close"
        asked = decided if isinstance(decided, Mapping) else {d: None for d in decided}
        bad = []
        for d in nyse.sessions_between(entry, exit_):
            if d.isoformat() not in asked:
                bad.append(f"{d}: no close decision")
                continue
            try:
                held = float((asked[d.isoformat()] or {}).get(symbol) or 0) > 0
            except (TypeError, ValueError):
                held = False
            if not held:
                bad.append(f"{d}: the close decision did not target {symbol}")
        if bad:
            return (f"{len(bad)} session(s) between {entry} and {exit_} on which nothing asked the rule to hold "
                    f"({'; '.join(bad[:3])}" + (f"; and {len(bad) - 3} more" if len(bad) > 3 else "") + ")")
    except LookupError as e:
        return str(e)
    return None


def _sleeve_fills(journal: list[dict]) -> list[dict]:
    """One row per filled sleeve stock order, oldest fill first: the reconcile phase re-journaled every fill for three
    sessions before 2026-10-26, and the spread's 'm-xsp' orders are not the calendar sleeve's."""
    by_id = {}
    for r in journal:
        if r.get("kind") == "order.fill" and str(r.get("client_order_id", "")).startswith("m-") \
                and not str(r.get("client_order_id", "")).startswith("m-xsp") and r.get("filled_avg_price"):
            by_id[r["client_order_id"]] = r
    return sorted(by_id.values(), key=lambda r: str(r.get("filled_at")))


RETIRE_MARGIN_S = 60                # a lot is checked against a decision's 'held' only when it filled this long before it


def _fifo(journal: list[dict]) -> tuple:
    """(closed trips, retired lots, open lots) of the sleeve's fills, FIFO by quantity per symbol.

    A closed trip is one piece of a sale matched to the oldest open purchase: {symbol, qty, buy, sell, entry, exit,
    outage_reason} (buy and sell are the order.fill rows; outage_reason as in ``outage_reason``).

    A RETIRED lot is a purchase the account stopped holding without any sleeve sale: {symbol, qty, entry_day,
    noticed_day, buy}. Every close and open decision journals what the account held ('held', read before that run's
    orders). When the book built from the fills holds more of a symbol than the account did at a decision, the oldest
    lots are retired down to the account's quantity. Why: a share sold by hand (the documented KILL procedure ends with
    "the user closes any position by hand"), an account that was reset, or keys of another account leave a lot at the
    head of the FIFO book for ever. Each later sale then pairs with the previous night's purchase: no QQQM trip is
    "the next session's open" again, so every trip is booked as an outage trip, the rule's P&L freezes, and the
    realised figure the live loss halt reads is computed against the wrong purchase prices. A retired lot carries no
    P&L (its sale is not in the journal, so no price is known); it is counted and listed. Only lots that filled at
    least RETIRE_MARGIN_S before the decision's own timestamp are compared, and a lot or a decision without a readable
    time is left alone: retiring is never a guess."""
    decided = decisions(journal)
    marks = []
    for r in journal:
        if r.get("kind") in ("close.decision", "open.decision") and not r.get("dry_run") and isinstance(r.get("held"), dict):
            t = nyse.instant(r.get("ts"))
            if t is not None:
                marks.append((t, r))
    marks.sort(key=lambda m: m[0])
    book, trips, retired = {}, [], []

    def apply(mark) -> None:
        t, row = mark
        for sym, lots in book.items():
            try:
                held = float(row["held"].get(sym) or 0)
            except (TypeError, ValueError):
                continue
            extra = sum(lot[0] for lot in lots) - held
            while extra > 1e-9 and lots:
                at = nyse.instant(lots[0][2].get("filled_at"))
                if at is None or at > t - timedelta(seconds=RETIRE_MARGIN_S):
                    break
                take = min(extra, lots[0][0])
                retired.append({"symbol": sym, "qty": take, "entry_day": fill_day(lots[0][2]), "noticed_day": str(row.get("day")),
                                "buy": lots[0][2]})
                lots[0][0] -= take
                extra -= take
                if lots[0][0] <= 1e-9:
                    lots.pop(0)

    mi = 0
    for r in _sleeve_fills(journal):
        at = nyse.instant(r.get("filled_at"))
        while at is not None and mi < len(marks) and marks[mi][0] < at:
            apply(marks[mi])
            mi += 1
        q, px, sym = float(r.get("filled_qty") or 0), float(r["filled_avg_price"]), r.get("symbol")
        lots = book.setdefault(sym, [])
        if r.get("side") == "buy":
            lots.append([q, px, r])
            continue
        while q > 0 and lots:
            take = min(q, lots[0][0])
            trips.append({"symbol": sym, "qty": take, "buy": lots[0][2], "sell": r, "entry": lots[0][1], "exit": px,
                          "outage_reason": outage_reason(sym, lots[0][2], r, decided)})
            lots[0][0] -= take; q -= take
            if lots[0][0] <= 0:
                lots.pop(0)
    for m in marks[mi:]:
        apply(m)
    return trips, retired, {sym: sum(lot[0] for lot in lots) for sym, lots in book.items() if lots}


def open_lots(journal: list[dict]) -> dict:
    """{symbol: shares} the journal's fills leave open, after the retired lots: what the sleeve should be holding now."""
    return _fifo(journal)[2]


def calendar_progress(journal: list[dict], today: Optional[date] = None) -> dict:
    """T-559 (and, on the live journal, T-744) from the journal: sessions decided, fills, the fill gap vs the official
    prints, the fill share, P&L over the round trips the rules asked for, and what went wrong (unfilled orders, missed
    and failed phases, fills no print could be found for, outage trips, lots that left the account without a sleeve
    order). ``today`` only dates 'older than one day' for ``fills_without_print``."""
    today = today or date.today()
    days = {str(r.get("day")) for r in journal if r.get("kind") == "close.decision"}
    decided = decided_days(journal)
    fills = _sleeve_fills(journal)
    rejected = sum(1 for r in journal if r.get("kind") == "order.rejected")
    # official prints (print.official rows, Yahoo): the rules are defined on the close and the open, the paper venue
    # fills at 15:44 ET and a few minutes after the open; every closed round trip is marked at both
    prints = {(r.get("symbol"), str(r.get("day"))): r for r in journal if r.get("kind") == "print.official"}

    def _print(cid: str) -> Optional[float]:
        parts = str(cid).split("-")                        # m-<cls|opg>-<SYM>-<YYYY-MM-DD>-<hex>
        if len(parts) < 7:
            return None
        when, sym, day = parts[1], parts[2], "-".join(parts[3:6])
        p = prints.get((sym, day))
        if not p:
            return None
        return p.get("close") if when == "cls" else p.get("open")
    crosses = {(r.get("symbol"), str(r.get("day"))): r for r in journal if r.get("kind") == "print.auction"}
    cross_bp = []                                          # the same gap against the exchange's own cross (T-744, T-931)
    for r in fills:
        x = str(r.get("client_order_id")).split("-") + [""] * 6
        when, sym, day = x[1], x[2], "-".join(x[3:6])
        ref = (crosses.get((sym, day)) or {}).get("close" if when == "cls" else "open")
        if ref:
            cross_bp.append(abs(float(r["filled_avg_price"]) - ref) / ref * 1e4)
    gaps_bp = []                                           # T-559 criterion (a): |fill - official print| per side, bp, every filled order
    no_print = 0                                           # filled orders, older than a day, that criterion cannot score
    for r in fills:
        px, ref = float(r["filled_avg_price"]), _print(r.get("client_order_id"))
        if ref:
            gaps_bp.append(abs(px - ref) / ref * 1e4)
        else:                                              # yesterday's and today's bars may simply not be published yet
            day = fill_day(r)
            no_print += 1 if day is None or (today - date.fromisoformat(day)).days > 1 else 0
    # Realised P&L from fills: sells minus buys, per symbol, over closed round trips (FIFO by quantity, _fifo); the
    # shadow P&L is the same round trips at the official prints, where both legs have one. A trip that is not the
    # holding its rule asks for (outage_reason) is summed apart and enters none of pnl, shadow, slippage or the trip counts.
    pnl, shadow, shadow_paper, n_trips, n_shadowed = 0.0, 0.0, 0.0, 0, 0
    outage_pnl, outage_list = 0.0, []
    trips, retired, _ = _fifo(journal)
    for t in trips:
        take, px, entry = t["qty"], t["exit"], t["entry"]
        if t["outage_reason"]:
            outage_pnl += take * (px - entry)
            outage_list.append((t["symbol"], fill_day(t["buy"]), fill_day(t["sell"])))
            continue
        pnl += take * (px - entry)
        n_trips += 1
        sell_print, buy_print = _print(t["sell"].get("client_order_id")), _print(t["buy"].get("client_order_id"))
        if sell_print is not None and buy_print is not None:
            shadow += take * (sell_print - buy_print)
            shadow_paper += take * (px - entry)
            n_shadowed += 1
    # an auction order that did not fill ends 'expired' on paper and 'canceled' (after the auction) or 'rejected'
    # (outside the acceptance window) on Alpaca live: all three are unfilled (T-744 criterion (b))
    expired = sum(1 for r in journal if r.get("kind") == "order.fill" and str(r.get("client_order_id", "")).startswith("m-")
                  and not str(r.get("client_order_id", "")).startswith("m-xsp")
                  and str(r.get("status")) in ("expired", "canceled", "cancelled", "rejected"))
    # An order Alpaca refuses at submission never becomes an Alpaca order: the runner journals 'order.rejected' and no
    # 'order.fill' row can follow, so the count above cannot see it. The registered text (LIVE_EXECUTION_TEST.md) counts
    # a rejected auction order as unfilled, so each one is counted here once, by client id. An id that does have an
    # order.fill row is left to that row (a submit that timed out after the order reached the broker is not unfilled
    # twice, and not unfilled at all if it filled).
    known = {str(r.get("client_order_id")) for r in journal if r.get("kind") == "order.fill"}
    refused = {str(r["order"].get("client_order_id", "")) for r in journal if r.get("kind") == "order.rejected" and isinstance(r.get("order"), dict)}
    rejected_auction = sum(1 for cid in refused if cid.startswith(("m-cls-", "m-opg-")) and cid not in known)
    unfilled = expired + rejected_auction

    def _phase_rows(kind: str) -> int:                     # the options phase is the spread's (spread_progress counts it)
        return sum(1 for r in journal if r.get("kind") == kind and r.get("phase") != "options")
    last = [r for r in journal if r.get("kind") == "close.decision"][-1:]
    old_code = bool(last and "SPLG" in (last[0].get("targets") or {}))        # the pre-2026-10-21 runner (SPLG, auction orders)
    return {"n_now": len(days), "fills": len(fills), "rejected": rejected, "expired": expired, "old_code": old_code,
            "rejected_auction": rejected_auction, "unfilled": unfilled,
            "auction_fill_share": round(len(fills) / (len(fills) + unfilled), 4) if (len(fills) + unfilled) else None,
            "pnl_usd": round(pnl, 2) if fills else None, "round_trips": n_trips,
            # closed trips no rule asked for (see outage_reason): never in pnl_usd, always shown next to it
            "outage_trips": len(outage_list), "outage_pnl_usd": round(outage_pnl, 2) if outage_list else None,
            "outage_trip_list": outage_list,
            # every closed trip, outage or not: the money that actually left or entered the account. A loss limit must
            # read this one, not pnl_usd.
            "realised_pnl_usd": round(pnl + outage_pnl, 2) if fills else None,
            # purchases the account stopped holding with no sleeve sale in the journal (see _fifo): no price, so no P&L;
            # whatever they lost is in NO figure here, realised_pnl_usd included
            "lots_retired": len(retired),
            "lots_retired_list": [(x["symbol"], x["entry_day"], x["qty"], x["noticed_day"]) for x in retired],
            "sessions_undecided": sessions_undecided(decided),
            "phase_missed": _phase_rows("phase.missed"), "phase_failed": _phase_rows("phase.failed"),
            "print_official_missing": sum(1 for r in journal if r.get("kind") == "print.official.missing"),
            "live_skipped": sum(1 for r in journal if r.get("kind") == "live.skipped"),
            "fills_without_print": no_print,
            "shadow_pnl_usd": round(shadow, 2) if n_shadowed else None,          # the same trips at the official prints
            "slippage_usd": round(shadow_paper - shadow, 2) if n_shadowed else None,   # paper minus official, those trips
            "shadowed_trips": n_shadowed,
            # the registered execution statistic: mean |fill - official auction print| per side in bp, 95% upper bound
            # (pass at 60 sessions: mean <= 1.5 bp, upper <= 2.5 bp). On Alpaca paper the fill is a 15:44 / 09:33 print,
            # so this measures the paper venue, not an auction; only live auction orders can pass it.
            "fill_gap_bp_mean": round(sum(gaps_bp) / len(gaps_bp), 2) if gaps_bp else None,
            "fill_gap_bp_upper95": (round(sum(gaps_bp) / len(gaps_bp) + 1.645 * _sd(gaps_bp) / len(gaps_bp) ** 0.5, 2)
                                    if len(gaps_bp) > 1 else None),
            "fill_gap_n": len(gaps_bp),
            "cross_gap_bp_mean": round(sum(cross_bp) / len(cross_bp), 2) if cross_bp else None,
            "cross_gap_bp_upper95": (round(sum(cross_bp) / len(cross_bp) + 1.645 * _sd(cross_bp) / len(cross_bp) ** 0.5, 2)
                                     if len(cross_bp) > 1 else None),
            "cross_gap_n": len(cross_bp)}


def _sd(x: list) -> float:
    m = sum(x) / len(x)
    return (sum((v - m) ** 2 for v in x) / (len(x) - 1)) ** 0.5


# Ledger seq 6985 (forward.amendment, 2026-12-10), registered before any post-outage fill: "every position opened on or
# before 2026-11-17 and closed after 2026-12-10 is an OUTAGE trip: reported apart and excluded from ... the round-trip
# count". The box was off from 2026-11-17 to 2026-12-10; the spreads it held then (XSP 716/713, GLD 340/335, TLT 77/75,
# all expiring 2026-12-18) passed their 21-day exit date with nobody watching, so their late exits are not the rule's.
OUTAGE_OPENED_BY, OUTAGE_CLOSED_FROM = "2026-11-17", "2026-12-10"


def spread_closes(journal: list[dict], marker: str) -> tuple:
    """(normal, outage): the client ids of OUR closing orders that filled, split by the outage rule above. ``marker`` picks
    the sleeve's closing orders ('m-xsp-close-' for the paper spread, '-close-' in the widened journal). The closing
    order's day is the end of its id; the spread's open day is the state of the newest spread.check, spread.restored or
    spread.closed row naming the leg that order bought back. A closing order whose spread cannot be found counts as
    normal: nothing is dropped from the record on a guess."""
    filled = sorted({str(r.get("client_order_id")) for r in journal if r.get("kind") == "order.fill" and r.get("status") == "filled"
                     and marker in str(r.get("client_order_id", ""))})
    bought = {}                                              # closing id -> the short leg it bought back
    for r in journal:
        o = r.get("order") or {}
        if r.get("kind") == "order.sent" and str(o.get("client_order_id")) in filled:
            bought[str(o["client_order_id"])] = next((leg.get("symbol") for leg in (o.get("legs") or []) if leg.get("side") == "buy"), None)
    normal, outage = [], []
    for cid in filled:
        day, opened = cid[-10:], None
        for r in journal:
            st = r.get("state") or {}
            if (r.get("kind") in ("spread.check", "spread.restored", "spread.closed") and st.get("short") and st.get("short") == bought.get(cid)
                    and str(r.get("day")) <= day or (r.get("kind") == "spread.closed" and r.get("closing_order") == cid)):
                opened = str(st.get("opened") or "") or opened
        (outage if opened and opened <= OUTAGE_OPENED_BY and day >= OUTAGE_CLOSED_FROM else normal).append(cid)
    return normal, outage


# --------------------------------------------------------------------------- ended spreads (ledger seq 7839) --
#
# Ledger seq 7839 (forward.amendment for T-560 and T-568, 2026-12-22), registered before the first closing order priced
# off the mid: "a spread counts in the read once it has ended, however it ended: our own closing fill, assignment or
# exercise, expiry, or a close-out by the broker. Its P&L is taken from the broker's records of what happened to each
# leg. Where the broker's records cannot price an end, it is booked at the spread's maximum loss." The leg "no loss
# beyond the declared maximum" is judged on every ended spread, and each read is reported pooled and split by the rule
# that priced the close. Until then a cycle counted only when one of our own closing orders filled: a spread that was
# assigned, expired or was closed out by the broker was "gone, no P&L booked", and those are the worst trips.
SPREAD_RULE_GROUPS = ("mid", "halfway", "quoted cost", "none")       # what a closing_price_rule label starts with
END_ACTIVITIES = ("OPEXP", "OPASN", "OPEXC", "OPXRC")               # the broker's end-of-contract rows (alpaca.OPTION_END_ACTIVITIES)
BY_OUR_ORDER, BY_ASSIGNMENT, BY_EXPIRY = "closed by our order", "assigned or exercised", "expired"
BY_CLOSE_OUT, NO_RECORD = "closed out by fills that were not ours", "gone with no record of how"
_OCC = re.compile(r"^([A-Z]{1,6})(\d{2})(\d{2})(\d{2})([CP])(\d{8})$")


def _num(x) -> Optional[float]:
    """A finite number, or None. Journal values arrive as strings, numbers or null."""
    if isinstance(x, bool):
        return None
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if v == v and abs(v) != float("inf") else None


def _iso_day(x) -> Optional[str]:
    try:
        return date.fromisoformat(str(x)[:10]).isoformat()
    except ValueError:
        return None


def _occ(sym) -> Optional[dict]:
    """Root, expiry and strike of an OCC option symbol (GLD261218P00340000), or None when the text is not one."""
    m = _OCC.match(str(sym or ""))
    if not m:
        return None
    try:
        expiry = date(2000 + int(m.group(2)), int(m.group(3)), int(m.group(4))).isoformat()
    except ValueError:
        return None
    return {"root": m.group(1), "expiry": expiry, "strike": int(m.group(6)) / 1000.0}


def _spread_label(short, long_) -> str:
    """'GLD 340/335' for a spread's two legs; '?' stands for a leg the row does not name."""
    so, lo = _occ(short), _occ(long_)
    return (f"{so['root']} {so['strike']:g}/" + (f"{lo['strike']:g}" if lo else "?")) if so else "?"


def _order_legs(order) -> dict:
    """{'buy': symbol, 'sell': symbol} of a two-leg order as sent. A side the order does not carry is None."""
    out = {"buy": None, "sell": None}
    legs = order.get("legs") if isinstance(order, dict) else None
    for leg in legs if isinstance(legs, list) else []:
        if isinstance(leg, dict) and leg.get("side") in out and out[leg["side"]] is None:
            out[leg["side"]] = leg.get("symbol")
    return out


def closing_rule_group(label) -> str:
    """The group a closing rule label reports under: what it starts with ('mid', 'halfway', 'quoted cost'), else 'none'.
    'none' holds every end that no closing rule priced, which is every spread no order of ours closed."""
    s = str(label or "").strip().lower()
    return next((g for g in SPREAD_RULE_GROUPS[:3] if s.startswith(g)), "none")


def _is_outage(opened: Optional[str], ended: Optional[str]) -> bool:
    return bool(opened and ended and opened <= OUTAGE_OPENED_BY and ended >= OUTAGE_CLOSED_FROM)


def _act_day(a: dict) -> Optional[str]:
    when = str(a.get("date") or "")
    return nyse.ny_date(when) or _iso_day(when)


def _leg_end(acts: list, sym, short_leg: bool) -> dict:
    """How one contract of a spread left the account, from the broker's rows on that contract: {'kind', ...}. kind is
    'fill' (the short leg bought back, or the long leg sold; with 'price'), 'expired', 'assigned' or 'exercised' (with
    'net', the cash on the row), 'unclear' (rows that are not one contract leaving once) or None (no end on the
    record). The fill that opened the leg is not an end."""
    mine = [a for a in acts if isinstance(a, dict) and a.get("symbol") == sym]
    ends = [a for a in mine if str(a.get("type") or "") in END_ACTIVITIES]
    side = "buy" if short_leg else "sell"
    closes = [a for a in mine if str(a.get("type") or "") not in END_ACTIVITIES and str(a.get("side") or "").lower().startswith(side)]
    rows = closes or ends
    if not rows:
        return {"kind": None}
    if (closes and ends) or len(rows) != 1 or abs(_num(rows[0].get("qty")) or 0.0) != 1:
        return {"kind": "unclear"}
    a, day = rows[0], _act_day(rows[0])
    if closes:
        price = _num(a.get("price"))
        return {"kind": "fill", "price": price, "day": day} if price is not None else {"kind": "unclear"}
    typ = str(a.get("type"))
    if typ == "OPEXP":
        return {"kind": "expired", "day": day}
    if typ == "OPASN" and short_leg:
        return {"kind": "assigned", "net": _num(a.get("net_amount")), "day": day}
    if typ in ("OPEXC", "OPXRC") and not short_leg:
        return {"kind": "exercised", "net": _num(a.get("net_amount")), "day": day}
    return {"kind": "unclear"}


def _gone_end(row: dict, short, long_, width: Optional[float]) -> dict:
    """How a spread that left the account ended and what the end cost, from the broker's activities on its
    'spread.gone' row: {'how', 'text', 'debit', 'why', 'day'}. ``debit`` is the cost of ending one spread, per share.
    It is None when the records do not price the end, and ``why`` then says what is missing: the caller books the
    maximum loss. Both legs need an end on the record. Priced ends:

      short bought back, long sold        the buy-back price minus the sale price (fills that no order of ours made)
      short bought back, long expired     the buy-back price
      short expired, long sold            minus the sale price
      both expired                        nothing
      short assigned, long exercised      the width: shares in at the short strike and out at the long strike. When the
                                          two rows carry cash (a cash-settled index option) the cash is used, if it is
                                          between nothing and the width
      short assigned for cash, long       the cash on the assignment row, if it is at most the width
      expired

    An assignment with the long leg still there, or with no cash on the row, leaves shares nothing here can price."""
    acts = row.get("activities")
    if not isinstance(acts, list):
        return {"how": NO_RECORD, "text": "the broker's activities could not be read when the row was written", "debit": None,
                "why": "the broker's activities could not be read", "day": None}
    s = _leg_end(acts, short, True) if short else {"kind": None}
    l = _leg_end(acts, long_, False) if long_ else {"kind": None}
    ks, kl = s["kind"], l["kind"]
    out = {"how": {"fill": BY_CLOSE_OUT, "expired": BY_EXPIRY, "assigned": BY_ASSIGNMENT}.get(ks, NO_RECORD), "debit": None, "why": None,
           "day": max((d for d in (s.get("day"), l.get("day")) if d), default=None)}
    if ks == "fill" and kl == "fill":
        out.update(debit=s["price"] - l["price"], text=f"the short leg was bought back at {s['price']:.2f} and the long leg sold at "
                                                       f"{l['price']:.2f} by fills that no order of ours made")
    elif ks == "fill" and kl == "expired":
        out.update(debit=s["price"], text=f"the short leg was bought back at {s['price']:.2f} by a fill that no order of ours made; "
                                          "the long leg expired")
    elif ks == "expired" and kl == "fill":
        out.update(how=BY_CLOSE_OUT, debit=-l["price"], text=f"the short leg expired; the long leg was sold at {l['price']:.2f} by a fill "
                                                              "that no order of ours made")
    elif ks == "expired" and kl == "expired":
        out.update(debit=0.0, text="both legs expired")
    elif ks == "assigned" and kl == "exercised":
        cash = (s.get("net"), l.get("net"))
        out["text"] = "the short leg was assigned and the long leg exercised"
        if width is None:
            out["why"] = "the row does not name both legs"
        elif not any(cash):
            out["debit"] = width
            out["text"] += ": the shares went in at the short strike and out at the long strike"
        elif None not in cash and -1e-9 <= -(cash[0] + cash[1]) / 100.0 <= width + 1e-9:
            out["debit"] = max(-(cash[0] + cash[1]) / 100.0, 0.0)
            out["text"] += " for cash"
        else:
            out["why"] = "the assignment and exercise rows carry cash that is not one spread's"
    elif ks == "assigned" and kl == "expired" and s.get("net") and width is not None and 0 < -s["net"] / 100.0 <= width + 1e-9:
        out.update(debit=-s["net"] / 100.0, text="the short leg was assigned for cash and the long leg expired")
    elif ks == "assigned":
        out.update(text="the short leg was assigned", why="the short leg was assigned and no row prices what became of the shares or of the long leg")
    elif ks is None and kl is None:
        out.update(text="the broker's activities hold no end for either leg", why="the broker's activities hold no end for either leg")
    else:
        leg = "short" if ks in (None, "unclear") else "long"
        out.update(text=f"the broker's activities do not show one end for the {leg} leg",
                   why=f"the broker's activities do not show one end for the {leg} leg")
    return out


def ended_spreads(journal: list[dict], open_marker: str, close_marker: str) -> list[dict]:
    """One row per spread of a sleeve that has ended, however it ended (ledger seq 7839), oldest end first.

    ``open_marker`` and ``close_marker`` pick the sleeve's orders by client id ('m-xsp-open' and 'm-xsp-close-' in the
    paper journal, '-open-' and '-close-' in the widened one). A spread has ended when the journal holds a
    'spread.closed' row for it, a 'spread.gone' row, or a filled closing order of ours whose 'spread.closed' row the
    next run has yet to write. Dry-run rows are not read, and a spread is one row whatever the journal repeats.

    Each row says how the spread ended (``how``, ``how_text``) and carries what the broker's records give:

      credit      what the opening order filled at (its 'order.fill' row, else the broker's two opening leg fills in
                  the activities). The state's own credit is the limit we sent: it sizes the maximum loss when no fill
                  is on record (``credit_from`` 'state') and never prices a P&L;
      debit       what ending one spread cost, per share: our closing order's fill price, or what ``_gone_end`` reads
                  from the broker's rows on the two legs;
      pnl_usd     (credit - debit) x 100 when both are the broker's (``priced``). Otherwise the end is booked at the
                  maximum loss, (width - credit) x 100 (``at_max_loss``, with ``why_unpriced``), and the beyond-maximum
                  leg is not judged on it (``beyond_max`` None). A row that does not name both legs has no figure;
      beyond_max  the P&L is a loss larger than the declared maximum;
      rule        the group of the closing rule that priced the end (closing_rule_group of the label on that day's
                  'spread.check' row); 'none' when no order of ours ended the spread;
      outage      opened on or before OUTAGE_OPENED_BY and ended on or after OUTAGE_CLOSED_FROM (ledger seq 6985):
                  reported apart and not a cycle. The beyond-maximum leg is judged on it all the same."""
    rows = [r for r in journal if isinstance(r, dict) and not r.get("dry_run")]
    sent, fills = {}, {}
    for r in rows:
        o = r.get("order")
        if r.get("kind") == "order.sent" and isinstance(o, dict) and o.get("client_order_id"):
            sent[str(o["client_order_id"])] = o
        elif r.get("kind") == "order.fill" and r.get("status") == "filled" and r.get("client_order_id"):
            cid = str(r["client_order_id"])
            if cid not in fills or _num(r.get("filled_avg_price")) is not None:      # journaled twice: keep a row with a price
                fills[cid] = r
    opening = {cid: _order_legs(o) for cid, o in sent.items() if open_marker in cid}
    closing = {cid: _order_legs(o) for cid, o in sent.items() if close_marker in cid}
    outage_ids = set(spread_closes(rows, close_marker)[1])

    def state_for(cid: str) -> dict:
        """The state of the spread a closing order bought back: the newest row naming that short leg up to its day."""
        leg, st = (closing.get(cid) or {}).get("buy"), {}
        for r in rows:
            s = r.get("state")
            if (isinstance(s, dict) and leg and s.get("short") == leg and str(r.get("day")) <= cid[-10:]
                    and r.get("kind") in ("spread.check", "spread.restored", "spread.closed")):
                st = s
        return st

    def entry(st: dict, short, long_, underlying) -> dict:
        so, lo = _occ(short), _occ(long_)
        return {"label": _spread_label(short, long_) if so else str(short or "?"), "underlying": underlying or (so or {}).get("root"),
                "short": short, "long": long_, "expiry": _iso_day(st.get("expiry")) or (so or {}).get("expiry"),
                "opened": _iso_day(st.get("opened")), "width": round(abs(so["strike"] - lo["strike"]), 4) if so and lo else None}

    def credit_of(e: dict, st: dict, named, acts) -> tuple:
        """(credit, where it comes from): the opening order's fill, else the broker's two opening leg fills, else the
        state's own figure, else nothing."""
        same = sorted(cid for cid, legs in opening.items() if cid in fills and legs == {"sell": e["short"], "buy": e["long"]})
        pick = str(named) if named and str(named) in fills else None
        if pick is None:
            dated = [c for c in same if e["opened"] and c[-10:] == e["opened"]]
            pick = dated[0] if len(dated) == 1 else same[0] if len(same) == 1 else None
        if pick is not None:
            p = _num(fills[pick].get("filled_avg_price"))
            if p is not None and _num(fills[pick].get("filled_qty")) == 1:
                return round(-p, 4) + 0.0, "opening fill"                           # a credit is a negative price on the fill row
        if isinstance(acts, list) and e["long"]:
            so = [a for a in acts if isinstance(a, dict) and a.get("symbol") == e["short"] and str(a.get("side") or "").lower().startswith("sell")]
            lo = [a for a in acts if isinstance(a, dict) and a.get("symbol") == e["long"] and str(a.get("side") or "").lower().startswith("buy")]
            if len(so) == 1 == len(lo) and all(abs(_num(a.get("qty")) or 0.0) == 1 and _num(a.get("price")) is not None for a in so + lo):
                return round(_num(so[0]["price"]) - _num(lo[0]["price"]), 4), "broker activities"
        own = _num(st.get("credit"))
        return (own, "state") if own is not None else (None, None)

    def finish(e: dict, st: dict, debit, why, named, acts) -> dict:
        credit, source = credit_of(e, st, named, acts)
        broker = source in ("opening fill", "broker activities")
        if debit is not None and not broker:
            why = "the opening fill is in neither the journal nor the broker's activities: the state's credit is our own limit, not a fill"
        priced = debit is not None and broker
        max_loss = None if e["width"] is None else round((e["width"] - (credit or 0.0)) * 100, 2)
        pnl = round((credit - debit) * 100, 2) if priced else (0.0 - max_loss if max_loss is not None else None)
        e.update(credit=credit, credit_from=source, max_loss_usd=max_loss, debit=round(debit, 4) + 0.0 if debit is not None else None,
                 pnl_usd=pnl, priced=priced, at_max_loss=(not priced) and max_loss is not None,
                 why_unpriced=None if priced else (why or "the row does not name both legs"),
                 beyond_max=(pnl < -max_loss - 0.005) if priced and max_loss is not None else None)
        return e

    def sent_for(short) -> int:
        return sum(1 for legs in closing.values() if short and legs["buy"] == short)

    def rule_of(cid: str, short) -> tuple:
        check = None
        for r in rows:
            s = r.get("state")
            if r.get("kind") == "spread.check" and isinstance(s, dict) and s.get("short") == short and str(r.get("day")) == cid[-10:]:
                check = r
        label = (check or {}).get("closing_price_rule")
        if label:
            return closing_rule_group(label), str(label)
        # A row written before the label existed (commit 8438a9a, 2026-12-22). The rule registered until then was a
        # day limit at the mid (ledger seq 7093), so the order is the mid rule's when its limit is that day's mid.
        limit, mid = _num((sent.get(cid) or {}).get("limit_price")), _num((check or {}).get("buyback_mid"))
        if limit is not None and mid is not None and abs(limit - round(max(mid, 0.0), 2)) < 0.005:
            return "mid", "mid (no label on the row: the limit sent is that day's mid, the rule registered before 2026-12-22)"
        return "none", "no rule label on the row, and the limit sent cannot be shown to be that day's mid"

    def by_our_order(st: dict, cid: str, kind: str, underlying, named, row_day) -> dict:
        legs = closing.get(cid) or {"buy": None, "sell": None}
        e = entry(st, st.get("short") or legs["buy"], st.get("long") or legs["sell"], underlying)
        fill = fills.get(cid)
        price, why = _num((fill or {}).get("filled_avg_price")), None
        if price is None:
            why = "our closing order filled and the journal does not hold its price yet"
        elif _num(fill.get("filled_qty")) != 1:
            price, why = None, "the closing fill is not for exactly one spread"
        e.update(how=BY_OUR_ORDER, how_text=f"our closing order {cid or '(not named on the row)'} filled" + (f" at {price:.2f}" if price is not None else ""),
                 row=kind, closing_order=cid or None, closing_sent=sent_for(e["short"]),
                 ended=_iso_day(cid[-10:]) or nyse.ny_date((fill or {}).get("filled_at")) or _iso_day(row_day))
        e["rule"], e["rule_label"] = rule_of(cid, e["short"])
        e["outage"] = (cid in outage_ids) if fill is not None else _is_outage(e["opened"], e["ended"])
        return finish(e, st, price, why, named, None)

    def gone(r: dict) -> dict:
        st = r.get("state") if isinstance(r.get("state"), dict) else {}
        e = entry(st, st.get("short"), st.get("long"), r.get("underlying"))
        end = _gone_end(r, e["short"], e["long"], e["width"])
        expiry, day = e["expiry"], _iso_day(r.get("day"))
        passed = bool(expiry and (r.get("past_expiry") or (day and expiry <= day)))
        e.update(how=end["how"], how_text=end["text"], row="spread.gone", closing_order=None, closing_sent=sent_for(e["short"]),
                 ended=end["day"] or (expiry if passed else day), rule="none", rule_label="none: no closing order of ours ended it")
        e["outage"] = _is_outage(e["opened"], e["ended"])
        return finish(e, st, end["debit"], end["why"], r.get("opening_order"), r.get("activities"))

    out: dict = {}

    def keep(e: dict) -> None:
        key = (e["short"], e["opened"]) if e["short"] else ("?", len(out))
        old = out.get(key)
        # one spread, one row: the first row stands unless a later one is the first the records can price. A spread our
        # own order closed is never re-read as gone.
        if old is None or (e["priced"] and not old["priced"] and (old["how"] != BY_OUR_ORDER or e["how"] == BY_OUR_ORDER)):
            out[key] = e

    named = set()
    for r in rows:
        if r.get("kind") == "spread.closed":
            cid = str(r.get("closing_order") or "")
            named.add(cid)
            st = {**state_for(cid), **(r.get("state") if isinstance(r.get("state"), dict) else {})}
            keep(by_our_order(st, cid, "spread.closed", r.get("underlying"), r.get("opening_order"), r.get("day")))
    for cid in sorted(c for c in fills if close_marker in c and c not in named):
        keep(by_our_order(state_for(cid), cid, "order.fill", None, None, None))
    for r in rows:
        if r.get("kind") == "spread.gone":
            keep(gone(r))
    return sorted(out.values(), key=lambda e: (e["ended"] or "9999", e["opened"] or "", str(e["short"])))


def ended_read(ended: list[dict]) -> dict:
    """The read over a sleeve's ended spreads (``ended_spreads``), pooled and split by the closing rule that priced each
    end. ``counted`` leaves out the outage trips (ledger seq 6985), which ``outage`` reports apart; ``all`` is every
    ended spread. ``beyond_max`` names every ended spread that lost more than its declared maximum, outage trip or not,
    and ``not_judged`` the ones that leg cannot be judged on (booked at the maximum loss, or with no figure)."""
    def part(rows: list) -> dict:
        booked = [e["pnl_usd"] for e in rows if e["pnl_usd"] is not None]
        return {"n": len(rows), "pnl_usd": round(sum(booked), 2) if booked else None,
                "mean_usd": round(sum(booked) / len(booked), 2) if booked else None,
                "at_max_loss": sum(1 for e in rows if e["at_max_loss"]), "no_figure": sum(1 for e in rows if e["pnl_usd"] is None),
                "beyond_max": sum(1 for e in rows if e["beyond_max"])}
    counted = [e for e in ended if not e["outage"]]
    by_how: dict = {}
    for e in ended:
        by_how[e["how"]] = by_how.get(e["how"], 0) + 1
    return {"counted": part(counted), "by_rule": {g: part([e for e in counted if e["rule"] == g]) for g in SPREAD_RULE_GROUPS},
            "outage": part([e for e in ended if e["outage"]]), "all": part(ended),
            "all_by_rule": {g: part([e for e in ended if e["rule"] == g]) for g in SPREAD_RULE_GROUPS}, "by_how": by_how,
            "beyond_max": [f"{e['label']}: {e['pnl_usd']:+.2f} USD against {e['max_loss_usd']:.2f}" for e in ended if e["beyond_max"]],
            "not_judged": [e["label"] for e in ended if e["beyond_max"] is None]}


def ended_words(read: dict) -> str:
    """The ended spreads as the tail of a status line (``read`` from ``ended_read``); empty when none has ended."""
    a, c, o = read["all"], read["counted"], read["outage"]
    if not a["n"]:
        return ""
    out = (f"; {a['n']} spread(s) ended ({', '.join(f'{n} {how}' for how, n in read['by_how'].items())}): {c['n']} counted"
           + (f" at {c['pnl_usd']:+.2f} USD" if c["pnl_usd"] is not None else ""))
    if o["n"]:
        out += f", {o['n']} outage trip(s) reported apart" + (f" at {o['pnl_usd']:+.2f} USD" if o["pnl_usd"] is not None else "")
    if a["at_max_loss"]:
        out += (f"; {a['at_max_loss']} booked at the maximum loss because the broker's records do not price the end "
                "(the beyond-maximum leg is not judged on them)")
    if a["no_figure"]:
        out += f"; {a['no_figure']} with no figure (the journal does not name both legs)"
    if read["beyond_max"]:
        out += f"; {len(read['beyond_max'])} lost more than the declared maximum loss ({'; '.join(read['beyond_max'][:3])})"
    return out


def close_missed(journal: list[dict], ended: list[dict]) -> dict:
    """The 'spread.close_missed' rows of a journal: a closing order that was due and ended unfilled while its spread was
    still held (the reconcile writes one row per closing id). ``rows`` is one entry per closing id, oldest first.
    ``open`` is the newest entry of each spread that no later row records as ended: an exit that was due is still
    open, and that is the warning. A field a row does not carry is None; the row is listed all the same."""
    seen, rows = set(), []
    for r in journal:
        if not isinstance(r, dict) or r.get("kind") != "spread.close_missed" or r.get("dry_run"):
            continue
        cid = str(r.get("closing_id") or "")
        if cid and cid in seen:
            continue
        seen.add(cid)
        rows.append({"day": _iso_day(r.get("day")) or _iso_day(cid[-10:]), "label": _spread_label(r.get("short"), r.get("long")),
                     "underlying": r.get("underlying") or (_occ(r.get("short")) or {}).get("root"), "short": r.get("short"),
                     "long": r.get("long"), "expiry": r.get("expiry"), "days_to_expiry": r.get("days_to_expiry"),
                     "closing_id": cid or None, "last_limit": r.get("last_limit"), "reason": r.get("reason"),
                     # the rule that priced the order that missed, as the row labels it (None on a row without the label)
                     "rule": closing_rule_group(r.get("closing_price_rule")) if r.get("closing_price_rule") else None,
                     "rule_label": r.get("closing_price_rule")})
    newest, over = {}, {}
    for x in rows:
        newest[x["short"] or x["closing_id"] or len(newest)] = x
    for e in ended:
        if e["short"]:
            over[e["short"]] = max(over.get(e["short"], ""), e["ended"] or "9999")
    still = [x for x in newest.values() if not (x["short"] in over and (x["day"] or "") <= over[x["short"]])]
    return {"n": len(rows), "rows": rows, "open": still}


def missed_words(m: dict) -> str:
    """Missed closes as the tail of a status line (``m`` from ``close_missed``): a warning while a due close is open."""
    if not m["n"]:
        return ""

    def one(x: dict) -> str:
        # The days left are the row's, counted on the day it was written: the line names that day and the expiry, so
        # it reads true whenever it is read.
        limit = _num(x["last_limit"])
        left = (f"{x['days_to_expiry']} day(s) left on {x['day'] or 'the day of the row'}" if x["days_to_expiry"] is not None
                else "days left not on the row")
        return (f"{x['label']} expiring {_iso_day(x['expiry']) or '?'}: {left}, last limit "
                + (f"{limit:.2f}" if limit is not None else "not on the row"))
    if m["open"]:
        return (f"; WARNING: {len(m['open'])} spread(s) with a due close still open ({'; '.join(one(x) for x in m['open'][:3])}); "
                f"{m['n']} closing order(s) missed in all (spread.close_missed rows)")
    return f"; {m['n']} closing order(s) that were due went unfilled (spread.close_missed rows); each such spread has since ended"


def spread_progress(journal: list[dict]) -> dict:
    opened = [r for r in journal if r.get("kind") == "order.sent" and str((r.get("order") or {}).get("client_order_id", "")).startswith("m-xsp-open")]
    closed = [r for r in journal if r.get("kind") == "order.sent" and str((r.get("order") or {}).get("client_order_id", "")).startswith("m-xsp-close")]
    plans = [r for r in journal if r.get("kind") == "spread.plan"]
    last = plans[-1]["reason"] if plans else None
    # distinct orders, not rows: the early reconcile journaled some outcomes more than once
    expired = len({str(r.get("client_order_id")) for r in journal if r.get("kind") == "order.fill"
                   and str(r.get("client_order_id", "")).startswith("m-xsp-open") and r.get("status") == "expired"})
    filled = len({str(r.get("client_order_id")) for r in journal if r.get("kind") == "order.fill"
                  and str(r.get("client_order_id", "")).startswith("m-xsp-open") and r.get("status") == "filled"})
    # A cycle is a spread that has ENDED, however it ended (ledger seq 7839), outage trips apart. Until 2026-12-22 it
    # was a closing order of ours that FILLED, so a spread that expired or was assigned was no cycle and had no P&L;
    # until 2026-12-10 it was a closing order SENT, which counted one spread once per session it stayed held.
    _, outage = spread_closes(journal, "m-xsp-close-")
    ended = ended_spreads(journal, "m-xsp-open", "m-xsp-close-")
    read = ended_read(ended)
    return {"n_now": read["counted"]["n"], "opened": len(opened), "filled": filled, "expired": expired, "last_plan": last,
            "closing_sent": len(closed),
            "outage_closed": outage,                         # our closing orders that filled late after the outage (seq 6985)
            "ended": ended, "read": read,                    # every ended spread with how it ended, and the read over them
            "close_missed": close_missed(journal, ended),    # closing orders that were due and ended unfilled
            # a run that found option positions on XSP with no state naming them and planned nothing (a person settles it)
            "orphan": sum(1 for r in journal if r.get("kind") == "spread.orphan"),
            # 'spread.gone' rows: a spread that left the account with no closing order of ours (expired, assigned or
            # closed by the broker). Each is in ``ended`` with the figures its row's activities give
            "gone": sum(1 for r in journal if r.get("kind") == "spread.gone"),
            "phase_missed": sum(1 for r in journal if r.get("kind") == "phase.missed" and r.get("phase") == "options"),
            "phase_failed": sum(1 for r in journal if r.get("kind") == "phase.failed" and r.get("phase") == "options")}


def ibs_two_session_shadow(journal: list[dict], sym: str = "SPYM") -> dict:
    """T-959, record only. For each close decision on or after IBS2_SHADOW_FROM whose ibs reason says hold: the official
    close that day to the official close one and two sessions later, each minus IBS2_COST_BP. Sessions are the days that
    carry an official print for ``sym``; a signal whose end print is not in the journal yet is pending, and one whose
    own print is missing is excluded and counted. Nothing is filled in from another source."""
    closes = {}
    for r in journal:
        if r.get("kind") == "print.official" and r.get("symbol") == sym and r.get("close") and not r.get("dry_run"):
            closes[str(r.get("day"))] = float(r["close"])
    days = sorted(closes)
    sig = sorted({str(r.get("day")) for r in journal if r.get("kind") == "close.decision" and not r.get("dry_run")
                  and str(r.get("day")) >= IBS2_SHADOW_FROM and "hold" in str((r.get("reasons") or {}).get("ibs", ""))})
    rows, pending, no_print = [], 0, 0
    for d in sig:
        if d not in closes:
            no_print += 1 if days and d < days[-1] else 0
            pending += 0 if days and d < days[-1] else 1
            continue
        i = days.index(d)
        if i + 2 >= len(days):
            pending += 1
            continue
        one = (closes[days[i + 1]] / closes[d] - 1) * 1e4 - IBS2_COST_BP
        two = (closes[days[i + 2]] / closes[d] - 1) * 1e4 - IBS2_COST_BP
        rows.append({"day": d, "one_bp": round(one, 2), "two_bp": round(two, 2), "overlaps_prior": bool(rows) and days.index(rows[-1]["day"]) + 2 > i})
    n = len(rows)
    out = {"from": IBS2_SHADOW_FROM, "signals": len(sig), "n_now": n, "pending": pending, "no_print": no_print, "rows": rows,
           "mean_two_bp": None, "mean_one_bp": None, "mean_diff_bp": None, "t_two": None}
    if n:
        two = [r["two_bp"] for r in rows]; one = [r["one_bp"] for r in rows]
        out["mean_two_bp"] = round(sum(two) / n, 2); out["mean_one_bp"] = round(sum(one) / n, 2)
        out["mean_diff_bp"] = round(out["mean_two_bp"] - out["mean_one_bp"], 2)
        if n > 1:
            m = sum(two) / n; sd = (sum((x - m) ** 2 for x in two) / (n - 1)) ** 0.5
            out["t_two"] = round(m / (sd / n ** 0.5), 2) if sd else None
    return out


def _bid_side(wide: list) -> dict:
    rows = [r for r in wide if r.get("kind") == "spread.plan" and r.get("plan") and r.get("credit_bid_side") is not None and not r.get("dry_run")]
    mids = [float(r["plan"]["credit_mid"]) for r in rows]
    bids = [float(r["credit_bid_side"]) for r in rows]
    return {"plans_with_quotes": len(rows),
            "mean_credit_mid": round(sum(mids) / len(mids), 3) if rows else None,
            "mean_credit_bid_side": round(sum(bids) / len(bids), 3) if rows else None,
            "bid_side_share_of_mid": round(sum(bids) / sum(mids), 3) if rows and sum(mids) > 0 else None,
            "plans_no_credit_at_bid": sum(1 for b in bids if b <= 0)}


IBS3_ENTRY, IBS3_EXIT, IBS3_MAX = 0.30, 0.5, 5        # T-963: the child's confirmed variant, not tuned here


def ibs_conditional_exit_shadow(journal: list[dict], sym: str = "SPYM") -> dict:
    """T-963, record only. Entry: a close decision on or after IBS2_SHADOW_FROM whose 15:45 snapshot IBS is below
    IBS3_ENTRY, while no shadow hold is open. Exit: the first later session whose snapshot IBS is above IBS3_EXIT, or the
    IBS3_MAX-th session. Prices are the journal's official closes; sessions are the days carrying one.

    The down-day column (T-984, allowed beside the shadow by ledger seq 7763): each scored entry carries ``down_day``,
    whether its entry day's official close is below the previous NYSE session's official close, and ``down_day`` in
    the result gives the mean of the down-day entries beside the others. It filters nothing: the shadow's own count,
    mean and t are over every entry, as registered. T-984 split on the dividend-adjusted return; the journal holds raw
    closes, so on an ex-dividend day the sign can differ. An entry whose previous session has no print in the journal
    is in neither group and is counted (``no_previous_close``)."""
    from mandel.live.sleeves import ibs as _ibs
    closes, snap = {}, {}
    for r in journal:
        if r.get("dry_run"):
            continue
        if r.get("kind") == "print.official" and r.get("symbol") == sym and r.get("close"):
            closes[str(r.get("day"))] = float(r["close"])
        if r.get("kind") == "close.decision":
            b = r.get("snapshot_splg") or {}
            snap[str(r.get("day"))] = _ibs(b.get("high"), b.get("low"), b.get("last"))
    days = sorted(closes)

    def down(d: str) -> Optional[bool]:
        try:
            prev = date.fromisoformat(d) - timedelta(days=1)
            while not nyse.is_session(prev):
                prev -= timedelta(days=1)
        except (ValueError, LookupError):
            return None
        before = closes.get(prev.isoformat())
        return None if before is None else closes[d] < before
    rows, pending, no_print, i = [], 0, 0, 0
    entries = sorted(d for d, x in snap.items() if d >= IBS2_SHADOW_FROM and x is not None and x < IBS3_ENTRY)
    busy_until = ""
    for d in entries:
        if d <= busy_until:
            continue                                     # inside an open shadow hold
        if d not in closes:
            if days and d < days[-1]:
                no_print += 1
            else:
                pending += 1
            continue
        i = days.index(d)
        exit_i = None
        for k in range(1, IBS3_MAX + 1):
            if i + k >= len(days):
                break
            x = snap.get(days[i + k])
            if (x is not None and x > IBS3_EXIT) or k == IBS3_MAX:
                exit_i = i + k
                break
        if exit_i is None:
            pending += 1
            busy_until = "9999"
            continue
        busy_until = days[exit_i]
        rows.append({"day": d, "exit": days[exit_i], "sessions": exit_i - i,
                     "bp": round((closes[days[exit_i]] / closes[d] - 1) * 1e4 - IBS2_COST_BP, 2),
                     "one_bp": round((closes[days[i + 1]] / closes[d] - 1) * 1e4 - IBS2_COST_BP, 2), "down_day": down(d)})
    n = len(rows)

    def side(flag: bool) -> dict:
        x = [r for r in rows if r["down_day"] is flag]
        return {"n": len(x), "mean_bp": round(sum(r["bp"] for r in x) / len(x), 2) if x else None,
                "mean_one_bp": round(sum(r["one_bp"] for r in x) / len(x), 2) if x else None}
    dn, up = side(True), side(False)
    out = {"from": IBS2_SHADOW_FROM, "entries": len(entries), "n_now": n, "pending": pending, "no_print": no_print, "rows": rows,
           "mean_bp": None, "mean_one_bp": None, "mean_diff_bp": None, "mean_sessions": None, "t": None,
           # T-984's split beside the unfiltered shadow: record only, and never part of T-963's read
           "down_day": {"rule": "the entry day's official close is below the previous session's official close (raw closes)",
                        "down": dn, "non_down": up, "no_previous_close": sum(1 for r in rows if r["down_day"] is None),
                        "diff_bp": round(dn["mean_bp"] - up["mean_bp"], 2) if dn["n"] and up["n"] else None}}
    if n:
        x = [r["bp"] for r in rows]
        out["mean_bp"] = round(sum(x) / n, 2); out["mean_one_bp"] = round(sum(r["one_bp"] for r in rows) / n, 2)
        out["mean_diff_bp"] = round(out["mean_bp"] - out["mean_one_bp"], 2); out["mean_sessions"] = round(sum(r["sessions"] for r in rows) / n, 2)
        if n > 1:
            m = sum(x) / n; sd = (sum((v - m) ** 2 for v in x) / (n - 1)) ** 0.5
            out["t"] = round(m / (sd / n ** 0.5), 2) if sd else None
    return out


def linode_progress(base: Path = LINODE_CAPTURE) -> dict:
    """The capture box's own records: shadow lines per test, the wide sleeve's decisions and fills, chain capture days."""
    shadow = _jsonl(base / "shadow.jsonl")
    wide = _jsonl(base / "wide-journal.jsonl")
    out = {}
    for tid in ("T-565", "T-566", "T-573"):
        days = sorted({r.get("day") for r in shadow if r.get(tid)})
        out[tid] = {"n_now": len(days), "first": days[0] if days else None, "last": days[-1] if days else None}
    dec = [r for r in wide if r.get("kind") == "close.decision"]
    for tid, flag in (("T-567", "pre_holiday_next"), ("T-576", "month_end_next")):
        out[tid] = {"days": len({r.get("day") for r in dec}), "n_now": sum(1 for r in dec if r.get(flag)),
                    "last": dec[-1].get("day") if dec else None}
    # Shadow column for T-859 (decision recorded 2026-12-21, from 2026-12-31 on): T-576's signal days again with the
    # quarter-end month ends (Mar, Jun, Sep, Dec) removed. It only removes holds; T-576's own count and read are
    # untouched. Days before 2026-12-31 are not counted: the column is forward only.
    qe = [str(r.get("day")) for r in dec if r.get("month_end_next") and str(r.get("day")) >= QE_SHADOW_FROM]
    out["T-576"]["shadow_from"] = QE_SHADOW_FROM
    out["T-576"]["shadow_signal_days"] = len(qe)
    out["T-576"]["shadow_kept_ex_quarter_end"] = sum(1 for d in qe if int(d[5:7]) not in (3, 6, 9, 12))
    fills = [r for r in wide if r.get("kind") == "order.fill" and "-open-" in str(r.get("client_order_id", ""))]
    _, outage = spread_closes(wide, "-close-")
    # A closed spread is one that has ENDED, however it ended (ledger seq 7839), outage trips apart: until 2026-12-22
    # only the spreads one of our own closing orders closed were counted, and none of the three that had ended was one.
    ended = ended_spreads(wide, "-open-", "-close-")
    read = ended_read(ended)
    # Distinct order ids: the early reconcile journaled some fills up to three times (5 filled and 18 expired rows for
    # 3 and 14 orders on 2026-11-16).
    out["T-568"] = {"filled": len({str(r.get("client_order_id")) for r in fills if r.get("status") == "filled"}),
                    "expired": len({str(r.get("client_order_id")) for r in fills if r.get("status") == "expired"}),
                    # 'spread.gone' rows; each is in ``ended`` with the figures its row's activities give
                    "gone": sum(1 for r in wide if r.get("kind") == "spread.gone"),
                    "ended": ended, "read": read,            # every ended spread with how it ended, and the read over them
                    "close_missed": close_missed(wide, ended),   # closing orders that were due and ended unfilled
                    # Bid-side columns (wide.quoted_sides, from the pin that carries them): opening plans priced at the
                    # short bid minus the long ask, and how much of the mid credit the quoted width takes. Record only.
                    **_bid_side(wide),
                    "outage_closed": outage,                 # closed late after the outage: reported apart (seq 6985)
                    # spreads the account held with no state naming them: brought back from the journal, or left alone
                    "restored": sum(1 for r in wide if r.get("kind") == "spread.restored"),
                    "orphan_days": len({(r.get("underlying"), r.get("day")) for r in wide if r.get("kind") == "spread.orphan"}),
                    # runs that could not tell what became of a spread in state (the broker could not be asked, or its
                    # answer contradicts the journal): the state file stayed and nothing was planned for that underlying
                    "unknown": sum(1 for r in wide if r.get("kind") == "spread.unknown"),
                    # an order phase that died before it finished (wide.main journals one row; the paper runner has
                    # done so since October): the day is not simply absent from the journal
                    "phase_failed": sum(1 for r in wide if r.get("kind") == "phase.failed"),
                    # exits that were due and sent no order: a leg had no quote, or the legs were listed past expiry
                    "no_order": sum(1 for r in wide if r.get("kind") == "spread.check" and r.get("no_order")),
                    "n_now": read["counted"]["n"]}
    try:
        fam = json.loads((base / "status.json").read_text()).get("families", {})
    except (OSError, ValueError):
        fam = {}
    out["chains"] = {s: fam.get(f"options-chain-{s}") for s in ("SPX", "VIX")}
    return out


def _jsonl(p: Path) -> list[dict]:
    try:
        return [json.loads(line) for line in p.read_text().splitlines() if line.strip()]
    except OSError:
        return []


def account_check(paper: list[dict], wide: list[dict]) -> dict:
    """Holdings of the paper account that no journal row explains, by symbol and side only.

    The paper runner journals what the whole account holds before each morning's orders ('open.decision', ``held``).
    The paper runner and the widened sleeve both trade that one account, so the two journals together are Mandel's
    record of it. For each snapshot, the fills the journals hold up to that moment are netted per symbol (a two-leg
    option order through the legs of its 'order.sent' row) and a holding is listed when
      * no journal fill stands behind it, or the fills net to nothing;
      * the journals' fills are on the other side;
      * it is larger than the journals' fills explain.
    Fewer than the journals say is not a holding: that is a lot that left the account, which ``_fifo`` retires. A fill
    within RETIRE_MARGIN_S of the snapshot counts either way, so a fill the positions answer may or may not have held
    yet is never a finding.

    Why this exists: on 2026-12-21 the account showed a short position in a symbol no Mandel program trades (another
    program shares the account), and the paper bar's account check for that session did not mention it.

    Returns ``rows`` (one per session and holding: {day, symbol, side, why}), ``latest`` (the rows of the newest
    session read) and ``holdings`` (one line per holding with the first and last session it was seen on). No quantity
    and no account value is returned; the journal rows hold those."""
    rows = [r for r in list(paper) + list(wide) if isinstance(r, dict) and not r.get("dry_run")]
    legs, fills = {}, {}
    for r in rows:
        o = r.get("order")
        if r.get("kind") == "order.sent" and isinstance(o, dict) and isinstance(o.get("legs"), list):
            legs[str(o.get("client_order_id"))] = o["legs"]
        elif r.get("kind") == "order.fill" and r.get("client_order_id") and (_num(r.get("filled_qty")) or 0.0) > 0:
            fills[str(r["client_order_id"])] = r                                # one fill per order, however often journaled
    moves = []                                                                   # (when, symbol, signed quantity)
    for cid, f in fills.items():
        at, qty = nyse.instant(f.get("filled_at")) or nyse.instant(f.get("ts")), _num(f.get("filled_qty"))
        if f.get("symbol"):
            sign = {"buy": 1, "sell": -1, "sell_short": -1}.get(str(f.get("side") or "").lower())
            if sign:
                moves.append((at, str(f["symbol"]), sign * qty))
            continue
        for leg in legs.get(cid, []):
            if isinstance(leg, dict) and leg.get("symbol") and leg.get("side") in ("buy", "sell"):
                moves.append((at, str(leg["symbol"]), (1 if leg["side"] == "buy" else -1) * qty * (_num(leg.get("ratio_qty")) or 1.0)))
    snaps, unread = [], 0
    for r in paper:
        if not isinstance(r, dict) or r.get("kind") != "open.decision" or r.get("dry_run") or r.get("live"):
            continue                       # a close decision lists the sleeve's own symbols only, and a live row another account
        t = nyse.instant(r.get("ts"))
        if t is None or not isinstance(r.get("held"), dict):
            unread += 1
            continue
        snaps.append((t, str(r.get("day") or t.date().isoformat()), r["held"]))
    snaps.sort(key=lambda s: s[0])
    margin, out, seen = timedelta(seconds=RETIRE_MARGIN_S), [], set()
    for t, day, held in snaps:
        before, around, traded = {}, {}, set()
        for at, sym, q in moves:
            if at is None or at <= t + margin:
                around[sym] = around.get(sym, 0.0) + q
            if at is None or at <= t - margin:
                before[sym] = before.get(sym, 0.0) + q
                traded.add(sym)
        for sym in sorted(held, key=str):
            h, net = _num(held[sym]), before.get(sym, 0.0)
            if h is None:
                side, why = "?", "the snapshot's quantity cannot be read"
            elif abs(h) < 1e-9 or abs(h - net) < 1e-9 or abs(h - around.get(sym, 0.0)) < 1e-9:
                continue
            elif abs(net) < 1e-9:
                side, why = ("long" if h > 0 else "short"), ("the journals' fills for this symbol net to nothing" if sym in traded
                                                           else "no journal fill for this symbol")
            elif (net > 0) != (h > 0):
                side, why = ("long" if h > 0 else "short"), "the journals' fills are on the other side"
            elif abs(h) > abs(net):
                side, why = ("long" if h > 0 else "short"), "more than the journals' fills explain"
            else:
                continue                   # fewer than the journals say: a lot that left the account, not a holding
            if (day, sym, side) not in seen:
                seen.add((day, sym, side))
                out.append({"day": day, "symbol": str(sym), "side": side, "why": why})
    days = sorted({day for _, day, _ in snaps})
    holdings: dict = {}
    for x in out:
        h = holdings.setdefault((x["symbol"], x["side"]), {"symbol": x["symbol"], "side": x["side"], "first_seen": x["day"], "sessions": 0})
        h.update(why=x["why"], last_seen=x["day"], sessions=h["sessions"] + 1)
    return {"sessions_checked": len(days), "first": days[0] if days else None, "last": days[-1] if days else None,
            "snapshots_unread": unread, "journals": {"paper": len(paper), "wide": len(wide)},
            "rows": out, "latest": [x for x in out if days and x["day"] == days[-1]], "holdings": list(holdings.values())}


def account_words(check: dict) -> str:
    """The account check as one line for the terminal: symbols and sides, never a quantity or an account value."""
    if not check["sessions_checked"]:
        return "account check: no snapshot of the paper account in the journal"
    now = {(x["symbol"], x["side"]) for x in check["latest"]}
    line = f"account check: {check['sessions_checked']} session(s) read, the newest {check['last']}; "
    line += (f"{len(now)} holding(s) there that no journal row explains: " + ", ".join(f"{x['symbol']} {x['side']}" for x in check["latest"])
             if now else "no holding there without a journal row behind it")
    past = [h for h in check["holdings"] if (h["symbol"], h["side"]) not in now]
    if past:
        line += "; earlier: " + ", ".join(f"{h['symbol']} {h['side']} ({h['first_seen']} to {h['last_seen']})" for h in past)
    return line


def archive_progress(bundles: dict, today: date) -> dict:
    spx = sorted(k for k in bundles if k.startswith("options-chain-SPX-"))
    vix = sorted(k for k in bundles if k.startswith("options-chain-VIX-"))
    since = date.fromisoformat(REGISTERED["T-543"])
    events = set()
    for r in _rows_of(bundles, "fomc-meetings"):
        d = (r.get("value") or {}).get("decision_day")
        if d and since < date.fromisoformat(d) <= today:
            events.add(d)
    for r in _rows_of(bundles, "macro-release-cpi"):
        d = (r.get("value") or {}).get("day")
        if d and since < date.fromisoformat(d) <= today:
            events.add(d)
    upcoming = sorted(((r.get("value") or {}).get("decision_day") for r in _rows_of(bundles, "fomc-meetings")
                       if ((r.get("value") or {}).get("decision_day") or "") > today.isoformat()))
    return {"T-542": {"n_now": len(spx), "last": spx[-1][-10:] if spx else None},
            "T-541": {"n_now": 0, "captures": len(vix), "last": vix[-1][-10:] if vix else None},
            "T-543": {"n_now": len(events), "next_fomc": upcoming[0] if upcoming else None}}


def _days_since(d: Optional[str], today: date) -> Optional[int]:
    return (today - date.fromisoformat(d)).days if d else None


def trouble(p: dict, orders: bool = True) -> str:
    """What went wrong, as the tail of a status line: empty when nothing did. Unfilled orders count against T-744's
    criterion (b). The rest is what the fill share cannot see, because no order exists: a session without a close
    decision and a missed phase are closes (or opens) on which nothing was placed; a failed or skipped run is one
    attempt that placed nothing (the timers fire each phase more than once inside its window, so the session may still
    have been served by the retry). A fill without a print is a hole in criterion (a); an outage trip is P&L booked
    apart. ``orders=False`` leaves the order counts out (the paper venue runs no auction)."""
    out = []
    if orders and p.get("unfilled"):
        out.append(f"{p['unfilled']} auction order(s) unfilled ({p['expired']} after acceptance, "
                   f"{p['rejected_auction']} rejected at submission)")
    if p.get("sessions_undecided"):
        out.append(f"{p['sessions_undecided']} session(s) without a close decision")
    if p.get("phase_missed"):
        out.append(f"{p['phase_missed']} phase(s) missed")
    if p.get("phase_failed"):
        out.append(f"{p['phase_failed']} run(s) failed")
    if orders and p.get("live_skipped"):
        out.append(f"{p['live_skipped']} run(s) skipped (clock, open order or oversized position)")
    if orders and p.get("fills_without_print"):
        out.append(f"{p['fills_without_print']} fill(s) without an official print")
    if p.get("outage_trips"):
        out.append(f"{p['outage_trips']} outage trip(s) booked apart ({p['outage_pnl_usd']:+.2f} USD, not in the P&L)")
    if p.get("lots_retired"):
        out.append(f"{p['lots_retired']} lot(s) left the account without a sleeve order (no price, in no P&L)")
    return "; " + ", ".join(out) if out else ""


WIDE_LIVE_SYMS = ("IEF", "IWM")     # T-931: the opt-in live extension (runner.WIDE_SYMS); scored apart from T-744


def _row_symbol(r: dict) -> Optional[str]:
    o = r.get("order")
    return str((o.get("symbol") if isinstance(o, dict) else None) or r.get("symbol") or "") or None


def split_wide(journal: list[dict]) -> tuple:
    """(T-744's rows, T-931's rows) of the live journal. Order, fill and print rows go to the side their symbol belongs
    to; every other row (decisions, arming, halts, phase records) goes to both. T-744 was registered on QQQM and SPYM,
    so IEF and IWM fills must not move its fill gap or fill share. The halt is on the account and stays pooled
    (runner.realised_loss reads the whole journal)."""
    base, wide = [], []
    for r in journal:
        sym = _row_symbol(r) if str(r.get("kind", "")).startswith(("order.", "print.")) else None
        if sym is None:
            base.append(r); wide.append(r)
        else:
            (wide if sym in WIDE_LIVE_SYMS else base).append(r)
    return base, wide


GLD_NIGHT_SYMS = ("GLD",)           # T-957: the opt-in paper GLD night (runner.GLD_NIGHT_SYM); scored apart from T-559


def split_syms(journal: list[dict], syms: tuple) -> tuple:
    """(rows without ``syms``, rows of ``syms``): order, fill and print rows go to the side their symbol belongs to,
    every other row to both. T-559 was registered on QQQM and SPYM, so GLD fills must not move its counts."""
    base, other = [], []
    for r in journal:
        sym = _row_symbol(r) if str(r.get("kind", "")).startswith(("order.", "print.")) else None
        if sym is None:
            base.append(r); other.append(r)
        else:
            (other if sym in syms else base).append(r)
    return base, other


def live_progress(journal: list[dict], today: Optional[date] = None) -> dict:
    """T-744 from the live journal: the calendar accounting plus the arming and halt records. ``unfilled`` (orders that
    ended canceled, expired or rejected after Alpaca accepted them, plus orders rejected at submission), the sessions
    nobody decided and the missed and failed phases come with it, and ``trouble`` says them in words."""
    cal = calendar_progress(journal, today)
    armed = [r for r in journal if r.get("kind") == "live.armed"]
    not_armed = [r for r in journal if r.get("kind") == "live.not_armed"]
    cal.update(armed_rows=len(armed) + len(not_armed), switch_on=any(r.get("switch") for r in armed),
               first_armed=min((str(r.get("ts"))[:10] for r in armed if r.get("switch")), default=None),
               halted=any(r.get("kind") == "live.halted" for r in journal),
               skipped=cal["live_skipped"], trouble=trouble(cal).lstrip("; "),
               blocked=any(r.get("kind") == "live.blocked" for r in journal),
               fill_days=len({str(r.get("filled_at"))[:10] for r in journal if r.get("kind") == "order.fill"
                              and r.get("status") == "filled" and r.get("filled_avg_price")}))
    return cal


def _spread_fields(p: dict) -> dict:
    """What a spread test's row carries from its progress (``spread_progress``, or the T-568 part of
    ``linode_progress``): every ended spread with how it ended, the read over them, the outage trips apart, and the two
    things a reader must not miss, a loss beyond the declared maximum and a due close that went unfilled. The row's P&L
    is the counted spreads'. ``read_verdict`` is set, to 'fail', only when an ended spread lost more than its declared
    maximum: ledger seq 7839 judges that leg on every ended spread, and after one such loss the pass as registered
    cannot be reached. The registry's own status is not this file's to change."""
    read, missed = p["read"], p["close_missed"]
    out = {"pnl_usd": read["counted"]["pnl_usd"], "ended_spreads": p["ended"], "spread_read": read,
           "outage_trips": read["outage"]["n"], "outage_pnl_usd": read["outage"]["pnl_usd"],
           "beyond_max": len(read["beyond_max"]),
           # closing orders that were due and ended unfilled: how many in all, the rows, and how many spreads still
           # stand open after one (the warning in the status line)
           "close_missed": missed["n"], "close_missed_open": len(missed["open"]), "close_missed_rows": missed["rows"]}
    if read["beyond_max"]:
        out["read_verdict"] = "fail"
    return out


def build(today: date, journal_path: Path, out: Path = OUT, live_journal_path: Path = LIVE_JOURNAL) -> list[dict]:
    reg = _registry()
    paper = _journal(journal_path)
    journal, gld_journal = split_syms(paper, GLD_NIGHT_SYMS)
    gld = calendar_progress(gld_journal, today)
    live_base, live_wide = split_wide(_journal(live_journal_path))
    live, wide = live_progress(live_base, today), live_progress(live_wide, today)
    bundles = _bundles()
    arch = archive_progress(bundles, today)
    cal, spr = calendar_progress(journal, today), spread_progress(journal)
    box = linode_progress(LINODE_CAPTURE)                  # read at call time, so a test can point it at its own records
    acct = account_check(paper, _jsonl(LINODE_CAPTURE / "wide-journal.jsonl"))
    rows = []
    for tid, m in MANDEL_TESTS.items():
        t = reg.get(tid, {})
        row = {"id": tid, "owner": "Mandel", "strategy": m["strategy"], "venue": m["venue"], "mode": m["mode"],
               "registry_status": t.get("status"), "unit": m["unit"], "n_target": m["n_target"], "decision": m["decision"],
               "started": REGISTERED.get(tid), "read_date": None, "pnl_usd": None, "fills": None, "verified": "Mandel records",
               "source": "theory registry"}
        if tid == "T-559":
            blocked = cal["n_now"] and not cal["fills"] and (cal["rejected"] or cal["expired"])
            row.update(n_now=cal["n_now"] if cal["fills"] else 0, fills=cal["fills"], pnl_usd=cal["pnl_usd"], capital_usd=None,
                       outage_trips=cal["outage_trips"], outage_pnl_usd=cal["outage_pnl_usd"], sessions_undecided=cal["sessions_undecided"],
                       lots_retired=cal["lots_retired"],
                       # holdings in the newest snapshot of the paper account that no journal row explains (account_check;
                       # the list is in account_check.json). None when the journal holds no snapshot to read.
                       account_unexplained=len(acct["latest"]) if acct["sessions_checked"] else None,
                       phase_missed=cal["phase_missed"], phase_failed=cal["phase_failed"], fills_without_print=cal["fills_without_print"],
                       status=(f"waiting: {cal['n_now']} session(s) decided, {cal['rejected']} order(s) rejected and {cal['expired']} "
                               "expired, 0 filled (SPLG renamed SPYM; paper runs no auction)" if blocked else
                               "running" if cal["n_now"] else ("installed: first close orders at the next 3:44 pm ET close" if journal
                                                                else "waiting on the Linode install")) + trouble(cal, orders=False),
                       next_step=("re-pin the Linode paper checkout to the fixed commit (deploy/paper/install.sh with PIN)"
                                  if blocked and cal["old_code"] else "run deploy/paper/install.sh on the Linode"
                                  if not (cal["n_now"] or journal) else "reconcile fills daily"),
                       started=None if not cal["n_now"] else REGISTERED[tid], source="paper journal")
        elif tid == "T-963":
            sh = ibs_conditional_exit_shadow(journal)
            dd = sh["down_day"]

            def _side(p: dict) -> str:
                return f"{p['n']}" + (f" at {p['mean_bp']:+.1f} bp" if p["n"] else "")
            row.update(n_now=sh["n_now"], shadow=sh,
                       status=(f"recording: {sh['n_now']} entr{'y' if sh['n_now'] == 1 else 'ies'} scored, {sh['pending']} pending"
                               + (f"; {sh['mean_bp']:+.1f} bp a trade over {sh['mean_sessions']} sessions vs one-session {sh['mean_one_bp']:+.1f} bp" if sh["n_now"] else "")
                               # T-984's split, beside the unfiltered figure and never in its place (ledger seq 7763)
                               + (f"; down-day entries {_side(dd['down'])}, other entries {_side(dd['non_down'])}"
                                  + (f", {dd['no_previous_close']} with no previous close" if dd["no_previous_close"] else "")
                                  + " (T-984 column, record only)" if sh["n_now"] else "")),
                       next_step="none: scored from the paper journal on each refresh; formal read at 60 entries",
                       started=REGISTERED[tid], source="paper journal")
        elif tid == "T-959":
            sh = ibs_two_session_shadow(journal)
            row.update(n_now=sh["n_now"], shadow=sh,
                       status=(f"recording: {sh['n_now']} signal(s) scored, {sh['pending']} pending"
                               + (f", {sh['no_print']} without an official print (excluded)" if sh["no_print"] else "")
                               + (f"; two-session {sh['mean_two_bp']:+.1f} bp vs one-session {sh['mean_one_bp']:+.1f} bp net" if sh["n_now"] else "")),
                       next_step="none: scored from the paper journal on each refresh; formal read at 60 signals",
                       started=REGISTERED[tid], source="paper journal")
        elif tid == "T-958":
            pj = _jsonl(PAIRS_JOURNAL)
            done = {str(r.get("day")) for r in pj if r.get("kind") == "pairs.decision" and r.get("action") == "exit" and not r.get("dry_run")}
            marked = {str(r.get("day")) for r in pj if r.get("kind") == "pairs.mark1400"}
            # With no journal here the line used to say the arm waits on its own paper account and an installer. The
            # user reported both in place on 2026-12-22 (ledger seq 7784). Nothing the box has pushed confirms that
            # yet, and the line says so: the first orders are due at the close before the 2027-01-27 decision.
            row.update(n_now=len(done), marks_1400=len(marked), marks_failed=sum(1 for r in pj if r.get("kind") == "mark.failed"),
                       status=f"running: {len(done)} decision day(s) closed, {len(marked)} with a 14:00 ET mark (record only)" if pj else
                       "set up by the user's report (ledger seq 7784): no pairs journal has been pushed yet, so nothing here confirms it; "
                       "first orders at the close before the 2027-01-27 decision",
                       next_step="none: runs on its timers" if pj else "look for a push of branch pairs/journal before 2027-01-27",
                       started=REGISTERED[tid] if pj else None, source="pairs journal")
        elif tid == "T-957":
            on = bool(gld["fills"])
            row.update(n_now=len({fill_day(f) for f in _sleeve_fills(gld_journal) if f.get("side") == "sell"}) if on else 0,
                       fills=gld["fills"], pnl_usd=gld["pnl_usd"] if on else None,
                       fill_gap_bp_mean=gld["fill_gap_bp_mean"], fill_gap_bp_upper95=gld["fill_gap_bp_upper95"],
                       status=("running" + trouble(gld, orders=False)) if on else
                              "registered: waits on the paper box's new pin and the env line MANDEL_PAPER_GLD_NIGHT=1",
                       next_step="reconcile fills daily" if on else "user: re-run deploy/paper/install.sh with the new PIN, then add the env line",
                       started=REGISTERED[tid] if on else None, source="paper journal")
        elif tid == "T-560":
            row.update(n_now=spr["n_now"], status=(f"running: {spr['opened']} opening order(s), {spr['filled']} filled, "
                                                   f"{spr['expired']} expired at the mid" if spr["opened"] else
                                                   ("installed: waiting for a qualifying spread" if journal else "waiting on the Linode install"))
                       + ended_words(spr["read"]) + missed_words(spr["close_missed"])
                       + (f"; {spr['orphan']} run(s) found XSP option positions no state names and planned nothing (spread.orphan)"
                          if spr["orphan"] else "") + trouble(spr),
                       next_step=spr["last_plan"] or "first plan at 15:20 ET once installed",
                       started=None if not spr["opened"] else REGISTERED[tid], source="paper journal", **_spread_fields(spr))
        elif tid in ("T-541", "T-542"):
            sym = "SPX" if tid == "T-542" else "VIX"
            boxed = box["chains"].get(sym) or {}
            last = max(filter(None, (arch[tid].get("last"), boxed.get("latest"))), default=None)
            stale = _days_since(last, today)
            n = arch[tid]["n_now"] if tid == "T-542" else 0
            # Ledger seq 6994 (2026-12-14): Cboe's delayed-chain source is closed for good. T-542 is frozen at its capture
            # days with no verdict; T-541 closes with no reading. Nothing is restarted, so the row must not ask for it.
            row.update(n_now=n, status=(f"closed source: the Cboe delayed chains ended {last} (ledger seq 6994); "
                                        + ("frozen at its capture days, no verdict" if tid == "T-542" else "closed with no reading")
                                        if stale is None or stale > 3 else
                                        f"recording: chains captured through {last} ({boxed.get('count', 0)} on the box)"),
                       next_step=("none: the source is closed; a replacement feed is a new family under its own registration"
                                  if stale is None or stale > 3 else
                                  "none: the capture box records daily" if tid == "T-542" else
                                  "first settlements follow the November VIX expiry"),
                       source="capture box + archive captures")
        elif tid in ("T-565", "T-566", "T-573"):
            p = box[tid]
            installed = (out / "capture_status.json").exists()
            row.update(n_now=p["n_now"], status=(f"recording: {p['n_now']} shadow day(s), first {p['first']}" if p["n_now"] else
                                                 "installed: first record after tonight's run" if installed else
                                                 "waiting on the Linode capture install"),
                       next_step="none: runs on its timers" if installed else "run deploy/capture/install.sh on the Linode",
                       started=p["first"], source="capture box shadow.jsonl")
        elif tid in ("T-567", "T-576"):
            p = box[tid]
            shadow = (f"; quarter-end shadow (T-859) from {p['shadow_from']}: {p['shadow_kept_ex_quarter_end']} of "
                      f"{p['shadow_signal_days']} hold(s) kept" if tid == "T-576" and p.get("shadow_signal_days") else "")
            row.update(n_now=p["n_now"], status=(f"running: {p['days']} session(s) decided, {p['n_now']} signal day(s) so far" + shadow
                                                 if p["days"] else "installed: first record after tonight's run"),
                       next_step="none: runs on its timers", started=REGISTERED.get(tid) if p["days"] else None,
                       source="capture box wide-journal.jsonl")
        elif tid == "T-568":
            p = box[tid]
            # 'filled' counts opening orders ever filled, not spreads held now: printed as "open" it read 3 open with 2
            # held on 2026-12-15, and would have gone on reading 3 after both closed.
            row.update(n_now=p["n_now"], fills=p["filled"], status=(f"running: {p['filled']} opening order(s) filled, {p['expired']} "
                                                                    "expired at the mid" if (p["filled"] or p["expired"])
                                                                    else "installed: first record after tonight's run")
                       + ended_words(p["read"]) + missed_words(p["close_missed"])
                       + (f"; {p['unknown']} run(s) could not tell whether a spread in state is held (spread.unknown rows: the state "
                          "file stays, nothing is planned beside it)" if p["unknown"] else "")
                       + (f"; {p['restored']} spread(s) restored from the journal" if p["restored"] else "")
                       + (f"; {p['orphan_days']} underlying-day(s) with option positions no state names, nothing planned (spread.orphan)"
                          if p["orphan_days"] else "")
                       + (f"; {p['no_order']} exit(s) due with no order sent (a leg had no quote, or the legs were listed past expiry)"
                          if p.get("no_order") else "")
                       + (f"; {p['phase_failed']} order run(s) failed (phase.failed rows)" if p.get("phase_failed") else ""),
                       next_step="none: runs on its timers", started=REGISTERED.get(tid) if p["filled"] else None,
                       source="capture box wide-journal.jsonl", **_spread_fields(p))
        elif tid == "T-744":
            gap = live["cross_gap_bp_mean"]            # amended before any live order: the exchange's cross, not Yahoo's bar
            row.update(n_now=live["fill_days"], fills=live["fills"], pnl_usd=live["pnl_usd"], capital_usd=400,
                       fill_gap_bp_mean=gap, fill_gap_bp_upper95=live["cross_gap_bp_upper95"], fill_gap_n=live["cross_gap_n"], yahoo_gap_bp_mean=live["fill_gap_bp_mean"],
                       auction_fill_share=live["auction_fill_share"], unfilled=live["unfilled"], expired=live["expired"],
                       rejected_auction=live["rejected_auction"], sessions_undecided=live["sessions_undecided"],
                       phase_missed=live["phase_missed"], phase_failed=live["phase_failed"],
                       skipped=live["skipped"], print_official_missing=live["print_official_missing"],
                       fills_without_print=live["fills_without_print"], outage_trips=live["outage_trips"],
                       outage_pnl_usd=live["outage_pnl_usd"], lots_retired=live["lots_retired"], realised_pnl_usd=live["realised_pnl_usd"],
                       status=("BLOCKED: the live account refuses to trade" if live["blocked"] else
                               "HALTED: marked loss passed the cap; buys stopped, held shares sell by their rule; the user decides" if live["halted"] else
                               f"running: {live['fill_days']} session(s) with a fill, {live['fills']} auction fills"
                               + (f", mean gap {gap} bp" if gap is not None else "") if live["fills"] else
                               "armed: the switch is set, no fill yet" if live["switch_on"] else
                               "installed, not armed: timers run and place nothing" if live["armed_rows"] else
                               "waiting on the user: install deploy/live/install.sh, fund the live account, type the switch")
                       + ("; " + live["trouble"] if live["trouble"] else ""),
                       next_step=("remove the HALT file only after reading the journal" if live["halted"] else
                                  "reconcile fills daily; read at 60 sessions" if live["fills"] else
                                  "first auction orders at the next 15:40 ET close" if live["switch_on"] else
                                  "echo MANDEL_ALPACA_LIVE=I-UNDERSTAND | sudo tee -a /etc/mandel-live.env (the user's switch)"),
                       started=live["first_armed"], source="live journal (branch live/journal)")
        elif tid == "T-931":
            gap = wide["cross_gap_bp_mean"]
            on = any(r.get("wide") for r in live_wide if r.get("kind") == "live.armed")
            row.update(n_now=wide["fill_days"], fills=wide["fills"], pnl_usd=wide["pnl_usd"], capital_usd=None,
                       fill_gap_bp_mean=gap, fill_gap_bp_upper95=wide["cross_gap_bp_upper95"], fill_gap_n=wide["cross_gap_n"],
                       auction_fill_share=wide["auction_fill_share"], unfilled=wide["unfilled"],
                       realised_pnl_usd=wide["realised_pnl_usd"],
                       status=(f"running: {wide['fill_days']} session(s) with an IEF/IWM fill, {wide['fills']} auction fills"
                               + (f", mean gap {gap} bp" if gap is not None else "") if wide["fills"] else
                               "enabled: waiting for a month-end or pre-holiday night" if on else
                               "off: the user enables it with MANDEL_LIVE_WIDE=1 in /etc/mandel-live.env"),
                       next_step=("reconcile fills daily; read at 20 fills" if wide["fills"] else
                                  "none: the next qualifying close places the orders" if on else
                                  "the user's choice, after T-744 is running"),
                       started=min((str(r.get("ts"))[:10] for r in live_wide if r.get("kind") == "live.armed" and r.get("wide")),
                                   default=None),
                       source="live journal (branch live/journal), IEF and IWM rows")
        elif tid == "T-543":
            row.update(n_now=arch["T-543"]["n_now"], status="recording",
                       next_step=f"next FOMC {arch['T-543']['next_fomc']}", source="archive calendars")
        rows.append(row)
    child = json.loads(CHILD_TESTS.read_text())
    for t in child["tests"]:
        rows.append({**{k: t.get(k) for k in ("id", "owner", "strategy", "venue", "mode", "unit", "n_now", "n_target", "read_date",
                                              "pnl_usd", "status", "next_step", "decision", "started", "capital_usd")},
                     "registry_status": None, "fills": None,
                     "verified": f"child's own figures as of {child['as_of']}" + (f"; Mandel check {t['mandel_check']}" if t.get("mandel_check") else ""),
                     "source": t.get("source")})
    for r in rows:
        if r.get("n_now") is None and r.get("unit") == "days" and r.get("started"):
            r["n_now"] = _days_since(r["started"], today)          # a dated forward record counts elapsed days
        st = (r.get("status") or "").lower()
        r["state"] = ("stalled" if "stalled" in st else "waiting" if "waiting" in st else "proposed" if "proposed" in st else "running")
        r["group"] = {"live": "Live money", "paper": "Paper", "forward": "Forward record"}[r["mode"]]
        if "halted" in st:
            r["state"] = "halted"
        r["progress"] = round(min(1.0, r["n_now"] / r["n_target"]), 4) if r.get("n_now") is not None and r.get("n_target") else None
        r["days_to_read"] = (date.fromisoformat(r["read_date"]) - today).days if r.get("read_date") else None
        r["as_of"] = today.isoformat()
    return rows


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m mandel.live.tracker")
    p.add_argument("--journal", type=Path, default=Path(os.environ.get("MANDEL_PAPER_STATE") or (MANDEL_ROOT / "state" / "paper")) / "journal.jsonl")
    p.add_argument("--live-journal", type=Path, default=LIVE_JOURNAL)
    p.add_argument("--out", type=Path, default=OUT)
    p.add_argument("--today", type=date.fromisoformat, default=date.today())
    a = p.parse_args(argv)
    rows = build(a.today, a.journal, live_journal_path=a.live_journal)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "strategies.json").write_text(json.dumps(rows, indent=1))
    hist = a.out / "history.jsonl"
    old = [json.loads(x) for x in hist.read_text().splitlines()] if hist.exists() else []
    old = [h for h in old if h["day"] != a.today.isoformat()]
    old += [{"day": a.today.isoformat(), "id": r["id"], "owner": r["owner"], "n_now": r["n_now"], "progress": r["progress"],
             "pnl_usd": r["pnl_usd"]} for r in rows]
    hist.write_text("".join(json.dumps(h) + "\n" for h in old))
    (a.out / "history.json").write_text(json.dumps(old, indent=1))       # the same rows as one JSON array, for upload
    # The paper account against the two journals that trade it. Its own file, not a row among the tests: it is a
    # finding about the account, and the rows of strategies.json are graded as tests.
    check = account_check(_journal(a.journal), _jsonl(LINODE_CAPTURE / "wide-journal.jsonl"))
    (a.out / "account_check.json").write_text(json.dumps(
        {"as_of": a.today.isoformat(), "account": "the first paper account, which the paper runner and the widened sleeve both trade",
         "reads": "each open.decision snapshot of the paper journal against the fills of both journals; symbols and sides only", **check},
        indent=1))
    print(f"{len(rows)} tests -> {a.out}")
    print(account_words(check))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
