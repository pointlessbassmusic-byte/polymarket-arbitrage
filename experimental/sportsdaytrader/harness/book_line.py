"""SDT-012 sportsbook close against the pre-game price. See prereg/SDT-012_sportsbook_close_vs_pregame.md.

`prep` matches ESPN and walks tapes to T - 15 min (cache data/tape_pre); the default run scores the cells.
"""
from __future__ import annotations

import json
import math
import statistics
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import espn
import near_certainty as nc
import soccer_state as ss
from common import DATA, cluster_mean, get_json, holm, iso_ts, norm_sf, taker_fee, trades_back_to
from latency import ESPN_SOCCER, words

START = iso_ts("2026-09-01T00:00:00Z")
LOOK, QLO, QHI = 600, 0.03, 0.97
THRESH = (0.02, 0.04)


def prob(odds) -> float | None:
    s = str(odds).strip().upper()
    if s in ("EVEN", "EV"):
        return 0.5
    try:
        o = float(s)
    except ValueError:
        return None
    if o == 0:
        return None
    return -o / (-o + 100.0) if o < 0 else 100.0 / (o + 100.0)


def lines(summary: dict, sides: tuple) -> dict | None:
    """{'close': {side: p}, 'open': {side: p}} de-vigged, or None if any close is missing."""
    pc = (summary.get("pickcenter") or [{}])[0]
    ml = pc.get("moneyline") or {}
    out = {}
    for when in ("close", "open"):
        raw = {s: prob(((ml.get(s) or {}).get(when) or {}).get("odds")) for s in sides}
        if any(v is None for v in raw.values()):
            if when == "close":
                return None
            continue
        tot = sum(raw.values())
        out[when] = {s: v / tot for s, v in raw.items()}
    return out


def two_way() -> tuple[list[dict], dict]:
    rows, _ = nc.population()
    games, drop = [], {}
    for r in rows:
        if r["group"] == "soccer":
            continue
        ev = espn.find_event(r["league"], r["start"], r["outs"])
        if ev is None:
            drop["no espn match"] = drop.get("no espn match", 0) + 1
            continue
        side_of = {}
        for ha, t in ev["teams"].items():
            for i, name in enumerate(r["outs"]):
                if str(name).lower() in (str(t.get("name") or "").lower(), str(t.get("short") or "").lower()):
                    side_of[ha] = i
        if set(side_of) != {"home", "away"} or side_of["home"] == side_of["away"]:
            drop["side map"] = drop.get("side map", 0) + 1
            continue
        ln = lines(espn.summary(r["league"], ev["id"]), ("home", "away"))
        if ln is None:
            drop["no close line"] = drop.get("no close line", 0) + 1
            continue
        games.append({"group": r["group"], "game": r["game"], "T": ev["start"], "lines": ln,
                      "books": {ha: {"cond": r["cond"], "token": r["tokens"][i], "res": r["res"][i], "rate": r["rate"],
                                     "name": r["outs"][i]} for ha, i in side_of.items()}})
    return games, drop


def soccer() -> tuple[list[dict], dict]:
    gs, drop = ss.games()
    games = []
    for g in gs:
        if g["start"] < START:
            continue
        day = datetime.fromtimestamp(g["start"], timezone.utc).strftime("%Y%m%d")
        path = ESPN_SOCCER[g["league"]]
        sb = get_json(f"{espn.BASE}/{path}/scoreboard", {"dates": day}, cache="espn_sb_soccer")
        hits = []
        for e in sb.get("events") or []:
            comp = (e.get("competitions") or [{}])[0]
            t = {c.get("homeAway"): c.get("team") or {} for c in comp.get("competitors") or []}
            if abs((iso_ts(e.get("date")) or 0) - g["start"]) > 600 or "home" not in t or "away" not in t:
                continue
            if words(g["home"]) & words(str(t["home"].get("displayName"))) and \
                    words(g["away"]) & words(str(t["away"].get("displayName"))):
                hits.append((e["id"], iso_ts(e.get("date"))))
        if len(hits) != 1:
            drop["no espn match"] = drop.get("no espn match", 0) + 1
            continue
        ln = lines(get_json(f"{espn.BASE}/{path}/summary", {"event": hits[0][0]}, cache="espn_sum_soccer"),
                   ("home", "away", "draw"))
        if ln is None:
            drop["no close line"] = drop.get("no close line", 0) + 1
            continue
        games.append({"group": "soccer", "game": g["slug"], "T": hits[0][1], "lines": ln,
                      "books": {s: {"cond": m["cond"], "token": m["yes"], "res": m["res"], "rate": m["rate"],
                                    "name": s} for s, m in g["mk"].items()}})
    return games, drop


def all_games():
    with ThreadPoolExecutor(2) as ex:
        a, b = ex.submit(two_way), ex.submit(soccer)
        (g1, d1), (g2, d2) = a.result(), b.result()
    return g1 + g2, {"two_way": d1, "soccer": d2}


def tape(cond: str, T: int):
    try:
        return trades_back_to(cond, T - 900, max_pages=nc.MAX_PAGES, cache="tape_pre")
    except Exception as e:  # noqa: BLE001
        return [], f"error {type(e).__name__}"


def prep() -> None:
    games, drop = all_games()
    print("games", len(games), drop, flush=True)
    jobs = sorted({(b["cond"], g["T"]) for g in games for b in g["books"].values()})
    short = done = 0
    with ThreadPoolExecutor(3) as ex:
        for _, ok in ex.map(lambda a: tape(*a), jobs):
            done += 1
            short += ok is not True
            if done % 300 == 0:
                print(done, "of", len(jobs), "short", short, flush=True)
    print("done", done, "short", short, flush=True)


def entries(games: list[dict]) -> tuple[list[dict], int]:
    out, short = [], 0
    for g in games:
        for side, b in g["books"].items():
            prints, ok = tape(b["cond"], g["T"])
            if ok is not True:
                short += 1
                continue
            last = None
            for t in prints:
                ts = int(t["timestamp"])
                if g["T"] - LOOK <= ts < g["T"] and str(t["token_id"]) == b["token"] and t["side"] == "BUY" \
                        and QLO <= float(t["price"]) <= QHI:
                    last = t
            if last is None:
                continue
            q = float(last["price"])
            fee = taker_fee(q, b["rate"])
            out.append({"game": g["game"], "group": g["group"], "side": side, "name": b["name"], "T": g["T"],
                        "q": q, "fee": fee, "pay": b["res"], "p_close": g["lines"]["close"][side],
                        "p_open": (g["lines"].get("open") or {}).get(side), "usd": q * float(last["size"]),
                        "lead_s": g["T"] - int(last["timestamp"])})
    return out, short


def cell(rows: list[dict], med: float) -> dict:
    vals = [100 * (e["pay"] - e["q"] - e["fee"]) for e in rows]
    c = cluster_mean(vals, [e["game"] for e in rows])
    if rows:
        n = len(rows)
        h = [[v for v, e in zip(vals, rows) if (e["T"] < med) == f] for f in (True, False)]
        c.update({"mean_q": sum(e["q"] for e in rows) / n, "win": sum(e["pay"] for e in rows) / n,
                  "mean_edge": 100 * sum(e["p_close"] - e["q"] - e["fee"] for e in rows) / n,
                  "half1": sum(h[0]) / len(h[0]) if h[0] else float("nan"),
                  "half2": sum(h[1]) / len(h[1]) if h[1] else float("nan"),
                  "usd_median": statistics.median(e["usd"] for e in rows),
                  "us_0695": sum(100 * (e["pay"] - e["q"] - taker_fee(e["q"], 0.0695)) for e in rows) / n,
                  "us_11": sum(100 * (e["pay"] - e["q"] - taker_fee(e["q"], 0.11)) for e in rows) / n,
                  "p": norm_sf(c["t"]) if c["t"] == c["t"] else float("nan")})
    return c


def report() -> dict:
    games, drop = all_games()
    ents, short = entries(games)
    med = statistics.median(g["T"] for g in games)
    out = {"games": len(games), "dropped": drop, "tape_short": short, "entries": len(ents),
           "cells": {}, "reverse": {}, "open_rule": {}}
    for grp in ("nba", "nhl", "soccer", "all"):
        sub = [e for e in ents if grp == "all" or e["group"] == grp]
        for th in THRESH:
            out["cells"][f"{grp}|{int(th*100)}c"] = cell([e for e in sub if e["p_close"] - e["q"] - e["fee"] >= th], med)
        out["reverse"][grp] = cell([e for e in sub if e["p_close"] - e["q"] - e["fee"] <= -0.02], med)
        out["open_rule"][grp] = cell([e for e in sub if e["p_open"] is not None
                                      and e["p_open"] - e["q"] - e["fee"] >= 0.02], med)
    adj = holm({k: v["p"] for k, v in out["cells"].items() if v.get("n")})
    for k, v in out["cells"].items():
        v["holm"] = adj.get(k)
        v["verdict"] = ("INCONCLUSIVE" if v["n"] < 200 or v["g"] < 150 else
                        "PASS" if v["mean"] > 0 and (v["holm"] or 1) < 0.05 and v["half1"] > 0 and v["half2"] > 0
                        else "FAIL")

    def score(key):
        b = sum((e[key] - e["pay"]) ** 2 for e in ents) / len(ents)
        ll = -sum(e["pay"] * math.log(max(e[key], 1e-6)) + (1 - e["pay"]) * math.log(max(1 - e[key], 1e-6))
                  for e in ents) / len(ents)
        return {"brier": b, "logloss": ll}
    out["calibration"] = {"polymarket_q": score("q"), "book_close": score("p_close"),
                          "mean_abs_gap_c": 100 * sum(abs(e["p_close"] - e["q"]) for e in ents) / len(ents),
                          "median_lead_s": statistics.median(e["lead_s"] for e in ents)}
    out["samples"] = [{k: (round(e[k], 3) if isinstance(e[k], float) else e[k])
                       for k in ("game", "name", "q", "p_close", "p_open", "pay")}
                      for e in ents if e["p_close"] - e["q"] - e["fee"] >= 0.04][:12]
    (DATA / "book_line").mkdir(parents=True, exist_ok=True)
    (DATA / "book_line" / "summary.json").write_text(json.dumps(out, indent=1))
    return out


def show(out: dict) -> None:
    print({k: out[k] for k in ("games", "dropped", "tape_short", "entries")})
    print(json.dumps(out["calibration"]))
    for key in ("cells", "reverse", "open_rule"):
        print(key)
        for k, v in out[key].items():
            if v.get("n"):
                print(f"  {k:10s} n {v['n']:4d} g {v['g']:4d} q {v['mean_q']:.3f} win {v['win']:.3f} edge {v['mean_edge']:+.2f}c "
                      f"ret {v['mean']:+6.2f}c se {v['se']:.2f} t {v['t']:+5.1f} h {v['half1']:+.2f}/{v['half2']:+.2f} "
                      f"us {v['us_0695']:+.2f}/{v['us_11']:+.2f} med$ {v['usd_median']:.0f} {v.get('holm', '')} {v.get('verdict', '')}")
    for e in out["samples"]:
        print("SAMPLE", e)


if __name__ == "__main__":
    prep() if sys.argv[1:] == ["prep"] else show(report())
