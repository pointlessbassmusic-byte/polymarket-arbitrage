"""PS-004 analysis: late-window favourite at an ask of 0.95-0.99, held to settlement, net of the taker fee."""
import json
import math
import sys
from collections import defaultdict
from datetime import datetime

import kx

OUT = kx.DATA / "ps004"
GROUPS = {"A": ["KXBTC15M", "KXETH15M", "KXSOL15M", "KXXRP15M", "KXDOGE15M"]}
MS = [10, 5, 3, 2, 1]
BANDS = {"0.95-0.99": (0.95, 0.99), "0.95-0.97": (0.95, 0.9699), "0.97-0.99": (0.97, 0.99)}
HALF = datetime.fromisoformat("2026-11-21T12:00:00+00:00").timestamp()  # midpoint of the window


def fee100(p):  # cents per contract, 100-contract order
    return math.ceil(7 * 100 * p * (1 - p) - 1e-9) / 100


def fee1(p):
    return math.ceil(7 * p * (1 - p) - 1e-9)


def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def entries(series):
    ms = {m["ticker"]: m for m in json.loads((OUT / f"{series}_markets.json").read_text())}
    cov = defaultdict(int)
    for line in (OUT / "candles.jsonl").read_text().splitlines():
        r = json.loads(line)
        m = ms.get(r["ticker"])
        if m is None:
            continue
        if m["result"] not in ("yes", "no"):
            cov["no_result"] += 1
            continue
        close = ts(m["close_time"])
        c = {k[0]: k for k in r["c"]}
        cov["markets"] += 1
        for lead in MS:
            k = c.get(int(close) - lead * 60)
            if not k or k[1] is None or k[2] is None:
                cov[f"no_candle_m{lead}"] += 1
                continue
            bid, ask = float(k[1]), float(k[2])
            side = None
            if 0.95 <= ask <= 0.99:
                side, p = "yes", ask
            elif 0.95 <= round(1 - bid, 4) <= 0.99:
                side, p = "no", round(1 - bid, 4)
            if side:
                win = m["result"] == side
                yield dict(series=series, lead=lead, p=p, win=win, close=close, cov=None,
                           r100=100 * win - 100 * p - fee100(p), r1=100 * win - 100 * p - fee1(p))
    yield dict(cov=dict(cov), series=series)


def stat(rows, key="r100"):
    n = len(rows)
    if n == 0:
        return None
    mean = sum(r[key] for r in rows) / n
    cl = defaultdict(float)
    for r in rows:
        cl[r["close"]] += r[key] - mean
    G = len(cl)
    se = math.sqrt(sum(v * v for v in cl.values()) * G / max(G - 1, 1)) / n
    loss = sum(not r["win"] for r in rows) / n
    avgp = sum(r["p"] for r in rows) / n
    cost = avgp + sum(fee100(r["p"]) for r in rows) / n / 100
    worst = min(sum(r[key] for r in rows if r["close"] == c) for c in set(r["close"] for r in rows)) if n < 200000 else float("nan")
    return dict(n=n, clusters=G, mean=mean, se=se, t=mean / se if se else float("nan"), loss=loss, be_loss=1 - cost,
                per_dollar=mean / (100 * cost), avg_ask=avgp, worst_cluster=worst)


def fmt(s):
    if not s:
        return "n 0"
    return (f"n {s['n']:5d} clusters {s['clusters']:5d} ask {s['avg_ask']:.3f} loss {100*s['loss']:.2f}% (break-even {100*s['be_loss']:.2f}%) "
            f"net {s['mean']:+.3f}c se {s['se']:.3f} t {s['t']:+.2f} per$ {100*s['per_dollar']:+.3f}% worst-cluster {s['worst_cluster']:+.0f}c")


if __name__ == "__main__":
    g = sys.argv[1] if len(sys.argv) > 1 else "A"
    rows = []
    for s in GROUPS[g]:
        for e in entries(s):
            if e["cov"] is not None:
                print("coverage", e["series"], e["cov"])
            else:
                rows.append(e)
    prim = [r for r in rows if r["lead"] == 3]
    print("\nPRIMARY (group", g, "m=3, ask 0.95-0.99):", fmt(stat(prim)))
    print("  one-contract fee ceiling:", fmt(stat(prim, "r1")))
    print("  first half :", fmt(stat([r for r in prim if r["close"] < HALF])))
    print("  second half:", fmt(stat([r for r in prim if r["close"] >= HALF])))
    for s in GROUPS[g]:
        print(f"  {s:10s}:", fmt(stat([r for r in prim if r["series"] == s])))
    print("\nCELLS")
    for lead in MS:
        for b, (lo, hi) in BANDS.items():
            print(f"  m={lead:2d} {b}:", fmt(stat([r for r in rows if r["lead"] == lead and lo <= r["p"] <= hi])))
