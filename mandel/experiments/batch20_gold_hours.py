"""
Batch 20, 2026-12-22: gold and silver futures by the hour, on Yahoo's stored 60-minute bars of GC=F and SI=F.

  * T-893  Same-window night. Gold futures from the open of the 16:00 New York bar to the open of the next NYSE
           session's 09:00 bar, against GLD's official close to open on the same nights; silver against SLV reported
           the same way. Percentile circular block bootstrap, block 5, 90% intervals.
  * T-938  The London morning auction hour. Open-to-next-open return of the hourly bar that holds 10:30 London time
           (05:00 New York, 06:00 while the US is on daylight time and the UK is not) against the bar before and the
           bar after, Newey-West t, halves by date.
  * T-892  The Asian window. Per session, r(18:00 to 02:00) / 8 minus r(02:00 to 17:00) / 15 from bar opens,
           Newey-West t; silver the same; the registered forward leg (250 sessions after 2026-12-18) is counted.

What the stored series is (checked on the archive on 2026-12-22, before any return was read):

  * Stamps are bar starts. Globex metals trade 18:00 to 17:00 New York time and the stamps run 18:00 to 16:00; a
    17:00 stamp is a stray print. `stamp_check` repeats this at every run and a failure stops the harness.
  * No bar opens at 17:00, so T-892's 17:00 price is the close of the 16:00 bar (see `choices`).
  * On NYSE half days Yahoo serves only 09:30 to 13:00 bars on the half hour: those nights and sessions drop out
    for want of a bar on the hour.
  * The series is NOT one contract around a roll. Yahoo no longer serves expired contracts (GCQ24.CMX answers 404),
    so rolls could not be dated contract by contract. Against the two it does serve (Dec 2026 and Feb 2027) the
    daily GC=F close changed contract on the first notice day (5 times) or the business day after it (6 times): all
    eleven changes from 2024-08 to 2026-11, and only in the cycle G, J, M, Q, Z. A twelfth step of 40 bp or more
    in that spread (2025-08-11, 53 bp the other way) is not a contract change; it lies inside the August zone. The hourly bars are worse: they move to the
    next contract one to two business days before first notice, some bars open on one contract and close on the
    other, and prints of the old contract keep appearing after the change (a bar opening 60 to 170 bp away from the
    close of the bar before it; seen up to eight business days after first notice, and in bar lows up to twelve).
    A single roll night therefore does not exist in this series. The two contract series are archived as
    comex-gold-contracts-daily (local-only; the harnesses read none of it).

The roll rule, a calendar rule fixed from the contract calendar and not from any price move: a trade date from
three business days before the first notice day of the front contract (the last business day of the month before
its delivery month) to that contract's last trading day (the third last business day of the delivery month) is in
the roll zone, and every night or session that touches one is dropped. Gold cycle G, J, M, Q, Z; silver H, K, N,
U, Z. That costs close to half of the sample, which is why none of the three trials reaches its min_n on the stored
bars. `seam_check` counts cross-contract opens inside and outside the zones at every run; one outside the gold zones
caps the verdict at inconclusive, because the calendar rule would then be shown not to cover the mixing.
"""

from __future__ import annotations

import datetime as dt
import math
from collections import Counter
from zoneinfo import ZoneInfo

import numpy as np

from mandel.experiments.batch6_surf import _out
from mandel.experiments.batch16_discovery import _need

NY = ZoneInfo("America/New_York")
LONDON = ZoneInfo("Europe/London")

# ------------------------------------------------------------------------------------------------ calendars ----
# The date lists below cover 2024-07-01 to 2027-12-31. A night or session outside that span is not read.
CAL_FIRST, CAL_LAST = "2024-07-01", "2027-12-31"

# CME Group holiday calendar (cmegroup.com/trading-hours.html, "Holiday calendar"), COMEX metals: New Year's Day,
# Martin Luther King Jr. Day, Presidents' Day, Good Friday, Memorial Day, Juneteenth, Independence Day, Labor Day,
# Thanksgiving, Christmas (observed dates). No settlement on these days: Globex is shut or halts early (14:30
# New York, 13:00 on Independence Day). 2027 as scheduled.
CME_CLOSED = frozenset("""
2024-07-04 2024-09-02 2024-11-28 2024-12-25
2025-01-01 2025-01-20 2025-02-17 2025-04-18 2025-05-26 2025-06-19 2025-07-04 2025-09-01 2025-11-27 2025-12-25
2026-01-01 2026-01-19 2026-02-16 2026-04-03 2026-05-25 2026-06-19 2026-07-03 2026-09-07 2026-11-26 2026-12-25
2027-01-01 2027-01-18 2027-02-15 2027-03-26 2027-05-31 2027-06-18 2027-07-05 2027-09-06 2027-11-25 2027-12-24
""".split())

# Same calendar: early closes (13:45 New York) on the Friday after Thanksgiving and on a weekday Christmas Eve.
CME_EARLY = frozenset("2024-11-29 2024-12-24 2025-11-28 2025-12-24 2026-11-27 2026-12-24 2027-11-26".split())
CME_HOLIDAY_DATES = CME_CLOSED | CME_EARLY

# NYSE holidays and early closes (nyse.com/markets/hours-calendars): the CME list plus the National Day of Mourning
# of 2025-01-09; 13:00 closes on the day before Independence Day (when both are weekdays), the Friday after
# Thanksgiving and a weekday Christmas Eve. Checked against daily-history-GLD: every weekday from 2024-08-01 to
# 2026-12-21 without a GLD bar is on the closed list and no listed day has a bar.
NYSE_CLOSED = CME_CLOSED | frozenset(["2025-01-09"])
NYSE_HALF = frozenset("2024-07-03 2024-11-29 2024-12-24 2025-07-03 2025-11-28 2025-12-24 2026-11-27 2026-12-24 2027-11-26".split())

# England and Wales bank holidays (gov.uk/bank-holidays), 2024-07 to 2027: no LBMA Gold Price auction on these days.
# Christmas Eve and New Year's Eve are not on it: the morning auction is held on both.
UK_BANK_HOLIDAYS = frozenset("""
2024-08-26 2024-12-25 2024-12-26
2025-01-01 2025-04-18 2025-04-21 2025-05-05 2025-05-26 2025-08-25 2025-12-25 2025-12-26
2026-01-01 2026-04-03 2026-04-06 2026-05-04 2026-05-25 2026-08-31 2026-12-25 2026-12-28
2027-01-01 2027-03-26 2027-03-29 2027-05-03 2027-05-31 2027-08-30 2027-12-27 2027-12-28
""".split())

# Delivery months Yahoo's continuous series follows (CME: the active months of GC and SI). Gold read from the spread of
# the daily GC=F close to the Dec 2026 contract, 2024-08 to 2026-11: eleven contract changes, all in this cycle.
GOLD_MONTHS = (2, 4, 6, 8, 12)
SILVER_MONTHS = (3, 5, 7, 9, 12)
ZONE_LEAD = 3                    # business days before first notice at which the roll zone starts
SEAM_BP = 40.0                   # a bar opening this far from the previous bar's close is a print from another contract

NW_LAGS = 5
MIN_N_893, MIN_N_938, MIN_N_892, FORWARD_N_892 = 550, 550, 600, 250
FORWARD_AFTER_892 = "2026-12-18"
CLAIM_D_BP, BAND_BP = 2.0, 4.0
# Round-trip cost of the reported Asia long, in price units: one tick plus 5.00 USD a contract (assumed commission
# and fees; the registration names no figure). Gold 100 oz, tick 0.10; silver 5,000 oz, tick 0.005.
COST_GOLD, COST_SILVER = 0.10 + 5.00 / 100, 0.005 + 5.00 / 5000


def _date(day: str) -> dt.date:
    return dt.date.fromisoformat(day)


def is_business_day(d: dt.date) -> bool:
    return d.weekday() < 5 and d.isoformat() not in CME_CLOSED


def shift_business_days(d: dt.date, k: int) -> dt.date:
    step = 1 if k > 0 else -1
    while k:
        d += dt.timedelta(days=step)
        if is_business_day(d):
            k -= step
    return d


def first_notice_day(year: int, month: int) -> dt.date:
    """COMEX gold and silver: the last business day of the month before the delivery month."""
    d = dt.date(year, month, 1) - dt.timedelta(days=1)
    while not is_business_day(d):
        d -= dt.timedelta(days=1)
    return d


def last_trading_day(year: int, month: int) -> dt.date:
    """COMEX gold and silver: the third last business day of the delivery month."""
    d = dt.date(year + (month == 12), month % 12 + 1, 1)
    left = 3
    while left:
        d -= dt.timedelta(days=1)
        if is_business_day(d):
            left -= 1
    return d


def roll_zones(months, first: str = "2024-08", last: str = "2027-12") -> list:
    """[(first trade date, last trade date)] of the roll zone of every delivery month in the cycle from `first` to
    `last` ('YYYY-MM'): ZONE_LEAD business days before first notice to the contract's last trading day."""
    out = []
    for y in range(int(first[:4]), int(last[:4]) + 1):
        for m in months:
            if first <= f"{y}-{m:02d}" <= last:
                out.append((shift_business_days(first_notice_day(y, m), -ZONE_LEAD).isoformat(), last_trading_day(y, m).isoformat()))
    return out


def in_zone(zones, first: str, last: str) -> bool:
    """True when a trade date from `first` to `last` lies in a roll zone."""
    return any(first <= z1 and last >= z0 for z0, z1 in zones)


def touches(dates, first: str, last: str) -> bool:
    d, e = _date(first), _date(last)
    while d <= e:
        if d.isoformat() in dates:
            return True
        d += dt.timedelta(days=1)
    return False


def _days(first: str, last: str):
    d, e = _date(first), _date(last)
    while d <= e:
        yield d
        d += dt.timedelta(days=1)


def _ts(day: str, hhmm: int) -> float:
    d = _date(day)
    return dt.datetime(d.year, d.month, d.day, hhmm // 100, hhmm % 100, tzinfo=NY).timestamp()


def auction_hour_et(day: str) -> int:
    """New York hour of the bar that holds 10:30 London time on `day`: 5, or 6 in the weeks when the US is on daylight
    time and the UK is not. Both clocks come from the tz database."""
    d = _date(day)
    return dt.datetime(d.year, d.month, d.day, 10, 30, tzinfo=LONDON).astimezone(NY).hour


# ----------------------------------------------------------------------------------------------------- bars ----

def _real(v: dict) -> bool:
    o, c = v.get("open"), v.get("close")
    if o is None or c is None or o <= 0 or c <= 0:
        return False
    return bool(v.get("volume")) or not (o == v.get("high") == v.get("low") == c)   # a flat zero-volume bar is a fill-in


def et_bars(values) -> dict:
    """{(ISO day, HHMM) in New York time: (open, close)} from stored hourly values (t = bar start, unix). A zero-volume
    bar whose four prices are one number is a fill-in or a stray print and is left out. Nothing is carried forward: a
    price exists only where a bar is stamped."""
    out = {}
    for v in values:
        if _real(v):
            t = dt.datetime.fromtimestamp(int(v["t"]), NY)
            out[(t.date().isoformat(), t.hour * 100 + t.minute)] = (float(v["open"]), float(v["close"]))
    return out


def stamp_check(bars: dict) -> dict:
    """Start or end stamps? Globex metals trade 18:00 to 17:00 New York time, so start stamps run 18:00 to 16:00 and
    leave 17:00 empty, while end stamps would run 19:00 to 17:00 and leave 18:00 empty. Monday to Thursday bars."""
    c = Counter(hhmm for (day, hhmm) in bars if _date(day).weekday() < 4)
    ok = c[1600] > 0 and c[1700] <= 0.05 * c[1600] and c[1800] >= 0.8 * c[1900] and c[1600] >= 0.8 * c[1500]
    return {"bars_at_1500": c[1500], "bars_at_1600": c[1600], "bars_at_1700": c[1700], "bars_at_1800": c[1800],
            "bars_at_1900": c[1900], "start_stamped": bool(ok)}


def seam_check(values, zones, min_bp: float = SEAM_BP) -> dict:
    """Consecutive bars one hour apart: a bar that opens `min_bp` or more from the previous bar's close is a print
    from another contract (or a bad tick). Counted inside and outside the roll zones, by the bar's trade date (a bar
    from 18:00 belongs to the next day's trade date). A count, never a filter: no night is chosen by it."""
    v = sorted((x for x in values if _real(x)), key=lambda x: x["t"])
    n = k_in = k_out = 0
    outside = []
    for p, c in zip(v, v[1:]):
        if c["t"] - p["t"] != 3600:
            continue
        n += 1
        if abs(c["open"] / p["close"] - 1) * 1e4 >= min_bp:
            t = dt.datetime.fromtimestamp(int(c["t"]), NY)
            td = (t.date() + dt.timedelta(days=1 if t.hour >= 18 else 0)).isoformat()
            if in_zone(zones, td, td):
                k_in += 1
            else:
                k_out += 1
                outside.append(td)
    return {"seams_checked": n, "threshold_bp": min_bp, "in_roll_zone": k_in, "outside_roll_zone": k_out,
            "outside_days": sorted(set(outside))[:12]}


# ----------------------------------------------------------------------------------------------- statistics ----

def nw_t(x, lags: int = NW_LAGS) -> float:
    """Mean over its Newey-West standard error (Bartlett weights)."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    if n < 2:
        return float("nan")
    c = x - x.mean()
    s = float(c @ c) / n
    for k in range(1, min(lags, n - 1) + 1):
        s += 2 * (1 - k / (lags + 1)) * float(c[k:] @ c[:-k]) / n
    return float(x.mean() / math.sqrt(s / n)) if s > 0 else float("nan")


def p_upper(t: float) -> float:
    """One-sided normal p of a t-statistic for a claim that the mean is positive."""
    return 0.5 * (1 - math.erf(t / math.sqrt(2))) if math.isfinite(t) else float("nan")


def block_ci(x, block: int = 5, draws: int = 10000, seed: int = 0, level: float = 0.90) -> tuple:
    """Two-sided percentile interval of the mean by circular block bootstrap."""
    x = np.asarray(x, dtype=float)
    n = len(x)
    b = max(1, min(int(block), n))
    nb = math.ceil(n / b)
    rng = np.random.default_rng(seed)
    means = np.empty(draws)
    step = max(1, 2_000_000 // max(n, 1))
    for s in range(0, draws, step):
        k = min(step, draws - s)
        idx = (rng.integers(0, n, size=(k, nb))[:, :, None] + np.arange(b)[None, None, :]).reshape(k, -1)[:, :n] % n
        means[s:s + k] = x[idx].mean(axis=1)
    a = (1 - level) / 2
    return float(np.quantile(means, a)), float(np.quantile(means, 1 - a))


def holm2(p1: float, p2: float) -> list:
    """Holm-adjusted p-values of two tests, in the order given."""
    lo, hi = min(p1, p2), max(p1, p2)
    a_lo = min(1.0, 2 * lo)
    a_hi = min(1.0, max(a_lo, hi))
    return [a_lo if p1 <= p2 else a_hi, a_hi if p1 <= p2 else a_lo]


def _span(bars: dict) -> tuple:
    days = sorted({d for d, _ in bars})
    return (max(days[0], CAL_FIRST), min(days[-1], CAL_LAST), days[-1]) if days else ("", "", "")


def _last_ts(bars: dict) -> float:
    d, h = max(bars)
    return _ts(d, h)


def _weekdays_after(day: str, last: str, below: int) -> int:
    """Days after `day` up to `last` whose weekday number is under `below` (5: Monday to Friday; 4: Monday to Thursday)."""
    return sum(1 for d in _days(day, last) if d.isoformat() > day and d.weekday() < below) if last > day else 0


# ------------------------------------------------------------------------------------------ T-893: the night ----

def nyse_sessions(first: str, last: str) -> list:
    return [d.isoformat() for d in _days(first, last) if d.weekday() < 5 and d.isoformat() not in NYSE_CLOSED]


def night_rows(bars: dict, etf: dict, zones) -> tuple:
    """One row per night between consecutive NYSE sessions a -> b. Futures: open of the bar stamped 16:00 on a to the
    open of the bar stamped 09:00 on b. Fund: official close of a to official open of b (etf[day] = (open, close)).
    Returns (rows, dropped): a night lands in the first rule that takes it."""
    rows, drop = [], Counter()
    if not bars:
        return rows, drop
    lo, hi, last_day = _span(bars)
    end = _last_ts(bars)
    drop["beyond_calendar"] = _weekdays_after(hi, last_day, 5)
    sess = nyse_sessions(lo, hi)
    for a, b in zip(sess, sess[1:]):
        if _ts(b, 900) > end:                                   # the night is not over in the stored bars
            continue
        if touches(CME_HOLIDAY_DATES, a, b):
            drop["cme_holiday"] += 1
        elif a in NYSE_HALF or b in NYSE_HALF:
            drop["nyse_half_day"] += 1
        elif in_zone(zones, a, b):
            drop["roll_zone"] += 1
        elif (a, 1600) not in bars or (b, 900) not in bars:
            drop["no_futures_bar"] += 1
        elif a not in etf or b not in etf:
            drop["no_fund_bar"] += 1
        else:
            p0, p1, g = bars[(a, 1600)][0], bars[(b, 900)][0], bars.get((b, 1000))
            rows.append({"day": b, "fut": math.log(p1 / p0), "etf": math.log(etf[b][0] / etf[a][1]),
                         "gap": math.log(g[0] / p1) if g else None})
    return rows, drop


def overnight_stat(rows, block: int = 5, draws: int = 10000, seed: int = 0) -> dict:
    n = len(rows)
    if not n:
        return {"n": 0}
    f = np.array([r["fut"] for r in rows])
    e = np.array([r["etf"] for r in rows])
    d = e - f                                                   # paired on the same nights
    g = [r["gap"] for r in rows if r["gap"] is not None]
    return {"n": n, "first_night": rows[0]["day"], "last_night": rows[-1]["day"],
            "m_fut_bp": float(f.mean() * 1e4), "m_fut_ci90_bp": [v * 1e4 for v in block_ci(f, block, draws, seed)],
            "m_fund_bp": float(e.mean() * 1e4), "d_bp": float(d.mean() * 1e4),
            "d_ci90_bp": [v * 1e4 for v in block_ci(d, block, draws, seed)],
            "fut_0900_to_1000_bp": float(np.mean(g) * 1e4) if g else None, "fut_0900_to_1000_n": len(g)}


def verdict_893(g: dict, min_n: int = MIN_N_893) -> tuple:
    """(verdict, criteria). Supported needs every reading of the claim at once: the metal drifts (m_fut > 0 with its
    90% lower bound above 0), the fund adds under 2 bp on average, the 90% interval of the difference lies strictly
    inside +-4 bp, and the difference is not itself above zero at 90% (that would be the wrapper reading)."""
    n = g.get("n", 0)
    if n < min_n:
        return "inconclusive", {"n_at_least_min_n": False}
    lo_f = g["m_fut_ci90_bp"][0]
    lo_d, hi_d = g["d_ci90_bp"]
    crit = {"n_at_least_min_n": True,
            "metal_drift_m_fut_and_lower_bound_above_0": bool(g["m_fut_bp"] > 0 and lo_f > 0),
            "fund_adds_under_2bp": bool(g["d_bp"] < CLAIM_D_BP),
            "d_interval_inside_4bp": bool(-BAND_BP < lo_d and hi_d < BAND_BP),
            "wrapper_reading_d_and_lower_bound_above_0": bool(g["d_bp"] > 0 and lo_d > 0)}
    if not (crit["metal_drift_m_fut_and_lower_bound_above_0"] and crit["fund_adds_under_2bp"] and crit["d_interval_inside_4bp"]):
        return "not_supported", crit
    return ("inconclusive" if crit["wrapper_reading_d_and_lower_bound_above_0"] else "supported"), crit


# ----------------------------------------------------------------------------------- T-938: the auction hour ----

def auction_rows(bars: dict, zones) -> tuple:
    """One row per weekday: open-to-next-open log returns of the bar before the auction bar, the auction bar and the
    bar after it (four bars in a row, each at its own stamp). UK bank holidays go to the placebo list.
    Returns (rows, placebo, dropped)."""
    rows, placebo, drop = [], [], Counter()
    if not bars:
        return rows, placebo, drop
    lo, hi, last_day = _span(bars)
    end = _last_ts(bars)
    drop["beyond_calendar"] = _weekdays_after(hi, last_day, 5)
    for d in _days(lo, hi):
        x = d.isoformat()
        if d.weekday() > 4:
            continue
        h = auction_hour_et(x)
        if _ts(x, (h + 2) * 100) > end:
            continue
        if x in CME_HOLIDAY_DATES:
            drop["cme_holiday"] += 1
        elif in_zone(zones, x, x):
            drop["roll_zone"] += 1
        elif any((x, (h + k) * 100) not in bars for k in (-1, 0, 1, 2)):
            drop["no_bar"] += 1
        else:
            o = [bars[(x, (h + k) * 100)][0] for k in (-1, 0, 1, 2)]
            row = {"day": x, "hour": h, "mismatch": h == 6, "before": math.log(o[1] / o[0]), "auc": math.log(o[2] / o[1]),
                   "after": math.log(o[3] / o[2])}
            if x in UK_BANK_HOLIDAYS:
                drop["uk_bank_holiday"] += 1
                placebo.append(row)
            else:
                rows.append(row)
    return rows, placebo, drop


def auction_stat(rows, lags: int = NW_LAGS) -> dict:
    n = len(rows)
    if not n:
        return {"n": 0}
    a = np.array([r["auc"] for r in rows])
    p = np.array([r["before"] for r in rows])
    q = np.array([r["after"] for r in rows])
    d = a - (p + q) / 2
    t = nw_t(a, lags)
    h = n // 2
    mm = np.array([r["mismatch"] for r in rows], dtype=bool)
    six_minus_five = np.where(mm, a - p, q - a)                 # the 06:00 bar minus the 05:00 bar, whichever is the auction
    return {"n": n, "first_session": rows[0]["day"], "last_session": rows[-1]["day"],
            "m_auc_bp": float(a.mean() * 1e4), "nw_t_auc": t, "p_one_sided": 1 - p_upper(t) if math.isfinite(t) else None,
            "d_bp": float(d.mean() * 1e4), "nw_t_d": nw_t(d, lags),
            "neighbours": {"before_bp": float(p.mean() * 1e4), "before_nw_t": nw_t(p, lags),
                           "after_bp": float(q.mean() * 1e4), "after_nw_t": nw_t(q, lags)},
            "halves": [{"n": int(len(a[s])), "m_auc_bp": float(a[s].mean() * 1e4) if len(a[s]) else None,
                        "d_bp": float(d[s].mean() * 1e4) if len(a[s]) else None} for s in (slice(0, h), slice(h, n))],
            "mismatch_weeks": {"n": int(mm.sum()), "bar_0600_minus_0500_bp": float(six_minus_five[mm].mean() * 1e4) if mm.any() else None},
            "other_weeks": {"n": int((~mm).sum()), "bar_0600_minus_0500_bp": float(six_minus_five[~mm].mean() * 1e4) if (~mm).any() else None}}


def verdict_938(s: dict, min_n: int = MIN_N_938) -> tuple:
    n = s.get("n", 0)
    if n < min_n:
        return "inconclusive", {"n_at_least_min_n": False}
    t = s["nw_t_auc"]
    crit = {"n_at_least_min_n": True, "m_auc_negative": bool(s["m_auc_bp"] < 0),
            "nw_t_at_most_minus_2": bool(t is not None and math.isfinite(t) and t <= -2.0),
            "d_negative": bool(s["d_bp"] < 0),
            "both_halves_negative": bool(all(x["m_auc_bp"] is not None and x["m_auc_bp"] < 0 and x["d_bp"] < 0 for x in s["halves"]))}
    return ("supported" if all(crit.values()) else "not_supported"), crit


# ----------------------------------------------------------------------------------- T-892: the Asian window ----

def session_rows(bars: dict, zones, cost: float) -> tuple:
    """One row per session that starts Monday to Thursday at 18:00 New York time: Asia = open of the 18:00 bar to the
    open of the 02:00 bar; rest = open of the 02:00 bar to the close of the 16:00 bar (the 17:00 price: no bar opens at
    17:00). `cost` is the round trip of the reported Asia long, in price units. Returns (rows, dropped)."""
    rows, drop = [], Counter()
    if not bars:
        return rows, drop
    lo, hi, last_day = _span(bars)
    end = _last_ts(bars)
    drop["beyond_calendar"] = _weekdays_after(hi, last_day, 4)
    for d in _days(lo, hi):
        e, t = d.isoformat(), (d + dt.timedelta(days=1)).isoformat()
        if d.weekday() in (4, 5) or t > CAL_LAST or _ts(t, 1600) > end:   # no evening session, or not over yet
            continue
        if d.weekday() == 6:
            drop["sunday_reopen"] += 1
        elif e in CME_HOLIDAY_DATES or t in CME_HOLIDAY_DATES:
            drop["cme_holiday"] += 1
        elif in_zone(zones, t, t):
            drop["roll_zone"] += 1
        elif (e, 1800) not in bars or (t, 200) not in bars or (t, 1600) not in bars:
            drop["no_bar"] += 1
        else:
            p18, p02, p17 = bars[(e, 1800)][0], bars[(t, 200)][0], bars[(t, 1600)][1]
            asia, rest = math.log(p02 / p18), math.log(p17 / p02)
            rows.append({"start": e, "asia": asia, "rest": rest, "d": asia / 8 - rest / 15, "net": asia - cost / p18})
    return rows, drop


def asia_stat(rows, lags: int = NW_LAGS) -> dict:
    n = len(rows)
    if not n:
        return {"n": 0}
    d = np.array([r["d"] for r in rows])
    asia = np.array([r["asia"] for r in rows])
    rest = np.array([r["rest"] for r in rows])
    net = np.array([r["net"] for r in rows])
    t = nw_t(d, lags)
    return {"n": n, "first_session": rows[0]["start"], "last_session": rows[-1]["start"],
            "d_bp_per_hour": float(d.mean() * 1e4), "nw_t": t, "p_one_sided": p_upper(t) if math.isfinite(t) else None,
            "asia_bp_per_hour": float(asia.mean() / 8 * 1e4), "rest_bp_per_hour": float(rest.mean() / 15 * 1e4),
            "asia_long_gross_bp": float(asia.mean() * 1e4), "asia_long_net_bp": float(net.mean() * 1e4),
            "asia_long_net_sum_pct": float(net.sum() * 100)}


def split_forward(rows, after: str = FORWARD_AFTER_892, first_n: int = FORWARD_N_892) -> tuple:
    """(historical rows, the first `first_n` forward rows, forward rows seen): a session is forward when it starts
    after `after`."""
    fwd = [r for r in rows if r["start"] > after]
    return [r for r in rows if r["start"] <= after], fwd[:first_n], len(fwd)


def verdict_892(gold: dict, silver: dict, gold_fwd: dict, silver_fwd: dict, min_n: int = MIN_N_892,
                fwd_n: int = FORWARD_N_892) -> tuple:
    """(verdict, criteria). Historical: gold d > 0 with NW t >= 2.0 and silver d > 0. Forward: on the first `fwd_n`
    sessions gold d > 0 with one-sided p < 0.10 and silver d > 0. Both legs are required; a leg that cannot be read
    yet is None and caps the verdict at inconclusive."""
    n = gold.get("n", 0)
    if n < min_n:
        return "inconclusive", {"n_at_least_min_n": False}
    t = gold["nw_t"]
    hist = bool(gold["d_bp_per_hour"] > 0 and t is not None and math.isfinite(t) and t >= 2.0)
    sil = bool(silver.get("n", 0) > 0 and silver["d_bp_per_hour"] > 0)
    fwd = None
    if gold_fwd.get("n", 0) >= fwd_n:
        p = gold_fwd["p_one_sided"]
        fwd = bool(gold_fwd["d_bp_per_hour"] > 0 and p is not None and p < 0.10
                   and silver_fwd.get("n", 0) > 0 and silver_fwd["d_bp_per_hour"] > 0)
    crit = {"n_at_least_min_n": True, "historical_gold_d_above_0_with_nw_t_2": hist, "historical_silver_same_sign": sil,
            "forward_250_sessions_gold_p_under_0.10_and_silver_same_sign": fwd}
    if not (hist and sil) or fwd is False:
        return "not_supported", crit
    return ("inconclusive" if fwd is None else "supported"), crit


# ------------------------------------------------------------------------------------------------ harnesses ----

ROLL_RULE = ("calendar rule: a trade date from three business days before the first notice day of the front contract "
             "(last business day of the month before its delivery month) to that contract's last trading day (third last "
             "business day of the delivery month) is in the roll zone; every night or session that touches one is "
             "dropped. Gold G, J, M, Q, Z; silver H, K, N, U, Z. Not found from price moves.")
ROLL_EVIDENCE = ("Yahoo answers 404 for expired contracts, so rolls are not dated contract by contract. Against the Dec "
                 "2026 and Feb 2027 contracts the daily GC=F close changed contract on the first notice day (5 times) "
                 "or the business day after (6 times): eleven changes, 2024-08 to 2026-11, only in the G, J, M, Q, Z cycle. One "
                 "more 40 bp step in that spread (2025-08-11) is not a contract change and lies inside a zone. The hourly "
                 "bars move one to two business days earlier, change contract inside a bar, and keep printing the old "
                 "contract for up to eight business days after first notice.")


def _missing(miss) -> tuple:
    return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")


def _hourly(archive, name: str) -> list:
    return [r["value"] for r in archive.load(name) if r.get("value")]


def _daily(archive, name: str) -> dict:
    """{ISO day: (official open, official close)}. A row whose available_at (bar time + 24 h) is later than the time
    the bundle was stored is a session that was still open at the fetch: its close is not a close, so it is dropped."""
    stored = getattr(archive.get(name), "created_at", None) or dt.datetime.now(dt.timezone.utc).isoformat()
    out = {}
    for r in archive.load(name):
        v = r.get("value") or {}
        o, c = v.get("open"), v.get("close")
        if str(r.get("available_at", "")) <= stored and o and c and o > 0 and c > 0:
            out[dt.datetime.fromtimestamp(int(v["t"]), NY).date().isoformat()] = (float(o), float(c))
    return out


def _load(archive, names: list) -> tuple:
    """(loaded bundles, names missing). A local-only bundle listed in the INDEX but not on this disk is missing."""
    miss = _need(archive, names)
    got = {}
    for b in names:
        if b in miss:
            continue
        try:
            got[b] = _daily(archive, b) if b.startswith("daily-history-") else _hourly(archive, b)
        except FileNotFoundError:
            miss.append(b)
    return got, miss


def _iso(t: int) -> str:
    return dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ")


def _sample(values) -> dict:
    ts = [int(v["t"]) for v in values]
    return {"first_bar": _iso(min(ts)), "last_bar": _iso(max(ts)), "bars": len(ts)} if ts else {"bars": 0}


def _bp(x, nd: int = 2) -> str:
    return "n/a" if x is None or not math.isfinite(x) else f"{x:+.{nd}f} bp"


def _drops(drop) -> str:
    names = {"roll_zone": "in a roll zone", "cme_holiday": "CME holiday or early close", "nyse_half_day": "NYSE half day",
             "no_futures_bar": "no futures bar at the stamp", "no_bar": "no bar at a stamp", "no_fund_bar": "no fund bar",
             "uk_bank_holiday": "UK bank holiday (kept as the placebo)", "sunday_reopen": "Sunday reopen",
             "beyond_calendar": "after the calendar lists end"}
    return ", ".join(f"{drop[k]} {names[k]}" for k in names if drop.get(k)) or "none"


def _guards(stamps: dict):
    """A reason to stop before any return is read, or None."""
    if not stamps["start_stamped"]:
        return (f"stamp check failed: {stamps['bars_at_1700']} bars at 17:00 and {stamps['bars_at_1800']} at 18:00 against "
                f"{stamps['bars_at_1600']} at 16:00, so the bars cannot be read as start stamped")
    return None


BUNDLES_893 = ["daily-history-GLD", "daily-history-SLV", "hourly-GC-F", "hourly-GLD", "hourly-SI-F"]
BUNDLES_938 = ["hourly-GC-F"]
BUNDLES_892 = ["hourly-GC-F", "hourly-SI-F"]

NOT_DONE_893 = ["the forward leg: r_fut(16:00 to 09:30) from 5-minute bars against the GLD opening mid (no 5-minute futures "
                "bars and no opening quotes are archived for it), so the 09:00 to 09:30 gap is disclosed, not closed",
                "nights before 2024-08-01: Yahoo's 60-minute window had rolled past them when the bars were first stored",
                "contract-by-contract roll dating: Yahoo no longer serves expired contracts"]
CHOICES_893 = [
    "Roll rule: " + ROLL_RULE,
    "A CME holiday or early-close date anywhere from the first session to the next drops the night; so does an NYSE half "
    "day at either end.",
    "Prices are read only from bars stamped exactly 16:00 and 09:00 New York time; a missing bar drops the night and a "
    "zero-volume bar with one price is not a bar.",
    "The fund's official close and open are Yahoo's daily bars; a daily bar stored while its session was open is dropped; "
    "hourly-GLD is a check only.",
    "Percentile circular block bootstrap of the mean, block 5, 10,000 draws, 5th and 95th percentiles; the difference is "
    "bootstrapped as one paired series.",
    "Supported needs all of: m_fut > 0 with its 90% lower bound above 0; d under 2 bp; d's 90% interval strictly inside "
    "+-4 bp; and d not above 0 at 90% (the wrapper reading would contradict 'GLD adds nothing': that case is inconclusive).",
    "The verdict is on gold. Silver against SLV is reported the same way and judges nothing.",
    "The 5-minute forward leg is a registered statistic, not a pass criterion: it is listed as not done.",
    "2025-01-09 (NYSE shut for a day of mourning, COMEX open) is not a CME holiday: the night across it is kept.",
]


def b20_gold_fut_vs_gld_night(archive):
    """T-893: gold futures 16:00 to 09:00 against GLD close to open on the same nights; silver reported."""
    got, miss = _load(archive, BUNDLES_893)
    if miss:
        return _missing(miss)
    gz, sz = roll_zones(GOLD_MONTHS), roll_zones(SILVER_MONTHS)
    gb, sb = et_bars(got["hourly-GC-F"]), et_bars(got["hourly-SI-F"])
    stamps, seams = stamp_check(gb), seam_check(got["hourly-GC-F"], gz)
    stat = {"sample": _sample(got["hourly-GC-F"]), "silver_sample": _sample(got["hourly-SI-F"]), "registered_start": "2024-07-28",
            "stamp_check": stamps, "mixing_check": {"gold": seams, "silver": seam_check(got["hourly-SI-F"], sz)},
            "roll_rule": ROLL_RULE, "roll_evidence": ROLL_EVIDENCE, "choices": CHOICES_893, "not_done": NOT_DONE_893}
    stop = _guards(stamps)
    if stop:
        return _out(stat, 0, "inconclusive", stop)
    grows, gdrop = night_rows(gb, got["daily-history-GLD"], gz)
    srows, sdrop = night_rows(sb, got["daily-history-SLV"], sz)
    g, s = overnight_stat(grows), overnight_stat(srows, seed=1)
    g["dropped"], s["dropped"] = dict(gdrop), dict(sdrop)
    hb = {}
    for v in got["hourly-GLD"]:
        if v.get("volume") and v.get("open") and v.get("close"):
            t = dt.datetime.fromtimestamp(int(v["t"]), NY)
            hb[(t.date().isoformat(), t.hour * 100 + t.minute)] = (float(v["open"]), float(v["close"]))
    etf = got["daily-history-GLD"]
    eo = [abs(hb[(d, 930)][0] / etf[d][0] - 1) * 1e4 for d in etf if (d, 930) in hb]
    ec = [abs(hb[(d, 1530)][1] / etf[d][1] - 1) * 1e4 for d in etf if (d, 1530) in hb]
    stat.update({"gold": g, "silver": s,
                 "gld_hourly_check": {"sessions": len(eo), "mean_abs_open_gap_bp": float(np.mean(eo)) if eo else None,
                                      "mean_abs_close_gap_bp": float(np.mean(ec)) if ec else None,
                                      "note": "official open against the open of the 09:30 bar, official close against the close of the 15:30 bar"}})
    n = g.get("n", 0)
    verdict, crit = verdict_893(g, MIN_N_893)
    stat["criteria"] = crit
    first = stat["sample"].get("first_bar", "")[:10]
    head = (f"The stored bars start {first}, not the registered 2024-07-28. Yahoo's hourly GC=F is not one contract around a "
            f"roll ({seams['in_roll_zone']} bars open {SEAM_BP:.0f} bp or more from the bar before inside the roll zones, "
            f"{seams['outside_roll_zone']} outside), so nights touching a trade date from three business days before a first "
            f"notice day to the old contract's last trading day are dropped. Gold nights dropped: {_drops(gdrop)}.")
    if not n:
        return _out(stat, 0, "inconclusive", f"0 gold nights < min_n {MIN_N_893}. {head}")
    num = (f"On {n} nights ({g['first_night']} to {g['last_night']}) gold futures 16:00 to 09:00 averaged {g['m_fut_bp']:+.2f} bp "
           f"(90% {g['m_fut_ci90_bp'][0]:+.2f} to {g['m_fut_ci90_bp'][1]:+.2f}), GLD close to open {g['m_fund_bp']:+.2f} bp, GLD "
           f"minus futures {g['d_bp']:+.2f} bp (90% {g['d_ci90_bp'][0]:+.2f} to {g['d_ci90_bp'][1]:+.2f}).")
    sil = (f" Silver, reported: {s['n']} nights, futures {s['m_fut_bp']:+.2f} bp (90% {s['m_fut_ci90_bp'][0]:+.2f} to "
           f"{s['m_fut_ci90_bp'][1]:+.2f}), SLV minus futures {s['d_bp']:+.2f} bp (90% {s['d_ci90_bp'][0]:+.2f} to "
           f"{s['d_ci90_bp'][1]:+.2f})." if s.get("n") else " Silver: no clean night.")
    gap = (f" Not done: the 5-minute forward leg and the opening quote, so the 09:00 to 09:30 gap is open (futures 09:00 to "
           f"10:00 averaged {g['fut_0900_to_1000_bp']:+.2f} bp on these nights)." if g.get("fut_0900_to_1000_bp") is not None
           else " Not done: the 5-minute forward leg and the opening quote, so the 09:00 to 09:30 gap is open.")
    if seams["outside_roll_zone"]:
        verdict = "inconclusive"
        num = f"Contract mixing outside the roll zones on {', '.join(seams['outside_days'])}: the calendar rule does not cover it. " + num
    if n < MIN_N_893:
        return _out(stat, n, "inconclusive", f"{n} clean gold nights < min_n {MIN_N_893}. {head} {num}{sil}{gap}")
    tail = {"supported": "Every reading of the claim holds: the metal drifts and GLD adds nothing measurable.",
            "not_supported": "Failed: " + "; ".join(k.replace("_", " ") for k, v in crit.items() if v is False and not k.startswith("wrapper")) + ".",
            "inconclusive": ("The data are mixed outside the roll zones: no verdict." if seams["outside_roll_zone"] else
                             "The metal drifts and the fund adds under 2 bp, but the difference is itself above zero at 90%: "
                             "the readings conflict, so no verdict.")}[verdict]
    return _out(stat, n, verdict, f"{num} {tail} {head}{sil}{gap}")


NOT_DONE_938 = ["sessions before 2024-08-01: Yahoo's 60-minute window had rolled past them when the bars were first stored",
                "the family steps (Benjamini-Hochberg at q 0.10 over the Overnight family, Holm over this lane's kept rows): "
                "the harness reports the one-sided p for them",
                "contract-by-contract roll dating: Yahoo no longer serves expired contracts"]
CHOICES_938 = [
    "Roll rule: " + ROLL_RULE,
    "The auction bar is the bar that holds 10:30 London time, from the tz database: 05:00 New York, 06:00 while the US is "
    "on daylight time and the UK is not.",
    "A session needs four bars in a row at their own stamps (the bar before, the auction bar and the two after); a missing "
    "bar drops it.",
    "d is the mean over sessions of the auction-bar return minus the average of the two neighbouring bars' returns on the "
    "same session.",
    "Newey-West t with 5 lags (the house setting; equal to floor(4 (n/100)^(2/9)) for n from 273 to 619).",
    "Halves are the first n // 2 sessions and the rest, by date; both m_auc and d must be negative in each.",
    "UK bank holidays are out of the test and are reported as the no-auction placebo; CME holiday and early-close dates "
    "are dropped.",
    "The family corrections are not applied here.",
]


def b20_gold_am_auction_hour(archive):
    """T-938: the hourly bar that holds the 10:30 London auction against its two neighbours."""
    got, miss = _load(archive, BUNDLES_938)
    if miss:
        return _missing(miss)
    gz = roll_zones(GOLD_MONTHS)
    gb = et_bars(got["hourly-GC-F"])
    stamps, seams = stamp_check(gb), seam_check(got["hourly-GC-F"], gz)
    stat = {"sample": _sample(got["hourly-GC-F"]), "registered_start": "2024-07", "stamp_check": stamps,
            "mixing_check": {"gold": seams}, "roll_rule": ROLL_RULE, "roll_evidence": ROLL_EVIDENCE, "choices": CHOICES_938,
            "not_done": NOT_DONE_938}
    stop = _guards(stamps)
    if stop:
        return _out(stat, 0, "inconclusive", stop)
    rows, placebo, drop = auction_rows(gb, gz)
    s = auction_stat(rows)
    s["dropped"] = dict(drop)
    pa = np.array([r["auc"] for r in placebo])
    stat.update({"auction": s, "uk_holiday_placebo": {"n": len(placebo), "same_bar_bp": float(pa.mean() * 1e4) if len(pa) else None,
                                                      "days": [r["day"] for r in placebo]}})
    n = s.get("n", 0)
    verdict, crit = verdict_938(s, MIN_N_938)
    stat["criteria"] = crit
    first = stat["sample"].get("first_bar", "")[:10]
    head = (f"The stored bars start {first}, not July 2024. Yahoo's hourly GC=F is not one contract around a roll "
            f"({seams['in_roll_zone']} bars open {SEAM_BP:.0f} bp or more from the bar before inside the roll zones, "
            f"{seams['outside_roll_zone']} outside), so sessions on a trade date from three business days before a first "
            f"notice day to the old contract's last trading day are dropped. Sessions dropped: {_drops(drop)}.")
    if not n:
        return _out(stat, 0, "inconclusive", f"0 sessions < min_n {MIN_N_938}. {head}")
    hv, nb, mm, ow = s["halves"], s["neighbours"], s["mismatch_weeks"], s["other_weeks"]
    num = (f"On {n} sessions ({s['first_session']} to {s['last_session']}) the auction bar returned {s['m_auc_bp']:+.2f} bp "
           f"(NW t {s['nw_t_auc']:.2f}, one-sided p {s['p_one_sided']:.3f}); minus its neighbours {s['d_bp']:+.2f} bp (NW t "
           f"{s['nw_t_d']:.2f}); the bar before {nb['before_bp']:+.2f} bp, the bar after {nb['after_bp']:+.2f} bp; halves "
           f"{hv[0]['m_auc_bp']:+.2f} / {hv[1]['m_auc_bp']:+.2f} bp (minus neighbours {hv[0]['d_bp']:+.2f} / {hv[1]['d_bp']:+.2f}).")
    rep = (f" Reported, not judged: the 06:00 bar minus the 05:00 bar is {_bp(mm['bar_0600_minus_0500_bp'])} in {mm['n']} "
           f"mismatch-week sessions and {_bp(ow['bar_0600_minus_0500_bp'])} in {ow['n']} others; on {len(placebo)} UK bank "
           f"holidays with no auction the same bar returned {_bp(stat['uk_holiday_placebo']['same_bar_bp'])}. The family "
           f"corrections are not applied.")
    if seams["outside_roll_zone"]:
        verdict = "inconclusive"
        num = f"Contract mixing outside the roll zones on {', '.join(seams['outside_days'])}: the calendar rule does not cover it. " + num
    if n < MIN_N_938:
        return _out(stat, n, "inconclusive", f"{n} clean sessions < min_n {MIN_N_938}. {head} {num}{rep}")
    tail = {"supported": "The auction bar is negative with t at most -2.0, below its neighbours, in both halves.",
            "not_supported": "Failed: " + "; ".join(k.replace("_", " ") for k, v in crit.items() if v is False) + ".",
            "inconclusive": "The data are mixed outside the roll zones: no verdict."}[verdict]
    return _out(stat, n, verdict, f"{num} {tail} {head}{rep}")


NOT_DONE_892 = ["the forward leg: 250 sessions that start after 2026-12-18 do not exist yet",
                "sessions before 2024-08-01: Yahoo's 60-minute window had rolled past them when the bars were first stored",
                "contract-by-contract roll dating: Yahoo no longer serves expired contracts"]
CHOICES_892 = [
    "Roll rule: " + ROLL_RULE + " A session belongs to the trade date it ends on.",
    "Sunday-evening sessions are excluded (the registered 'Sunday reopen'), which leaves four sessions a week; min_n 600 is "
    "kept as registered.",
    "No bar opens at 17:00 New York time (Globex is shut 17:00 to 18:00), so the 17:00 price is the close of the 16:00 bar. "
    "Every other price is a bar open. The other reading, the open of the next 18:00 bar, would put the one-hour halt into "
    "the 15-hour window; which of the two is harder to pass cannot be known without the data, so the registered window "
    "was kept.",
    "A session that starts or ends on a CME holiday or early-close date is excluded, the reopen after a holiday included.",
    "A session needs the bars stamped 18:00, 02:00 and 16:00; a missing bar drops it.",
    "Newey-West t with 5 lags; one-sided p from the normal.",
    "Historical sessions start on or before 2026-12-18; the forward leg is the first 250 sessions that start after it, "
    "judged by the same statistic with one-sided p < 0.10, and silver must have the same sign in each leg.",
    "Holm over two metals at one-sided 5% is implied by gold's t >= 2.0 (2 x 0.0228 < 0.05); adjusted p-values are reported.",
    "The mixing check that can cap the verdict reads gold's bars; silver's count is reported beside it.",
    "Reported net Asia long: one tick plus an assumed 5.00 USD a contract per round trip (gold 0.15 USD/oz, silver 0.006 "
    "USD/oz); the registration names no commission.",
]


def b20_gold_asia_window(archive):
    """T-892: per-hour return 18:00 to 02:00 minus 02:00 to 17:00, gold judged, silver same sign, forward leg counted."""
    got, miss = _load(archive, BUNDLES_892)
    if miss:
        return _missing(miss)
    gz, sz = roll_zones(GOLD_MONTHS), roll_zones(SILVER_MONTHS)
    gb, sb = et_bars(got["hourly-GC-F"]), et_bars(got["hourly-SI-F"])
    stamps, seams = stamp_check(gb), seam_check(got["hourly-GC-F"], gz)
    stat = {"sample": _sample(got["hourly-GC-F"]), "registered_start": "2024-07-28", "stamp_check": stamps,
            "mixing_check": {"gold": seams, "silver": seam_check(got["hourly-SI-F"], sz)}, "roll_rule": ROLL_RULE,
            "roll_evidence": ROLL_EVIDENCE, "choices": CHOICES_892, "not_done": NOT_DONE_892}
    stop = _guards(stamps)
    if stop:
        return _out(stat, 0, "inconclusive", stop)
    grows, gdrop = session_rows(gb, gz, COST_GOLD)
    srows, sdrop = session_rows(sb, sz, COST_SILVER)
    gh, gf, gseen = split_forward(grows, FORWARD_AFTER_892, FORWARD_N_892)
    sh, sf, _ = split_forward(srows, FORWARD_AFTER_892, FORWARD_N_892)
    g, s, gfs, sfs = asia_stat(gh), asia_stat(sh), asia_stat(gf), asia_stat(sf)
    g["dropped"], s["dropped"] = dict(gdrop), dict(sdrop)
    stat.update({"gold": g, "silver": s, "forward": {"after": FORWARD_AFTER_892, "sessions_so_far": gseen, "needed": FORWARD_N_892,
                                                    "gold": gfs, "silver": sfs}})
    if g.get("p_one_sided") is not None and s.get("p_one_sided") is not None:
        stat["holm_p"] = dict(zip(("gold", "silver"), holm2(g["p_one_sided"], s["p_one_sided"])))
    n = g.get("n", 0)
    verdict, crit = verdict_892(g, s, gfs, sfs, MIN_N_892, FORWARD_N_892)
    stat["criteria"] = crit
    first = stat["sample"].get("first_bar", "")[:10]
    head = (f"The stored bars start {first}, not the registered 2024-07-28. Yahoo's hourly GC=F is not one contract around a "
            f"roll ({seams['in_roll_zone']} bars open {SEAM_BP:.0f} bp or more from the bar before inside the roll zones, "
            f"{seams['outside_roll_zone']} outside), so sessions on a trade date from three business days before a first notice "
            f"day to the old contract's last trading day are dropped. Sessions dropped: {_drops(gdrop)}.")
    fwd = (f" The forward leg has {gseen} of {FORWARD_N_892} sessions after {FORWARD_AFTER_892}; the pass needs both legs, so the "
           f"theory cannot be supported yet.")
    if not n:
        return _out(stat, 0, "inconclusive", f"0 historical sessions < min_n {MIN_N_892}. {head}{fwd}")
    num = (f"On {n} historical sessions ({g['first_session']} to {g['last_session']}) gold made {g['asia_bp_per_hour']:+.3f} bp an "
           f"hour over 18:00 to 02:00 and {g['rest_bp_per_hour']:+.3f} bp an hour over 02:00 to 17:00: d {g['d_bp_per_hour']:+.3f} bp "
           f"an hour, NW t {g['nw_t']:.2f} (bar: d > 0 with t >= 2.0). The 17:00 price is the close of the 16:00 bar. The Asia long "
           f"made {g['asia_long_gross_bp']:+.2f} bp a session before costs and {g['asia_long_net_bp']:+.2f} bp after one tick plus "
           f"5 USD a contract (reported).")
    sil = (f" Silver: {s['n']} sessions, d {s['d_bp_per_hour']:+.3f} bp an hour, NW t {s['nw_t']:.2f}." if s.get("n")
           else " Silver: no clean session.")
    if seams["outside_roll_zone"]:
        verdict = "inconclusive"
        num = f"Contract mixing outside the roll zones on {', '.join(seams['outside_days'])}: the calendar rule does not cover it. " + num
    if n < MIN_N_892:
        return _out(stat, n, "inconclusive", f"{n} historical sessions < min_n {MIN_N_892}. {head} {num}{sil}{fwd}")
    tail = {"supported": "Both legs pass for gold and silver has the same sign in each.",
            "not_supported": "Failed: " + "; ".join(k.replace("_", " ") for k, v in crit.items() if v is False) + ".",
            "inconclusive": ("The data are mixed outside the roll zones: no verdict." if seams["outside_roll_zone"] else
                             "The historical leg passes; no verdict until the forward leg exists.")}[verdict]
    return _out(stat, n, verdict, f"{num}{sil} {tail} {head}{fwd if crit.get('forward_250_sessions_gold_p_under_0.10_and_silver_same_sign') is None else ''}")


HARNESSES = {"b20_gold_fut_vs_gld_night": b20_gold_fut_vs_gld_night, "b20_gold_am_auction_hour": b20_gold_am_auction_hour,
             "b20_gold_asia_window": b20_gold_asia_window}
THEORY_MAP = {"T-893": "b20_gold_fut_vs_gld_night", "T-938": "b20_gold_am_auction_hour", "T-892": "b20_gold_asia_window"}
BUNDLES = {"b20_gold_fut_vs_gld_night": BUNDLES_893, "b20_gold_am_auction_hour": BUNDLES_938, "b20_gold_asia_window": BUNDLES_892}
