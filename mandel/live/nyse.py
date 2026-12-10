"""
NYSE sessions, offline: the full-day holidays as a static table. No I/O, standard library only.
===============================================================================================

The tracker has to say, from a journal alone and long after the fact, whether a closed round trip was the holding its
rule asks for: was this opening sale on the session right after the purchase, and which sessions lie between two
closes? The runner answers that from Alpaca's /v2/calendar at decision time; the tracker runs off the box, without
keys, so it reads this table.

Source: https://www.nyse.com/markets/hours-calendars (read 2026-12-10), which lists 2026, 2027 and 2028. Only FULL-DAY
closures are here. Early closes (13:00 on 2026-11-27, 2026-12-24, 2027-11-26, 2028-07-03 and 2028-11-24) are sessions
and need no entry: a day either has a close or it does not.

Two limits, both deliberate:
  * a day outside the table's years raises LookupError. A weekday-only guess would be wrong at every holiday, silently;
    the caller must treat an unknown day as unknown. Extend HOLIDAYS when NYSE publishes a new year.
  * an unscheduled closure (a day of mourning, a storm) is not in a static table. The session after it then reads as one
    day late, so a trip across it is booked as an outage trip: reported apart, never lost.
"""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta, timezone
from typing import Optional
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
SOURCE = "https://www.nyse.com/markets/hours-calendars"

# New Year's Day, Martin Luther King Jr. Day, Washington's Birthday, Good Friday, Memorial Day, Juneteenth, Independence
# Day, Labor Day, Thanksgiving Day, Christmas Day, in the order NYSE lists them. A holiday on a Saturday is observed the
# Friday before (2026-07-03, 2027-06-18, 2027-12-24) and one on a Sunday the Monday after (2027-07-05). The exception is
# on the page too: New Year's Day 2028 falls on a Saturday and is NOT observed, so 2027-12-31 is a session and 2028 has
# nine holidays.
HOLIDAYS = {
    2026: ("2026-01-01", "2026-01-19", "2026-02-16", "2026-04-03", "2026-05-25", "2026-06-19", "2026-07-03", "2026-09-07",
           "2026-11-26", "2026-12-25"),
    2027: ("2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26", "2027-05-31", "2027-06-18", "2027-07-05", "2027-09-06",
           "2027-11-25", "2027-12-24"),
    2028: ("2028-01-17", "2028-02-21", "2028-04-14", "2028-05-29", "2028-06-19", "2028-07-04", "2028-09-04", "2028-11-23",
           "2028-12-25"),
}
_CLOSED = {y: frozenset(date.fromisoformat(d) for d in days) for y, days in HOLIDAYS.items()}


def is_session(day: date) -> bool:
    """True when NYSE holds a session on ``day`` (a weekday that is not a full-day holiday). LookupError for a year the
    table does not carry: never a guess."""
    if day.year not in _CLOSED:
        raise LookupError(f"no NYSE holiday table for {day.year} (mandel/live/nyse.py carries {min(_CLOSED)}-{max(_CLOSED)})")
    return day.weekday() < 5 and day not in _CLOSED[day.year]


def next_session(day: date) -> date:
    """The first session strictly after ``day``."""
    d = day + timedelta(days=1)
    while not is_session(d):
        d += timedelta(days=1)
    return d


def sessions_between(first: date, last: date) -> list[date]:
    """The sessions strictly between two days, oldest first (none when ``last`` is not after ``first``)."""
    out, d = [], first + timedelta(days=1)
    while d < last:
        if is_session(d):
            out.append(d)
        d += timedelta(days=1)
    return out


_TS = re.compile(r"(\d{4}-\d{2}-\d{2})[T ](\d{2}:\d{2}:\d{2})(?:\.\d+)?(Z|[+-]\d{2}:?\d{2})$")


def instant(ts) -> Optional[datetime]:
    """A broker or journal timestamp (2026-10-27T19:44:08.528720542Z, 2026-11-16T20:44:07.563285+00:00) as an aware
    datetime, whole seconds, or None when it is missing or cannot be read. Alpaca serves up to nine fractional digits
    and 'Z', neither of which Python 3.10's fromisoformat takes; a timestamp without an offset is None, never read as
    local time (alpaca.parse_ts has the same rule; this module must import without httpx)."""
    m = _TS.fullmatch(str(ts).strip()) if ts else None
    if not m:
        return None
    off = m.group(3)
    try:
        tz = timezone.utc if off == "Z" else timezone((1 if off[0] == "+" else -1) * timedelta(hours=int(off[1:3]), minutes=int(off[-2:])))
        return datetime.fromisoformat(f"{m.group(1)}T{m.group(2)}").replace(tzinfo=tz)
    except ValueError:
        return None


def ny_date(ts) -> Optional[str]:
    """The New York calendar date (YYYY-MM-DD) of a timestamp ``instant`` can read, else None."""
    t = instant(ts)
    return t.astimezone(ET).date().isoformat() if t else None
