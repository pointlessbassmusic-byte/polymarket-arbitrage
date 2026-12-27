"""Sizes at the best quotes for the 5-minute coin books of updown5_books (T-1091, T-1092): same files, same windows, same seconds.

Sizes are hundredths of a contract: su and sau at the Up token's bid and ask, sd and sad at the Down token's. Stays local (size).

    python3 -m mandel.data.updown5_sizes <directory with the parquet files>        needs pyarrow
"""

from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import numpy as np

from mandel.data.updown5_books import COINS, LAST_S, REPO, REV, SHA, iso

SIZES, COLS = "intl-updown5-sizes-2026-04-05", ("su", "sau", "sd", "sad")


def rows_of(coin: str, starts: list, tick_ids: np.ndarray, t: np.ndarray, sz: np.ndarray):
    """One row a window, ticks in the order updown5_books stores them (stable on window and second)."""
    st = np.array(starts, dtype=np.int64)
    sec = t - st[tick_ids]
    keep = (sec >= 0) & (sec <= LAST_S)
    k, s, z = tick_ids[keep], sec[keep], np.rint(np.nan_to_num(sz[keep], nan=0.0) * 100).astype(np.int64)
    o = np.lexsort((s, k))
    k, s, z = k[o], s[o], z[o]
    lo, hi = np.searchsorted(k, np.arange(len(st))), np.searchsorted(k, np.arange(len(st)), side="right")
    for i in np.argsort(st, kind="stable"):
        q, w = z[lo[i]:hi[i]], int(st[i])
        yield {"source": f"huggingface.co/datasets/{REPO}@{REV[:8]}", "kind": "updown5_sizes", "key": f"{coin}-{w}", "observed_at": iso(w), "available_at": iso(w + 300),
               "value": {"coin": coin, "t": w, "s": s[lo[i]:hi[i]].tolist(), **{c: q[:, j].tolist() for j, c in enumerate(COLS)}}}


def sizes(folder: Path):
    import pyarrow.compute as pc
    import pyarrow.parquet as pq
    for name, want in SHA.items():
        if not hashlib.sha256((folder / f"{name}.parquet").read_bytes()).hexdigest().startswith(want):
            raise SystemExit(f"{name}: not the file this was written for")
    for c in COINS:
        m = pq.read_table(folder / f"{c}_markets.parquet", columns=["condition_id", "market_start"])
        starts = [int(x.timestamp()) for x in m["market_start"].to_pylist()]
        k = pq.read_table(folder / f"{c}_ticks.parquet", columns=["condition_id", "t", *COLS])
        idx = pc.index_in(k["condition_id"], value_set=m["condition_id"].combine_chunks()).to_numpy()
        ok = ~np.isnan(idx.astype(float))
        yield from rows_of(c, starts, idx[ok].astype(np.int64), k["t"].to_numpy()[ok], np.column_stack([k[x].to_numpy() for x in COLS])[ok])


if __name__ == "__main__":
    from mandel.archive import Archive
    print(Archive().store(SIZES, kind="data", rows=sizes(Path(sys.argv[1])), in_git=False, tags=["crypto", "updown5", "reference-only"],
                          recipe=f"python3 -m mandel.data.updown5_sizes <dir>: https://huggingface.co/datasets/{REPO} at {REV}, CC0", schema="value = {coin, t (window start), s (seconds), su, sau, sd, sad (hundredths of a contract)}"))
