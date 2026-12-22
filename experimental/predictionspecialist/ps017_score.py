"""PS-017 score: do early-window flow signals beat the ask one minute into a Polymarket US 15-minute window?
Written before any recorded row was read. Usage: python3 ps017_score.py
2026-12-22 amendment (before any scoring): the keyless book is a copy refreshed every 30 s. Ticks are collapsed to
dated copies (ps016_score.dated). The decision copy is the last one dated at or before open + 60 s; signals use
copies up to it; the entry price is the next copy's ask (one copy, so the worse-of-two rule no longer applies)."""
import json
import math
import os
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from ps016_score import dated

D = Path(os.environ.get("PS_DATA_DIR", "ps_data")) / "ps017"
FEE = 0.0695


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
    return f"n {n} clusters {G} mean {100*m:+.2f}c se {100*se:.2f} t {m/se if se else float('nan'):+.2f}"


if __name__ == "__main__":
    out = {}
    for r in map(json.loads, (D / "outcomes.jsonl").open()):
        pr = json.loads(r["prices"]) if isinstance(r["prices"], str) else (r["prices"] or [])
        if len(pr) == 2 and {float(pr[0]), float(pr[1])} == {0.0, 1.0}:
            out[(r["coin"], r["w"])] = float(pr[0]) > 0.5
    ticks = defaultdict(list)
    for r in map(json.loads, (D / "ticks.jsonl").open()):
        if r["bid"] and r["ask"]:
            ticks[(r["coin"], r["w"])].append(r)
    cbi = {}
    for r in map(json.loads, (D / "cb.jsonl").open()):
        buy = sell = 0.0
        for t, side, size, _ in r["tr"]:
            ts = datetime.fromisoformat(t.replace("Z", "+00:00")).timestamp()
            if r["w"] - 60 <= ts < r["w"]:
                # Coinbase reports the MAKER side: side 'sell' means a taker bought
                if side == "sell":
                    buy += float(size)
                else:
                    sell += float(size)
        if buy + sell > 0:
            cbi[(r["coin"], r["w"])] = (buy - sell) / (buy + sell)
    cells = defaultdict(list)
    skipped = defaultdict(int)
    for k, up in out.items():
        tk = dated(ticks[k]) if ticks.get(k) else None
        w = k[1]
        if not tk:
            skipped["undatable or no two-sided ticks"] += 1
            continue
        e1 = next((r for r in reversed(tk) if r["t"] <= w + 60), None)          # decision copy
        e2 = next((r for r in tk if e1 and r["t"] > e1["t"] + 1), None)         # entry copy, 30 s later
        if not e1 or not e2 or e1["t"] < w + 29 or e2["t"] > w + 95:
            skipped["no decision or entry copy"] += 1
            continue
        tk = [r for r in tk if r["t"] <= e1["t"]]
        ask_y, ask_n = float(e2["ask"][0]), 1 - float(e2["bid"][0])

        def trade(cell, yes):
            p = ask_y if yes else ask_n
            if 0.02 < p < 0.98:
                cells[cell].append(((up == yes) - p - FEE * p * (1 - p), w))

        # venue trade flow in the first minute, by the tick rule against the previous read's quote
        f = v = 0.0
        for a, b in zip(tk, tk[1:]):
            if b["t"] > w + 60 or a["vol"] is None or b["vol"] is None or b["ltp"] is None:
                continue
            dv = float(b["vol"]) - float(a["vol"])
            if dv <= 0:
                continue
            lt = float(b["ltp"])
            sgn = 1 if lt >= float(a["ask"][0]) - 1e-9 else (-1 if lt <= float(a["bid"][0]) + 1e-9 else 0)
            f += sgn * dv
            v += dv
        if v >= 50 and abs(f / v) >= 0.5:
            trade("F1 venue flow, follow", f > 0)
            trade("F2 venue flow, fade", f < 0)
        bs, as_ = float(e1["bid"][1]), float(e1["ask"][1])
        if bs + as_ > 0 and abs(bs - as_) / (bs + as_) >= 0.5:
            trade("B1 book imbalance at the best, follow", bs > as_)
            trade("B2 book imbalance at the best, fade", bs < as_)
        if k in cbi and abs(cbi[k]) >= 0.3:
            trade("C1 Coinbase pre-open taker imbalance, follow", cbi[k] > 0)
            trade("C2 Coinbase pre-open taker imbalance, fade", cbi[k] < 0)
        trade("REF buy Up one minute in (cost of taking)", True)
    print("windows skipped:", dict(skipped))
    for c in sorted(cells):
        v = cells[c]
        ts = sorted(t for _, t in v)
        half = ts[len(ts) // 2]
        print(f"{c}: {stat(v)} | halves {stat([x for x in v if x[1] < half])} / {stat([x for x in v if x[1] >= half])}")
