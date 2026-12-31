"""One-minute Coinbase candles for the days on which a T-556 short reached its stop or its target (T-1178), and the names of the perpetuals one
offshore venue lists (T-1175, read as a reference only).

    python3 -m mandel.data.coinbase_minute_days

Keyless public reads. Both bundles stay on this machine: the exchanges' terms grant no redistribution right. A refusal stops the run."""

from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone

import httpx

from mandel.archive import Archive

MINUTES, PERPS = "coinbase-1m-bounce-days-2026-12-31", "hyperliquid-perp-names-2026-12-31"
URL = "https://api.exchange.coinbase.com/products/{}/candles"


def minute_days(client: httpx.Client, pid: str, day: str, gap: float = 0.25) -> list:
    """[(open second, open, high, low, close)] of one UTC day, oldest first; minutes with no trade are absent."""
    t0, out = datetime.fromisoformat(day).replace(tzinfo=timezone.utc), {}
    for k in range(5):
        a = t0 + timedelta(minutes=300 * k)
        r = client.get(URL.format(pid), params={"granularity": 60, "start": a.isoformat(), "end": (min(a + timedelta(minutes=299), t0 + timedelta(minutes=1439))).isoformat()})
        r.raise_for_status()
        out.update({int(t): (float(o), float(h), float(lo), float(c)) for t, lo, h, o, c, _ in r.json()})
        time.sleep(gap)
    lo, hi = int(t0.timestamp()), int(t0.timestamp()) + 86400
    return [(t, *out[t]) for t in sorted(out) if lo <= t < hi]


def main() -> None:
    from mandel.experiments import batch57_coin_shorts as B
    a, now, rows = Archive(), datetime.now(timezone.utc).isoformat(), []
    with httpx.Client(timeout=30, headers={"User-Agent": "research"}) as c:
        def read(pid: str, day: str) -> list:
            m = minute_days(c, pid, day)
            rows.extend({"source": "coinbase", "kind": "bar1m", "key": pid, "observed_at": datetime.fromtimestamp(x[0], timezone.utc).isoformat(),
                         "available_at": datetime.fromtimestamp(x[0] + 60, timezone.utc).isoformat(), "value": {"t": x[0], "ohlc": x[1:], "day": day}} for x in m)
            return m
        B.walk(*B.frozen(a), read)
        names = c.post("https://api.hyperliquid.xyz/info", json={"type": "meta"}).raise_for_status().json()["universe"]
    a.store(MINUTES, kind="data", rows=rows, recipe="python3 -m mandel.data.coinbase_minute_days", tags=["coinbase", "minutes", "T-1178"], schema={"value": "t (open second), ohlc, day"}, in_git=False)
    a.store(PERPS, kind="data", rows=[{"source": "hyperliquid", "kind": "listing", "key": u["name"], "observed_at": now, "available_at": now, "value": {"delisted": bool(u.get("isDelisted"))}} for u in names],
            recipe="python3 -m mandel.data.coinbase_minute_days (public info meta, names only)", tags=["reference-only", "T-1175"], schema={"value": "delisted"}, in_git=False)
    print(len(rows), "minutes,", len({(r["key"], r["value"]["day"]) for r in rows}), "coin days,", len(names), "names")


if __name__ == "__main__":
    main()
