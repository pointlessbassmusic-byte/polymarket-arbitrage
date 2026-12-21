"""SDT-016 head-to-head underdog. See prereg/SDT-016_h2h_underdog.md.
python3 h2h.py prep   # ESPN season scoreboards + tapes to T - 15 min
python3 h2h.py        # score
"""
from __future__ import annotations

import json
import statistics
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta

import book_line as bl
import espn
import near_certainty as nc
import resting_bid as rb
from common import DATA, cluster_mean, get_json, holm, iso_ts, norm_sf, taker_fee

SEASON_B = iso_ts("2026-09-01T00:00:00Z")
FIRST, LAST = date(2025, 10, 1), date(2026, 12, 20)


def season_games(lg: str) -> list[dict]:
    """Completed regular-season and play-off games: start, winner and loser nicknames (lower case)."""
    days, d = [], FIRST
    while d <= LAST:
        days.append(d.strftime("%Y%m%d"))
        d += timedelta(days=1)

    def one(day):
        return get_json(f"{espn.BASE}/{espn.PATH[lg]}/scoreboard", {"dates": day, "limit": 200}, cache=f"espn_sb_{lg}")
    out, seen = [], set()
    with ThreadPoolExecutor(4) as ex:
        for body in ex.map(one, days):
            for e in body.get("events") or []:
                if e.get("id") in seen:
                    continue
                seen.add(e.get("id"))
                typ = int((e.get("season") or {}).get("type") or 0)
                c = (e.get("competitions") or [{}])[0]
                done = bool(((e.get("status") or {}).get("type") or {}).get("completed"))
                teams = [(str((x.get("team") or {}).get("name") or "").lower(), bool(x.get("winner"))) for x in c.get("competitors") or []]
                if typ in (2, 3) and done and len(teams) == 2 and sum(w for _, w in teams) == 1:
                    out.append({"start": iso_ts(e.get("date")), "type": typ,
                                "win": next(n for n, w in teams if w), "lose": next(n for n, w in teams if not w)})
    return out


def games() -> tuple[list[dict], dict]:
    rows = [r for r in nc.population()[0] + rb.population()[0] if r["group"] in ("nba", "nhl")]
    out, drop = [], {}
    for r in rows:
        ev = espn.find_event(r["league"], r["start"], r["outs"])
        if ev is None:
            drop["no espn match"] = drop.get("no espn match", 0) + 1
            continue
        out.append({**r, "T": ev["start"]})
    return out, drop


def prep() -> None:
    for lg in ("nba", "nhl"):
        print(lg, "season games", len(season_games(lg)), flush=True)
    gs, drop = games()
    print("priced games", len(gs), drop, flush=True)
    short = 0
    with ThreadPoolExecutor(3) as ex:
        for _, ok in ex.map(lambda g: bl.tape(g["cond"], g["T"]), gs):
            short += ok is not True
    print("tapes short", short, flush=True)


def classify(g: dict, hist: list[dict], dog: str, other: str) -> tuple[str, int, int, bool]:
    lo = SEASON_B if g["T"] >= SEASON_B else iso_ts("2025-10-01T00:00:00Z")
    hi = g["T"] - 3600
    prior = [h for h in hist if lo <= h["start"] < hi and {h["win"], h["lose"]} == {dog, other}]
    w = sum(h["win"] == dog for h in prior)
    n = len(prior)
    cls = "N" if n == 0 else "one" if n == 1 else "H" if 2 * w >= n else "L"
    return cls, n, w, any(h["type"] == 3 for h in prior)


def report() -> dict:
    hist = {lg: season_games(lg) for lg in ("nba", "nhl")}
    gs, drop = games()
    ents, short, noprice = [], 0, 0
    for g in gs:
        prints, ok = bl.tape(g["cond"], g["T"])
        if ok is not True:
            short += 1
            continue
        last = {}
        for t in prints:
            ts = int(t["timestamp"])
            if g["T"] - bl.LOOK <= ts < g["T"] and t["side"] == "BUY" and str(t["token_id"]) in g["tokens"]:
                last[str(t["token_id"])] = float(t["price"])
        dogs = [(i, last[tok]) for i, tok in enumerate(g["tokens"]) if tok in last and 0.03 <= last[tok] <= 0.35]
        if not dogs:
            noprice += 1
            continue
        i, q = min(dogs, key=lambda x: x[1])
        dog, other = str(g["outs"][i]).lower(), str(g["outs"][1 - i]).lower()
        cls, n, w, po = classify(g, hist[g["league"]], dog, other)
        ents.append({"game": g["game"], "lg": g["league"], "T": g["T"], "cls": cls, "meet": n, "won": w, "playoff": po,
                     "q": q, "pay": g["res"][i], "ret": 100 * (g["res"][i] - q - taker_fee(q, g["rate"]))})
    med = statistics.median(e["T"] for e in ents)

    def cell(rows):
        c = cluster_mean([e["ret"] for e in rows], [e["game"] for e in rows])
        if rows:
            n = len(rows)
            h = [[e["ret"] for e in rows if (e["T"] < med) == f] for f in (True, False)]
            c.update({"mean_q": sum(e["q"] for e in rows) / n, "win": sum(e["pay"] for e in rows) / n,
                      "half1": sum(h[0]) / len(h[0]) if h[0] else float("nan"),
                      "half2": sum(h[1]) / len(h[1]) if h[1] else float("nan"),
                      "p": norm_sf(c["t"]) if c["t"] == c["t"] else float("nan")})
        return c
    out = {"priced_games": len(gs), "dropped": drop, "tape_short": short, "no_underdog_print": noprice,
           "underdogs": len(ents), "cells": {}, "controls": {}}
    for lg in ("nba", "nhl", "all"):
        sub = [e for e in ents if lg == "all" or e["lg"] == lg]
        out["cells"][f"H|{lg}"] = cell([e for e in sub if e["cls"] == "H"])
        for c in ("L", "N", "one"):
            out["controls"][f"{c}|{lg}"] = cell([e for e in sub if e["cls"] == c])
        out["controls"][f"any|{lg}"] = cell(sub)
        out["controls"][f"H-playoff-history|{lg}"] = cell([e for e in sub if e["cls"] == "H" and e["playoff"]])
    adj = holm({k: v["p"] for k, v in out["cells"].items() if v.get("n") and v["p"] == v["p"]})
    for k, v in out["cells"].items():
        v["holm"] = adj.get(k)
        v["verdict"] = ("INCONCLUSIVE" if v["n"] < 100 else
                        "PASS" if v["win"] - v["mean_q"] >= 0.03 and v["mean"] > 0 and (v["holm"] or 1) < 0.05
                        and v["half1"] > 0 and v["half2"] > 0 else "FAIL")
    (DATA / "h2h").mkdir(parents=True, exist_ok=True)
    (DATA / "h2h" / "summary.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    if sys.argv[1:] == ["prep"]:
        prep()
    else:
        o = report()
        print({k: o[k] for k in ("priced_games", "dropped", "tape_short", "no_underdog_print", "underdogs")})
        for key in ("cells", "controls"):
            print(key)
            for k, v in o[key].items():
                if v.get("n"):
                    print(f"  {k:24s} n {v['n']:4d} q {v['mean_q']:.3f} win {v['win']:.3f} ret {v['mean']:+6.2f}c se {v['se']:.2f} "
                          f"t {v['t']:+5.1f} h {v['half1']:+.2f}/{v['half2']:+.2f} {v.get('holm', '')} {v.get('verdict', '')}")
