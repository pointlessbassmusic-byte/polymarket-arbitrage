"""T-976, T-977 and T-982, step 1, run here and not on the box: our own chance of Up for each second around every quarter hour.

    PYTHONPATH=. python3 -m mandel.live.kalshi_jobs.speed_fair <empty dir for downloads>      -> speed_fair.json beside this file

Input: Binance's public daily files of one-second BTCUSDT and ETHUSDT candles (local only, never committed). A Kalshi 15-minute market asks
whether the mean of the 60 seconds before its close is at least the mean of the 60 seconds before its open, so both ends are taken from the
same feed and the dollar-tether difference cancels but for its drift over 15 minutes (BASIS_BP).
"Known at second u" uses only candles that ended at or before u. sigma: root mean square of 5-second log returns over the hour before u's boundary.
  last minute, n seconds left: mean = (known seconds + n x last price) / 60; sd = sigma x root(n(n+1)(2n+1)/6) / 60, basis added in squares
  first seconds, k after the open: mean = last price; sd = sigma x root(900 - k - 39.5), basis added in squares
Each chance is one byte: 1 + round(249 p), 0 unknown. No price can be read back. Jump: seconds left at the end of the first 5-second move of at
least three of the hour's 5-second standard deviations that ends with 30 to 8 seconds left; 0 none. Signed by JUMP_UP.
"""
import base64
import json
import math
import subprocess
import sys
import zipfile
import zlib
from datetime import datetime, timezone
from pathlib import Path
from statistics import NormalDist

T0 = int(datetime(2026, 11, 20, tzinfo=timezone.utc).timestamp())      # quarter hours judged: T0 <= boundary < T1
T1 = int(datetime(2026, 12, 28, tzinfo=timezone.utc).timestamp())
STEP, BASIS_BP = 900, 1.0
LEFT = tuple(range(57, 2, -1))      # seconds left, in file order
SINCE = tuple(range(0, 31))         # seconds since the open, in file order
COINS = {"btc": "BTCUSDT", "eth": "ETHUSDT"}
OUT = Path(__file__).parent / "speed_fair.json"
cdf = NormalDist().cdf


def code(p):
    return 0 if p is None else 1 + round(249 * p)


def chance(mean, strike, var):
    return cdf(math.log(mean / strike) / math.sqrt(var + (BASIS_BP * 1e-4) ** 2))


def boundary(c, b):
    """(bytes for the last minute of the window closing at b, bytes for the first seconds of the one opening at b, jump). c: {second: close}."""
    none = bytes(len(LEFT)), bytes(len(SINCE)), 0
    r = [c.get(b - 60 - 5 * i) for i in range(721)]
    old = [c.get(b - STEP - 60 + i) for i in range(60)]
    end = [c.get(b - 60 + i) for i in range(60)]
    if None in r or None in old or None in end:
        return none
    v5 = sum(math.log(r[i] / r[i + 1]) ** 2 for i in range(720)) / 720
    if v5 <= 0:
        return none
    s2, k0, k1 = v5 / 5, sum(old) / 60, sum(end) / 60
    last = []
    for n in LEFT:
        known = end[:60 - n]                      # candles that opened at b-60 .. b-n-1 ended at or before b-n
        last.append(chance((sum(known) + n * known[-1]) / 60, k0, s2 * n * (n + 1) * (2 * n + 1) / 6 / 3600))
    first = []
    for k in SINCE:
        p = c.get(b + k - 1)
        first.append(None if p is None else chance(p, k1, s2 * (STEP - k - 39.5)))
    jump = 0
    for n in range(30, 7, -1):
        x = math.log(end[59 - n] / end[54 - n])   # from n+5 to n seconds left
        if abs(x) >= 3 * math.sqrt(v5):
            jump = n if x > 0 else -n
            break
    return bytes(map(code, last)), bytes(map(code, first)), jump


def day(sym, d, folder):
    """{second a candle opened: close}, from one daily file."""
    f = folder / f"{sym}-{d}.zip"
    if not f.exists():
        subprocess.run(["curl", "-fsS", "-m", "120", "-o", str(f), f"https://data.binance.vision/data/spot/daily/klines/{sym}/1s/{sym}-1s-{d}.zip"], check=True)
    out = {}
    with zipfile.ZipFile(f) as z:
        for line in z.read(z.namelist()[0]).decode().splitlines():
            x = line.split(",", 5)
            out[int(x[0]) // 1_000_000] = float(x[4])
    return out


def coin(name, folder):
    last, first, jumps, prev = [], [], [], {}
    iso = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d")
    cur = day(COINS[name], iso(T0 - 86400), folder)
    for d0 in range(T0, T1, 86400):
        prev = {t: p for t, p in cur.items() if t >= d0 - 7200}
        cur = {**prev, **day(COINS[name], iso(d0), folder)}
        for b in range(d0, d0 + 86400, STEP):
            x = boundary(cur, b)
            last.append(x[0])
            first.append(x[1])
            jumps.append(x[2])
    pack = lambda v: base64.b64encode(zlib.compress(b"".join(v), 9)).decode()
    return dict(last=pack(last), first=pack(first), jumps=jumps)


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(2) as ex:
        got = dict(zip(COINS, ex.map(coin, COINS, [folder] * 2)))
    OUT.write_text(json.dumps(dict(t0=T0, t1=T1, step=STEP, left=[LEFT[0], LEFT[-1]], since=[SINCE[0], SINCE[-1]], coins=got)))
    for k, v in got.items():
        print(k, len(v["jumps"]), "boundaries", sum(j != 0 for j in v["jumps"]), "jumps", sum(zlib.decompress(base64.b64decode(v["last"]))[::len(LEFT)].count(0) for _ in (0,)), "unknown")
    print(OUT.stat().st_size, "bytes")
