"""SPDR Gold Shares (GLD) daily NAV and premium/discount history from SSGA (keyless), for T-935."""
from __future__ import annotations

import datetime as dt
import io
import urllib.request

BASE = "https://www.ssga.com/library-content/products/fund-data/etfs/us/"


def _rows(name: str) -> list[tuple]:
    import openpyxl
    req = urllib.request.Request(BASE + name, headers={"User-Agent": "mandel-research"})
    data = urllib.request.urlopen(req, timeout=120).read()
    ws = openpyxl.load_workbook(io.BytesIO(data), read_only=True).active
    out = []
    for r in ws.iter_rows(values_only=True):
        if not r or not isinstance(r[0], str):
            continue
        try:
            day = dt.datetime.strptime(r[0], "%d-%b-%Y").date().isoformat()  # noqa: DTZ007 (a calendar date)
        except ValueError:
            continue
        out.append((day, *r[1:4]))
    return out


def fetch_gld(store=None) -> dict:
    from mandel.archive import Archive
    archive = store or Archive()
    nav = _rows("navhist-us-en-gld.xlsx")
    prem = {d: v for d, v, *_ in _rows("pdhist-us-en-gld.xlsx") if isinstance(v, (int, float))}
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    rows = [{"source": "ssga", "kind": "nav", "key": d, "observed_at": now, "available_at": now,
             "value": {"day": d, "nav": float(n), "premium_pct": prem.get(d)}}
            for d, n, *_ in nav if isinstance(n, (int, float))]
    archive.store("ssga-gld-nav", "data", rows,
                  recipe="mandel.data.ssga_nav.fetch_gld(): SSGA navhist-us-en-gld.xlsx and pdhist-us-en-gld.xlsx (keyless)",
                  tags=["ssga", "gold", "nav", "T-935"], in_git=False,
                  schema="value = {day, nav (USD per share, LBMA PM strike), premium_pct (4 PM close vs iNAV, percent; 2025 on)}")
    return {"rows": len(rows), "premium_rows": len(prem), "first": min(r["key"] for r in rows), "last": max(r["key"] for r in rows)}


if __name__ == "__main__":
    print(fetch_gld())
