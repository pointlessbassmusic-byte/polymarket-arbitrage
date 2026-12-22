"""
Batch 19, 2026-12-22: T-971, the touch-quote pick-off replay on settled Polymarket US daily up/down windows.

The question is the break-even pool share: what fraction of a program's daily liquidity pool a 100-contract two-sided
quote at the touch, refreshed once a minute, would need to earn to pay for its estimated losses to stale fills. It is
an estimate from one-minute stored best bid and ask, not a bound: no queue, no real fills.

Two things live here and they are kept apart.

The registered procedure is replay() and pickoff_family(), and the verdict is registered_verdict() read on their 10%
cap score alone. X-9bfeef7c is the result of record; those functions still reproduce it number for number, and a rerun
is recorded beside it, never in its place.

The post-hoc block is replay_post_hoc(), post_hoc_family() and stamp_evidence(). It was written after that result was
seen and reviewed, it goes into the statistic under the key post_hoc with a label that says so, and nothing in it
reaches the verdict. The review found that the 10% volume cap binds in every window, so a registered share is an assumed
participation times a loss per contract and the direction of the verdict moves with the cap; that locked and crossed
display points were quoted on both sides at no net result, which spends the cap; that a window was counted from its
first stored point and not from its open; and that the registered stamp check against live books was never made. The
reason text now says the first and the last of these, and the post-hoc block measures the rest.
"""

from __future__ import annotations

import bisect
import datetime as dt
import math
import re

import numpy as np

from mandel.experiments.batch6_surf import _out
from mandel.experiments.batch16_discovery import _need

BUNDLE = "pmus-daily-updown-minute-history-2026-12-22"
POOLS = {"gold": 1000.0, "silver": 750.0, "wti": 500.0, "natgas": 250.0}
WINDOW_S, QTY, INV_MAX, TICK = 81_900, 100.0, 500.0, 0.01
CAPS = (("cap10", 0.10), ("cap100", 1.00))                                    # the two registered scores
VERDICT_CAP = "cap10"                                                         # the registered pass rule names the 10% cap
MIN_N = 90
POST_HOC_CAPS = (("uncapped", None), ("cap10", 0.10), ("cap100", 1.00))

POST_HOC_LABEL = ("Post hoc: written on 2026-12-22 after the result of record X-9bfeef7c was seen and reviewed. This block is "
                  "not the registered procedure and is never used for the verdict.")
POST_HOC_RULES = (
    "The window is the 81,900 seconds from the open time in the slug, and a point stamped outside it is not read. "
    "A quote is placed at a stored point a minute or more after the last quote. Its fill point is the first point stamped "
    "60 to under 120 seconds later and its mark point is the first stamped 360 to under 420 seconds later. A quote with "
    "either missing is skipped. "
    "A point whose ask is less than one tick above its bid is locked or crossed and is not a book: it is not quoted and it "
    "cannot fill a quote. At most one side fills in a minute. "
    "A skipped minute is not replayed, so a move across skipped minutes is charged to no quote: skipped_minutes and "
    "quoted_minutes_per_window say how much of a window the figures cover. "
    "The rails, the 10c spread limit, the 100 contract size, the 500 contract inventory limit, the zero maker fee and the "
    "way a volume cap is spent in time order are as registered. "
    "uncapped has no volume cap, and fills_over_volume says how many times the venue's traded volume it fills, so it is "
    "not a measurement either. "
    "The one-tick-back ratios are read uncapped because under a binding cap the back quote spends the same budget on "
    "larger moves. "
    "at_risk_vs_venue_bound sets the dollars at risk in the replay's fills, contracts times min(price, 1 - price), which is "
    "the smaller of the two sides' stakes, over an upper bound on the venue's, min(notional, contracts - notional). It "
    "reads the bundle's notional field as dollars at the Yes price, which its values fit and which was not checked against "
    "the venue's documentation. "
    "marked_off_book_share is the share of filled contracts whose six-minute mark is a point that would not be quoted.")
STAMP_READING = (
    "The venue's FAQ, as the review of 2026-12-22 read it, says a window usually settles about a minute after it ends and "
    "does not open for trading before its start. A stamp that was an instant would then rarely show the settled value at "
    "the end stamp, and rarely a two-sided book at the open second. Until the registered live check is made a stored stamp "
    "is a minute label of unknown offset.")
NOT_DONE = ("the registered live stamp check of the price-history endpoint (its request was refused as malformed). Until it "
            "is made a stored stamp is a minute label of unknown offset and not an instant. The end-stamp and open-stamp "
            "counts are in post_hoc.stamp_evidence")


# ============================================================================== the registered procedure ==

def replay(points: list, settlement, shares_traded: float, cap_share: float, back: int = 0) -> dict:
    """One window under the registered procedure. points: [timestamp, best ask of Yes, one minus best bid]. Quotes rest at
    the bid and the ask of minute t (moved `back` ticks away); a buy fills when the next minute's ask is at or below our
    bid, a sell when the next minute's bid is at or above our ask. Marked at the mid six minutes after the quote, and again
    at settlement. Kept as it ran for the result of record: the window is counted from the first stored point, the next
    minute and the mark are taken by position, and a locked or crossed point is quoted on both sides."""
    if not points:
        return {"fills": 0.0, "minutes": 0, "pnl_6min": 0.0, "pnl_settlement": 0.0 if settlement is not None else None}
    t0 = points[0][0]
    pts = [(int(t), float(a), 1.0 - float(s)) for t, a, s in points if a is not None and s is not None and t - t0 < WINDOW_S]
    cap, filled, inv = cap_share * float(shares_traded or 0.0), 0.0, 0.0
    pnl6 = pnl_set = 0.0
    used = 0
    for k in range(len(pts) - 6):
        t, ask, bid = pts[k]
        t1, ask1, bid1 = pts[k + 1]
        if ask - bid > 0.10 + 1e-9 or bid <= 0 or ask >= 1 or t1 - t > 120:      # wide book or a gap over two minutes
            continue
        used += 1
        my_bid, my_ask = bid - back * TICK, ask + back * TICK
        mid6 = (pts[k + 6][1] + pts[k + 6][2]) / 2
        for side, hit, px in ((+1, ask1 <= my_bid + 1e-9, my_bid), (-1, bid1 >= my_ask - 1e-9, my_ask)):
            if not hit or filled >= cap - 1e-9 or abs(inv + side * QTY) > INV_MAX + 1e-9:
                continue
            q = min(QTY, cap - filled)
            filled += q
            inv += side * q
            pnl6 += side * q * (mid6 - px)
            if settlement is not None:
                pnl_set += side * q * (float(settlement) - px)
    return {"fills": filled, "minutes": used, "pnl_6min": pnl6, "pnl_settlement": pnl_set if settlement is not None else None}


def session_date(slug: str) -> str:
    """The session date the bootstrap resamples by: the YYYY-MM-DD of a slug that ends in -YYYY-MM-DD-HHMMz."""
    return slug[-16:-6]


def _priced(points) -> list:
    """The stored points that carry both prices, as (stamp, ask, bid), in stored order."""
    return [(int(p[0]), float(p[1]), 1.0 - float(p[2])) for p in points or []
            if len(p) >= 3 and p[0] is not None and p[1] is not None and p[2] is not None]


def _volume(row: dict) -> float:
    """Contracts traded in the window. 0.0 when the field is missing, is not a number or is not positive."""
    try:
        v = float(row.get("shares_traded") or 0.0)
    except (TypeError, ValueError):
        return 0.0
    return v if math.isfinite(v) and v > 0 else 0.0


def _date_bootstrap(s: np.ndarray, days: np.ndarray, draws: int, rng) -> list:
    """95% interval of the median of s when whole session dates are resampled with replacement."""
    ud = sorted(set(days))
    groups = [s[days == d] for d in ud]
    boot = [np.median(np.concatenate([groups[i] for i in rng.choice(len(ud), len(ud))])) for _ in range(draws)]
    return [float(np.quantile(boot, 0.025)), float(np.quantile(boot, 0.975))]


def pickoff_family(rows: list, draws: int = 4000, seed: int = 0) -> dict:
    """The registered statistic by asset, at the two registered caps. A stored window with no priced point cannot be
    replayed, and one with no traded volume has a cap of zero and so a loss of zero by construction: both are left out and
    counted under `excluded`, not scored as a share of zero."""
    rng = np.random.default_rng(seed)
    out = {}
    for asset, pool in POOLS.items():
        every = [r for r in rows if r.get("asset") == asset]
        why = ["no_points" if not _priced(r.get("points")) else "no_volume" if _volume(r) <= 0 else "" for r in every]
        wins = [r for r, w in zip(every, why) if not w]
        vols = [_volume(r) for r in wins]
        wpool = pool * WINDOW_S / 86_400
        days = np.array([session_date(r["slug"]) for r in wins])
        cell = {"windows": len(wins), "window_pool_usd": round(wpool, 2), "session_dates": len(set(days.tolist())),
                "excluded": {k: why.count(k) for k in ("no_points", "no_volume")}}
        for label, cap in CAPS:
            res = [replay(r["points"], r.get("settlement"), v, cap) for r, v in zip(wins, vols)]
            back = [replay(r["points"], r.get("settlement"), v, cap, back=1) for r, v in zip(wins, vols)]
            s = np.array([-x["pnl_6min"] / wpool for x in res])               # share of the pool needed to pay the loss
            fills = sum(x["fills"] for x in res)
            loss = -sum(x["pnl_6min"] for x in res)
            lb = -sum(x["pnl_6min"] for x in back)
            cell[label] = {"median_share_needed": float(np.median(s)) if wins else None,
                           "ci95": _date_bootstrap(s, days, draws, rng) if wins else [None, None],
                           "fills_per_window": fills / max(1, len(wins)), "loss_per_filled_contract_cents": 100 * loss / fills if fills else None,
                           "loss_usd_per_window": loss / max(1, len(wins)),
                           "settlement_pnl_usd_per_window": sum((x["pnl_settlement"] or 0.0) for x in res) / max(1, len(wins)),
                           "one_tick_back_loss_ratio": lb / loss if loss else None,
                           "one_tick_back_fills_per_window": sum(x["fills"] for x in back) / max(1, len(wins)),
                           # Added after the result of record. The pooled share is total loss over total pool, so it is
                           # fills_per_window times the loss per filled contract over the window pool. The two counts say
                           # how many windows spend the whole cap, and in how many the back quote fills as many contracts
                           # as the touch quote, so that its loss ratio compares equal counts taken on larger moves.
                           "pooled_share_needed": loss / (wpool * len(wins)) + 0.0 if wins else None,
                           "cap_binds_windows": sum(1 for x, v in zip(res, vols) if x["fills"] >= cap * v - 1e-6),
                           "one_tick_back_same_fills_windows": sum(1 for x, y in zip(res, back) if abs(x["fills"] - y["fills"]) < 1e-6)}
        cell["pool_usd_per_contract_traded_cents"] = 100 * wpool * len(wins) / max(1.0, sum(vols))
        out[asset] = cell
    return out


def bar_counts(cells: dict) -> tuple:
    """How many assets meet each side of the registered pass rule, as (support, refute). cells: {asset: {"median_share_needed",
    "ci95": [lower, upper]}}. An asset with no scored window meets neither."""
    scored = [c for c in cells.values() if c.get("median_share_needed") is not None]
    sup = sum(1 for c in scored if c["median_share_needed"] >= 0.05 and c["ci95"][0] >= 0.02)
    ref = sum(1 for c in scored if c["median_share_needed"] < 0.02 and c["ci95"][1] < 0.05)
    return sup, ref


def registered_verdict(cells: dict) -> str:
    """The registered pass rule. Supported when the median share is at least 5% with a lower bound of at least 2% on three
    of the four assets, not supported when the median is under 2% with an upper bound under 5% on three, inconclusive
    otherwise. The harness passes it the 10% cap cells, as registered."""
    sup, ref = bar_counts(cells)
    return "supported" if sup >= 3 else ("not_supported" if ref >= 3 else "inconclusive")


# ================================================================================= the post-hoc block ==

_SLUG_OPEN = re.compile(r"(\d{4})-(\d{2})-(\d{2})-(\d{2})(\d{2})z$")


def slug_open_ts(slug) -> int | None:
    """The window's open in epoch seconds, read from a slug that ends in -YYYY-MM-DD-HHMMz. None when it does not parse:
    the caller drops the window and says so, and never falls back to the first stored point."""
    m = _SLUG_OPEN.search(slug) if isinstance(slug, str) else None
    if not m:
        return None
    try:
        return int(dt.datetime(*(int(x) for x in m.groups()), tzinfo=dt.timezone.utc).timestamp())
    except ValueError:
        return None


def _not_quoted(ask: float, bid: float) -> str | None:
    """Why the post-hoc replay does not quote into a point, or None for a two-sided book one tick to 10c wide. The stored
    prices are whole cents held as floats and the bid is rebuilt as one minus a stored price, so a one-tick book can
    compute to a hair under a tick: the comparison carries a tolerance."""
    if bid <= 0 or ask >= 1:
        return "rail"
    if ask - bid < TICK - 1e-9:
        return "locked_or_crossed"
    if ask - bid > 0.10 + 1e-9:
        return "wide"
    return None


def replay_post_hoc(points: list, settlement, shares_traded, cap_share: float | None, open_ts: int, back: int = 0) -> dict:
    """One window under the post-hoc rules, which are not the registered procedure and which no verdict reads.

    The window is the 81,900 seconds from open_ts, the open time in the slug, and a point stamped outside it is not read.
    A quote is placed at the first point and then at each point a minute or more after the last quote. The point that
    carries the next quote is the fill point of this one when it is stamped under two minutes on, and the mark point is
    the first one stamped six to under seven minutes on. A quote with no fill point or no mark point is skipped. A point
    whose ask is less than a tick above its bid is locked or crossed and is not a book: it is not quoted and it cannot
    fill a quote. At most one side fills in a minute. cap_share None is the uncapped score. The rest is as registered."""
    pts = sorted((p for p in _priced(points) if open_ts <= p[0] < open_ts + WINDOW_S), key=lambda p: p[0])
    ts = [p[0] for p in pts]
    cap = math.inf if cap_share is None else cap_share * float(shares_traded or 0.0)
    filled = inv = pnl6 = pnl_set = at_risk = off_book = most = 0.0
    quoted, cap_at = 0, None
    skipped = dict.fromkeys(("rail", "locked_or_crossed", "wide", "no_fill_point", "no_mark_point",
                             "fill_point_locked_or_crossed", "both_sides_hit"), 0)
    k = 0
    while k < len(pts):
        t, ask, bid = pts[k]
        j = bisect.bisect_left(ts, t + 60, k + 1)                              # the first point a minute or more on
        k = j                                                                  # it carries the next quote
        why = _not_quoted(ask, bid)
        if why:
            skipped[why] += 1
            continue
        if j >= len(pts) or ts[j] >= t + 120:
            skipped["no_fill_point"] += 1
            continue
        m = bisect.bisect_left(ts, t + 360, j)
        if m >= len(pts) or ts[m] >= t + 420:
            skipped["no_mark_point"] += 1
            continue
        _, ask1, bid1 = pts[j]
        if ask1 - bid1 < TICK - 1e-9:                                          # not a book, so it shows no trade through us
            skipped["fill_point_locked_or_crossed"] += 1
            continue
        my_bid, my_ask = bid - back * TICK, ask + back * TICK
        buy, sell = ask1 <= my_bid + 1e-9, bid1 >= my_ask - 1e-9
        if buy and sell:                                                       # a book that is not crossed cannot do this
            skipped["both_sides_hit"] += 1
            continue
        quoted += 1
        if not (buy or sell):
            continue
        side, px = (+1, my_bid) if buy else (-1, my_ask)
        if filled >= cap - 1e-9 or abs(inv + side * QTY) > INV_MAX + 1e-9:
            continue
        q = min(QTY, cap - filled)
        _, ask6, bid6 = pts[m]
        filled += q
        inv += side * q
        most = max(most, q)
        pnl6 += side * q * ((ask6 + bid6) / 2 - px)
        at_risk += q * min(px, 1.0 - px)
        if _not_quoted(ask6, bid6):
            off_book += q
        if settlement is not None:
            pnl_set += side * q * (float(settlement) - px)
        if cap_at is None and filled >= cap - 1e-9:
            cap_at = ts[j] - open_ts
    return {"fills": filled, "minutes": quoted, "pnl_6min": pnl6, "pnl_settlement": pnl_set if settlement is not None else None,
            "skipped": skipped, "cap_reached_s": cap_at, "at_risk_usd": at_risk, "marked_off_book": off_book,
            "max_fill_in_a_minute": most, "first_stamp_read": ts[0] if ts else None, "last_stamp_read": ts[-1] if ts else None}


def _at_risk_vs_venue_bound(res: list, rows: list, vols: list) -> dict:
    """Dollars at risk in the replay's fills over an upper bound on the venue's, window by window. The bound is
    min(notional, contracts - notional), which holds if notional is dollars at the Yes price. A window whose notional is
    missing or does not fit that reading is not counted."""
    ratios = []
    for x, r, v in zip(res, rows, vols):
        try:
            notional = float(r.get("notional"))
        except (TypeError, ValueError):
            continue
        bound = min(notional, v - notional)
        if math.isfinite(bound) and bound > 0:
            ratios.append(x["at_risk_usd"] / bound)
    return {"windows": len(ratios), "median_ratio": float(np.median(ratios)) if ratios else None,
            "windows_over_1": sum(1 for q in ratios if q > 1.0)}


def post_hoc_family(rows: list, draws: int = 4000, seed: int = 1) -> dict:
    """The post-hoc block of the statistic: replay_post_hoc by asset with no cap, the 10% cap and the 100% cap, and the
    one-tick-back ratios with no cap. A window whose slug does not give an open time is dropped and named; so is one with
    no priced point inside its window or no traded volume. Not the registered procedure, never read by the verdict."""
    rng = np.random.default_rng(seed)                                          # its own generator: the registered draws stand
    out = {"label": POST_HOC_LABEL, "rules": POST_HOC_RULES}
    for asset, pool in POOLS.items():
        wins, opens, why, unread = [], [], [], []
        for r in (r for r in rows if r.get("asset") == asset):
            o = slug_open_ts(r.get("slug"))
            if o is None:
                why.append("slug_not_parsed")
                unread.append(str(r.get("slug"))[:80])
            elif not any(o <= p[0] < o + WINDOW_S for p in _priced(r.get("points"))):
                why.append("no_points")
            elif _volume(r) <= 0:
                why.append("no_volume")
            else:
                wins.append(r)
                opens.append(o)
        cell = {"windows": len(wins), "excluded": {k: why.count(k) for k in ("slug_not_parsed", "no_points", "no_volume")}}
        if unread:
            cell["slugs_not_parsed"] = unread[:20]
        out[asset] = cell
        if not wins:
            continue
        n, wpool, vols = len(wins), pool * WINDOW_S / 86_400, [_volume(r) for r in wins]
        days = np.array([session_date(r["slug"]) for r in wins])
        runs = {}
        for label, cap in POST_HOC_CAPS:
            res = runs[label] = [replay_post_hoc(r["points"], r.get("settlement"), v, cap, o) for r, v, o in zip(wins, vols, opens)]
            s = np.array([-x["pnl_6min"] / wpool for x in res])
            fills = sum(x["fills"] for x in res)
            loss = 0.0 - sum(x["pnl_6min"] for x in res)                       # written so that no loss is 0.0, not -0.0
            reached = [x["cap_reached_s"] for x in res if x["cap_reached_s"] is not None]
            cell[label] = {"median_share_needed": float(np.median(s)), "ci95": _date_bootstrap(s, days, draws, rng),
                           "pooled_share_needed": loss / (wpool * n),
                           "fills_per_window": fills / n, "fills_over_volume": fills / sum(vols),
                           "loss_per_filled_contract_cents": 100 * loss / fills if fills else None,
                           "loss_usd_per_window": loss / n,
                           "settlement_pnl_usd_per_window": sum((x["pnl_settlement"] or 0.0) for x in res) / n,
                           "cap_binds_windows": None if cap is None else len(reached),
                           "median_hours_to_cap": float(np.median(reached)) / 3600 if reached else None,
                           "marked_off_book_share": sum(x["marked_off_book"] for x in res) / fills if fills else None,
                           "at_risk_vs_venue_bound": _at_risk_vs_venue_bound(res, wins, vols)}
        unc = runs["uncapped"]
        back = [replay_post_hoc(r["points"], r.get("settlement"), v, None, o, back=1) for r, v, o in zip(wins, vols, opens)]
        loss, fills = 0.0 - sum(x["pnl_6min"] for x in unc), sum(x["fills"] for x in unc)
        cell["one_tick_back_uncapped"] = {"loss_ratio": (0.0 - sum(x["pnl_6min"] for x in back)) / loss if loss else None,
                                          "fills_ratio": sum(x["fills"] for x in back) / fills if fills else None,
                                          "fills_per_window": sum(x["fills"] for x in back) / n}
        cell["quoted_minutes_per_window"] = sum(x["minutes"] for x in unc) / n
        cell["skipped_minutes"] = {key: sum(x["skipped"][key] for x in unc) for key in unc[0]["skipped"]}
        cell["max_contracts_in_a_minute"] = max(x["max_fill_in_a_minute"] for x in unc)
    return out


def stamp_evidence(rows: list) -> dict:
    """Counts that bear on what a stored stamp is, over the windows of the four judged assets whose slug gives an open
    time: how often the point stamped at the window's end, and the one a minute before it, already shows the settled
    value on both sides, and how often a point stamped at the open second is a two-sided book. `present` counts the
    windows that store such a point and, for the two end stamps, a settlement to hold it against. The registered check
    against live books is what would settle it; this only counts."""
    n = 0
    end, before = {"present": 0, "shows_settled_value": 0}, {"present": 0, "shows_settled_value": 0}
    first = {"present": 0, "two_sided_book": 0}
    for r in rows:
        o, st = slug_open_ts(r.get("slug")), r.get("settlement")
        by = {p[0]: p for p in reversed(_priced(r.get("points")))}             # the first stored point of a stamp is kept
        if r.get("asset") not in POOLS or o is None or not by:
            continue
        n += 1
        for cell, stamp in ((end, o + WINDOW_S), (before, o + WINDOW_S - 60)):
            p = by.get(stamp)
            if p is not None and st is not None:
                cell["present"] += 1
                cell["shows_settled_value"] += int(abs(p[1] - float(st)) < 1e-9 and abs(p[2] - float(st)) < 1e-9)
        p = by.get(o)
        if p is not None:
            first["present"] += 1
            first["two_sided_book"] += int(_not_quoted(p[1], p[2]) is None)
    return {"windows": n, "end_stamp": end, "minute_before_end": before, "open_stamp": first, "reading": STAMP_READING}


# ========================================================================================= the harness ==

def _post_hoc_block(rows: list) -> dict:
    """The post_hoc key of the statistic. The block is an addition to a registered result, so a fault inside it is written
    down in its place and is not allowed to cost the run its registered statistic and verdict."""
    try:
        return dict(post_hoc_family(rows), stamp_evidence=stamp_evidence(rows))
    except (ArithmeticError, AttributeError, LookupError, TypeError, ValueError) as e:
        return {"label": POST_HOC_LABEL, "error": f"the post-hoc block was not computed: {type(e).__name__}: {str(e)[:200]}"}


def _left_out_sentence(fam: dict) -> str:
    empty = sum(fam[a]["excluded"]["no_points"] for a in POOLS)
    idle = sum(fam[a]["excluded"]["no_volume"] for a in POOLS)
    if not empty + idle:
        return ""
    return (f"{empty + idle} window{' was' if empty + idle == 1 else 's were'} left out and not scored: {empty} with no stored "
            f"points and {idle} with no traded volume. ")


def _dropped_sentence(dropped: int) -> str:
    if not dropped:
        return ""
    return (f"{dropped} window{' is' if dropped == 1 else 's are'} missing from the post-hoc block because the slug gives no "
            f"open time. ")


def _num(x: float, places: int) -> str:
    """A number for the reason text. A value that rounds to zero is printed without a minus sign."""
    return f"{round(x, places) + 0.0:.{places}f}"


def _usd(x: float) -> str:
    """Dollars for the reason text, with the minus sign of a gain in front of the dollar sign."""
    v = round(x, 2) + 0.0
    return f"-${-v:.2f}" if v < 0 else f"${v:.2f}"


def _reason(fam: dict, n: int, verdict: str, at_cap100: str) -> str:
    """The reason text. It prints the registered figures at both registered caps and says what they rest on. Of the
    post-hoc block it says only where it is, what it is not, and how many windows it had to drop: no post-hoc score."""
    scored = [a for a in POOLS if fam[a]["cap10"]["median_share_needed"] is not None]
    unscored = [a for a in POOLS if a not in scored]
    c10, c100 = {a: fam[a]["cap10"] for a in scored}, {a: fam[a]["cap100"] for a in scored}
    binds = sum(c10[a]["cap_binds_windows"] for a in scored)
    same = sum(c10[a]["one_tick_back_same_fills_windows"] for a in scored)
    medians = "; ".join(f"{a} {_num(c10[a]['median_share_needed'] * 100, 1)}% (95% {_num(c10[a]['ci95'][0] * 100, 1)} to "
                        f"{_num(c10[a]['ci95'][1] * 100, 1)}) and {_num(c100[a]['median_share_needed'] * 100, 1)}% at the 100% cap"
                        for a in scored)
    pooled = "; ".join(f"{a} {_num(c10[a]['fills_per_window'], 0)} contracts filled a window times "
                       f"{_num(c10[a]['loss_per_filled_contract_cents'] or 0.0, 3)}c lost a contract is "
                       f"{_usd(c10[a]['loss_usd_per_window'])} a window, {_num(c10[a]['pooled_share_needed'] * 100, 2)}% of its "
                       f"{_usd(fam[a]['window_pool_usd'])} window pool" for a in scored)
    sup, ref = bar_counts({a: fam[a][VERDICT_CAP] for a in POOLS})
    bar = ("The registered support bar is met" if verdict == "supported" else
           "The registered refute bar is met" if verdict == "not_supported" else "Neither bar is met")
    if at_cap100 != verdict:
        cap_line = (f"The verdict reads the 10% cap alone and its direction depends on the assumed cap: the same rule on the "
                    f"registered 100% cap figures would read {at_cap100.replace('_', ' ')}, which is not a verdict")
    else:
        cap_line = ("The verdict reads the 10% cap alone. The same rule on the registered 100% cap figures reads the same here, "
                    "and a share still moves with the assumed cap wherever the cap binds")
    post = fam.get("post_hoc") or {}
    dropped = sum(((post.get(a) or {}).get("excluded") or {}).get("slug_not_parsed", 0) for a in POOLS)
    if "error" in post:
        post_line = ("The post-hoc block of the statistic was not computed, and post_hoc.error says why; it is not the "
                     "registered procedure and is never used for the verdict. ")
    else:
        post_line = (f"Post-hoc figures in the statistic under post_hoc are not the registered procedure and are never used for the "
                     f"verdict. They hold the one-tick-back ratio with no cap, because at the 10% cap the back quote fills as many "
                     f"contracts as the touch quote in {same} of {n} windows, and the capped fills' dollars at risk beside the "
                     f"venue's, because the cap counts contracts. {_dropped_sentence(dropped)}")
    return (f"{n} settled windows, fills capped at 10% of each window's volume, marked six minutes on. "
            f"{_left_out_sentence(fam)}"
            f"{'No window was scored for ' + ', '.join(unscored) + '. ' if unscored else ''}"
            f"The cap binds in {binds} of {n} windows, and there a share is the assumed cap times a loss per contract, not a "
            f"measured break-even. "
            f"Median window share of the pool needed at the 10% cap, with the registered 100% cap median beside it: {medians}. "
            f"Pooled over windows at the 10% cap: {pooled}. "
            f"{bar}: at the 10% cap {sup} of {len(POOLS)} assets meet the support test and {ref} of {len(POOLS)} the refute "
            f"test, and each needs 3. "
            f"{cap_line}. "
            f"Registered stamp check not done: a stored stamp is a minute label of unknown offset. "
            f"{post_line}"
            f"An estimate from minute points, not a bound")


def b19_pmus_pickoff_replay(archive):
    """T-971: the pool share a touch quote needs to break even on its estimated stale-fill losses."""
    miss = _need(archive, [BUNDLE])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {BUNDLE} (rule 9)")
    rows = [r["value"] if "value" in r and "asset" not in r else r for r in archive.load(BUNDLE)]
    rows = [r for r in rows if r.get("asset") in POOLS]
    fam = pickoff_family(rows)
    n = sum(fam[a]["windows"] for a in POOLS)
    enough = n >= MIN_N                                                       # under the registered minimum neither bar can be met
    v = registered_verdict({a: fam[a][VERDICT_CAP] for a in POOLS}) if enough else "inconclusive"   # the 10% cap cells alone
    at_cap100 = registered_verdict({a: fam[a]["cap100"] for a in POOLS}) if enough else "inconclusive"
    sup, ref = bar_counts({a: fam[a][VERDICT_CAP] for a in POOLS})
    fam["registered_bar"] = {"cap": VERDICT_CAP, "windows": n, "min_windows": MIN_N, "assets_meeting_support": sup,
                             "assets_meeting_refute": ref, "assets_needed": 3}
    fam["rule_read_at_cap100"] = {"reading": at_cap100, "note": "The registered pass rule read on the registered 100% cap score. "
                                  "Not a verdict: the registered bar names the 10% cap."}
    fam["post_hoc"] = _post_hoc_block(rows)                                   # built after the verdict, and never read by it
    fam["not_done"] = NOT_DONE
    if not enough:
        return _out(fam, n, "inconclusive", f"{n} windows < min_n {MIN_N}. {_left_out_sentence(fam)}Registered stamp check not done")
    return _out(fam, n, v, _reason(fam, n, v, at_cap100))


HARNESSES = {"b19_pmus_pickoff_replay": b19_pmus_pickoff_replay}
THEORY_MAP = {"T-971": "b19_pmus_pickoff_replay"}
