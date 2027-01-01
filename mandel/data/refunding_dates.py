"""Release day of every quarterly refunding policy statement the Treasury lists: python3 -m mandel.data.refunding_dates  (one page every 1.5 seconds; a 401, 403 or 429 ends the run)."""

from __future__ import annotations

import re
import time
from datetime import datetime, timezone

import httpx

from mandel.archive import Archive

HOME = "https://home.treasury.gov"
LIST = HOME + "/policy-issues/financing-the-government/quarterly-refunding/quarterly-refunding-archives/official-remarks-on-quarterly-refunding-by-calendar-year"
NAME = "treasury-refunding-statements"


def listed(page: str) -> list:
    """[(year, quarter, path)] from the archive table, newest first."""
    out, year = [], None
    for m in re.finditer(r"<th colspan=\"?4\"?[^>]*>\s*(?:<p>)?\s*(\d{4})|<a[^>]*href=\"?([^\">\s]*press-releases/[a-z]+-?\d+)[^>]*>\s*(\d)(?:st|nd|rd|th) Quarter", page):
        if m.group(1):
            year = int(m.group(1))
        elif year:
            out.append((year, int(m.group(3)), m.group(2)))
    return out


def release_day(page: str):
    """The press release's own date, from its first <time datetime=...>."""
    m = re.search(r"<time[^>]*datetime=\"?(\d{4}-\d{2}-\d{2})", page)
    return m.group(1) if m else None


def main(since: int = 2009) -> None:
    rows = []
    with httpx.Client(timeout=30, follow_redirects=True) as c:
        def get(u):
            time.sleep(1.5)
            r = c.get(u)
            if r.status_code in (401, 403, 429):
                raise SystemExit(f"refused: {r.status_code}")
            return r.text if r.status_code == 200 else ""
        for y, q, path in listed(get(LIST)):
            if y < since:
                continue
            p = get(HOME + path if path.startswith("/") else path)
            d = release_day(p)
            t = re.search(r"<title>(.*?)</title>", p, re.S)
            rows.append({"key": f"{y}Q{q}", "kind": "event", "source": "home.treasury.gov", "observed_at": f"{d or f'{y}-01-01'}T12:30:00+00:00", "available_at": datetime.now(timezone.utc).isoformat(),
                         "value": {"year": y, "quarter": q, "day": d, "path": path, "title": t and re.sub(r"\s+", " ", t.group(1)).strip()}})
            print(y, q, d, path, flush=True)
    Archive().store(NAME, kind="data", rows=rows, recipe="python3 -m mandel.data.refunding_dates", tags=["treasury", "calendar", "T-779"], schema={"value": "year, quarter, day, path, title"})


if __name__ == "__main__":
    main()
