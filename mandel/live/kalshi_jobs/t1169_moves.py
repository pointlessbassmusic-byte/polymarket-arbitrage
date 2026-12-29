"""T-1169 step 1, run here and not on the box: T-1140's moves for the windows after its sample, 2026-10-28 to 12-26, same rule and same code.

    PYTHONPATH=. python3 -m mandel.live.kalshi_jobs.t1169_moves     stored Coinbase minutes -> t1169_moves.json beside this file
"""
import json
from datetime import datetime, timezone
from pathlib import Path

from mandel.archive import Archive
from mandel.live.kalshi_jobs.t1140_moves import COINS, LOOKS, STEP, UNIT, code, moves

T0 = int(datetime(2026, 10, 28, tzinfo=timezone.utc).timestamp())
T1 = int(datetime(2026, 12, 27, tzinfo=timezone.utc).timestamp())
OUT = Path(__file__).parent / "t1169_moves.json"


def main():
    a, out = Archive(), dict(t0=T0, t1=T1, step=STEP, looks=list(LOOKS), unit=UNIT, codes={})
    for c, prod in COINS.items():
        value, close = {}, {}
        for month in ("2026-10", "2026-11", "2026-12"):
            for r in a.load(f"coinbase-1m-{prod}-{month}"):
                r = r["value"]
                t = int(r["t"]) + 60
                if t % STEP == 0:
                    value[t] = (r["open"] + r["high"] + r["low"] + r["close"]) / 4
                elif (t % STEP) // 60 in LOOKS:
                    close[t] = r["close"]
        z = [moves(value, close, t) for t in range(T0, T1, STEP)]
        out["codes"][c] = "".join(f"{code(x):02x}" for row in z for x in row)
        print(c, "windows", len(z), "unknown at minute 3", sum(r[1] is None for r in z))
    OUT.write_text(json.dumps(out) + "\n")


if __name__ == "__main__":
    main()
