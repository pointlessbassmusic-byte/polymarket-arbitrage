"""PS-007 score: does the Polymarket US book in the final minute price the 60-second settlement average?
Written before any recorded book was read. Usage: python3 ps007_score.py"""
import json
import math
import os
from collections import defaultdict
from pathlib import Path

D = Path(os.environ.get("PS_DATA_DIR", "ps_data")) / "ps007"
LAT = 4          # index seconds with timestamp <= decision - LAT are treated as known
THETA = 0.03     # minimum modelled edge after the fee, dollars
DEC = [40, 30, 20, 10]
PRIMARY = 20
FEES = {"0.11": 0.11, "0.0695": 0.0695}


def N(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def load():
    win, idx, books = {}, {}, defaultdict(list)
    for l in (D / "windows.jsonl").read_text().splitlines():
        r = json.loads(l)
        win[(r["coin"], r["w"])] = r
    for l in (D / "index.jsonl").read_text().splitlines():
        r = json.loads(l)
        idx[(r["coin"], r["w"])] = {k[0]: float(k[1]) for k in r["c"]}
    for l in (D / "books.jsonl").read_text().splitlines():
        r = json.loads(l)
        if r["ok"] and r["bids"] and r["offers"]:
            books[(r["coin"], r["w"])].append(r)
    return win, idx, books


def avg(ix, a, b):  # mean of closes with timestamps a..b inclusive, None if any second is missing
    v = [ix.get(t) for t in range(a, b + 1)]
    return None if any(x is None for x in v) else sum(v) / len(v)


def precondition(win, idx):
    """Which 60 seconds settle the contract: A = [T-60, T-1], B = [T-59, T]. Chosen by reproduction of settlementPrice."""
    out = {}
    for name, off in (("A", 0), ("B", 1)):
        ok = n = oks = 0
        for k, r in win.items():
            if r["settle"] is None or r["strike"] is None or k not in idx:
                continue
            T, tol = k[1] + 900, 1.5 * 10 ** -(r["dec"] or 2)
            s, o = avg(idx[k], T - 60 + off, T - 1 + off), avg(idx[k], k[1] - 60 + off, k[1] - 1 + off)
            if s is None or o is None:
                continue
            n += 1
            ok += abs(s - float(r["settle"])) <= tol
            oks += abs(o - float(r["strike"])) <= tol
        out[name] = (n, ok, oks)
    return out


def fair(ix, T, t_dec, K, off, mode):
    last = t_dec - LAT                      # newest known index second
    first = T - 60 + off
    known = [ix.get(t) for t in range(first, last + 1)]
    S = ix.get(last)
    hist = [ix.get(t) for t in range(T - 660, T - 60)]
    if S is None or any(x is None for x in known) or any(x is None for x in hist):
        return None
    d = [math.log(hist[i + 1] / hist[i]) for i in range(len(hist) - 1)]
    sig = math.sqrt(sum(x * x for x in d) / len(d)) * S   # per-second, price units
    if sig <= 0:
        return None
    if mode == "avg":
        n = 60 - len(known)                 # seconds of the average still unknown
        need = (60 * K - sum(known)) / n    # mean the unknown seconds must reach
        sd = sig * math.sqrt((n + 1) * (2 * n + 1) / (6 * n))
    else:                                   # control: a digital on the last index value at the close
        n = (T - 1 + off) - last
        need, sd = K, sig * math.sqrt(n)
    return N((S - need) / sd)


def entries(win, idx, books, off, mode, coef):
    rows = []
    for k, r in win.items():
        if r["settle"] is None or r["strike"] is None or k not in idx or r["prices"] in (None, "", '["0","0"]'):
            continue
        T, K = k[1] + 900, float(r["strike"])
        pr = json.loads(r["prices"]) if isinstance(r["prices"], str) else r["prices"]
        up = float(pr[0]) > 0.5
        bs = sorted(books.get(k, []), key=lambda b: b["t1"])
        for s in DEC:
            snap = next((b for b in bs if T - s <= b["t1"] < T - s + 3), None)
            if not snap:
                continue
            conf = next((b for b in bs if b["t1"] >= snap["t1"] + 2 and b["t1"] < snap["t1"] + 6), None)
            F = fair(idx[k], T, T - s, K, off, mode)
            if F is None or conf is None:
                continue
            ay, an = float(snap["offers"][0][0]), 1 - float(snap["bids"][0][0])
            ay2, an2 = max(ay, float(conf["offers"][0][0])), max(an, 1 - float(conf["bids"][0][0]))
            mid = (ay + 1 - an) / 2
            fee = lambda p: coef * p * (1 - p)
            ey, en = F - ay2 - fee(ay2), (1 - F) - an2 - fee(an2)
            side = "yes" if ey >= en else "no"
            e, p = (ey, ay2) if side == "yes" else (en, an2)
            size = float(conf["offers"][0][1]) if side == "yes" else float(conf["bids"][0][1])
            rows.append(dict(coin=k[0], T=T, s=s, F=F, mid=mid, up=up, take=e >= THETA and 0 < p < 1, side=side, p=p,
                             size=size, ret=((up if side == "yes" else not up) - p - fee(p))))
    return rows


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
    return (f"n {n} clusters {G} mean {100*m:+.2f}c se {100*se:.2f} t {m/se if se else float('nan'):+.2f} "
            f"win {sum(r['ret'] > 0 for r in rows)/n:.2f} avg price {sum(r['p'] for r in rows)/n:.3f} median size {sz[n//2]:.0f}")


if __name__ == "__main__":
    win, idx, books = load()
    pc = precondition(win, idx)
    print("precondition (window-coins, settle reproduced, strike reproduced):", pc)
    off = 0 if pc["A"][1] >= pc["B"][1] else 1
    n, ok, oks = pc["AB"[off]]
    print("convention", "AB"[off], "settle share", ok / max(n, 1), "strike share", oks / max(n, 1))
    for fname, coef in FEES.items():
        for mode in ("avg", "spot"):
            rows = entries(win, idx, books, off, mode, coef)
            print(f"\nfee {fname} model {mode}: snapshots {len(rows)}")
            for s in DEC:
                x = [r for r in rows if r["s"] == s]
                if not x:
                    continue
                brier_f = sum((r["F"] - r["up"]) ** 2 for r in x) / len(x)
                brier_m = sum((r["mid"] - r["up"]) ** 2 for r in x) / len(x)
                tk = [r for r in x if r["take"]]
                tag = " PRIMARY" if s == PRIMARY and mode == "avg" and fname == "0.11" else ""
                print(f"  s={s:2d}{tag}: n {len(x)} Brier model {brier_f:.4f} book mid {brier_m:.4f} | entries: {stat(tk)}")
                if tag:
                    ts = sorted({r["T"] for r in x})
                    half = ts[len(ts) // 2] if ts else 0
                    print("     first half :", stat([r for r in tk if r["T"] < half]))
                    print("     second half:", stat([r for r in tk if r["T"] >= half]))
                    for c in sorted({r["coin"] for r in tk}):
                        print(f"     {c:5s}:", stat([r for r in tk if r["coin"] == c]))
