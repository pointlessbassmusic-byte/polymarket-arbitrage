"""T-1140 / T-1142 step 1, run here and not on the box: each coin's move at minutes 2, 3 and 4 of every window, in its own volatility.

    PYTHONPATH=. python3 -m mandel.live.kalshi_jobs.t1140_moves     stored Coinbase minutes -> t1140_moves.json beside this file

z = log(close of the minute that ends m minutes in / start value) / (volatility x root of the share of the window left). Start value: the
(open+high+low+close)/4 of the minute that ends at the open. Volatility: root mean square of the 96 quarter-hour log returns of such values
that end at the open. Rounded to 0.05 and held to +-6.35, one byte each, so no price can be read back. Everything is known at the look.
The file: coin -> six hex digits a window from T0 on (minutes 2, 3, 4); a byte is z / 0.05 + 128, and 00 means unknown.
"""
import json
import math
from datetime import datetime, timezone
from pathlib import Path

from mandel.archive import Archive

T0 = int(datetime(2026, 1, 1, tzinfo=timezone.utc).timestamp())
T1 = int(datetime(2026, 10, 28, tzinfo=timezone.utc).timestamp())
STEP, BACK, LOOKS, UNIT = 900, 96, (2, 3, 4), 0.05
COINS = {"btc": "BTC-USD", "eth": "ETH-USD", "sol": "SOL-USD"}
OUT = Path(__file__).parent / "t1140_moves.json"


def moves(value, close, t):
    """[z at minute 2, 3, 4] of the window opening at t. value: {boundary: four-price mean}, close: {minute end: close}."""
    w = [value.get(t - k * STEP) for k in range(BACK + 1)]
    if None in w:
        return [None] * len(LOOKS)
    vol = math.sqrt(sum(math.log(w[k] / w[k + 1]) ** 2 for k in range(BACK)) / BACK)
    out = []
    for m in LOOKS:
        p = close.get(t + 60 * m)
        out.append(math.log(p / w[0]) / (vol * math.sqrt((15 - m) / 15)) if p and vol > 0 else None)
    return out


def code(z):
    return 0 if z is None else max(1, min(255, round(z / UNIT) + 128))


def main():
    a, out = Archive(), dict(t0=T0, t1=T1, step=STEP, looks=list(LOOKS), unit=UNIT, codes={})
    for c, prod in COINS.items():
        value, close = {}, {}
        for month in ("2025-12", *(f"2026-{k:02d}" for k in range(1, 11))):
            name = f"coinbase-1m-{prod}-{month}"
            if month == "2025-12" and c != "btc":      # not stored: ETH is unknown on 1 January, and Kalshi's SOL windows open on the 9th
                continue
            for r in a.load(name):
                r = r["value"]
                t = int(r["t"]) + 60
                if t % STEP == 0:
                    value[t] = (r["open"] + r["high"] + r["low"] + r["close"]) / 4
                elif (t % STEP) // 60 in LOOKS:
                    close[t] = r["close"]
        z = [moves(value, close, t) for t in range(T0, T1, STEP)]
        out["codes"][c] = "".join(f"{code(x):02x}" for row in z for x in row)
        print(c, "windows", len(z), "unknown at minute 3", sum(r[1] is None for r in z), "root mean square", round(math.sqrt(sum(r[1] ** 2 for r in z if r[1]) / len(z)), 3))
    OUT.write_text(json.dumps(out) + "\n")


if __name__ == "__main__":
    main()
