"""T-1166, step 1, run here and not on the box: T-1165's chance that a 15-minute run turns, for every run of 2026, one byte each.

    PYTHONPATH=. python3 -m mandel.live.kalshi_jobs.t1166_scores     stored Coinbase minutes -> t1166_scores.json beside this file

The model is T-1165's as committed: fitted on bitcoin 2022 to 2025 only, known at the open. Byte: 0 no run or unknown; 1 to 125 an up run, 126 to 250 a
down run, chance = 0.35 + 0.0025 x (byte - 1 or 126). Two hex digits a quarter hour from T0 on. cuts: the training years' thirds. No price can be read back.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from mandel.archive import Archive
from mandel.experiments import batch51_which_streaks_turn as B

T0 = int(datetime(2026, 1, 1, tzinfo=timezone.utc).timestamp())
T1 = int(datetime(2026, 12, 27, tzinfo=timezone.utc).timestamp())
COINS = {"btc": "BTC-USD", "eth": "ETH-USD", "sol": "SOL-USD"}
OUT = Path(__file__).parent / "t1166_scores.json"


def code(q: float, up: bool) -> int:
    return (1 if up else 126) + max(0, min(124, round((q - 0.35) / 0.0025)))


def main():
    A = Archive()
    btc = B.features(*B.load(A, B.BTC, B.EARLY + B.LATE))
    tr = (btc[0] >= B.Y22) & (btc[0] < B.Y26)
    Z, k = B.squash(btc[1][tr])
    w = B.fit(Z, btc[2][tr])
    out = {}
    for c, sym in COINS.items():
        t0, a = B.load(A, sym, B.EARLY[-1:] + B.LATE) if c == "btc" else B.load(A, sym, B.LATE)
        T, X, _ = B.features(t0, a)
        q = B.chance(w, B.squash(X, *k)[0])
        p = a[14::15, :4].mean(1)                                  # value at the end of quarter hour i
        v = bytearray((T1 - T0) // 900)
        for t, x in zip(T, q):
            if T0 <= t < T1:
                i = (int(t) - t0) // 900
                v[(int(t) - T0) // 900] = code(float(x), bool(p[i - 1] >= p[i - 2]))
        out[c] = v.hex()
    cuts = np.quantile(B.chance(w, Z), [1 / 3, 2 / 3]).round(6).tolist()
    OUT.write_text(json.dumps(dict(t0=T0, step=900, cuts=cuts, codes=out)))
    print(OUT.stat().st_size, "bytes, cuts", cuts, {c: sum(b > 0 for b in bytes.fromhex(v)) for c, v in out.items()})


if __name__ == "__main__":
    main()
