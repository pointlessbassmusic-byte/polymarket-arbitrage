"""PS-039 / T-1130 step 1, run off the box: which third of size a run of 3 to 12 same-way 15-minute windows is in.

    python3 ps039_sizes.py fetch    Coinbase Exchange one-minute candles (keyless) -> $PS_DATA_DIR/ps039/ (never in git)
    python3 ps039_sizes.py build    -> ps039_sizes.json, thirds only (no price can be read back from it)

The box's reader reaches Kalshi and Polymarket US only, so the size cannot be worked out there. Size is T-1054's
(sized_calls in mandel/experiments/batch42_run_size.py): value at a boundary = (open+high+low+close)/4 of the minute
that ends there; size = |log move over the run| / (root mean square of the 96 quarter-hour log returns that ended before
the run began x root of the run length). Everything used is known at the window's open.
The file: coin -> one 5-hex-digit code per window start from T0 on; the code holds ten base-4 digits, run length 3 in
the lowest: 0 small, 1 middle, 2 big, 3 unknown (a missing minute).
"""
import json
import math
import os
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

T0 = int(datetime(2026, 1, 1, tzinfo=timezone.utc).timestamp())
T1 = int(datetime(2026, 12, 27, tzinfo=timezone.utc).timestamp())      # last window start, exclusive
STEP, BACK, LENS, CUTS, SCALE = 900, 96, range(3, 13), (0.8217, 1.4425), 1e8
COINS = {"btc": "BTC-USD", "eth": "ETH-USD", "sol": "SOL-USD"}
OUT = Path(__file__).parent / "ps039_sizes.json"


def third(z):
    """Frozen cuts: small <= 0.8217, big >= 1.4425."""
    return 3 if z is None else 0 if z <= CUTS[0] else 2 if z >= CUTS[1] else 1


def size(v, t, n):
    """Size of the run of n windows that ends at t, or None. v: {boundary: value}."""
    s = t - n * STEP
    w = [v.get(s - k * STEP) for k in range(BACK + 1)]
    if None in w or v.get(t) is None:
        return None
    r = [math.log(w[k + 1] / w[k]) for k in range(BACK)]
    vol = math.sqrt(sum(x * x for x in r) / BACK)
    return abs(math.log(v[t] / v[s])) / (vol * n ** 0.5) if vol > 0 else None


def code(v, t):
    return sum(third(size(v, t, n)) << (2 * i) for i, n in enumerate(LENS))


def decode(c, n):
    """The third for a run of n (None when unknown or n is outside 3 to 12)."""
    d = (c >> (2 * (n - 3))) & 3 if n in LENS else 3
    return None if d == 3 else d


def page(job):
    prod, a, f = job
    if f.exists():
        return
    iso = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    u = f"https://api.exchange.coinbase.com/products/{prod}/candles?granularity=60&start={iso(a)}&end={iso(a + 299 * 60)}"
    for go in range(5):
        try:
            j = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "research-reader/1.0"}), timeout=20))
            break
        except urllib.error.HTTPError as e:
            if e.code in (401, 403):
                raise SystemExit(f"refused {e.code}")
            time.sleep(20 if e.code == 429 else 3)
        except OSError:
            time.sleep(3)
    else:
        raise RuntimeError("lost " + u)
    f.write_text(json.dumps([[r[0], r[3], r[2], r[1], r[4]] for r in j if (r[0] + 60) % STEP == 0]))     # t, open, high, low, close
    time.sleep(0.6)


def main():
    raw = Path(os.environ["PS_DATA_DIR"]) / "ps039"
    raw.mkdir(parents=True, exist_ok=True)
    lo = T0 - (BACK + 12) * STEP
    if sys.argv[1] == "fetch":
        jobs = [(p, a, raw / f"{c}_{a}.json") for c, p in COINS.items() for a in range(lo - 60, T1 + 1, 300 * 60)]
        with ThreadPoolExecutor(4) as ex:
            list(ex.map(page, jobs))
        print(len(jobs), "pages")
        return
    out = dict(t0=T0, step=STEP, lens=[3, 12], cuts=CUTS, codes={})
    for c in COINS:
        v = {}
        for f in raw.glob(c + "_*.json"):
            for t, *m in json.loads(f.read_text()):
                if min(m) > 0:
                    v[t + 60] = sum(round(x * SCALE) for x in m)
        cs = [code(v, t) for t in range(T0, T1, STEP)]
        out["codes"][c] = "".join(f"{x:05x}" for x in cs)
        print(c, "boundaries", len(v), "windows", len(cs), "unknown at length 3:", sum(decode(x, 3) is None for x in cs))
    OUT.write_text(json.dumps(out))


if __name__ == "__main__":
    main()
