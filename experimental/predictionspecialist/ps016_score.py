"""PS-016 score: the shadow orders. A shadow bid at the best bid of the reversal side, read at the first tick
after the open, cancelled 120 s after the open if no public trade printed at or through it.
Written before any shadow tick was read. Usage: python3 ps016_score.py"""
import json
import math
import os
from collections import defaultdict
from pathlib import Path

D = Path(os.environ.get("PS_DATA_DIR", "ps_data")) / "ps016"


def stat(v):
    n = len(v)
    if not n:
        return "n 0"
    m = sum(v) / n
    se = math.sqrt(sum((x - m) ** 2 for x in v) / max(n - 1, 1) / n)
    return f"n {n} mean {100*m:+.2f}c se {100*se:.2f} t {m/se if se else float('nan'):+.2f}"


if __name__ == "__main__":
    sig = {(r["coin"], r["w"]): r for r in map(json.loads, (D / "signals.jsonl").open()) if r["signal"]}
    ticks = defaultdict(list)
    for r in map(json.loads, (D / "ticks.jsonl").open()):
        if r["bid"] and r["ask"]:
            ticks[(r["coin"], r["w"])].append(r)
    out = {}
    if (D / "outcomes.jsonl").exists():
        for r in map(json.loads, (D / "outcomes.jsonl").open()):
            pr = json.loads(r["prices"]) if isinstance(r["prices"], str) else (r["prices"] or [])
            if len(pr) == 2 and {float(pr[0]), float(pr[1])} == {0.0, 1.0}:
                out[(r["coin"], r["w"])] = float(pr[0]) > 0.5
    res = dict(orders=0, thr=[], tch=[], settle_thr=[], settle_all=[], first=[], spread=[], size=[], unfilled_settle=[])
    for k, s in sig.items():
        tk = sorted(ticks.get(k, []), key=lambda r: r["t"])
        if len(tk) < 100:
            continue
        yes = s["side"] == "yes"
        px = lambda r: (float(r["bid"][0]), float(r["ask"][0])) if yes else (1 - float(r["ask"][0]), 1 - float(r["bid"][0]))   # reversal-side bid, ask
        t0 = tk[0]
        q = px(t0)[0]
        res["orders"] += 1
        res["first"].append(t0["t"] - k[1])
        res["spread"].append(px(t0)[1] - q)
        res["size"].append(float((t0["bid"] if yes else t0["ask"])[1]))
        fill_thr = fill_tch = None
        for a, b in zip(tk, tk[1:]):
            if b["t"] > k[1] + 120:
                break
            traded = b["vol"] != a["vol"] and b["ltp"] is not None
            tp = (float(b["ltp"]) if yes else 1 - float(b["ltp"])) if traded else None   # last trade in reversal-side terms
            if fill_thr is None and traded and tp < q - 1e-9:
                fill_thr = b       # a public trade printed THROUGH the bid: filled whatever the queue
            if fill_tch is None and ((traded and tp <= q + 1e-9) or px(b)[0] < q - 1e-9):
                fill_tch = b       # a print at the bid, or the level gone: filled only at the front of the queue
        win = out.get(k)
        for f, key in ((fill_thr, "thr"), (fill_tch, "tch")):
            if f is None:
                continue
            later = next((r for r in tk if r["t"] >= f["t"] + 60), None)
            if later:
                res[key].append(sum(px(later)) / 2 - q)     # 60-second markout per fill
            if key == "thr" and win is not None:
                res["settle_thr"].append((win == yes) - q)
        if win is not None:
            res["settle_all"].append((win == yes) - q)
            if fill_tch is None:
                res["unfilled_settle"].append((win == yes) - q)
    n = res["orders"]
    med = lambda v: sorted(v)[len(v) // 2] if v else float("nan")
    print(f"shadow orders {n}; first read {med(res['first']):.1f} s after the open; spread at placement median {100*med(res['spread']):.1f}c; size at the quote median {med(res['size']):.0f}")
    print(f"through fills {len(res['thr'])} ({100*len(res['thr'])/max(n,1):.0f}%): 60 s markout {stat(res['thr'])}; held to settlement {stat(res['settle_thr'])}")
    print(f"touch fills {len(res['tch'])} ({100*len(res['tch'])/max(n,1):.0f}%): 60 s markout {stat(res['tch'])}")
    print(f"every order, as if filled at the bid (upper bound), to settlement: {stat(res['settle_all'])}")
    print(f"orders never touched, to settlement (what the maker misses): {stat(res['unfilled_settle'])}")
