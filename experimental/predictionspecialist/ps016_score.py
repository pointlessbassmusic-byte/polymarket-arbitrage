"""PS-016 score: the shadow orders. A shadow bid at the best bid of the reversal side, read at the first tick
after the open, cancelled 120 s after the open if no public trade printed at or through it.
Written before any shadow tick was read. Usage: python3 ps016_score.py"""
import json
import math
import os
from collections import defaultdict
from pathlib import Path

D = Path(os.environ.get("PS_DATA_DIR", "ps_data")) / "ps016"


PWIN = {3: 0.523, 4: 0.526, 5: 0.546}   # PS-014 win rate of the reversal side by streak length (5 = 5 or more)
KUNIT = 0.02                            # a Kelly fraction of 0.02 is one unit


def kelly(streak, q):
    f = max(0.0, (PWIN[min(streak, 5)] - q) / (1 - q)) if 0 < q < 1 else 0.0
    return min(3.0, f / KUNIT)


def wstat(v):
    """v: list of (value, weight). Weighted mean per unit staked, with a plain standard error on the weighted terms."""
    v = [(x, w) for x, w in v if w > 0]
    W = sum(w for _, w in v)
    if not v or W <= 0:
        return "n 0"
    m = sum(x * w for x, w in v) / W
    se = math.sqrt(sum((w * (x - m)) ** 2 for x, w in v)) / W
    return f"n {len(v)} units {W:.1f} mean {100*m:+.2f}c per unit se {100*se:.2f} t {m/se if se else float('nan'):+.2f}"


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
    raw = {k: kelly(s["streak"], (lambda t, yes: float(t["bid"][0]) if yes else 1 - float(t["ask"][0]))(sorted(ticks[k], key=lambda r: r["t"])[0], s["side"] == "yes")) for k, s in sig.items() if len(ticks.get(k, [])) >= 100}
    tot = defaultdict(float)
    for k, w in raw.items():
        tot[k[1]] += w
    wt = {k: w * min(1.0, 3.0 / tot[k[1]]) if tot[k[1]] > 0 else 0.0 for k, w in raw.items()}   # window total capped at 3 units
    W = dict(thr=[], tch=[], settle_thr=[], settle_all=[])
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
                W[key].append((sum(px(later)) / 2 - q, wt[k]))
            if key == "thr" and win is not None:
                res["settle_thr"].append((win == yes) - q)
                W["settle_thr"].append(((win == yes) - q, wt[k]))
        if win is not None:
            res["settle_all"].append((win == yes) - q)
            W["settle_all"].append(((win == yes) - q, wt[k]))
            if fill_tch is None:
                res["unfilled_settle"].append((win == yes) - q)
    n = res["orders"]
    med = lambda v: sorted(v)[len(v) // 2] if v else float("nan")
    print(f"shadow orders {n}; first read {med(res['first']):.1f} s after the open; spread at placement median {100*med(res['spread']):.1f}c; size at the quote median {med(res['size']):.0f}")
    print(f"through fills {len(res['thr'])} ({100*len(res['thr'])/max(n,1):.0f}%): 60 s markout {stat(res['thr'])}; held to settlement {stat(res['settle_thr'])}")
    print(f"touch fills {len(res['tch'])} ({100*len(res['tch'])/max(n,1):.0f}%): 60 s markout {stat(res['tch'])}")
    print(f"every order, as if filled at the bid (upper bound), to settlement: {stat(res['settle_all'])}")
    print(f"orders never touched, to settlement (what the maker misses): {stat(res['unfilled_settle'])}")
    print("\nSECONDARY (amendment, gates nothing): size-weighted by capped fractional Kelly from PS-014 win rates")
    print(f"  orders with zero weight (bid at or above the PS-014 win rate): {sum(w == 0 for w in wt.values())} of {len(wt)}")
    print(f"  through fills, 60 s markout: flat {stat(res['thr'])} | weighted {wstat(W['thr'])}")
    print(f"  touch fills, 60 s markout:   flat {stat(res['tch'])} | weighted {wstat(W['tch'])}")
    print(f"  through fills to settlement: flat {stat(res['settle_thr'])} | weighted {wstat(W['settle_thr'])}")
    print(f"  every order to settlement:   flat {stat(res['settle_all'])} | weighted {wstat(W['settle_all'])}")
