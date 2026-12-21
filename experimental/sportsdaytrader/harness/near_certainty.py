"""SDT-008 in-play near-certainty. See prereg/SDT-008_inplay_near_certainty.md.

`fetch` walks each market's tape back to its start time (cache: data/tape_nc).
`report` scores the registered cells and writes data/near_certainty/summary.json.
"""
from __future__ import annotations

import json
import statistics
import sys
from concurrent.futures import ThreadPoolExecutor

from common import DATA, SOCCER, cluster_mean, fee_rate, holm, iso_ts, jlist, norm_sf, taker_fee, trades_back_to
from post_final import TAGS, moneylines, resolution

BANDS = (("B1", 0.90, 0.95), ("B2", 0.95, 0.97), ("B3", 0.97, 0.99), ("B4", 0.99, 0.995 + 1e-9))
SKIP_START, SKIP_END, MIN_LEN = 1800, 120, 2700
GROUPS = ("nba", "nfl", "nhl", "soccer", "all")
MAX_PAGES = 120


def clopper_upper(k: int, n: int, alpha: float = 0.05) -> float:
    """One-sided upper bound on a binomial rate; the CDF is summed in logs so large n does not overflow."""
    from math import exp, lgamma, log
    if k >= n:
        return 1.0

    def cdf(p):
        return sum(exp(lgamma(n + 1) - lgamma(i + 1) - lgamma(n - i + 1) + i * log(p) + (n - i) * log(1 - p))
                   for i in range(k + 1))
    lo, hi = k / n, 1.0
    for _ in range(50):
        mid = (lo + hi) / 2
        if 0 < mid < 1 and cdf(mid) > alpha:
            lo = mid
        else:
            hi = mid
    return hi


def band(q: float) -> str | None:
    for name, lo, hi in BANDS:
        if lo <= q < hi:
            return name
    return None


def population() -> tuple[list[dict], dict]:
    rows, dropped = [], {}
    for league in TAGS:
        for m in moneylines(league):
            ev = (m.get("events") or [{}])[0]
            res, fin, start = resolution(m), iso_ts(ev.get("finishedTimestamp")), iso_ts(m.get("gameStartTime"))
            toks = [str(t) for t in jlist(m.get("clobTokenIds"))]
            why = ("no payout" if res is None or len(toks) != 2 else "no final stamp" if fin is None or start is None
                   else "short game" if fin <= start + MIN_LEN else "")
            if why:
                dropped[why] = dropped.get(why, 0) + 1
                continue
            rows.append({"league": league, "group": "soccer" if league in SOCCER else league,
                         "game": ev.get("slug"), "cond": m["conditionId"], "tokens": toks, "res": res,
                         "start": start, "fin": fin, "rate": fee_rate(m), "q": m.get("question"),
                         "score": ev.get("score"), "outs": jlist(m.get("outcomes"))})
    return rows, dropped


def tape(r: dict):
    try:
        return trades_back_to(r["cond"], r["start"], max_pages=MAX_PAGES, cache="tape_nc")
    except Exception as e:  # noqa: BLE001
        return [], f"error {type(e).__name__}"


def fetch() -> None:
    rows, dropped = population()
    print("population", len(rows), "dropped", dropped, flush=True)
    done = short = 0
    with ThreadPoolExecutor(3) as ex:
        for _, ok in ex.map(tape, rows):
            done += 1
            short += ok is not True
            if done % 200 == 0:
                print(done, "walked", short, "short", flush=True)
    print("done", done, "short", short, flush=True)


def entries(r: dict, prints: list[dict]) -> list[dict]:
    lo, hi = r["start"] + SKIP_START, r["fin"] - SKIP_END
    out, seen = [], set()
    for t in prints:
        ts = int(t["timestamp"])
        if not (lo <= ts < hi):
            continue
        tok, side = str(t["token_id"]), t["side"]
        if tok not in r["tokens"] or side not in ("BUY", "SELL"):
            continue
        q = float(t["price"])
        b = band(q)
        if b is None or (tok, side, b) in seen:
            continue
        seen.add((tok, side, b))
        assert ts < r["fin"] - SKIP_END
        pay = r["res"][r["tokens"].index(tok)]
        sign = 1.0 if side == "BUY" else -1.0
        out.append({"game": r["game"], "group": r["group"], "band": b, "side": side, "q": q, "pay": pay,
                    "gross": sign * (pay - q), "rate": r["rate"], "size": float(t["size"]), "start": r["start"],
                    "to_final": r["fin"] - ts, "question": r["q"], "score": r["score"],
                    "outcome": r["outs"][r["tokens"].index(tok)] if len(r["outs"]) == 2 else None})
    return out


def cell(rows: list[dict], median_start: float) -> dict:
    net = [100 * (e["gross"] - taker_fee(e["q"], e["rate"])) for e in rows]
    c = cluster_mean(net, [e["game"] for e in rows])
    n = len(rows)
    if n == 0:
        return c
    buy = rows[0]["side"] == "BUY"
    losses = sum(1 for e in rows if (e["pay"] < 0.5 if buy else e["pay"] > 0.5))
    halves = []
    for first in (True, False):
        h = [v for v, e in zip(net, rows) if (e["start"] < median_start) == first]
        halves.append(sum(h) / len(h) if h else float("nan"))
    sizes = [e["size"] * e["q"] for e in rows]
    c.update({
        "mean_q": sum(e["q"] for e in rows) / n, "losses": losses, "loss_rate": losses / n,
        "implied_loss": 1 - sum(e["q"] for e in rows) / n, "loss_u95": clopper_upper(losses, n),
        "half1": halves[0], "half2": halves[1],
        "net_us_0695": sum(100 * (e["gross"] - taker_fee(e["q"], 0.0695)) for e in rows) / n,
        "net_us_11": sum(100 * (e["gross"] - taker_fee(e["q"], 0.11)) for e in rows) / n,
        "gross": sum(100 * e["gross"] for e in rows) / n,
        "size_median_usd": statistics.median(sizes), "size_total_usd": sum(sizes),
        "p": norm_sf(c["t"]) if c["t"] == c["t"] else float("nan")})
    for name, a, b in (("over30", 1800, 10 ** 9), ("10to30", 600, 1800), ("under10", 0, 600)):
        sub = [v for v, e in zip(net, rows) if a <= e["to_final"] < b]
        c["tf_" + name] = {"n": len(sub), "mean": sum(sub) / len(sub) if sub else None}
    return c


def report() -> dict:
    rows, dropped = population()
    ents, short, markets, games = [], 0, 0, set()
    for r in rows:
        prints, ok = tape(r)
        if ok is not True:
            short += 1
            continue
        markets += 1
        games.add(r["game"])
        ents.extend(entries(r, prints))
    median_start = statistics.median(sorted({(e["game"], e["start"]) for e in ents}, key=lambda x: x[1])[i][1]
                                     for i in range(len({(e["game"], e["start"]) for e in ents})))
    out = {"markets": markets, "games": len(games), "dropped": dropped, "tape_short": short,
           "entries": len(ents), "cells": {}, "mirror": {}}
    for side, key in (("BUY", "cells"), ("SELL", "mirror")):
        for g in GROUPS:
            for b, _, _ in BANDS:
                sub = [e for e in ents if e["side"] == side and e["band"] == b and (g == "all" or e["group"] == g)]
                out[key][f"{g}|{b}"] = cell(sub, median_start)
        adj = holm({k: v["p"] for k, v in out[key].items() if v.get("n")})
        for k, v in out[key].items():
            v["holm"] = adj.get(k)
            v["verdict"] = ("INCONCLUSIVE" if v["n"] < 150 or v["g"] < 100 else
                            "PASS" if v["mean"] > 0 and (v["holm"] or 1) < 0.05 and v["half1"] > 0 and v["half2"] > 0
                            else "FAIL")
    out["loss_samples"] = [{k: e[k] for k in ("game", "question", "outcome", "score", "q", "pay", "band", "to_final")}
                           for e in ents if e["side"] == "BUY" and e["pay"] < 0.5][:12]
    (DATA / "near_certainty").mkdir(parents=True, exist_ok=True)
    (DATA / "near_certainty" / "summary.json").write_text(json.dumps(out, indent=1))
    return out


def show(out: dict) -> None:
    print({k: out[k] for k in ("markets", "games", "dropped", "tape_short", "entries")})
    for key in ("cells", "mirror"):
        print(key)
        for k, v in out[key].items():
            if not v.get("n"):
                print(f"  {k:10s} n 0")
                continue
            print(f"  {k:10s} n {v['n']:5d} g {v['g']:4d} q {v['mean_q']:.3f} net {v['mean']:+6.2f}c se {v['se']:.2f} "
                  f"t {v['t']:+5.1f} holm {v['holm']:.3f} loss {v['losses']:3d} {100*v['loss_rate']:.1f}% "
                  f"(impl {100*v['implied_loss']:.1f}%, u95 {100*v['loss_u95']:.1f}%) h {v['half1']:+.2f}/{v['half2']:+.2f} "
                  f"us {v['net_us_0695']:+.2f}/{v['net_us_11']:+.2f} med$ {v['size_median_usd']:.0f} {v['verdict']}")
    for e in out["loss_samples"]:
        print("LOSS", e)


if __name__ == "__main__":
    if sys.argv[1:] == ["fetch"]:
        fetch()
    else:
        show(report())
