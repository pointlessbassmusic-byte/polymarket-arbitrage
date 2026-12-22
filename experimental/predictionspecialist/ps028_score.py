"""PS-028 score: hourly Up/Down on Polymarket US, 40 taker cells, fit then hold-out.
Usage: ps028_score.py check | score | selftest     (score is run once)"""
import json
import math
import os
import random
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

D = Path(os.environ.get("PS_DATA_DIR", "ps_data")) / "ps028"
SPLIT = int(datetime(2026, 12, 1, tzinfo=timezone.utc).timestamp())
GROUP = {a: "crypto" for a in ("btc", "eth", "sol", "xrp")} | {a: "commodity" for a in ("gold", "silver", "wti", "natgas")}
EDGES = [(0.05, 0.20), (0.20, 0.35), (0.35, 0.50), (0.50, 0.65), (0.65, 0.80), (0.80, 0.95)]
FEE = 0.0695
CELLS = [("price", g, m, e) for g in ("crypto", "commodity") for m in (15, 30, 45) for e in EDGES] + [("streak3", g, m, None) for g in ("crypto", "commodity") for m in (2, 5)]


def stat(v):
    n = len(v)
    if not n:
        return dict(n=0, mean=0.0, se=0.0, t=0.0, G=0)
    m = sum(x for x, _ in v) / n
    cl = defaultdict(float)
    for x, g in v:
        cl[g] += x - m
    G = len(cl)
    se = math.sqrt(sum(e * e for e in cl.values()) * G / max(G - 1, 1)) / n
    return dict(n=n, G=G, mean=100 * m, se=100 * se, t=m / se if se else 0.0)


def load():
    B = {}
    for r in map(json.loads, (D / "index.jsonl").open()):
        for t, v in r["v"].items():
            if v is not None:
                B[(r["a"], int(t))] = float(v)
    W = {}
    for r in map(json.loads, (D / "windows.jsonl").open()):
        k = (r["a"], r["w"])
        s, e = B.get(k), B.get((r["a"], r["w"] + 3600))
        ph = {round(t / 60): (float(l), float(x)) for t, l, x in r["ph"] if l is not None and x is not None}
        if s is not None and e is not None and len(ph) >= 30:
            W[k] = dict(up=e >= s, ph=ph)
    return W, B


def trades(W, keys, cell):
    """-> [(net return, close, ask, win)]. The ask that sets the condition is minute m's; the ask paid is minute m+1's."""
    kind, g, m, e = cell
    out = []
    for a, w in keys:
        if GROUP[a] != g:
            continue
        r = W[(a, w)]
        c, x = r["ph"].get(m), r["ph"].get(m + 1)
        if not c or not x:
            continue
        if kind == "price":
            sides = [i for i in (0, 1) if e[0] <= c[i] < e[1]]
        else:
            p = [W.get((a, w - 3600 * j)) for j in (1, 2, 3)]
            if None in p or len({q["up"] for q in p}) != 1:
                continue
            sides = [1 if p[0]["up"] else 0]
        for i in sides:
            ask = x[i]
            if 0.02 <= ask <= 0.98:
                win = r["up"] == (i == 0)
                out.append((win - ask - FEE * ask * (1 - ask), w + 3600, ask, win))
    return out


def show(cell, v):
    s = stat([(x[0], x[1]) for x in v])
    n = max(len(v), 1)
    nm = f"{cell[0]} {cell[1]} m={cell[2]}" + (f" ask {cell[3][0]:.2f}-{cell[3][1]:.2f}" if cell[3] else "")
    return s, f"{nm:44s} n {s['n']:6d} closes {s['G']:5d} ask {sum(x[2] for x in v)/n:.3f} win {sum(x[3] for x in v)/n:.3f} net {s['mean']:+.2f}c se {s['se']:.2f} t {s['t']:+.2f}"


def score(W):
    fit, hold = [k for k in W if k[1] < SPLIT], [k for k in W if k[1] >= SPLIT]
    print("windows", len(W), "fit", len(fit), "hold-out", len(hold), {a: sum(k[0] == a for k in W) for a in GROUP})
    sel = []
    print("FIT")
    for c in CELLS:
        s, line = show(c, trades(W, fit, c))
        print(" ", line)
        if s["n"] >= 300 and s["mean"] > 0 and s["t"] >= 3.0:
            sel.append((s["t"], c))
    sel = [c for _, c in sorted(sel, key=lambda z: -z[0])[:3]]
    if not sel:
        print("nothing selected on the fit part; the hold-out was not read")
    for c in sel:
        s, line = show(c, trades(W, hold, c))
        print("HOLD-OUT", line, "PASS" if s["n"] >= 200 and s["mean"] > 0 and s["t"] >= 2.5 else "FAIL")
    return sel


def check():
    W, B = load()
    n = eq = tie = out = 0
    fees = defaultdict(int)
    for r in map(json.loads, (D / "events.jsonl").open()):
        if r["strike"] is None or r["settle"] is None:
            continue
        s, e = B.get((r["a"], r["w"])), B.get((r["a"], r["w"] + 3600))
        fees[(GROUP[r["a"]], r["fee"])] += 1
        if s is None or e is None:
            continue
        n += 1
        eq += abs(s - float(r["strike"])) <= 1e-4 * s and abs(e - float(r["settle"])) <= 1e-4 * e
        pr = json.loads(r["prices"] or "[]")
        if len(pr) == 2 and {float(pr[0]), float(pr[1])} == {0.0, 1.0}:
            tie += 1
            out += (float(pr[0]) == 1.0) == (e >= s)
    print("events checked", n, "strike and settlement within 1 bp", eq, "| outcome checked", tie, "equal", out, "| fee field", dict(fees), "| usable windows", len(W))


def selftest():
    for edge in (0.0, 0.08):                              # planted on both sides of the 0.65-0.80 band
        rg, W = random.Random(5), {}
        for i in range(1500):
            w = SPLIT - 1000 * 3600 + 3600 * i
            for a in GROUP:
                p = rg.uniform(0.1, 0.9)
                e = edge if 0.65 <= p + 0.005 < 0.80 else -edge if 0.65 <= 1 - p + 0.005 < 0.80 else 0
                W[(a, w)] = dict(up=rg.random() < p + e, ph={m: (p + 0.005, 1 - p + 0.005) for m in range(61)})
        print("planted edge", edge, "->", score(W))


if __name__ == "__main__":
    {"check": check, "score": lambda: score(load()[0]), "selftest": selftest}[sys.argv[1]]()
