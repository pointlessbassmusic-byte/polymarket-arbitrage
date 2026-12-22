"""PS-016 score: the shadow orders. A shadow bid at the best bid of the reversal side, read at the first tick
after the open, cancelled 120 s after the open if no public trade printed at or through it.
Written before any shadow tick was read. Usage: python3 ps016_score.py
2026-12-22 amendment (before any scoring): the keyless book is a copy refreshed every 30 s, so every tick is dated
by the book's transactTime (older ticks: by the window's refresh grid, rebuilt from an observed change) and the
ticks are collapsed to one row per copy. A signal is kept only if the streak recomputed from the index candles
stamped T-1 (the settlement values) agrees with the side that was logged."""
import json
import math
import os
from collections import defaultdict
from pathlib import Path

import time
import urllib.request
from datetime import datetime

D = Path(os.environ.get("PS_DATA_DIR", "ps_data")) / "ps016"
drop = defaultdict(int)


def tts(s):
    return datetime.fromisoformat(s[:26].rstrip("Z") + "+00:00").timestamp()


def dated(tk):
    """Ticks of one window -> one row per book copy, each with 't' replaced by the copy's own time. None if undatable."""
    tk = sorted(tk, key=lambda r: r["t"])
    key = lambda r: (r["bid"], r["ask"], r["vol"], r["ltp"], r.get("ltt"))
    if all(r.get("tt") for r in tk):
        out = {}
        for r in tk:
            out.setdefault(r["tt"], dict(r, t=tts(r["tt"])))
        return sorted(out.values(), key=lambda r: r["t"])
    ch = [b["t"] for a, b in zip(tk, tk[1:]) if key(a) != key(b) and b["t"] - a["t"] < 2.5]
    if not ch:
        return None
    ph = (ch[0] - 0.5) % 30          # a change is seen up to one read (1 s) after the refresh
    out = {}
    for r in tk:
        g = math.floor((r["t"] - ph) / 30) * 30 + ph
        out.setdefault(round(g, 1), dict(r, t=g))
    return sorted(out.values(), key=lambda r: r["t"])


def settle_values(need):
    """Index candle stamped T-1 for each (coin, T): the settlement value of the window ending at T. Cached."""
    f = D / "boundary_cache.json"
    c = json.loads(f.read_text()) if f.exists() else {}
    for coin, T in sorted(need):
        k = f"{coin}:{T}"
        if k in c:
            continue
        try:
            u = f"https://gateway.polymarket.us/v1/asset-prices/history?assets=crypto:{coin}&from={T - 3}&to={T + 1}&bucket=ASSET_PRICE_BUCKET_1S"
            j = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "research-reader/1.0"}), timeout=8))
            d = {int(x["timestamp"]): float(x["close"]) for s_ in j.get("series", []) for x in s_.get("candles", [])}
            c[k] = d.get(T - 1)
        except Exception:
            c[k] = None
        time.sleep(0.25)
    f.write_text(json.dumps(c))
    return c


def recheck(sig):
    """Keep a signal only if the venue-settlement streak ending at its open has length >= 3 and the same side."""
    c = settle_values({(k[0], k[1] - 900 * i) for k in sig for i in range(0, 10)})
    keep = {}
    for k, s_ in sig.items():
        v = [c.get(f"{k[0]}:{k[1] - 900 * i}") for i in range(0, 10)]
        outs = []
        for x, y in zip(v, v[1:]):
            if x is None or y is None:
                break
            outs.append(x >= y)
        n = 0
        for u in outs:
            if u != outs[0]:
                break
            n += 1
        if n >= 3 and ("no" if outs[0] else "yes") == s_["side"]:
            keep[k] = dict(s_, streak=n)
        else:
            drop["signal disagrees with settlement values"] += 1
    return keep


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
    sig = recheck(sig)
    raw_ticks = defaultdict(list)
    for r in map(json.loads, (D / "ticks.jsonl").open()):
        if r["bid"] and r["ask"]:
            raw_ticks[(r["coin"], r["w"])].append(r)
    ticks = {}
    for k, v in raw_ticks.items():
        if k not in sig:
            continue
        d = dated(v)
        if d is None:
            drop["window cannot be dated (no observed change)"] += 1
            continue
        d = [r for r in d if r["t"] >= k[1]]          # the order is placed on the first copy dated at or after the open
        if len(d) < 6 or d[0]["t"] > k[1] + 31 or d[-1]["t"] < k[1] + 180:
            drop["no two-sided copy dated within 31 s of the open, or fewer than 6 copies"] += 1
            continue
        ticks[k] = d
    out = {}
    if (D / "outcomes.jsonl").exists():
        for r in map(json.loads, (D / "outcomes.jsonl").open()):
            pr = json.loads(r["prices"]) if isinstance(r["prices"], str) else (r["prices"] or [])
            if len(pr) == 2 and {float(pr[0]), float(pr[1])} == {0.0, 1.0}:
                out[(r["coin"], r["w"])] = float(pr[0]) > 0.5
    raw = {k: kelly(s["streak"], (lambda t, yes: float(t["bid"][0]) if yes else 1 - float(t["ask"][0]))(sorted(ticks[k], key=lambda r: r["t"])[0], s["side"] == "yes")) for k, s in sig.items() if k in ticks}
    tot = defaultdict(float)
    for k, w in raw.items():
        tot[k[1]] += w
    wt = {k: w * min(1.0, 3.0 / tot[k[1]]) if tot[k[1]] > 0 else 0.0 for k, w in raw.items()}   # window total capped at 3 units
    W = dict(thr=[], tch=[], settle_thr=[], settle_all=[])
    res = dict(orders=0, thr=[], tch=[], settle_thr=[], settle_all=[], first=[], spread=[], size=[], unfilled_settle=[])
    for k, s in sig.items():
        tk = ticks.get(k)
        if not tk:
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
    print("excluded:", dict(drop))
    print(f"shadow orders {n}; first dated copy {med(res['first']):.1f} s after the open; spread at placement median {100*med(res['spread']):.1f}c; size at the quote median {med(res['size']):.0f}")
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
