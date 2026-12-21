"""PS-003 analysis: fee-clearing coherence violations on minute-end quotes (no size information)."""
import json
import math
import sys
from collections import defaultdict
from datetime import datetime

import kx

OUT = kx.DATA / "ps003"


def fee(p):  # dollars per contract, 100-contract order
    return math.ceil(7 * 100 * p * (1 - p) - 1e-9) / 10000


def ts(s):
    return int(datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp())


def two(q):
    return q and q[0] is not None and q[1] is not None and float(q[0]) > 0 and float(q[1]) < 1


def load15():
    c15 = {}
    p = kx.DATA / "ps004" / "candles.jsonl"
    if p.exists():
        for line in p.read_text().splitlines():
            r = json.loads(line)
            if r["ticker"].startswith(("KXBTC15M", "KXETH15M")):
                c15[r["ticker"]] = {k[0]: (k[1], k[2]) for k in r["c"]}
    return c15


def run(half=None, drawn=None, coin=None):
    c15 = load15()
    res = {s: dict(n=0, v=[], runs=defaultdict(int), lastmin=[]) for s in "abcd"}
    cov = defaultdict(int)
    for line in (OUT / "quotes.jsonl").read_text().splitlines():
        r = json.loads(line)
        if "skip" in r:
            cov["skipped_hours"] += 1
            continue
        if coin and r["coin"] != coin:
            continue
        if half is not None and (drawn.index(r["close"]) % 2) != half:
            continue
        cov["coin_hours"] += 1
        close = ts(r["close"])
        th = [(k, {c[0]: (c[1], c[2]) for c in cs}) for _, k, cs in r["th"]]
        bk = [(k, {c[0]: (c[1], c[2]) for c in cs}) for _, k, cs in r["bk"]]
        q15 = c15.get(r["t15"], {})
        prev = {s: set() for s in "abcd"}
        runlen = {s: defaultdict(int) for s in "abcd"}
        for t in range(close - 3600 + 60, close + 1, 60):
            final = t > close - 60
            T = [(k, float(c[t][0]), float(c[t][1])) for k, c in th if two(c.get(t))]
            B = [(k, float(c[t][0]), float(c[t][1])) for k, c in bk if two(c.get(t))]
            Tm = {round(k, 2): (b, a) for k, b, a in T}
            viol = {s: {} for s in "abcd"}
            ok = {s: False for s in "abcd"}
            # (a) monotonic: YES(K1) + NO(K2), K1 < K2
            if len(T) >= 2:
                ok["a"] = True
                for i, (k1, b1, a1) in enumerate(T):
                    for k2, b2, a2 in T[i + 1:]:
                        v = b2 - a1 - fee(a1) - fee(1 - b2)
                        if v > 0:
                            viol["a"][(k1, k2)] = v
            # (b) NO on every bucket with a bid pays >= N-1
            if len(B) >= 2:
                ok["b"] = True
                v = sum(b for _, b, _ in B) - 1 - sum(fee(1 - b) for _, b, _ in B)
                if v > 0:
                    viol["b"][("allno",)] = v
            # (c) bucket against its two thresholds
            for lo, bb, ba in B:
                step = 100 if lo > 10000 else 5
                L, U = Tm.get(round(lo - 0.01, 2)), Tm.get(round(lo + step - 0.01, 2))
                if L and U:
                    ok["c"] = True
                    v1 = 1 - (ba + (1 - L[0]) + U[1]) - fee(ba) - fee(1 - L[0]) - fee(U[1])
                    v2 = 2 - ((1 - bb) + L[1] + (1 - U[0])) - fee(1 - bb) - fee(L[1]) - fee(1 - U[0])
                    if v1 > 0:
                        viol["c"][(lo, 1)] = v1
                    if v2 > 0:
                        viol["c"][(lo, 2)] = v2
            # (d) 15-minute market on the hour against the ladder
            q = q15.get(t)
            if two(q) and T:
                ok["d"] = True
                b15, a15 = float(q[0]), float(q[1])
                for k, b, a in T:
                    if k < r["s15"]:
                        v = b15 - a - fee(a) - fee(1 - b15)   # YES(K1) + NO(15M)
                    else:
                        v = b - a15 - fee(a15) - fee(1 - b)   # YES(15M) + NO(K2)
                    if v > 0:
                        viol["d"][k] = v
            for s in "abcd":
                if not ok[s]:
                    continue
                if final:
                    res[s]["lastmin"].append(max(viol[s].values(), default=0))
                    continue
                res[s]["n"] += 1
                res[s]["v"].append(max(viol[s].values(), default=0))
                big = {k for k, v in viol[s].items() if v >= 0.01}
                for k in list(runlen[s]):
                    if k not in big:
                        res[s]["runs"][runlen[s].pop(k)] += 1
                for k in big:
                    runlen[s][k] += 1
        for s in "abcd":
            for k, n in runlen[s].items():
                res[s]["runs"][n] += 1
    return res, cov


def show(res, cov, label):
    print(label, dict(cov))
    names = dict(a="(a) ladder monotonic", b="(b) buckets all-NO", c="(c) bucket vs thresholds", d="(d) 15m vs ladder")
    for s in "abcd":
        x = res[s]
        n = x["n"]
        if not n:
            print(f"  {names[s]}: n 0")
            continue
        any0 = sum(v > 0 for v in x["v"])
        c1 = sum(v >= 0.01 for v in x["v"])
        vs = sorted(v for v in x["v"] if v >= 0.01)
        runs = sorted(k for k, c in x["runs"].items() for _ in range(c))
        med = runs[len(runs) // 2] if runs else 0
        lm = x["lastmin"]
        print(f"  {names[s]}: event-minutes {n}, fee-clearing {any0} ({100*any0/n:.3f}%), >=1c {c1} ({100*c1/n:.3f}%), "
              f"median size {100*vs[len(vs)//2] if vs else 0:.1f}c max {100*max(x['v']):.1f}c, runs {len(runs)} median life {med} min "
              f"share of runs >=2 min {sum(r >= 2 for r in runs)/len(runs) if runs else 0:.2f}; final minute: {sum(v >= 0.01 for v in lm)}/{len(lm)} >=1c")


if __name__ == "__main__":
    import pathlib
    drawn = json.loads((pathlib.Path(__file__).parent / "draws/ps003_close_hours.json").read_text())["close_hours"]
    show(*run(), "ALL")
    show(*run(0, drawn), "HALF even draw index")
    show(*run(1, drawn), "HALF odd draw index")
    for coin in ("BTC", "ETH"):
        show(*run(coin=coin), coin)
