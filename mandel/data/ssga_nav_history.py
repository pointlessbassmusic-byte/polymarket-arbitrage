"""State Street's daily net asset value files for its ETFs, one bundle a fund (``ssga-nav-history-<SYM>``). Local only: (c) State Street, not for passing on.
Usage: python3 -m mandel.data.ssga_nav_history SRLN,JNK,SJNK,HYMB  (one keyless request a fund, no retry)"""

from __future__ import annotations

import io
import sys
import time
from datetime import datetime, timedelta

URL = "https://www.ssga.com/library-content/products/fund-data/etfs/us/navhist-us-en-{}.xlsx"


def parse(content: bytes) -> list:
    """[(ISO day, value)] oldest first."""
    import openpyxl
    out = []
    for r in openpyxl.load_workbook(io.BytesIO(content), read_only=True, data_only=True).active.iter_rows(values_only=True):
        try:
            out.append((datetime.strptime(str(r[0]), "%d-%b-%Y").date().isoformat(), float(r[1])))
        except (TypeError, ValueError):
            continue
    return sorted(set(out))


def rows(sym: str, V: list) -> list:
    nxt = lambda d: (datetime.fromisoformat(d) + timedelta(days=1)).strftime("%Y-%m-%dT00:00:00+00:00")
    return [{"source": "ssga", "kind": "nav", "key": sym, "observed_at": f"{d}T21:00:00+00:00", "available_at": nxt(d), "value": {"symbol": sym, "day": d, "nav": x}} for d, x in V]


def main(symbols: list) -> None:
    import httpx

    from mandel.archive import Archive
    a = Archive()
    for s in symbols:
        r = httpx.get(URL.format(s.lower()), timeout=60, follow_redirects=True)
        if r.status_code != 200:
            print(s, r.status_code, "stopped")
            return
        V = parse(r.content)
        a.store(f"ssga-nav-history-{s}", kind="data", rows=rows(s, V), recipe=f"mandel.data.ssga_nav_history {s}", tags=["ssga", "nav", "local-only"], schema="kind nav: value = {symbol, day, nav}", in_git=False)
        print(s, len(V), V[0], V[-1])
        time.sleep(2)


if __name__ == "__main__":
    main(sys.argv[1].split(","))
