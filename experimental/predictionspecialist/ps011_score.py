"""PS-011: does a thin Polymarket US 15-minute book lag its own settlement index? Minute-end books from the PS-006
recorder against the venue's per-second index. Written before any of these books was read against the index.
Usage: python3 ps011_score.py fetch | score"""
import json
import math
import os
import sys
import time
import urllib.request
from collections import defaultdict
from pathlib import Path

D = Path(os.environ.get("PS_DATA_DIR", "ps_data"))
START = 1797886800  # 2026-12-21T21:00:00Z: first window used (after the registration push)
LAT, THETA = 4, 0.03
FEES = {"0.0695": 0.0695, "0.11": 0.11}
ALTS, MAJ = ("sol", "xrp", "doge"), ("btc", "eth")
N = lambda x: 0.5 * (1 + math.erf(x / math.sqrt(2)))


def get(path):
    req = urllib.request.Request("https://gateway.polymarket.us" + path, headers={"User-Agent": "research-reader/1.0", "Accept": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=15))


def windows():
    w = {}
    for l in (D / "ps006" / "windows.jsonl").read_text().splitlines():
        r = json.loads(l)
        if r["w"] >= START and r["strike"] and r["prices"] not in (None, "", '["0","0"]'):
            w[(r["coin"], r["w"])] = r
    return w


def fetch():
    out = D / "ps011"
    out.mkdir(exist_ok=True)
    f = out / "index.jsonl"
    done = {tuple(json.loads(l)["k"]) for l in f.read_text().splitlines()} if f.exists() else set()
    with f.open("a") as fh:
        for (c, w) in sorted(windows()):
            if (c, w) in done:
                continue
            j = get(f"/v1/asset-prices/history?assets=crypto:{c}&from={w - 605}&to={w + 905}&bucket=ASSET_PRICE_BUCKET_1S")
            cs = [[int(k["timestamp"]), k["close"]] for s in j.get("series", []) for k in s.get("candles", [])]
            fh.write(json.dumps(dict(k=[c, w], c=cs)) + "\n")
            time.sleep(0.15)


def score():
    win = windows()
    idx = {}
    for l in (D / "ps011" / "index.jsonl").read_text().splitlines():
        r = json.loads(l)
        idx[tuple(r["k"])] = {t: float(v) for t, v in r["c"]}
    books = defaultdict(dict)
    for l in (D / "ps006" / "books.jsonl").read_text().splitlines():
        r = json.loads(l)
        if r["ok"] and r["bids"] and r["offers"] and r["w"] >= START:
            books[(r["coin"], r["w"])][r["minute_end"]] = r
    # settlement-seconds convention by reproduction of the strike (A = [w-60, w-1], B = [w-59, w])
    rep = {}
    for name, off in (("A", 0), ("B", 1)):
        ok = n = 0
        for k, r in win.items():
            ix = idx.get(k, {})
            v = [ix.get(t) for t in range(k[1] - 60 + off, k[1] + off)]
            if any(x is None for x in v):
                continue
            n += 1
            ok += abs(sum(v) / 60 - float(r["strike"])) <= 2e-4 * float(r["strike"])
        rep[name] = (n, ok)
    off = 0 if rep["A"][1] >= rep["B"][1] else 1
    print("strike reproduction (windows, within 2bp):", rep, "convention", "AB"[off])
    for fname, coef in FEES.items():
        rows = []
        for k, r in win.items():
            ix, bk = idx.get(k), books.get(k)
            if not ix or not bk:
                continue
            w, T, K = k[1], k[1] + 900, float(r["strike"])
            pr = json.loads(r["prices"]) if isinstance(r["prices"], str) else r["prices"]
            up = float(pr[0]) > 0.5
            hist = [ix.get(t) for t in range(w - 600, w)]
            if any(x is None for x in hist):
                continue
            d = [math.log(hist[i + 1] / hist[i]) for i in range(len(hist) - 1)]
            sig = math.sqrt(sum(x * x for x in d) / len(d))
            if sig <= 0:
                continue
            for me in range(w + 120, w + 780 + 1, 60):   # minute ends 2..13
                b = bk.get(me)
                S = ix.get(me - LAT)
                if not b or S is None or b["t"] - me > 3:
                    continue
                n1 = (T - 60 + off) - (me - LAT)
                sd = sig * S * math.sqrt(n1 + 61 * 121 / 360)
                F = N((S - K) / sd)
                ay, an = float(b["offers"][0][0]), 1 - float(b["bids"][0][0])
                fee = lambda p: coef * p * (1 - p)
                ey, en = F - ay - fee(ay), (1 - F) - an - fee(an)
                side, e, p = ("yes", ey, ay) if ey >= en else ("no", en, an)
                size = float(b["offers"][0][1] if side == "yes" else b["bids"][0][1])
                rows.append(dict(coin=k[0], T=T, me=me, F=F, mid=(ay + 1 - an) / 2, up=up, take=e >= THETA and 0.02 < p < 0.98, p=p, size=size,
                                 ret=(up if side == "yes" else not up) - p - fee(p)))
        print(f"\nfee {fname}: window-minutes {len(rows)}")
        for label, coins in (("ALTS (sol, xrp, doge)" + (" PRIMARY" if fname == "0.0695" else ""), ALTS), ("MAJORS (btc, eth) control", MAJ)):
            x = [r for r in rows if r["coin"] in coins]
            if not x:
                continue
            first = {}
            for r in sorted(x, key=lambda r: r["me"]):   # one entry per window-coin: the first minute the rule fires
                if r["take"]:
                    first.setdefault((r["coin"], r["T"]), r)
            tk = list(first.values())
            bf, bm = sum((r["F"] - r["up"]) ** 2 for r in x) / len(x), sum((r["mid"] - r["up"]) ** 2 for r in x) / len(x)
            print(f"  {label}: n {len(x)} Brier model {bf:.4f} book mid {bm:.4f} | entries: {stat(tk)}")
            ts = sorted({r["T"] for r in x})
            half = ts[len(ts) // 2]
            print("     first half :", stat([r for r in tk if r["T"] < half]))
            print("     second half:", stat([r for r in tk if r["T"] >= half]))
            for c in coins:
                print(f"     {c:5s}:", stat([r for r in tk if r["coin"] == c]))


def stat(rows):
    n = len(rows)
    if not n:
        return "n 0"
    m = sum(r["ret"] for r in rows) / n
    cl = defaultdict(float)
    for r in rows:
        cl[r["T"]] += r["ret"] - m
    G = len(cl)
    se = math.sqrt(sum(v * v for v in cl.values()) * G / max(G - 1, 1)) / n
    sz = sorted(r["size"] for r in rows)
    return f"n {n} clusters {G} mean {100*m:+.2f}c se {100*se:.2f} t {m/se if se else float('nan'):+.2f} avg price {sum(r['p'] for r in rows)/n:.3f} median size {sz[n//2]:.0f}"


if __name__ == "__main__":
    {"fetch": fetch, "score": score}[sys.argv[1]]()
