"""SDT-015 pre-game drift. See prereg/SDT-015_pregame_drift.md.
python3 pregame_drift.py fetch   # walk tapes to T - 27 h (cache data/tape_day)
python3 pregame_drift.py         # score
"""
from __future__ import annotations

import json
import statistics
import sys
from concurrent.futures import ThreadPoolExecutor

import near_certainty as nc
from common import DATA, cluster_mean, holm, norm_sf, taker_fee, trades_back_to

H = 3600
THRESH = (0.02, 0.04)


def pop() -> list[dict]:
    return [r for r in nc.population()[0] if r["group"] != "soccer"]


def tape(r: dict):
    try:
        return trades_back_to(r["cond"], r["start"] - 27 * H, max_pages=200, cache="tape_day")
    except Exception as e:  # noqa: BLE001
        return [], f"error {type(e).__name__}"


def fetch() -> None:
    rows = pop()
    print("markets", len(rows), flush=True)
    done = short = 0
    with ThreadPoolExecutor(3) as ex:
        for _, ok in ex.map(tape, rows):
            done += 1
            short += ok is not True
            if done % 200 == 0:
                print(done, "short", short, flush=True)
    print("done", done, "short", short, flush=True)


def score(r: dict, prints: list[dict]):
    T = r["start"]
    ser = [(int(t["timestamp"]), float(t["price"]) if str(t["token_id"]) == r["tokens"][0] else 1 - float(t["price"]),
            str(t["token_id"]), t["side"], float(t["price"]), float(t["size"]))
           for t in prints if str(t["token_id"]) in r["tokens"] and int(t["timestamp"]) < T]

    def med(lo, hi, need=3):
        v = [p for ts, p, *_ in ser if lo <= ts < hi]
        return statistics.median(v) if len(v) >= need else None
    p24, p6, close = med(T - 26 * H, T - 22 * H), med(T - 7 * H, T - 5 * H), med(T - 900, T)
    if p24 is None or p6 is None or not (0.10 <= p24 <= 0.90):
        return None, []
    d = p6 - p24
    base = {"game": r["game"], "group": r["group"], "start": T, "d": d, "p6": p6, "close": close}
    out = []
    if abs(d) >= THRESH[0]:
        for role in ("momentum", "fade"):
            idx = (0 if d > 0 else 1) if role == "momentum" else (1 if d > 0 else 0)
            ent = next(((q, sz) for ts, _, tk, side, q, sz in ser
                        if T - 5 * H <= ts < T - 4 * H and tk == r["tokens"][idx] and side == "BUY"), None)
            if ent is None:
                continue
            q = ent[0]
            fee = taker_fee(q, r["rate"])
            cl = None if close is None else (close if idx == 0 else 1 - close)
            out.append({**base, "role": role, "absd": abs(d), "q": q, "fee": fee, "usd": q * ent[1],
                        "clv": None if cl is None else cl - q - fee, "gross": None if cl is None else cl - q,
                        "hold": r["res"][idx] - q - fee})
    return base, out


def cell(rows, med):
    rows = [e for e in rows if e["clv"] is not None]
    vals = [100 * e["clv"] for e in rows]
    c = cluster_mean(vals, [e["game"] for e in rows])
    if rows:
        n = len(rows)
        h = [[v for v, e in zip(vals, rows) if (e["start"] < med) == f] for f in (True, False)]
        hold = cluster_mean([100 * e["hold"] for e in rows], [e["game"] for e in rows])
        c.update({"half1": sum(h[0]) / len(h[0]) if h[0] else float("nan"),
                  "half2": sum(h[1]) / len(h[1]) if h[1] else float("nan"),
                  "gross": 100 * sum(e["gross"] for e in rows) / n, "hold": hold["mean"], "hold_t": hold["t"],
                  "drift": 100 * sum(e["absd"] for e in rows) / n,
                  "usd_median": statistics.median(e["usd"] for e in rows),
                  "p": norm_sf(c["t"]) if c["t"] == c["t"] else float("nan")})
    return c


def report() -> dict:
    rows = pop()
    bases, ents, short = [], [], 0
    for r in rows:
        prints, ok = tape(r)
        if ok is not True:
            short += 1
            continue
        b, e = score(r, prints)
        if b:
            bases.append(b)
            ents.extend(e)
    med = statistics.median(b["start"] for b in bases)
    out = {"markets": len(rows), "tape_short": short, "with_both_medians": len(bases),
           "drift_2c": sum(abs(b["d"]) >= 0.02 for b in bases), "drift_4c": sum(abs(b["d"]) >= 0.04 for b in bases),
           "cells": {}, "by_sport": {}}
    for role in ("momentum", "fade"):
        for th in THRESH:
            sub = [e for e in ents if e["role"] == role and e["absd"] >= th]
            out["cells"][f"{role}|{int(th*100)}c"] = cell(sub, med)
            for g in ("nba", "nfl", "nhl"):
                out["by_sport"][f"{g}|{role}|{int(th*100)}c"] = cell([e for e in sub if e["group"] == g], med)
    adj = holm({k: v["p"] for k, v in out["cells"].items() if v.get("n")})
    for k, v in out["cells"].items():
        v["holm"] = adj.get(k)
        v["verdict"] = ("INCONCLUSIVE" if v["n"] < 200 or v["g"] < 150 else
                        "PASS" if v["mean"] > 0 and (v["holm"] or 1) < 0.05 and v["half1"] > 0 and v["half2"] > 0
                        and v["hold"] >= 0 else "FAIL")
    reg = [(b["d"], b["close"] - b["p6"], b["game"]) for b in bases if b["close"] is not None]
    mx, my = sum(x for x, _, _ in reg) / len(reg), sum(y for _, y, _ in reg) / len(reg)
    sxx = sum((x - mx) ** 2 for x, _, _ in reg)
    slope = sum((x - mx) * (y - my) for x, y, _ in reg) / sxx
    se = (sum(((x - mx) * (y - my - slope * (x - mx))) ** 2 for x, y, _ in reg)) ** 0.5 / sxx
    out["regression"] = {"n": len(reg), "slope": slope, "se": se, "t": slope / se}
    out["odd_close"] = [b["game"] for b in bases if b["close"] is not None and abs(b["close"] - b["p6"]) > 0.15][:20]
    (DATA / "pregame_drift").mkdir(parents=True, exist_ok=True)
    (DATA / "pregame_drift" / "summary.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    if sys.argv[1:] == ["fetch"]:
        fetch()
    else:
        o = report()
        print({k: o[k] for k in ("markets", "tape_short", "with_both_medians", "drift_2c", "drift_4c", "regression")})
        print("odd close", len(o["odd_close"]), o["odd_close"][:6])
        for key in ("cells", "by_sport"):
            print(key)
            for k, v in o[key].items():
                if v.get("n"):
                    print(f"  {k:18s} n {v['n']:4d} g {v['g']:4d} drift {v['drift']:.1f}c clv {v['mean']:+5.2f}c se {v['se']:.2f} "
                          f"t {v['t']:+5.1f} gross {v['gross']:+.2f} h {v['half1']:+.2f}/{v['half2']:+.2f} "
                          f"hold {v['hold']:+.2f} (t {v['hold_t']:+.1f}) med$ {v['usd_median']:.0f} {v.get('holm', '')} {v.get('verdict', '')}")
