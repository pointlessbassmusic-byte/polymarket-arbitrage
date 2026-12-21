"""SDT-003 no-event moves in play. See prereg/SDT-003_no_event_moves.md.

  python3 no_event.py fetch    # tapes + ESPN plays into data/ (resumable)
  python3 no_event.py report   # the registered 24 cells + control class E
"""
from __future__ import annotations

import bisect
import json
import statistics
import sys
from concurrent.futures import ThreadPoolExecutor

import espn
from common import DATA, cluster_mean, fee_rate, holm, iso_ts, jlist, norm_sf, taker_fee, trades_back_to
from post_final import moneylines

WINDOWS = {"nba": ("2026-12-05", "2026-12-20", 60), "nfl": ("2026-11-19", "2026-12-20", None)}
H = (60, 300, 900)
MAX_PAGES = 150


def games(league: str) -> list[dict]:
    lo, hi, top = WINDOWS[league]
    rows = []
    for m in moneylines(league):
        start = (m.get("gameStartTime") or "").replace(" ", "T")[:10]
        outs = jlist(m.get("outcomes"))
        try:
            res = [float(x) for x in jlist(m.get("outcomePrices"))]
        except ValueError:
            continue
        if lo <= start < hi and len(outs) == 2 and len(res) == 2:
            rows.append({"league": league, "cond": m["conditionId"], "outs": outs, "res": res,
                         "tokens": [str(t) for t in jlist(m.get("clobTokenIds"))],
                         "start_ts": iso_ts(m.get("gameStartTime")), "rate": fee_rate(m),
                         "vol": float(m.get("volumeNum") or 0), "q": m.get("question")})
    rows.sort(key=lambda r: -r["vol"])
    return rows[:top] if top else rows


def load(g: dict):
    """(tape, plays) or a string saying why the game is dropped."""
    ev = espn.find_event(g["league"], g["start_ts"], g["outs"])
    if ev is None:
        return "no ESPN match"
    pl = espn.plays(g["league"], ev["id"])
    if len(pl) < 50:
        return "no play stamps"
    tape, ok = trades_back_to(g["cond"], pl[0]["ts"] - 120, max_pages=MAX_PAGES, cache="tape_full")
    if not ok:
        return "tape walk short"
    return tape, pl


def moves(g: dict, tape: list[dict], pl: list[dict]) -> list[dict]:
    t0, t1 = pl[0]["ts"], pl[-1]["ts"]
    ts = [int(t["timestamp"]) for t in tape]
    px = [float(t["price"]) if str(t["token_id"]) == g["tokens"][0] else 1.0 - float(t["price"]) for t in tape]
    play_ts = [p["ts"] for p in pl]
    score_ts = [p["ts"] for p in pl if p["scoring"]]

    def any_in(arr, lo, hi):
        i = bisect.bisect_left(arr, lo)
        return i < len(arr) and arr[i] <= hi

    bars, last = {}, None                         # bar end time -> price (carried forward)
    t = t0
    while t <= t1:
        i, j = bisect.bisect_right(ts, t - 10), bisect.bisect_right(ts, t)
        if j > i:
            last = statistics.median(px[i:j])
        bars[t] = last
        t += 10
    out, quiet_until = [], 0
    for t in sorted(bars):
        p_now, p_then = bars[t], bars.get(t - 60)
        if t < quiet_until or p_now is None or p_then is None:
            continue
        if abs(p_now - p_then) < 0.03 - 1e-9 or not (0.10 <= p_then <= 0.90):
            continue
        if bisect.bisect_right(ts, t) - bisect.bisect_right(ts, t - 60) < 3:
            continue
        quiet_until = t + 120
        side = 1 if p_now > p_then else 0          # the side whose price fell
        fp = (lambda v: v) if side == 0 else (lambda v: 1.0 - v)
        scoring = any_in(score_ts, t - 90, t + 15)
        row = {"game": g["cond"], "league": g["league"], "t": t, "start": g["start_ts"],
               "A": not scoring, "B": not any_in(play_ts, t - 45, t + 15), "E": scoring,
               "A_cut": not any_in(score_ts, t - 90, t), "B_cut": not any_in(play_ts, t - 45, t)}
        lo, hi = bisect.bisect_left(ts, t + 5), bisect.bisect_right(ts, t + 65)

        def markouts(fill_ts: int, paid: float) -> dict:
            res = {}
            for h in H:
                a, b = bisect.bisect_left(ts, fill_ts + h - 30), bisect.bisect_right(ts, fill_ts + h + 30)
                a = max(a, bisect.bisect_right(ts, fill_ts))      # never the fill print itself
                if b - a >= 2:
                    res[h] = statistics.median(fp(v) for v in px[a:b]) - paid
            res["settle"] = g["res"][side] - paid
            return res
        for k in range(lo, hi):                    # taker: first BUY print of the fade token
            tr = tape[k]
            if tr["side"] == "BUY" and str(tr["token_id"]) == g["tokens"][side]:
                q = float(tr["price"])
                row["taker"] = markouts(ts[k], q + taker_fee(q, g["rate"]))
                break
        bid = round(fp(p_now) - 0.01, 4)
        for k in range(lo, hi):                    # maker: strict through-print only
            if fp(px[k]) < bid - 1e-9:
                row["maker"] = markouts(ts[k], bid)
                break
        out.append(row)
    return out


def fetch() -> None:
    for league in WINDOWS:
        gs = games(league)
        with ThreadPoolExecutor(3) as ex:
            res = list(ex.map(lambda g: (g, _safe(g)), gs))
        drops = {}
        for g, r in res:
            if isinstance(r, str):
                drops[r] = drops.get(r, 0) + 1
        print(league, "games", len(gs), "usable", sum(1 for _, r in res if not isinstance(r, str)), "dropped", drops, flush=True)


def _safe(g):
    try:
        return load(g)
    except Exception as exc:  # noqa: BLE001
        return f"error {type(exc).__name__}"


def report() -> dict:
    rows, meta = [], {}
    for league in WINDOWS:
        gs = games(league)
        used, drops = 0, {}
        for g in gs:
            r = _safe(g)
            if isinstance(r, str):
                drops[r] = drops.get(r, 0) + 1
                continue
            used += 1
            rows.extend(moves(g, *r))
        meta[league] = {"games": len(gs), "used": used, "dropped": drops,
                        "moves": sum(1 for x in rows if x["league"] == league)}
    cells, pvals = {}, {}
    for league in WINDOWS:
        lr = [r for r in rows if r["league"] == league]
        starts = sorted({r["start"] for r in lr})
        mid = starts[len(starts) // 2] if starts else 0
        for cls in ("A", "B", "E", "A_cut", "B_cut"):
            for style in ("maker", "taker"):
                for h in H + ("settle",):
                    have = [r for r in lr if r[cls] and style in r and h in r[style]]
                    c = cluster_mean([100 * r[style][h] for r in have], [r["game"] for r in have])
                    h1 = [100 * r[style][h] for r in have if r["start"] < mid]
                    h2 = [100 * r[style][h] for r in have if r["start"] >= mid]
                    c["half1"] = sum(h1) / len(h1) if h1 else None
                    c["half2"] = sum(h2) / len(h2) if h2 else None
                    c["moves_in_class"] = sum(1 for r in lr if r[cls])
                    key = f"{league}|{cls}|{style}|{h}"
                    cells[key] = c
                    if cls in ("A", "B") and h != "settle":
                        pvals[key] = norm_sf(c["t"]) if c["t"] == c["t"] else 1.0
    adj = holm(pvals)
    for k, p in adj.items():
        c = cells[k]
        c["p_holm"] = p
        enough = c["n"] >= 200 and c["g"] >= 40
        same = c["half1"] is not None and c["half2"] is not None and c["half1"] > 0 and c["half2"] > 0
        c["verdict"] = ("INCONCLUSIVE" if not enough else
                        "PASS" if c["mean"] > 0 and p < 0.05 and same else "FAIL")
    return {"meta": meta, "cells": cells, "family": len(pvals)}


if __name__ == "__main__":
    if sys.argv[1:] == ["fetch"]:
        fetch()
    else:
        res = report()
        (DATA / "no_event").mkdir(parents=True, exist_ok=True)
        (DATA / "no_event" / "summary.json").write_text(json.dumps(res, indent=1))
        print(json.dumps(res["meta"]))
        for k, c in res["cells"].items():
            print(f"{k:<28} n {c['n']:5d} g {c['g']:3d} mean {c['mean']:+7.3f}c se {c['se']:.3f} t {c['t']:+.2f} "
                  f"h1 {c['half1'] if c['half1'] is None else round(c['half1'],2)} h2 {c['half2'] if c['half2'] is None else round(c['half2'],2)} "
                  f"{('holm %.3f ' % c['p_holm']) if 'p_holm' in c else ''}{c.get('verdict','')}")
