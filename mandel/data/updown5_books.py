"""Public second-by-second books of 5-minute coin markets (T-1058, T-1072), cut to what the tests read.

Source: Hugging Face dataset kachoio/polymarket-5-minute-crypto-up-down-markets, CC0, pinned revision, sha256 checked. It is a
third party's recording of the international venue: a read-only price reference, never a place to trade from here.
One row a window: seconds 0 to 125 after the open, both tokens' best bid and ask in tenths of a cent.
Also Coinbase five-minute candles for HYPE and BNB, used only to check the recorded outcomes. Both bundles stay local
(size; Coinbase's terms). Needs pyarrow, which nothing else in Mandel does:

    python3 -m mandel.data.updown5_books <directory with the parquet files> [late]

"late" stores only seconds 195 to 245 of the same files (T-1145).
"""

from __future__ import annotations

import hashlib
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

REPO, REV = "kachoio/polymarket-5-minute-crypto-up-down-markets", "42d917dc8e3205dde8ac909792af0cce2d715c9f"
BOOKS, CANDLES, LAST_S = "intl-updown5-books-2026-04-05", "coinbase-5m-HYPE-BNB-2026-04-05", 125
LATE, LATE_S = "intl-updown5-books-late-2026-04-05", (195, 245)      # T-1145: the same files, the last looks
SHA = {"bnb_markets": "a92e99a096b70ddb", "bnb_ticks": "1958c9643a15add7", "btc_markets": "8e0ed78021bd98d3", "btc_ticks": "173760b951ac0a2c",
       "doge_markets": "4f88f876c9c8f3ae", "doge_ticks": "7fabd65d9af567ca", "eth_markets": "c933f18b7d3f712c", "eth_ticks": "381ab9177bbaaa6e",
       "hype_markets": "ec4d69203f581cc2", "hype_ticks": "f99e833ba91bde24", "sol_markets": "4cd0112dd1a9f12f", "sol_ticks": "adc6146a85821582",
       "xrp_markets": "23fb1f93a5c88066", "xrp_ticks": "c71dd3da3641b7a3"}
COINS = ("btc", "eth", "sol", "xrp", "doge", "hype", "bnb")
iso = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def rows_of(coin: str, starts: list, outcomes: list, ids: list, tick_ids: np.ndarray, t: np.ndarray, px: np.ndarray, first: int = 0, last: int = LAST_S):
    """px: (n, 4) of bu, au, bd, ad. tick_ids index into ids. Windows with no tick in the span still give a row."""
    st = np.array([starts[i] for i in range(len(ids))], dtype=np.int64)
    sec = t - st[tick_ids]
    keep = (sec >= first) & (sec <= last)
    k, s, p = tick_ids[keep], sec[keep], np.rint(np.nan_to_num(px[keep], nan=0.0) * 1000).astype(np.int64)
    o = np.lexsort((s, k))
    k, s, p = k[o], s[o], p[o]
    lo, hi = np.searchsorted(k, np.arange(len(ids))), np.searchsorted(k, np.arange(len(ids)), side="right")
    for i in np.argsort(st, kind="stable"):
        a, b, w = lo[i], hi[i], int(st[i])
        q = p[a:b]
        yield {"source": f"huggingface.co/datasets/{REPO}@{REV[:8]}", "kind": "updown5_book", "key": f"{coin}-{w}", "observed_at": iso(w), "available_at": iso(w + 300),
               "value": {"coin": coin, "t": w, "outcome": outcomes[i], "s": s[a:b].tolist(), "bu": q[:, 0].tolist(), "au": q[:, 1].tolist(), "bd": q[:, 2].tolist(), "ad": q[:, 3].tolist()}}


def books(folder: Path, first: int = 0, last: int = LAST_S):
    import pyarrow.compute as pc
    import pyarrow.parquet as pq
    for name, want in SHA.items():
        if not hashlib.sha256((folder / f"{name}.parquet").read_bytes()).hexdigest().startswith(want):
            raise SystemExit(f"{name}: not the file this was written for")
    for c in COINS:
        m = pq.read_table(folder / f"{c}_markets.parquet", columns=["condition_id", "market_start", "outcome"])
        ids = m["condition_id"].to_pylist()
        starts = [int(x.timestamp()) for x in m["market_start"].to_pylist()]
        k = pq.read_table(folder / f"{c}_ticks.parquet", columns=["condition_id", "t", "bu", "au", "bd", "ad"])
        idx = pc.index_in(k["condition_id"], value_set=m["condition_id"].combine_chunks()).to_numpy()
        px = np.column_stack([k[x].to_numpy() for x in ("bu", "au", "bd", "ad")])
        ok = ~np.isnan(idx.astype(float))
        yield from rows_of(c, starts, m["outcome"].to_pylist(), ids, idx[ok].astype(np.int64), k["t"].to_numpy()[ok], px[ok], first, last)


def candles(lo: int = 1775347200, hi: int = 1779148800):
    import httpx
    with httpx.Client(timeout=20, headers={"User-Agent": "research-candle-reader/1.0"}) as cl:
        for coin in ("HYPE", "BNB"):
            for a in range(lo, hi, 300 * 300):
                r = cl.get(f"https://api.exchange.coinbase.com/products/{coin}-USD/candles", params={"granularity": 300, "start": iso(a), "end": iso(min(a + 299 * 300, hi))})
                r.raise_for_status()                      # any refusal ends the run: nothing is asked twice
                for t, low, high, op, close, vol in sorted(r.json()):
                    yield {"source": "api.exchange.coinbase.com candles 300", "kind": "bar5m", "key": f"{coin}-USD", "observed_at": iso(t), "available_at": iso(t + 300),
                           "value": {"symbol": f"{coin}-USD", "t": t, "open": op, "high": high, "low": low, "close": close, "volume": vol}}
                time.sleep(0.4)


if __name__ == "__main__":
    from mandel.archive import Archive
    A = Archive()
    if sys.argv[2:] == ["late"]:
        print(A.store(LATE, kind="data", rows=books(Path(sys.argv[1]), *LATE_S), in_git=False, tags=["crypto", "updown5", "reference-only"],
                      recipe=f"python3 -m mandel.data.updown5_books <dir> late: https://huggingface.co/datasets/{REPO} at {REV}, CC0, seconds {LATE_S[0]} to {LATE_S[1]}", schema="as " + BOOKS))
        raise SystemExit
    print(A.store(CANDLES, kind="data", rows=candles(), in_git=False, tags=["crypto", "coinbase"], recipe="python3 -m mandel.data.updown5_books: Coinbase Exchange public candles, granularity 300, 2026-04-05..05-18"))
    print(A.store(BOOKS, kind="data", rows=books(Path(sys.argv[1])), in_git=False, tags=["crypto", "updown5", "reference-only"],
                  recipe=f"python3 -m mandel.data.updown5_books <dir>: https://huggingface.co/datasets/{REPO} at {REV}, CC0", schema="value = {coin, t (window start), outcome (inferred by the recorder), s (seconds), bu, au, bd, ad (tenths of a cent)}"))
