"""Binance's public monthly files of one-minute BTCUSDT candles, closes only, for T-1051 (keyless, local only).

    python3 -m mandel.data.binance_minutes 2022 2026      first and last year

https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1m/BTCUSDT-1m-YYYY-MM.zip, each checked against its .CHECKSUM file.
One row a UTC day: 1,440 closes in order, null where a minute is missing or nothing traded. From 2025 the files count time in microseconds.
"""
from __future__ import annotations

import hashlib
import io
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone

URL = "https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1m/BTCUSDT-1m-{}.zip"
name = lambda y: f"binance-minutes-BTCUSDT-{y}"


def parse(text: str) -> dict:
    """{UTC day number: 1,440 closes}"""
    out: dict = {}
    for line in text.splitlines():
        x = line.split(",")
        if not x[0].isdigit():
            continue
        t = int(x[0]) // (1_000_000 if len(x[0]) > 13 else 1000)
        if t % 60 == 0 and float(x[5]) > 0:
            out.setdefault(t // 86400, [None] * 1440)[t % 86400 // 60] = float(x[4])
    return out


def month(m: str) -> dict:
    import httpx
    with httpx.Client(timeout=90, headers={"User-Agent": "research-candle-reader/1.0"}) as c:
        z, s = c.get(URL.format(m)), c.get(URL.format(m) + ".CHECKSUM")
        z.raise_for_status()
        s.raise_for_status()
    if hashlib.sha256(z.content).hexdigest() != s.text.split()[0]:
        raise SystemExit(f"{m}: the file does not match its checksum")
    f = zipfile.ZipFile(io.BytesIO(z.content))
    return parse(f.read(f.namelist()[0]).decode())


def main(first: int, last: int) -> None:
    from mandel.archive import Archive
    A, today = Archive(), datetime.now(timezone.utc).date()
    iso = lambda d: datetime.fromtimestamp(d * 86400, timezone.utc).isoformat()
    for y in range(first, last + 1):
        ms = [f"{y}-{m:02d}" for m in range(1, 13) if date(y, m, 1) < today.replace(day=1)]
        with ThreadPoolExecutor(4) as ex:
            days = {k: v for d in ex.map(month, ms) for k, v in d.items()}
        rows = [{"source": "data.binance.vision", "kind": "closes1m", "key": f"BTCUSDT-{iso(d)[:10]}", "observed_at": iso(d), "available_at": iso(d + 1), "value": {"day": d, "close": days[d]}} for d in sorted(days)]
        e = A.store(name(y), kind="data", rows=rows, in_git=False, tags=["crypto", "binance", "T-1051"], recipe=f"python3 -m mandel.data.binance_minutes {y} {y}", schema="value = {day (days since 1970), close: 1,440 one-minute closes, candle stamped by its start}")
        print(e.name, e.rows, "days")


if __name__ == "__main__":
    main(int(sys.argv[1]), int(sys.argv[2]))
