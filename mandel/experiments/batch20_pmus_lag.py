"""
Batch 20, 2026-12-22: T-975, how fast the Polymarket US daily gold and WTI quotes follow their settlement reference.

The registered control comes first and decides whether anything else is read. Both endpoints' stamps have to be tied
to an instant on live minutes, each to within 5 seconds:

- /v1/asset-prices/history, 1-second candles. Read live, a candle is labelled with the second in progress and its tick
  arrives a second or two later, so the stamp is the START of the second.
- /v1/price-history, one point a minute. Read live, a point appears at its stamp and KEEPS CHANGING until its minute is
  over: the stored value is the last quote of the labelled minute, the quote at stamp + 60 s. A join on equal stamps
  would hand the quote a minute of future.

The live sessions are stored as the bundle pmus-stamp-check-2026-12-22 (stamps and times only, no prices). When that
bundle pins both stamps the harness shifts every quote stamp by 60 s and runs the registered statistic; when it does
not, the harness returns inconclusive and loads nothing else.

Statistic (registered): event minute = a one-minute reference move over 2 standard deviations of the same clock hour
in the prior 5 windows; completion = sum of signed mid changes to the first quote at or after the minute's end, over
the sum to the first quote 5 minutes later; taker = buy toward a normal digital fair value at the first ask stored
after T+60, full 0.0695 fee, held to settlement, with a window-clustered t.
"""

from __future__ import annotations

import math
from bisect import bisect_left, bisect_right

import numpy as np

from mandel.experiments.batch6_surf import _out
from mandel.experiments.batch16_discovery import _need

HARNESS = "b20_pmus_quote_lag"
QUOTES = "pmus-daily-updown-minute-history-2026-12-22"
REFERENCE = "pmus-asset-prices-reference-2026-12-22"
STAMPS = "pmus-stamp-check-2026-12-22"
ASSETS = ("gold", "wti")

PIN_S = 5.0                     # each stamp must be tied to an instant within this many seconds
BUCKET_S = 60                   # a stored quote point covers one minute
MIN_REF_CHECKS = 500            # live (poll, candle) pairs at least 5 s old, per asset
MIN_COPIES = 40                 # cached bbo copies in which the display quote is compared with the book at one instant
SD_MULT, PRIOR_SD, PRIOR_VOL, MIN_CELL = 2.0, 5, 20, 60
MERGE_S = 600                   # events under 10 minutes apart are one event
MID_LO, MID_HI, MAX_SPREAD = 0.05, 0.95, 0.05
FEE, EDGE = 0.0695, 0.02
MIN_EVENTS, MIN_WINDOWS = 300, 40
PASS_COMPLETION, PASS_LOWER, PASS_T, AUDIT_T = 0.90, 0.80, 1.65, 2.0
DRAWS, SEED = 10_000, 0

CHOICES = [
    ("stamp check: 'pinned to within 5 seconds' is read as an interval at most 5 s wide that also stays inside 5 s "
     "either side of the minute's end, and it needs live evidence on both sides: a time at which the venue still "
     "served an older quote than the point's final value, and a time by which it served a newer one that the point "
     "does not hold. The looser reading (each bound inside 5 s, any width up to 10 s) is reported as "
     "every_bound_within_5s, per market in bounds_within_5s_by_market, and decides nothing"),
    ("stamp check: the rule was fixed after the first live session showed that a stored point keeps changing "
     "inside its minute and before the second session was read; it was not changed afterwards"),
    ("stamp check: gold and WTI must each be pinned by their own bracket (bounds pooled over the live sessions of "
     "that market only); the bracket pooled over both markets is reported and pins nothing by itself, but one "
     "inconsistent pair in it (lower bound at or above upper bound) means not pinned; only the store's own readings "
     "decide, the uncached market quote is a second witness that is reported. As first written the pooled bracket "
     "decided; the review found that to be the easier reading and it was replaced, with no change to the verdict"),
    ("stamp check: a point served with a non-final value 5 s or more after its minute ended, a later fetch that "
     "disagrees with the last live read, or a cached bbo copy whose display quote differs from the book in the "
     "same copy, each mean not pinned; at least 40 such copies must have been compared"),
    ("stamp check: the reference stamp passes only if no 1-second candle that ended up with a tick was still "
     "without one 5 s after its stamp, and no close changed after that"),
    ("quote stamps are shifted by 60 s (a point describes the end of its labelled minute); the point that "
     "describes T froze within a few seconds of T on either side: the live check saw brackets from about 2 s before "
     "to about 5 s after a minute's end, so a point can miss the last seconds before T (which lowers completion) or "
     "hold a few seconds of quote from after T (which raises it)"),
    ("reference as of a minute boundary T = the last published close stamped T-1 s or earlier inside that minute; "
     "a minute with no published tick has no value and ends no event"),
    ("clock hour = the UTC hour in which the reference minute starts; an hour needs 60 one-minute moves in the "
     "prior 5 windows, standard deviation with one degree of freedom removed, and the move must be strictly larger "
     "than 2 of them"),
    ("prior windows = the windows of the same asset that start earlier and have a reference row with at least half "
     "of its one-minute moves published, whether or not a quote history exists for them; a window with fewer than "
     "5 has no events and with fewer than 20 has no taker"),
    ("merged events: a run of event minutes with gaps under 10 minutes is one event at its first minute, signed by "
     "that minute's reference move"),
    ("book points must sit on the minute grid next to their target: before in (T-120, T-60], after in [T, T+60), "
     "five minutes in [T+300, T+360); an event with a missing point is dropped, never filled from a later one"),
    ("the mid and spread exclusions apply to all three points of an event and to the taker's fill point; a crossed "
     "or one-sided point is excluded"),
    "an event needs T+300 at or before the window's end",
    ("completion = ratio of sums; its lower bound is the 2.5th percentile of 10,000 window-resampled ratios (seed "
     "0), and a resample whose denominator is not positive counts as minus infinity"),
    ("volatility = root mean square of one-minute log moves of the prior 20 windows, scaled by the square root of "
     "the minutes left; fair value uses the reference as of T, never a later one"),
    ("taker fill = the first point that describes an instant strictly after T+60 and no later than T+180 and the "
     "window's end; the fee 0.0695 p (1-p) is charged on the price paid and the return is per $1 of price plus fee"),
    ("the taker buys Yes when fair - ask - fee >= 0.02, otherwise No when the same holds for the No ask; one trade "
     "per merged event"),
    ("taker t = mean over the window-clustered standard error; it must be computable (trades in at least 2 "
     "windows) for a pass, and the interval shown is mean +- 1.96 standard errors"),
    ("verdict: completion under 90% is not supported; 90% or more with a lower bound at or under 80% is "
     "inconclusive; a taker t of 1.65 or more is not supported, and at 2.0 or more it is flagged as the separate "
     "finding that needs a leak audit and a forward record"),
]


# ------------------------------------------------------------------------------------------------ stamp check

def _clock(rows: list) -> dict:
    return {r["session"]: (float(r.get("clock_lo") or 0.0), float(r.get("clock_hi") or 0.0)) for r in rows if r.get("kind") == "session"}


def reference_stamp(rows: list) -> dict:
    """ref_poll rows: sent, recv (local clock), first stamp, n candles, the stamps without a tick in that poll, the stamps
    without a tick in the history fetched afterwards, and the stamps whose close later differed. A stamp is the start
    of its second when no label ever lies after the response and some label lies at or before the request. The value is
    in place within PIN_S when no candle that ended up ticked was still unticked PIN_S after its stamp."""
    clock = _clock(rows)
    out = {}
    for asset in sorted({r["asset"] for r in rows if r.get("kind") == "ref_poll"}):
        polls = [r for r in rows if r.get("kind") == "ref_poll" and r["asset"] == asset]
        checks = late = revised = future = started = 0
        worst_missing = quickest = None
        for p in polls:
            lo, hi = clock.get(p["session"], (0.0, 0.0))
            unt, fin, diff = set(p.get("unticked", [])), set(p.get("final_unticked", [])), set(p.get("close_diff", []))
            newest = p["first"] + p["n"] - 1
            future += newest > p["recv"] + hi
            started += newest <= p["sent"] + lo
            for st in range(p["first"], p["first"] + p["n"]):
                if st in fin:
                    continue                                   # nothing was ever published for that second
                age = p["sent"] + lo - st                      # seconds since the stamp when the request left, at least
                if st in unt:
                    worst_missing = age if worst_missing is None else max(worst_missing, age)
                else:
                    seen = p["recv"] + hi - st
                    quickest = seen if quickest is None else min(quickest, seen)
                if age >= PIN_S:
                    checks += 1
                    late += st in unt
                    revised += st in diff
        ok = checks >= MIN_REF_CHECKS and late == 0 and revised == 0 and future == 0 and started >= 1
        out[asset] = {"polls": len(polls), "checks_5s": checks, "unticked_after_5s": late, "revised_after_5s": revised,
                      "labels_in_future": future, "labels_at_or_before_send": started, "longest_seen_missing_s": worst_missing,
                      "quickest_seen_s": quickest, "pinned": bool(ok)}
    return out


def history_stamp(rows: list) -> dict:
    """ph_point rows say when each stored minute point was first served, when it was last served with a value other than
    its final one, and whether a later fetch agrees. ph_end rows (src ph: the store's own live readings) bracket the
    freeze of a point around the end of its minute: lo = a time the point itself was still served with another value,
    hi = a time by which a newer point was served with a value the final one does not hold. anchor rows compare cached
    book copies (exact snapshot time) with the uncached quote."""
    clock = _clock(rows)
    pts = [r for r in rows if r.get("kind") == "ph_point"]
    ends = [r for r in rows if r.get("kind") == "ph_end" and r.get("src") == "ph"]
    other = [r for r in rows if r.get("kind") == "ph_end" and r.get("src") != "ph"]
    anchors = [r for r in rows if r.get("kind") == "anchor"]
    out: dict = {"points": len(pts)}
    if not pts:
        out.update(pinned=False, why="no stored minute point was read live")
        return out
    los, his = [], []
    for e in ends:
        lo, hi = clock.get(e["session"], (0.0, 0.0))
        end = e["stamp"] + BUCKET_S
        if e.get("lo") is not None:
            los.append((e["lo"] + lo - end, e["market"]))
        if e.get("hi") is not None:
            his.append((e["hi"] + hi - end, e["market"]))
    L = max(x for x, _ in los) if los else None
    U = min(x for x, _ in his) if his else None
    markets = sorted({p["market"] for p in pts})
    mutable = {m: sum(1 for p in pts if p["market"] == m and p.get("last_nonfinal_sent") is not None) for m in markets}
    late = [p["last_nonfinal_after_end_sent"] - (p["stamp"] + BUCKET_S) for p in pts if p.get("last_nonfinal_after_end_sent") is not None]
    fresh = [a["bound"] for a in anchors if a.get("case") == "fresh" and a.get("bound") is not None]
    inside = [a for a in anchors if a.get("copy_display_differs") is not None]
    mk_lo = [e["lo"] - (e["stamp"] + BUCKET_S) for e in other if e.get("lo") is not None]
    mk_hi = [e["hi"] - (e["stamp"] + BUCKET_S) for e in other if e.get("hi") is not None]
    born = [p["first_seen"] - p["stamp"] for p in pts if p.get("not_yet") is not None]     # points whose creation was watched
    by_market = {m: {"lower_s": max((x for x, k in los if k == m), default=None), "upper_s": min((x for x, k in his if k == m), default=None)}
                 for m in markets}
    for m, bm in by_market.items():
        lo_m, up_m = bm["lower_s"], bm["upper_s"]
        bm["width_s"] = (up_m - lo_m) if lo_m is not None and up_m is not None else None
        bm["lower_events_within_5s"] = sum(1 for x, k in los if k == m and x >= -PIN_S)
        bm["upper_events_within_5s"] = sum(1 for x, k in his if k == m and x <= PIN_S)
    # reported, never used for the verdict: the looser reading of 'within 5 seconds' (each bound inside 5 s of the minute's end)
    loose = {m: bool(bm["width_s"] is not None and bm["width_s"] > 0 and bm["lower_s"] >= -PIN_S and bm["upper_s"] <= PIN_S)
             for m, bm in by_market.items()}
    out.update({
        "freeze_by_market": by_market,
        "bounds_within_5s_by_market": loose,
        "every_bound_within_5s": bool(all(loose.get(m, False) for m in set(ASSETS) | set(markets))),
        "points_by_market": {m: sum(1 for p in pts if p["market"] == m) for m in markets},
        "first_served_after_stamp_s": [min(born), max(born)] if born else None,
        "absent_before_stamp_s": max((p["not_yet"] - p["stamp"] for p in pts if p.get("not_yet") is not None), default=None),
        "points_that_changed_after_first_read": mutable,
        "latest_change_after_minute_end_s": max(late) if late else None,
        "points_changed_5s_after_end": sum(1 for x in late if x >= PIN_S),
        "fetch_disagrees": sum(1 for p in pts if not p.get("fetch_agrees", False)),
        "min_reads_after_end": min(p.get("reads_after_end", 0) for p in pts),
        "freeze_lower_s": L, "freeze_upper_s": U,
        "lower_events_within_5s": sum(1 for x, _ in los if x >= -PIN_S), "upper_events_within_5s": sum(1 for x, _ in his if x <= PIN_S),
        "width_s": (U - L) if L is not None and U is not None else None,
        "market_quote_witness": {"lower_s": max(mk_lo) if mk_lo else None, "upper_s": min(mk_hi) if mk_hi else None,
                                 "unmatched": sum(1 for e in other if e.get("case") == "unmatched")},
        "cached_copies": {"n": len(anchors), "agree_with_uncached_quote_before_and_after": sum(1 for a in anchors if a.get("case") == "same"),
                          "quote_moved_after_copy_within_s": min(fresh) if fresh else None,
                          "display_quote_compared_inside_copy": len(inside),
                          "display_differs_inside_copy": sum(1 for a in inside if a["copy_display_differs"])},
    })
    why = []
    for m in sorted(set(ASSETS) | set(markets)):                 # each market needs its own bracket; the pooled one pins nothing
        bm = by_market.get(m) or {"lower_s": None, "upper_s": None}
        lo_m, up_m = bm["lower_s"], bm["upper_s"]
        if lo_m is None or up_m is None:
            why.append(f"{m}: no live quote change fell close enough to a minute end to bracket the freeze on both sides")
        elif lo_m >= up_m:
            why.append(f"{m}: the two bounds contradict each other (lower {lo_m:+.2f} s, upper {up_m:+.2f} s)")
        elif up_m - lo_m > PIN_S or lo_m < -PIN_S or up_m > PIN_S:
            why.append(f"{m}: the freeze is bracketed only to between {lo_m:+.2f} s and {up_m:+.2f} s of the minute's end, {up_m - lo_m:.2f} s wide")
    if any(w.endswith(" wide") for w in why):
        why.append(f"the rule needs, for each market, a bracket at most {PIN_S:.0f} s wide that stays inside {PIN_S:.0f} s either side of the minute's end")
    if L is not None and U is not None and L >= U:
        why.append(f"pooled over the markets the two bounds contradict each other (lower {L:+.2f} s, upper {U:+.2f} s)")
    if out["points_changed_5s_after_end"]:
        why.append(f"{out['points_changed_5s_after_end']} points still changed 5 s or more after their minute ended")
    if out["fetch_disagrees"]:
        why.append(f"{out['fetch_disagrees']} points differ between the last live read and the later fetch")
    if out["min_reads_after_end"] < 2:
        why.append("a point was read fewer than twice after its minute ended")
    if out["cached_copies"]["display_differs_inside_copy"]:
        why.append(f"{out['cached_copies']['display_differs_inside_copy']} cached copies carry a display quote that differs from the book in the same copy")
    if len(inside) < MIN_COPIES:
        why.append(f"only {len(inside)} cached copies compared the display quote with the book")
    for m in ASSETS:
        if not mutable.get(m):
            why.append(f"no {m} point was seen to change inside its minute")
    out.update(pinned=not why, why="; ".join(why))
    return out


def stamp_pin(rows: list) -> dict:
    """Both stamps pinned or not, from the stored live check. quote_offset_s is the shift applied to every quote stamp."""
    ref, hist = reference_stamp(rows), history_stamp(rows)
    sessions = [r for r in rows if r.get("kind") == "session"]
    ref_ok = all(a in ref and ref[a]["pinned"] for a in ASSETS)
    why = []
    if not ref_ok:
        why.append("reference stamp: " + "; ".join(
            f"{a} " + ("was not read live" if a not in ref else f"{ref[a]['checks_5s']} checks, {ref[a]['unticked_after_5s']} late, "
                       f"{ref[a]['revised_after_5s']} revised, {ref[a]['labels_in_future']} labels in the future") for a in ASSETS))
    if not hist["pinned"]:
        why.append("quote stamp: " + hist["why"])
    live_s = sum(float(s.get("last_recv") or 0.0) - float(s.get("first_sent") or 0.0) for s in sessions)
    return {"sessions": len(sessions), "live_minutes": live_s / 60.0, "requests": sum(int(s.get("requests") or 0) for s in sessions),
            "reference": ref, "history": hist, "pinned": bool(ref_ok and hist["pinned"]), "why": "; ".join(why),
            "quote_offset_s": BUCKET_S if (ref_ok and hist["pinned"]) else None}


# ------------------------------------------------------------------------------------------------ the statistic

def minute_moves(ref_row: dict) -> list:
    """[(T, log move over [T-60, T))] from a reference row whose ref[i] is the reference as of start + 60 i (None where
    that minute had no published tick). A move needs a published value on both sides."""
    ref, start = ref_row["ref"], int(ref_row["start"])
    out = []
    for i in range(1, len(ref)):
        a, b = ref[i - 1], ref[i]
        if a is not None and b is not None and a > 0 and b > 0:
            out.append((start + BUCKET_S * i, math.log(b / a)))
    return out


def hour_of(T: int) -> int:
    """UTC hour in which the reference minute that ends at T starts."""
    return ((int(T) - BUCKET_S) % 86_400) // 3600


def hour_sds(prior_rows: list) -> dict:
    cells: dict = {}
    for row in prior_rows:
        for T, r in minute_moves(row):
            cells.setdefault(hour_of(T), []).append(r)
    return {h: float(np.std(v, ddof=1)) for h, v in cells.items() if len(v) >= MIN_CELL}


def event_minutes(ref_row: dict, prior_rows: list) -> list:
    """Reference minutes of this window whose move is over 2 standard deviations of the same hour in the prior windows."""
    sds = hour_sds(prior_rows)
    out = []
    for T, r in minute_moves(ref_row):
        sd = sds.get(hour_of(T))
        if sd and abs(r) > SD_MULT * sd:
            out.append({"T": T, "r": r, "sd": sd, "sign": 1 if r > 0 else -1})
    return out


def merge_events(events: list) -> list:
    """Runs of event minutes with gaps under 10 minutes become one event: the first minute of the run."""
    out, last = [], None
    for e in sorted(events, key=lambda x: x["T"]):
        if last is None or e["T"] - last >= MERGE_S:
            out.append({**e, "merged": 1})
        else:
            out[-1]["merged"] += 1
        last = e["T"]
    return out


def described(points: list, offset_s: int) -> list:
    """Quote points as (instant described, ask of Yes, bid of Yes), in time order. A stored point is [stamp, best ask of
    Yes, one minus best bid]; the stamp check gives the shift from stamp to instant."""
    out = []
    for p in points or []:
        t, ask, short = p[0], p[1], p[2]
        if ask is None or short is None:
            continue
        out.append((int(t) + int(offset_s), float(ask), 1.0 - float(short)))
    out.sort(key=lambda x: x[0])
    return out


def point_ok(ask: float, bid: float) -> bool:
    """The registered exclusions: mid inside 0.05 to 0.95 and spread at most 5c; a crossed or one-sided point is out."""
    if not (0.0 < bid <= ask < 1.0):
        return False
    return (ask - bid) <= MAX_SPREAD + 1e-9 and MID_LO - 1e-9 <= (ask + bid) / 2.0 <= MID_HI + 1e-9


def _first_in(times: list, lo: float, hi: float, right_open: bool = True) -> int | None:
    """Index of the first time in [lo, hi) (or [lo, hi] when right_open is False)."""
    i = bisect_left(times, lo)
    if i < len(times) and (times[i] < hi if right_open else times[i] <= hi):
        return i
    return None


def completion_term(event: dict, book: list, times: list, end: int) -> tuple:
    """(signed mid change to the first quote at or after T, signed change to the first quote at or after T+300) or
    (None, reason). before = last quote in (T-120, T-60]."""
    T, s = event["T"], event["sign"]
    if T + 300 > end:
        return None, "past_end"
    i = bisect_right(times, T - BUCKET_S) - 1
    if i < 0 or times[i] <= T - 2 * BUCKET_S:
        return None, "no_before"
    j = _first_in(times, T, T + BUCKET_S)
    if j is None:
        return None, "no_after"
    k = _first_in(times, T + 300, T + 300 + BUCKET_S)
    if k is None:
        return None, "no_five"
    mids = []
    for name, idx in (("before", i), ("after", j), ("five", k)):
        _, ask, bid = book[idx]
        if not point_ok(ask, bid):
            return None, name + "_excluded"
        mids.append((ask + bid) / 2.0)
    return (s * (mids[1] - mids[0]), s * (mids[2] - mids[0])), "used"


def minute_vol(prior_rows: list) -> float | None:
    """Root mean square of one-minute log moves over the prior windows."""
    r = [x for row in prior_rows for _, x in minute_moves(row)]
    return float(np.sqrt(np.mean(np.square(r)))) if len(r) >= MIN_CELL else None


def fair_up(ref_now: float, open_: float, sigma_min: float, seconds_left: float) -> float | None:
    """Normal digital: probability that the reference ends at or above the open."""
    if not ref_now or not open_ or ref_now <= 0 or open_ <= 0 or not sigma_min or sigma_min <= 0 or seconds_left <= 0:
        return None
    z = math.log(ref_now / open_) / (sigma_min * math.sqrt(seconds_left / 60.0))
    return 0.5 * (1.0 + math.erf(z / math.sqrt(2.0)))


def fee(p: float) -> float:
    return FEE * p * (1.0 - p)


def taker_trade(event: dict, fair: float | None, book: list, times: list, end: int, settlement) -> tuple:
    """(return per $1 paid, side) or (None, reason). Fill = the first quote that describes an instant strictly after T+60."""
    T = event["T"]
    if fair is None:
        return None, "no_fair"
    if settlement not in (0, 1):
        return None, "unsettled"
    i = bisect_right(times, T + BUCKET_S)
    if i >= len(times) or times[i] > T + 3 * BUCKET_S or times[i] > end:
        return None, "no_fill_point"
    _, ask, bid = book[i]
    if not point_ok(ask, bid):
        return None, "fill_excluded"
    ask_no = 1.0 - bid
    if fair - ask - fee(ask) >= EDGE - 1e-12:
        cost, pay, side = ask + fee(ask), float(settlement), "yes"
    elif (1.0 - fair) - ask_no - fee(ask_no) >= EDGE - 1e-12:
        cost, pay, side = ask_no + fee(ask_no), 1.0 - float(settlement), "no"
    else:
        return None, "no_edge"
    return (pay - cost) / cost, side


def cluster_ratio(a_by_window: dict, b_by_window: dict, draws: int = DRAWS, seed: int = SEED) -> dict:
    """Ratio of sums with a window-resampled 95% interval."""
    keys = sorted(a_by_window)
    A = np.array([a_by_window[k] for k in keys], dtype=float)
    B = np.array([b_by_window[k] for k in keys], dtype=float)
    if len(keys) == 0 or B.sum() <= 0:
        return {"ratio": None, "lower": None, "upper": None, "windows": len(keys), "bad_draws": None}
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(keys), size=(draws, len(keys)))
    num, den = A[idx].sum(axis=1), B[idx].sum(axis=1)
    bad = den <= 0
    r = np.where(bad, -np.inf, num / np.where(bad, 1.0, den))
    lo = float(np.sort(r)[math.floor(0.025 * (draws - 1))])
    hi = float(np.sort(r)[math.ceil(0.975 * (draws - 1))])
    return {"ratio": float(A.sum() / B.sum()), "lower": None if math.isinf(lo) else lo, "upper": None if math.isinf(hi) else hi,
            "windows": len(keys), "bad_draws": int(bad.sum())}


def cluster_mean(x_by_window: dict) -> dict:
    """Mean with a window-clustered standard error and t."""
    xs = [v for vs in x_by_window.values() for v in vs]
    n, g = len(xs), sum(1 for vs in x_by_window.values() if vs)
    if n == 0:
        return {"n": 0, "windows": 0, "mean": None, "se": None, "t": None, "ci95": None}
    m = float(np.mean(xs))
    if g < 2:
        return {"n": n, "windows": g, "mean": m, "se": None, "t": None, "ci95": None}
    ss = sum(float(np.sum(np.asarray(vs) - m)) ** 2 for vs in x_by_window.values() if vs)
    se = math.sqrt(g / (g - 1.0) * ss) / n
    return {"n": n, "windows": g, "mean": m, "se": se, "t": (m / se) if se > 0 else None,
            "ci95": [m - 1.96 * se, m + 1.96 * se] if se > 0 else None}


def judge(n_events: int, n_windows: int, completion, lower, taker_t) -> tuple:
    """The registered bar. A taker t of 2.0 or more is never a pass."""
    if n_events < MIN_EVENTS or n_windows < MIN_WINDOWS:
        return "inconclusive", f"{n_events} event minutes over {n_windows} windows, under the registered {MIN_EVENTS} over {MIN_WINDOWS}"
    if completion is None:
        return "inconclusive", "the 5-minute mid moves do not sum to a positive number, so completion is undefined"
    if completion < PASS_COMPLETION:
        return "not_supported", f"completion {completion * 100:.1f}% is under the registered 90%"
    if lower is None or lower <= PASS_LOWER:
        return "inconclusive", "completion is at or over 90% but its lower 95% bound is not above 80%"
    if taker_t is None:
        return "inconclusive", "completion passes but the taker made trades in fewer than 2 windows, so its t cannot be computed"
    if taker_t >= AUDIT_T:
        return "not_supported", (f"completion passes but the taker's t is {taker_t:.2f}: at 2.0 or more this is a separate finding that "
                                 "needs a leak audit and a forward record, not a pass")
    if taker_t >= PASS_T:
        return "not_supported", f"completion passes but the taker's t is {taker_t:.2f}, not below the registered 1.65"
    return "supported", "completion is at or over 90% with its lower bound above 80% and the taker's t is below 1.65"


def half_covered(ref_row: dict) -> bool:
    """A reference row counts as a prior window only when at least half of its one-minute moves were published."""
    return 2 * len(minute_moves(ref_row)) >= max(1, len(ref_row["ref"]) - 1)


def quote_lag(quote_rows: list, ref_rows: list, offset_s: int) -> dict:
    """The registered statistic on rows. quote_rows: asset, slug, settlement, points. ref_rows: asset, start, end, slug,
    open, ref (one value a minute, as of start + 60 i)."""
    by_asset: dict = {}
    for r in ref_rows:
        by_asset.setdefault(r["asset"], []).append(r)
    for rows in by_asset.values():
        rows.sort(key=lambda r: r["start"])
    quotes = {q["slug"]: q for q in quote_rows if q.get("asset") in ASSETS}
    a_w, b_w, rets, sides = {}, {}, {}, {"yes": 0, "no": 0}
    drops: dict = {}
    per_asset: dict = {a: {"reference_windows": 0, "reference_windows_half_covered": 0, "windows_with_quotes": 0, "windows_with_5_prior": 0,
                           "windows_with_20_prior": 0, "raw_event_minutes": 0, "merged_events": 0, "used_events": 0, "taker_trades": 0} for a in ASSETS}
    for asset in ASSETS:
        rows = by_asset.get(asset, [])
        counted = [half_covered(r) for r in rows]
        per_asset[asset]["reference_windows"] = len(rows)
        per_asset[asset]["reference_windows_half_covered"] = sum(counted)
        for n, row in enumerate(rows):
            q = quotes.get(row.get("slug"))
            if q is None:
                continue
            cell = per_asset[asset]
            cell["windows_with_quotes"] += 1
            prior = [r for r, ok in zip(rows[:n], counted[:n]) if ok]
            if len(prior) < PRIOR_SD:
                drops["window_under_5_prior"] = drops.get("window_under_5_prior", 0) + 1
                continue
            cell["windows_with_5_prior"] += 1
            raw = event_minutes(row, prior[-PRIOR_SD:])
            events = merge_events(raw)
            cell["raw_event_minutes"] += len(raw)
            cell["merged_events"] += len(events)
            book = described(q.get("points"), offset_s)
            times = [p[0] for p in book]
            start, end = int(row["start"]), int(row["end"])
            sigma = minute_vol(prior[-PRIOR_VOL:]) if len(prior) >= PRIOR_VOL else None
            cell["windows_with_20_prior"] += sigma is not None
            for e in events:
                term, why = completion_term(e, book, times, end)
                drops[why] = drops.get(why, 0) + 1
                if term is not None:
                    a_w[row["slug"]] = a_w.get(row["slug"], 0.0) + term[0]
                    b_w[row["slug"]] = b_w.get(row["slug"], 0.0) + term[1]
                    cell["used_events"] += 1
                if sigma is None:
                    drops["taker_window_under_20_prior"] = drops.get("taker_window_under_20_prior", 0) + 1
                    continue
                ref_T = row["ref"][(e["T"] - start) // BUCKET_S]
                fair = fair_up(ref_T, row.get("open"), sigma, end - e["T"])
                ret, why = taker_trade(e, fair, book, times, end, q.get("settlement"))
                if ret is None:
                    drops["taker_" + why] = drops.get("taker_" + why, 0) + 1
                    continue
                rets.setdefault(row["slug"], []).append(ret)
                sides[why] += 1
                cell["taker_trades"] += 1
    comp = cluster_ratio(a_w, b_w)
    taker = cluster_mean(rets)
    n_events = sum(c["used_events"] for c in per_asset.values())
    verdict, why = judge(n_events, len(a_w), comp["ratio"], comp["lower"], taker["t"])
    return {"quote_offset_s": offset_s, "events": n_events, "windows": len(a_w), "by_asset": per_asset, "dropped": drops,
            "completion": comp, "taker": {**taker, "sides": sides, "fee": FEE, "edge": EDGE}, "verdict": verdict, "why": why}


# ------------------------------------------------------------------------------------------------ harness

NOT_DONE_UNPINNED = ("the reference was not downloaded and no completion ratio or taker return was computed: the registered control "
                     "stops the run when a stamp is not pinned to within 5 seconds, and no offset was guessed. The delay between the "
                     "book and the stored point was not bounded by itself")

# How the reference bundle is to be built once a stamp check pins both stamps (it is not built before that).
REFERENCE_RECIPE = (
    "GET https://gateway.polymarket.us/v1/asset-prices/history?assets=commodity:gold&assets=commodity:wti&from=<s>&to=<s+3599>"
    "&bucket=ASSET_PRICE_BUCKET_1S (keyless, at most 3600 candles a request, one request a second) for every daily window from 20 "
    "trading windows before the first stored quote window to the last; one row per window and asset: asset, start, end, slug (None "
    "without a stored quote window), open (assetPriceTerms.priceToBeat of /v1/market/slug/<slug>), ref = for i in 0..1365 the "
    "close of the last candle with tickCount > 0 stamped in the 60 s before start + 60 i, None when that minute has none; end is the "
    "settlement instant of the window, not the market's later endDate. "
    "Counted on 2026-12-22 without reading a price: the gold series has candles on 2026-10-28 and none on 2026-10-14, the WTI "
    "series has candles on 2026-11-20 and none on 2026-11-16, so the first WTI quote window (2026-11-22) has at most 4 prior windows")


def _rows(archive, name: str) -> list:
    return [r["value"] if isinstance(r, dict) and "value" in r and "kind" not in r and "asset" not in r else r for r in archive.load(name)]


def _pin_text(pin: dict) -> str:
    h, ref = pin["history"], pin["reference"]
    parts = [f"The stamp check read {pin['sessions']} live sessions ({pin['live_minutes']:.0f} minutes, {pin['requests']} requests) on the open gold and WTI daily windows."]
    for a in ASSETS:
        if a in ref:
            r = ref[a]
            miss = "none seen missing" if r["longest_seen_missing_s"] is None else f"longest seen missing {r['longest_seen_missing_s']:.1f} s"
            parts.append(f"Reference {a}: a 1-second candle is stamped with the start of its second ({r['labels_in_future']} labels in the future in {r['polls']} polls); "
                         f"{r['unticked_after_5s']} of {r['checks_5s']} candles lacked their tick 5 s after their stamp and {r['revised_after_5s']} closes changed "
                         f"afterwards ({miss}).")
    if h.get("points"):
        ch = sum(h.get("points_that_changed_after_first_read", {}).values())
        born = h.get("first_served_after_stamp_s")
        parts.append(f"Quote history: {h['points']} minute points read live" + (f", first served {born[0]:.1f} to {born[1]:.1f} s after their stamp" if born else "")
                     + f"; {ch} of them changed again inside their minute and {h['points_changed_5s_after_end']} changed 5 s or more after it ended, so a stored point is "
                     "the last quote of the minute it is stamped with, the quote at stamp + 60 s.")
        if h["freeze_lower_s"] is not None and h["freeze_upper_s"] is not None:
            parts.append(f"Pooled over the markets, the store's own readings bracket the last change of a point between {h['freeze_lower_s']:+.2f} s and "
                         f"{h['freeze_upper_s']:+.2f} s of its minute's end ({h['lower_events_within_5s']} and {h['upper_events_within_5s']} quote changes "
                         "within 5 s of an end); the pooled bracket is reported and pins nothing, each market needs its own.")
        else:
            parts.append("No live quote change bracketed the freeze on " + ("either side." if h["freeze_lower_s"] is None and h["freeze_upper_s"] is None
                         else "the lower side." if h["freeze_lower_s"] is None else "the upper side."))
        w = h.get("market_quote_witness") or {}
        if w.get("lower_s") is not None and w.get("upper_s") is not None:
            parts.append(f"The uncached market quote read alongside puts the same instant between {w['lower_s']:+.2f} s and {w['upper_s']:+.2f} s; it is "
                         "reported and does not decide the pin, because a quote that flickers between two ticks can match by accident.")
        c = h.get("cached_copies") or {}
        if c.get("n"):
            parts.append(f"{c['agree_with_uncached_quote_before_and_after']} of {c['n']} cached book copies, which carry their own snapshot time, agree with "
                         f"the quote read just before and just after them, and the display quote differs from the book inside "
                         f"{c['display_differs_inside_copy']} of the {c['display_quote_compared_inside_copy']} copies that carry both.")
        loose = h.get("bounds_within_5s_by_market") or {}
        for m, bm in sorted((h.get("freeze_by_market") or {}).items()):
            if bm.get("lower_s") is None or bm.get("upper_s") is None:
                parts.append(f"Own bracket of {m}: not closed on both sides.")
            else:
                parts.append(f"Own bracket of {m}: {bm['lower_s']:+.2f} s to {bm['upper_s']:+.2f} s, {bm['width_s']:.2f} s wide "
                             f"({bm['lower_events_within_5s']} and {bm['upper_events_within_5s']} quote changes within 5 s of an end); "
                             + ("both bounds are" if loose.get(m) else "not both bounds are") + " inside 5 s of the minute's end.")
        if not h.get("pinned"):
            parts.append("The looser reading of the 5 seconds (each bound inside 5 s of the end, any width) is reported and was not the rule; it "
                         + ("holds for every market." if h.get("every_bound_within_5s") else
                            "fails for " + ", ".join(m for m in sorted(loose) if not loose[m]) + "." if loose else "could not be checked."))
    return " ".join(parts)


def b20_pmus_quote_lag(archive):
    """T-975: completion of the quote's 5-minute move by the first stored point after a large reference minute, and the
    taker toward a digital fair value. The stamp check is read first and decides whether anything else is loaded."""
    miss = _need(archive, [STAMPS])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {STAMPS} (rule 9)")
    try:
        pin = stamp_pin(_rows(archive, STAMPS))
    except FileNotFoundError:
        return _out({"missing": [STAMPS]}, 0, "inconclusive", f"{STAMPS} is listed but is not on this machine")
    if not pin["pinned"]:
        return _out({"stamp_check": pin, "choices": CHOICES, "not_done": NOT_DONE_UNPINNED}, 0, "inconclusive",
                    f"{_pin_text(pin)} Not pinned to within 5 seconds: {pin['why']}. Nothing further was read; {NOT_DONE_UNPINNED}.")
    miss = _need(archive, [QUOTES, REFERENCE])
    if miss:
        return _out({"missing": miss, "stamp_check": pin}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    try:
        quotes, ref = _rows(archive, QUOTES), _rows(archive, REFERENCE)
    except FileNotFoundError as e:
        return _out({"missing": [QUOTES, REFERENCE], "stamp_check": pin}, 0, "inconclusive", f"a local-only bundle is not on this machine: {str(e)[:120]}")
    stat = quote_lag(quotes, ref, pin["quote_offset_s"])
    stat.update(stamp_check=pin, choices=CHOICES,
                not_done="no variant was run; the taker is a replay on stored one-minute asks, not fills; settled windows only")
    c, t = stat["completion"], stat["taker"]
    comp = "undefined" if c["ratio"] is None else (f"{c['ratio'] * 100:.1f}% (95% window-clustered interval "
                                                    f"{'below any bound' if c['lower'] is None else format(c['lower'] * 100, '.1f') + '%'} to "
                                                    f"{'n/a' if c['upper'] is None else format(c['upper'] * 100, '.1f') + '%'})")
    tk = ("no taker trades" if not t["n"] else f"taker {t['n']} trades in {t['windows']} windows, mean {t['mean'] * 100:+.1f} per $100 paid"
          + ("" if t["t"] is None else f", t {t['t']:.2f}, 95% {t['ci95'][0] * 100:+.1f} to {t['ci95'][1] * 100:+.1f}"))
    reason = (f"Quote stamps shifted by {pin['quote_offset_s']} s after the live stamp check. {stat['events']} merged event minutes over {stat['windows']} windows "
              f"(gold {stat['by_asset']['gold']['used_events']}, WTI {stat['by_asset']['wti']['used_events']}): completion {comp}; {tk}, full 0.0695 fee. "
              f"{stat['why'][0].upper() + stat['why'][1:]}. Not done: fills, queue and any variant")
    return _out(stat, stat["events"], stat["verdict"], reason)


HARNESSES = {HARNESS: b20_pmus_quote_lag}
THEORY_MAP = {"T-975": HARNESS}
BUNDLES = {HARNESS: [STAMPS]}       # the quote and reference bundles are loaded only after the stamp check passes; the harness checks them itself
