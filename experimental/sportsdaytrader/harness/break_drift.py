"""SDT-013 intermission drift. See prereg/SDT-013_intermission_drift.md.   python3 break_drift.py"""
from __future__ import annotations

import json
import statistics
from datetime import datetime, timezone

import espn
import near_certainty as nc
import soccer_state as ss
from common import DATA, cluster_mean, get_json, holm, iso_ts, norm_sf, taker_fee
from latency import ESPN_SOCCER, words

THRESH = (0.01, 0.02)
EDGE_S, ENTRY_S, MK = 90, 60, (240, 360)


def breaks_two_way(r: dict):
    ev = espn.find_event(r["league"], r["start"], r["outs"])
    if ev is None:
        return "no espn match"
    pl = espn.plays(r["league"], ev["id"])
    out = []
    for k in ((1, 2) if r["league"] == "nhl" else (2,)):
        a = [p["ts"] for p in pl if p["period"] == k]
        b = [p["ts"] for p in pl if p["period"] == k + 1]
        if a and b:
            out.append((max(a), min(b)))
    return out or "no break stamps"


def soccer_breaks() -> dict:
    """slug -> [(S, R)] or a reason string."""
    out = {}
    gs, _ = ss.games()
    for g in gs:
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
                hits.append(e["id"])
        if len(hits) != 1:
            out[g["slug"]] = "no espn match"
            continue
        s = get_json(f"{espn.BASE}/{path}/summary", {"event": hits[0]}, cache="espn_sum_soccer")
        st = {str((k.get("type") or {}).get("text", "")): iso_ts(k.get("wallclock")) for k in s.get("keyEvents") or []}
        S, R = st.get("Halftime"), st.get("Start 2nd Half")
        out[g["slug"]] = [(S, R)] if S and R else "no break stamps"
    return out


def trades_for(r: dict, brk: list) -> tuple[list[dict], int]:
    prints, ok = nc.tape(r)
    if ok is not True:
        return [], 0
    ser = [(int(t["timestamp"]), float(t["price"]) if str(t["token_id"]) == r["tokens"][0] else 1 - float(t["price"]),
            str(t["token_id"]), t["side"], float(t["price"]), float(t["size"]))
           for t in prints if str(t["token_id"]) in r["tokens"]]
    out, measured = [], 0
    for S, R in brk:
        if not (480 <= R - S <= 2400):
            continue
        a = [p for ts, p, *_ in ser if S <= ts < S + EDGE_S]
        b = [p for ts, p, *_ in ser if R - EDGE_S <= ts < R]
        if len(a) < 2 or len(b) < 2:
            continue
        ps, pe = statistics.median(a), statistics.median(b)
        if not (0.10 <= ps <= 0.90):
            continue
        measured += 1
        d = pe - ps
        for role in ("fade", "momentum"):
            if abs(d) < THRESH[0]:
                continue
            idx = (0 if d < 0 else 1) if role == "fade" else (1 if d < 0 else 0)
            tok = r["tokens"][idx]
            ent = next(((ts, q, sz) for ts, _, tk, side, q, sz in ser
                        if R <= ts < R + ENTRY_S and tk == tok and side == "BUY"), None)
            if ent is None:
                continue
            q = ent[1]
            fee = taker_fee(q, r["rate"])
            w = [(p if idx == 0 else 1 - p) for ts, p, *_ in ser if R + MK[0] <= ts <= R + MK[1]]
            out.append({"game": r["game"], "group": r["group"], "start": r["start"], "role": role, "d": abs(d),
                        "q": q, "fee": fee, "usd": q * ent[2],
                        "mk": (statistics.median(w) - q - fee) if len(w) >= 2 else None,
                        "mk_gross": (statistics.median(w) - q) if len(w) >= 2 else None,
                        "hold": r["res"][idx] - q - fee})
    return out, measured


def cell(rows, med):
    rows = [e for e in rows if e["mk"] is not None]
    vals = [100 * e["mk"] for e in rows]
    c = cluster_mean(vals, [e["game"] for e in rows])
    if rows:
        n = len(rows)
        h = [[v for v, e in zip(vals, rows) if (e["start"] < med) == f] for f in (True, False)]
        hold = cluster_mean([100 * e["hold"] for e in rows], [e["game"] for e in rows])
        c.update({"half1": sum(h[0]) / len(h[0]) if h[0] else float("nan"),
                  "half2": sum(h[1]) / len(h[1]) if h[1] else float("nan"),
                  "gross": 100 * sum(e["mk_gross"] for e in rows) / n, "hold": hold["mean"], "hold_t": hold["t"],
                  "mean_drift_c": 100 * sum(e["d"] for e in rows) / n,
                  "usd_median": statistics.median(e["usd"] for e in rows),
                  "p": norm_sf(c["t"]) if c["t"] == c["t"] else float("nan")})
    return c


def report() -> dict:
    rows, _ = nc.population()
    sb = soccer_breaks()
    drop, ents, measured, games = {}, [], 0, set()
    for r in rows:
        brk = sb.get(r["game"], "no espn match") if r["group"] == "soccer" else breaks_two_way(r)
        if isinstance(brk, str):
            drop[brk] = drop.get(brk, 0) + 1
            continue
        e, m = trades_for(r, brk)
        ents.extend(e)
        measured += m
        games.add(r["game"])
    med = statistics.median(s for _, s in {(e["game"], e["start"]) for e in ents})
    out = {"games": len(games), "dropped_markets": drop, "breaks_measured": measured, "cells": {}, "momentum": {}}
    for grp in ("nba", "nhl", "soccer", "all"):
        for th in THRESH:
            for role, key in (("fade", "cells"), ("momentum", "momentum")):
                sub = [e for e in ents if e["role"] == role and e["d"] >= th and (grp == "all" or e["group"] == grp)]
                out[key][f"{grp}|{int(th*100)}c"] = cell(sub, med)
    adj = holm({k: v["p"] for k, v in out["cells"].items() if v.get("n")})
    for k, v in out["cells"].items():
        v["holm"] = adj.get(k)
        v["verdict"] = ("INCONCLUSIVE" if v["n"] < 200 or v["g"] < 150 else
                        "PASS" if v["mean"] > 0 and (v["holm"] or 1) < 0.05 and v["half1"] > 0 and v["half2"] > 0
                        and v["hold"] >= 0 else "FAIL")
    (DATA / "break_drift").mkdir(parents=True, exist_ok=True)
    (DATA / "break_drift" / "summary.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    o = report()
    print({k: o[k] for k in ("games", "dropped_markets", "breaks_measured")})
    for key in ("cells", "momentum"):
        print(key)
        for k, v in o[key].items():
            if v.get("n"):
                print(f"  {k:10s} n {v['n']:4d} g {v['g']:4d} drift {v['mean_drift_c']:.1f}c mk {v['mean']:+5.2f}c se {v['se']:.2f} "
                      f"t {v['t']:+5.1f} gross {v['gross']:+.2f} h {v['half1']:+.2f}/{v['half2']:+.2f} "
                      f"hold {v['hold']:+.2f} (t {v['hold_t']:+.1f}) med$ {v['usd_median']:.0f} {v.get('holm', '')} {v.get('verdict', '')}")
