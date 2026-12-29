"""Binance's public daily files of one-second candles, only the closes around the stored Polymarket US settlements, for T-1187 (keyless, local only).

    python3 -m mandel.data.binance_seconds

https://data.binance.vision/data/spot/daily/klines/<PAIR>/1s/<PAIR>-1s-YYYY-MM-DD.zip, each checked against its .CHECKSUM file. One row a settled
window: closes of the seconds stamped end-3700 to end-1, a second without a trade carrying the last close. Whole days are never stored.
"""
from __future__ import annotations

import hashlib
import io
import zipfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

URL = "https://data.binance.vision/data/spot/daily/klines/{0}/1s/{0}-1s-{1}.zip"
SETTLED, NAME, BACK = "pmus-15m-settlement-candles-2026-12-22", "binance-seconds-pmus-15m", 3700
iso = lambda t: datetime.fromtimestamp(t, timezone.utc).isoformat()


def parse(text: str) -> dict:
    out = {}
    for line in text.splitlines():
        x = line.split(",", 5)
        if x[0].isdigit():
            out[int(x[0]) // (1_000_000 if len(x[0]) > 13 else 1000)] = float(x[4])
    return out


def cut(c: dict, end: int) -> list | None:
    """Closes of end-BACK .. end-1; None when the file has no candle in the first minute of them."""
    out, last = [], None
    for s in range(end - BACK, end):
        last = c.get(s, last)
        out.append(last)
    k = next((i for i, x in enumerate(out) if x is not None), BACK)
    return None if k >= 60 else [out[k]] * k + out[k:]


def day(pair: str, d: str) -> dict:
    import httpx
    with httpx.Client(timeout=120, headers={"User-Agent": "research-candle-reader/1.0"}) as c:
        z, s = c.get(URL.format(pair, d)), c.get(URL.format(pair, d) + ".CHECKSUM")
        z.raise_for_status()
        s.raise_for_status()
    if hashlib.sha256(z.content).hexdigest() != s.text.split()[0]:
        raise SystemExit(f"{pair} {d}: the file does not match its checksum")
    f = zipfile.ZipFile(io.BytesIO(z.content))
    return parse(f.read(f.namelist()[0]).decode())


def part(job: tuple) -> list:
    """Every window of one coin that ends on one day."""
    coin, d0, ends = job
    pair, c = coin.upper() + "USDT", {}
    for x in sorted({(e - BACK) // 86400 for e in ends} | {d0}):
        c.update(day(pair, iso(86400 * x)[:10]))
    return [(coin, e, v) for e in ends if (v := cut(c, e))]


def main() -> None:
    from mandel.archive import Archive
    A, by = Archive(), defaultdict(set)
    for r in A.load(SETTLED):
        v = r.get("value", r)
        if v.get("status") == "settled":
            by[(v["asset"], (v["end"] - 1) // 86400)].add(v["end"])
    with ThreadPoolExecutor(4) as ex:
        got = [x for p in ex.map(part, [(c, d, sorted(e)) for (c, d), e in sorted(by.items())]) for x in p]
    rows = [{"source": "data.binance.vision", "kind": "closes1s", "key": f"{c}-{e}", "observed_at": iso(e), "available_at": iso(e), "value": {"coin": c, "end": e, "close": v}} for c, e, v in sorted(got)]
    e = A.store(NAME, kind="data", rows=rows, in_git=False, tags=["crypto", "binance", "T-1187"], recipe="python3 -m mandel.data.binance_seconds", schema=f"value = {{coin, end (window end, unix s), close: {BACK} one-second closes stamped end-{BACK} .. end-1}}")
    print(e.name, e.rows, "windows of", sum(map(len, by.values())))


if __name__ == "__main__":
    main()
