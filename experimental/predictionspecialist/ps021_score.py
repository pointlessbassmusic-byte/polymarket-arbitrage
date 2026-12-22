"""PS-021 score: final-minute settlement average on Polymarket US 15-minute crypto windows, with dated book copies.
Replaces PS-007 (void). Written before any dated row was read. Usage: python3 ps021_score.py (once, at minimum n)"""
import json
import math
import os
from collections import defaultdict
from datetime import datetime
from pathlib import Path

D = Path(os.environ.get("PS_DATA_DIR", "ps_data")) / "ps007"
T_REG = 1797915600   # 2026-12-22T05:00Z: only windows opening at or after this count


def tts(s):
    return datetime.fromisoformat(s[:26].rstrip("Z") + "+00:00").timestamp()


def stat(v):
    n = len(v)
    if not n:
        return "n 0"
    m = sum(a for a, _ in v) / n
    cl = defaultdict(float)
    for a, c in v:
        cl[c] += a - m
    G = len(cl)
    se = math.sqrt(sum(x * x for x in cl.values()) * G / max(G - 1, 1)) / n
    return f"n {n} close times {G} mean {100*m:+.2f}c se {100*se:.2f} t {m/se if se else float('nan'):+.2f}"


W, IX, B = {}, {}, defaultdict(dict)
for r in map(json.loads, (D / "windows.jsonl").open()):
    W[(r["coin"], r["w"])] = r
for r in map(json.loads, (D / "index.jsonl").open()):
    IX[(r["coin"], r["w"])] = {c[0]: float(c[1]) for c in r["c"]}
for r in map(json.loads, (D / "books.jsonl").open()):
    if r["w"] >= T_REG and r.get("tt") and r["bids"] and r["offers"]:
        B[(r["coin"], r["w"])].setdefault(r["tt"], r)
cells, skip = defaultdict(list), defaultdict(int)
for k, copies in B.items():
    w, T = k[1], k[1] + 900
    win, c = W.get(k), IX.get(k)
    if not win or not c or win.get("strike") is None:
        skip["no window record"] += 1
        continue
    pr = json.loads(win["prices"]) if win.get("prices") else []
    if len(pr) != 2 or {float(pr[0]), float(pr[1])} != {0.0, 1.0}:
        skip["not settled"] += 1
        continue
    up = float(pr[0]) > 0.5
    dec = [r for tt, r in copies.items() if T - 45 <= tts(tt) < T - 15]
    if len(dec) != 1:
        skip["no single decision copy"] += 1
        continue
    r = dec[0]
    tau = tts(r["tt"])
    u = int(math.floor(tau)) - 3                     # newest index candle a reader has at tau
    if u not in c or u - 30 not in c:
        skip["index missing"] += 1
        continue
    K = float(win["strike"])
    slope = (c[u] - c[u - 30]) / 30
    spot = 2 * c[u] - c[u - 30]                      # linear estimate of spot from two trailing averages
    L = u - T + 61                                   # seconds of the settlement minute already elapsed
    E = (L * (spot - slope * (L - 1) / 2) + (60 - L) * spot) / 60
    m = (E - K) / K
    yes = m >= 0
    ask = float(r["offers"][0][0]) if yes else 1 - float(r["bids"][0][0])
    for th in (3, 5, 10):
        if abs(m) >= th / 1e4 and 0.50 <= ask <= 0.97:
            for fee in (0.11, 0.0695):
                cells[(th, fee)].append(((up == yes) - ask - fee * ask * (1 - ask), T))
    if 0.50 <= ask <= 0.97:
        cells[("REF favoured side by the rule, any margin", 0.11)].append(((up == yes) - ask - 0.11 * ask * (1 - ask), T))
print("windows with dated copies", len(B), "skipped", dict(skip))
for key in sorted(cells, key=str):
    v = cells[key]
    ts = sorted(t for _, t in v)
    h = ts[len(ts) // 2]
    print(f"margin >= {key[0]} bp, fee {key[1]}: {stat(v)} | halves {stat([x for x in v if x[1] < h])} / {stat([x for x in v if x[1] >= h])}")
