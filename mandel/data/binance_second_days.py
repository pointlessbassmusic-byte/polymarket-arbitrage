"""Binance one-second closes for whole days, one bundle a coin and month (``binance-1s-<PAIR>-<YYYY-MM>``), from the public daily files, each checked against its
.CHECKSUM. One row a day: 86,400 closes as whole ten-thousandths, the first in full and then the steps; ``absent`` lists seconds the file lacks, which carry the
last close. A close stamped s is the last trade inside second s, so it is known at s + 1.
Usage: python3 -m mandel.data.binance_second_days BTCUSDT 2026-01 2026-12 [last day]"""

from __future__ import annotations

import hashlib
import io
import sys
import urllib.error
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

import numpy as np

URL = "https://data.binance.vision/data/spot/daily/klines/{0}/1s/{0}-1s-{1}.zip"
SCALE = 10000


def bundle(pair: str, month: str) -> str:
    return f"binance-1s-{pair}-{month}"


def months(a: str, b: str) -> list:
    y, m, out = int(a[:4]), int(a[5:]), []
    while (k := f"{y}-{m:02d}") <= b:
        out.append(k)
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def parse(csv: bytes, day: str) -> tuple:
    """(whole-number closes for each second, absent seconds)."""
    t0 = int(datetime.fromisoformat(day + "T00:00:00+00:00").timestamp())
    a = np.loadtxt(io.BytesIO(csv), delimiter=",", usecols=(0, 4), ndmin=2, skiprows=0 if csv[:1].isdigit() else 1)
    s = (a[:, 0] / (1e6 if a[0, 0] > 1e14 else 1e3)).round().astype(np.int64) - t0
    ok = (s >= 0) & (s < 86400)
    full = np.full(86400, -1, np.int64)
    full[s[ok]] = np.rint(a[ok, 1] * SCALE)
    gone = np.flatnonzero(full < 0)
    full[: np.argmax(full >= 0)] = full[np.argmax(full >= 0)]
    at = np.maximum.accumulate(np.where(full >= 0, np.arange(86400), 0))
    return full[at], gone


def pack(pair: str, day: str, p: np.ndarray, gone: np.ndarray) -> dict:
    end = (date.fromisoformat(day) + timedelta(days=1)).isoformat() + "T00:00:00+00:00"
    return {"source": "data.binance.vision", "kind": "day1s", "key": f"{pair}-{day}", "observed_at": day + "T00:00:00+00:00", "available_at": end, "value": {"symbol": pair, "day": day, "first": int(p[0]), "steps": np.diff(p).tolist(), "absent": gone.tolist()}}


def unpack(v: dict) -> tuple:
    """(closes, absent mask) of one stored row's value."""
    gone = np.zeros(86400, bool)
    gone[v["absent"]] = True
    return np.cumsum(np.r_[v["first"], v["steps"]]) / SCALE, gone


def get(url: str) -> bytes | None:
    for k in range(3):
        try:
            return urllib.request.urlopen(url, timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            raise                                                            # a refusal ends the run
        except OSError:
            if k == 2:
                raise


def fetch(pair: str, day: str) -> dict | None:
    u = URL.format(pair, day)
    z = get(u)
    if z is None:
        return None
    if hashlib.sha256(z).hexdigest() != get(u + ".CHECKSUM").split()[0].decode():
        raise ValueError(f"checksum differs: {pair} {day}")
    f = zipfile.ZipFile(io.BytesIO(z))
    return pack(pair, day, *parse(f.read(f.namelist()[0]), day))


def main(pair: str, a: str, b: str, last: str = "2026-12-28") -> None:
    from mandel.archive import Archive
    store = Archive()
    have = {e.name for e in store.entries()}
    for m in months(a, b):
        if bundle(pair, m) in have:
            continue
        d, days = date.fromisoformat(m + "-01"), []
        while d.isoformat()[:7] == m and d.isoformat() <= last:
            days.append(d.isoformat())
            d += timedelta(days=1)
        with ThreadPoolExecutor(6) as ex:
            rows = list(ex.map(lambda x: fetch(pair, x), days))
        got = [r for r in rows if r]
        store.store(bundle(pair, m), kind="data", rows=got, recipe=f"mandel.data.binance_second_days {pair} {m} {m} {last}", tags=["binance", "1s", "local-only"], schema="kind day1s: value = {symbol, day, first, steps (ten-thousandths), absent}", in_git=False)
        print(datetime.now(timezone.utc).strftime("%H:%M:%S"), pair, m, len(got), "days,", len(days) - len(got), "not published", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
