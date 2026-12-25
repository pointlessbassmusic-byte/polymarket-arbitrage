"""T-1063: what the overnight venue (Blue Ocean, feed=boats) quotes at five fixed times. Derived rows only.

Step 0, 2026-12-25: the free plan answers feed=boats back to at least 2025-06-10, and sizes are single shares.
A row is the first valid quote within 60 s after the mark: half-spread in bp and the smaller of the two sizes. No quote
is kept as nulls and enters the medians as an infinite spread and no size.  python3 -m mandel.data.night_boats OUT FIRST LAST"""

from __future__ import annotations

import json
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

from mandel.data.alpaca_quotes import ET, _iso, spread_bp
from mandel.data.night_marks import Pace, Reader, pick
from mandel.live.nyse import sessions_between

FUNDS = ("QQQ", "IWM", "SPY", "GLD", "QQQM", "SLV", "GDX", "TLT", "SOXL", "TQQQ")
MARKS = (("20:30", 1), ("22:00", 1), ("00:00", 0), ("02:00", 0), ("03:30", 0))
FIRST_VALID_S = 60


def cell(quotes: list, at: datetime) -> dict:
    hit = pick(quotes, at, "after")
    if not hit:
        return {"half_bp": None, "size": None}
    q = hit[1]
    return {"half_bp": round(spread_bp(q) / 2, 3), "size": min(q.get("bs") or 0, q.get("as") or 0)}


def night(get, day: str) -> list:
    """The rows of the night that ends on the morning of ``day``."""
    rows = []
    for name, back in MARKS:
        d = date.fromisoformat(day) - timedelta(days=back)
        at = datetime(d.year, d.month, d.day, int(name[:2]), int(name[3:]), tzinfo=ET)
        got = {}
        for width in (2, FIRST_VALID_S):                                   # a short window first: the liquid funds quote every few milliseconds
            for s in [s for s in FUNDS if s not in got]:
                r = get(symbols=s, start=_iso(at), end=_iso(at + timedelta(seconds=width)), limit=200, feed="boats")
                if pick((r.get("quotes") or {}).get(s), at, "after"):
                    got[s] = r["quotes"][s]
        rows += [{"d": day, "mark": name, "s": s, **cell(got.get(s), at)} for s in FUNDS]
    return rows


def main(out: Path, first: str, last: str, per_minute: float = 30) -> None:
    days = [d.isoformat() for d in sessions_between(date.fromisoformat(first) - timedelta(days=1), date.fromisoformat(last) + timedelta(days=1))]
    done = {json.loads(x)["d"] for x in out.read_text().splitlines()} if out.exists() else set()
    rd = Reader(Pace(per_minute))
    for d in days:
        if d not in done:
            rows = night(rd.get, d)
            with out.open("a") as f:
                f.write("".join(json.dumps(r) + "\n" for r in rows))
    print("complete", len(days), rd.pace.calls)


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2], sys.argv[3])
