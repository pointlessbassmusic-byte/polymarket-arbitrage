"""
Batch 20, 2026-12-22: T-980, the age of the keyless Polymarket US 15-minute crypto book.

The registration has two halves. Half one, the cache: polled every 2 seconds without a key, is the book a cached copy
with a median age above 10 seconds? It is read here from the timing rows that mandel/data/pmus_book_age.py stores
(headers and transactTime only, no prices). Half two, the effect: does dating the desks' recorder rows by quote time
move a headline by 1c? That needs recorder logs that are not in this repository; it is reported as not done, and
without it the theory cannot be judged supported.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import Optional

import numpy as np

from mandel.experiments.batch6_surf import _out
from mandel.experiments.batch16_discovery import _need

BUNDLE = "pmus-book-age-polls"
COINS = ("btc", "eth", "sol", "xrp")
WINDOW_S = 900
MIN_POLLS, MIN_WINDOWS, TIMES_OF_DAY = 2000, 20, 5
WINDOW_MIN_POLLS = MIN_POLLS // MIN_WINDOWS      # 100: the registered 2,000 polls spread over the registered 20 windows
BAR_S = 10.0                                     # the median age must be ABOVE this
MAX_GAP_S = 2.25                                 # the 2 s schedule plus the quarter second the poller may run late
CLOCK_TOL_S = 1.0
DATE_HALF_S = 0.5                                # Date is a whole second: it reads up to 1 s early, half a second at the middle
NOT_DONE = ("the second half of the registration (re-dating the desks' recorder rows). The recorder logs of PS-006, PS-007, PS-008, "
            "PS-010, PS-016 and PS-017 are kept by the prediction desk outside git and are not in this repository, so no row was "
            "re-dated by transactTime, no repeated snapshot was collapsed and no headline was recomputed")
CHOICES = [
    "the cache half is judged on the pooled median over polls, and it must be above 10 s on three measures at once: the Age "
    "header, receive time minus transactTime, and the response Date minus transactTime (no local clock in the last)",
    "a 200 response with no Age header, or one that is not a whole number, counts as age 0",
    "an answer that is not a 200 is left out, including the cached 404 a new window can serve after its open: its Age header "
    "would raise the median",
    "a negative receive time minus transactTime is kept as it is, never dropped or set to zero",
    "only a poll sent at or after its window's open and received before its close counts",
    "a window counts with at least 100 usable polls (2,000 over 20 windows), a median gap between sends of at most 2.25 s, "
    "and a local clock within 1 s of the response Date at its median; polls of a window that does not count are left out",
    "each coin needs five distinct UTC hours of day among its counted windows",
    "percentiles are linear interpolations between order statistics",
    "no age statistic is reported below the registered minimum",
    "with the effect half not run the theory is inconclusive even if the cache half holds; if the cache half fails it is not supported",
]

_SLUG = re.compile(r"^(cpc|cpceth|cpcsol|cpcxrp)-(btc|eth|sol|xrp)-updown-15m-(\d{4})-(\d\d)-(\d\d)-(\d\d)(\d\d)z$")
_ISO = re.compile(r"^(\d{4})-(\d\d)-(\d\d)T(\d\d):(\d\d):(\d\d)(\.\d+)?Z$")


def slug_window(slug) -> Optional[tuple]:
    """(coin, window open in epoch seconds) of a 15-minute up/down market of the four registered coins, else None."""
    m = _SLUG.match(slug) if isinstance(slug, str) else None
    if not m or m.group(1) != ("cpc" if m.group(2) == "btc" else "cpc" + m.group(2)):
        return None
    try:
        t = datetime(int(m.group(3)), int(m.group(4)), int(m.group(5)), int(m.group(6)), int(m.group(7)), tzinfo=timezone.utc)
    except ValueError:
        return None
    ts = int(t.timestamp())
    return (m.group(2), ts) if ts % WINDOW_S == 0 else None


def iso_ts(text) -> Optional[float]:
    """Epoch seconds of a UTC stamp such as 2026-12-22T08:02:29.688645032Z; None when it is not one."""
    m = _ISO.match(text) if isinstance(text, str) else None
    if not m:
        return None
    try:
        t = datetime(*(int(m.group(i)) for i in range(1, 7)), tzinfo=timezone.utc)
    except ValueError:
        return None
    return t.timestamp() + float(m.group(7) or 0.0)


def http_date_ts(text) -> Optional[float]:
    """Epoch seconds of an HTTP Date header (a whole second); None when missing, malformed or without a zone."""
    try:
        d = parsedate_to_datetime(text)
    except (TypeError, ValueError, IndexError):
        return None
    return d.timestamp() if d is not None and d.tzinfo is not None else None


def age_header_s(text) -> Optional[float]:
    """The Age header in whole seconds; None when it is missing or not a whole number (the poll then counts as age 0)."""
    s = "" if text is None or isinstance(text, bool) else str(text).strip()
    return float(s) if s.isascii() and s.isdigit() else None


def _num(x) -> Optional[float]:
    return float(x) if isinstance(x, (int, float)) and not isinstance(x, bool) and np.isfinite(x) else None


def read_poll(row: dict) -> tuple:
    """(why the poll is excluded or None, the derived poll). Times are epoch seconds."""
    win = slug_window(row.get("slug"))
    if win is None or row.get("coin") != win[0]:
        return "not_registered_market", None
    if row.get("status") != 200:
        return "not_200", None
    tt, date = iso_ts(row.get("transact_time")), http_date_ts(row.get("date"))
    if tt is None:
        return "no_transact_time", None
    if date is None:
        return "no_date", None
    sent, recv = _num(row.get("sent")), _num(row.get("recv"))
    if sent is None or recv is None or recv < sent:
        return "bad_times", None
    coin, opened = win
    if sent < opened or recv >= opened + WINDOW_S:
        return "outside_window", None
    age = age_header_s(row.get("age"))
    return None, {"coin": coin, "slug": row["slug"], "open": opened, "sent": sent, "recv": recv, "date": date, "tt": tt,
                  "book": row["transact_time"], "age": 0.0 if age is None else age, "no_age": age is None,
                  "hit": row.get("cf_cache_status") == "HIT", "colo": row.get("colo"), "block": row.get("block")}


def window_check(polls: list) -> Optional[str]:
    """Why one window's polls do not count, or None. polls: the usable polls of one slug."""
    if len(polls) < WINDOW_MIN_POLLS:
        return "sparse_window"
    sent = np.sort(np.array([p["sent"] for p in polls]))
    if float(np.median(np.diff(sent))) > MAX_GAP_S + 1e-9:
        return "off_cadence_window"
    clock = float(np.median([p["recv"] - p["date"] for p in polls]))
    if abs(clock - DATE_HALF_S) > CLOCK_TOL_S + 1e-9:
        return "clock_off_window"
    return None


def select(rows: list) -> tuple:
    """(counted polls, {exclusion: polls}). Per-poll rules first, then the per-window rules on what is left."""
    excluded, by_slug = {}, {}
    for r in rows:
        why, p = read_poll(r)
        if why:
            excluded[why] = excluded.get(why, 0) + 1
        else:
            by_slug.setdefault(p["slug"], []).append(p)
    kept = []
    for slug in sorted(by_slug):
        why = window_check(by_slug[slug])
        if why:
            excluded[why] = excluded.get(why, 0) + len(by_slug[slug])
        else:
            kept += by_slug[slug]
    return kept, excluded


def not_found(rows: list) -> dict:
    """Descriptive only, not in the verdict: 404 answers inside a registered window. Just after an open the venue can
    still serve its cached "no such market" for the new window; those polls are excluded as not_200."""
    hits = []
    for r in rows:
        win, sent = slug_window(r.get("slug")), _num(r.get("sent"))
        if win and r.get("status") == 404 and sent is not None and 0 <= sent - win[1] < WINDOW_S:
            age = age_header_s(r.get("age"))
            hits.append((r["slug"], sent - win[1], age if r.get("cf_cache_status") == "HIT" else None))
    if not hits:
        return {"polls": 0}
    cached = [h[2] for h in hits if h[2] is not None]          # a cache HIT that also carries a whole-number Age header
    return {"polls": len(hits), "windows": len({h[0] for h in hits}), "last_s_after_open": max(h[1] for h in hits),
            "cache_hits_with_age": len(cached), "max_age_header_s": max(cached) if cached else None}


def design(polls: list) -> dict:
    hours = {c: sorted({int(p["open"] % 86_400 // 3600) for p in polls if p["coin"] == c}) for c in COINS}
    return {"polls": len(polls), "windows": len({p["slug"] for p in polls}), "utc_hours_by_coin": hours}


def short_of(d: dict) -> list:
    """What the counted sample lacks against the registered minimum; [] when it is met."""
    out = []
    if d["windows"] < MIN_WINDOWS:
        out.append(f"{d['windows']} windows < {MIN_WINDOWS}")
    if d["polls"] < MIN_POLLS:
        out.append(f"{d['polls']} polls < min_n {MIN_POLLS}")
    thin = [f"{c.upper()} {len(d['utc_hours_by_coin'][c])}" for c in COINS if len(d["utc_hours_by_coin"][c]) < TIMES_OF_DAY]
    if thin:
        out.append(f"times of day under {TIMES_OF_DAY} ({', '.join(thin)})")
    return out


def spread(x) -> dict:
    a = np.asarray(list(x), dtype=float)
    return {"median": float(np.median(a)), "p90": float(np.percentile(a, 90)), "max": float(a.max())}


def cell(polls: list) -> dict:
    """The registered statistic on one set of counted polls."""
    books = len({(p["slug"], p["book"]) for p in polls})
    return {"n": len(polls), "windows": len({p["slug"] for p in polls}),
            "age_header_s": spread(p["age"] for p in polls),
            "receive_minus_transact_s": spread(p["recv"] - p["tt"] for p in polls),
            "date_minus_transact_s": spread(p["date"] - p["tt"] for p in polls),
            "hit_share": float(np.mean([p["hit"] for p in polls])), "no_age_header": int(sum(p["no_age"] for p in polls)),
            "quote_after_receipt": int(sum(p["recv"] < p["tt"] for p in polls)),
            "books_served": books, "polls_per_book": len(polls) / books}


def checks(polls: list) -> dict:
    """The controls: the local clock against Date, and the gap between sends inside each window."""
    if not polls:
        return {}
    clock = np.array([p["recv"] - p["date"] for p in polls])
    gaps = np.concatenate([np.diff(np.sort(np.array([q["sent"] for q in polls if q["slug"] == s]))) for s in {p["slug"] for p in polls}])
    return {"receive_minus_date_s": {"median": float(np.median(clock)), "min": float(clock.min()), "max": float(clock.max())},
            "clock_offset_estimate_s": float(np.median(clock)) - DATE_HALF_S,
            "send_gap_s": {"median": float(np.median(gaps)), "share_over_2.25": float(np.mean(gaps > MAX_GAP_S + 1e-9))} if len(gaps) else None,
            "edge_locations": sorted({str(p["colo"]) for p in polls}), "blocks": sorted({str(p["block"]) for p in polls})}


def cache_half(pooled: dict) -> str:
    """supported only when the pooled median is above 10 s on all three measures."""
    meds = [pooled[k]["median"] for k in ("age_header_s", "receive_minus_transact_s", "date_minus_transact_s")]
    return "supported" if all(m > BAR_S for m in meds) else "not_supported"


def judge(rows: list) -> tuple:
    """(statistic, n, verdict, reason) from stored poll rows."""
    polls, excluded = select(rows)
    d = design(polls)
    nf = not_found(rows)
    stat = {"polls_stored": len(rows), "excluded": excluded, "not_found_in_window": nf, **d, "controls": checks(polls), "min_polls": MIN_POLLS,
            "min_windows": MIN_WINDOWS, "halves": {"cache": "inconclusive", "effect": "not_done"}, "not_done": NOT_DONE, "choices": CHOICES}
    n_ex = sum(excluded.values())
    ex_txt = f"{n_ex} of {len(rows)} stored polls were excluded" + (f" ({', '.join(f'{k} {v}' for k, v in sorted(excluded.items()))})" if excluded else "")
    if nf["polls"]:
        ex_txt += (f"; {nf['polls']} of the not_200 polls, in {nf['windows']} windows, were 404 answers up to {nf['last_s_after_open']:.0f} s after the open "
                   + (f"({nf['cache_hits_with_age']} of them cache hits with an Age header up to {nf['max_age_header_s']:.0f} s)"
                      if nf["cache_hits_with_age"] else "(none of them a cache hit with an Age header)"))
    short = short_of(d)
    if short:
        return (stat, d["polls"], "inconclusive",
                f"{d['windows']} windows and {d['polls']} polls counted, under the registered minimum of {MIN_WINDOWS} windows and {MIN_POLLS} polls "
                f"at {TIMES_OF_DAY} times of day a coin: {'; '.join(short)}. No age statistic is reported below the minimum. {ex_txt}. Not done: {NOT_DONE}")
    pooled = cell(polls)
    by_coin = {c: cell([p for p in polls if p["coin"] == c]) for c in COINS}
    half = cache_half(pooled)
    stat.update({"pooled": pooled, "by_coin": by_coin, "bar_median_age_s": BAR_S})
    stat["halves"]["cache"] = half
    c = stat["controls"]
    txt = (f"Cache half {half.replace('_', ' ')}: over {pooled['n']} polls on {pooled['windows']} windows (BTC, ETH, SOL, XRP, "
           f"{min(len(h) for h in d['utc_hours_by_coin'].values())} times of day each) the Age header has median {pooled['age_header_s']['median']:.1f} s "
           f"and 90th percentile {pooled['age_header_s']['p90']:.1f} s, and receive time minus transactTime has median "
           f"{pooled['receive_minus_transact_s']['median']:.1f} s and 90th percentile {pooled['receive_minus_transact_s']['p90']:.1f} s; the bar is a median above "
           f"{BAR_S:.0f} s. By coin the median Age and median receive minus transactTime are "
           + ", ".join(f"{k.upper()} {by_coin[k]['age_header_s']['median']:.1f} and {by_coin[k]['receive_minus_transact_s']['median']:.1f} s" for k in COINS)
           + f". Clock check: the local receive time is {c['receive_minus_date_s']['median']:.2f} s after the response Date at the median (Date is a whole second), "
           f"and Date minus transactTime has median {pooled['date_minus_transact_s']['median']:.1f} s. {pooled['books_served']} distinct books were served, "
           f"{pooled['polls_per_book']:.1f} polls a book; {100 * pooled['hit_share']:.0f}% of answers were cache hits; edge {', '.join(c['edge_locations'])}. {ex_txt}. "
           f"Effect half not done: {NOT_DONE}. ")
    if half == "supported":
        return stat, pooled["n"], "inconclusive", txt + "The registered pass needs both halves, so the theory stays inconclusive until the logs are re-dated"
    return stat, pooled["n"], "not_supported", txt + "The pooled median is not above 10 s on every measure, so the claim fails whatever the effect half would show"


def b20_pmus_book_cache_age(archive):
    """T-980, cache half: Age and receive time minus transactTime of the keyless book polled every 2 seconds."""
    miss = _need(archive, [BUNDLE])
    if miss:
        return _out({"missing": miss, "not_done": NOT_DONE}, 0, "inconclusive", f"not archived: {BUNDLE} (rule 9)")
    try:
        rows = [r["value"] if "value" in r and "slug" not in r else r for r in archive.load(BUNDLE)]
    except FileNotFoundError:
        return _out({"missing": [BUNDLE], "not_done": NOT_DONE}, 0, "inconclusive", f"not archived on this machine: {BUNDLE} (rule 9)")
    return _out(*judge(rows))


HARNESSES = {"b20_pmus_book_cache_age": b20_pmus_book_cache_age}
THEORY_MAP = {"T-980": "b20_pmus_book_cache_age"}
BUNDLES = {"b20_pmus_book_cache_age": [BUNDLE]}
