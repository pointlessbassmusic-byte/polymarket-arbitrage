"""SDT-010 soccer state holder between goals. See prereg/SDT-010_soccer_state_holder.md.

`prep` matches ESPN and fills caches; the default run scores the registered cells.
"""
from __future__ import annotations

import json
import statistics
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import espn
import near_certainty as nc
from common import DATA, GAMMA, SOCCER, cluster_mean, fee_rate, get_json, holm, iso_ts, jlist, norm_sf, taker_fee
from latency import ESPN_SOCCER, words
from post_final import TAGS, moneylines

import os

# SDT-011 reuses this harness on another window: SS_WINDOW="2025-08-01,2026-03-01" SS_OUT=soccer_state_011
WINDOW = tuple(os.environ.get("SS_WINDOW", "2026-03-01,2026-12-20").split(","))
OUT = os.environ.get("SS_OUT", "soccer_state")
ALT = "SS_WINDOW" in os.environ
MINUTES = (60, 70, 80, 85)
WIN_S, QUIET_S, QLO, QHI = 180, 120, 0.05, 0.97


def raw_markets(lg: str) -> list[dict]:
    out, offset = ([] if ALT else list(moneylines(lg))), 0
    lo, hi = (f"{WINDOW[0]}T00:00:00Z", f"{WINDOW[1]}T00:00:00Z") if ALT else ("2026-02-20T00:00:00Z", "2026-09-10T00:00:00Z")
    if ALT:                                   # endDate can trail the start by days; widen the listing by 10 days
        from datetime import date, timedelta
        lo = (date.fromisoformat(WINDOW[0]) - timedelta(days=10)).isoformat() + "T00:00:00Z"
        hi = (date.fromisoformat(WINDOW[1]) + timedelta(days=10)).isoformat() + "T00:00:00Z"
    while True:
        page = get_json(f"{GAMMA}/markets", {"closed": "true", "sports_market_types": "moneyline", "tag_id": TAGS[lg],
                                             "limit": 100, "offset": offset, "end_date_min": lo,
                                             "end_date_max": hi}, cache="gamma_ml11" if ALT else "gamma_ml9")
        if not page:
            break
        out.extend(m for m in page if str(((m.get("events") or [{}])[0]).get("slug", "")).startswith(lg + "-"))
        offset += 100
        if len(page) < 100:
            break
    return out


def games() -> tuple[list[dict], dict]:
    out, drop = {}, {}
    for lg in sorted(SOCCER):
        seen = set()
        for m in raw_markets(lg):
            if m["conditionId"] in seen:
                continue
            seen.add(m["conditionId"])
            ev = (m.get("events") or [{}])[0]
            day = (m.get("gameStartTime") or "").replace(" ", "T")[:10]
            title = str(ev.get("title") or "")
            if not (WINDOW[0] <= day < WINDOW[1]) or " vs. " not in title:
                continue
            home, away = (s.strip() for s in title.split(" vs. ", 1))
            g = out.setdefault(ev["slug"], {"league": lg, "slug": ev["slug"], "home": home, "away": away,
                                            "start": iso_ts(m.get("gameStartTime")), "score": ev.get("score"), "mk": {}})
            t = str(m.get("groupItemTitle") or "")
            side = "home" if t == home else "away" if t == away else "draw" if t.startswith("Draw") else None
            toks = [str(x) for x in jlist(m.get("clobTokenIds"))]
            try:
                res = float(jlist(m.get("outcomePrices"))[0])
            except (ValueError, IndexError):
                continue
            if side and len(toks) == 2 and jlist(m.get("outcomes")) == ["Yes", "No"]:
                g["mk"][side] = {"cond": m["conditionId"], "yes": toks[0], "rate": fee_rate(m), "res": res}
    keep = []
    for g in out.values():
        if len(g["mk"]) != 3 or not g["start"]:
            drop["books"] = drop.get("books", 0) + 1
        else:
            keep.append(g)
    return keep, drop


def clock(g: dict):
    """(second-half start ts, [(goal ts, 'home'|'away')]) or a reason string."""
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
            hits.append((e["id"], str(t["home"].get("id")), str(t["away"].get("id"))))
    if len(hits) != 1:
        return "no espn match"
    eid, hid, aid = hits[0]
    s = get_json(f"{espn.BASE}/{path}/summary", {"event": eid}, cache="espn_sum_soccer")
    half2, goals = None, []
    for k in s.get("keyEvents") or []:
        ts, text = iso_ts(k.get("wallclock")), str((k.get("type") or {}).get("text", ""))
        if ts is None:
            continue
        if text == "Start 2nd Half":
            half2 = ts
        per = int((k.get("period") or {}).get("number", 0) or 0)
        tid = str((k.get("team") or {}).get("id"))
        if k.get("scoringPlay") and not k.get("shootout") and per in (1, 2) and tid in (hid, aid):
            goals.append((ts, "home" if tid == hid else "away", "own" in text.lower()))
    if half2 is None:
        return "no second-half stamp"
    try:
        fh, fa = (int(x) for x in str(g["score"]).split("-")[:2])
    except ValueError:
        return "no final score"
    flip = {"home": "away", "away": "home"}
    for own_flips in (True, False):
        gl = [(ts, flip[t] if (own and own_flips) else t) for ts, t, own in goals]
        if (sum(1 for _, t in gl if t == "home"), sum(1 for _, t in gl if t == "away")) == (fh, fa):
            return half2, sorted(gl)
    return "score mismatch"


def tape(g: dict, side: str):
    return nc.tape({"cond": g["mk"][side]["cond"], "start": g["start"]})


def prep() -> None:
    gs, drop = games()
    print("matches", len(gs), drop, flush=True)
    why = {}
    with ThreadPoolExecutor(4) as ex:
        for c in ex.map(clock, gs):
            if isinstance(c, str):
                why[c] = why.get(c, 0) + 1
    print("clock drops", why, flush=True)
    short = 0
    with ThreadPoolExecutor(3) as ex:
        for _, ok in ex.map(lambda a: tape(*a), [(g, s) for g in gs for s in ("home", "draw", "away")]):
            short += ok is not True
    print("tapes short", short, flush=True)


def first_print(prints, token, side, t0, t1):
    for t in prints:
        ts = int(t["timestamp"])
        if ts >= t1:
            break
        if ts >= t0 and str(t["token_id"]) == token and t["side"] == side and QLO <= float(t["price"]) <= QHI:
            return ts, float(t["price"]), float(t["size"])
    return None


def score_game(g: dict, half2: int, goals: list) -> list[dict]:
    out = []
    tapes = {}
    for m in MINUTES:
        T = half2 + (m - 45) * 60
        h = sum(1 for ts, t in goals if ts <= T and t == "home")
        a = sum(1 for ts, t in goals if ts <= T and t == "away")
        d = h - a
        state = "tied" if d == 0 else "lead1" if abs(d) == 1 else "lead2+"
        holder = "draw" if d == 0 else "home" if d > 0 else "away"
        other = "home" if d == 0 else "away" if d > 0 else "home"
        for role, side in (("holder", holder), ("control", other)):
            if side not in tapes:
                tapes[side] = tape(g, side)
            prints, ok = tapes[side]
            if ok is not True:
                continue
            mk = g["mk"][side]
            for kind in ("BUY", "SELL"):
                p = first_print(prints, mk["yes"], kind, T, T + WIN_S)
                if p is None or any(T - QUIET_S <= ts <= p[0] for ts, _ in goals):
                    continue
                out.append({"game": g["slug"], "start": g["start"], "state": state, "m": m, "role": role, "kind": kind,
                            "q": p[1], "pay": mk["res"], "rate": mk["rate"], "usd": p[1] * p[2],
                            "home": g["home"], "away": g["away"], "side": side, "final": g["score"], "at": f"{h}-{a}"})
    return out


def cell(rows, fee, med):
    vals = [100 * (e["pay"] - e["q"] - (taker_fee(e["q"], e["rate"] if fee is None else fee) if fee != 0 else 0.0))
            for e in rows]
    c = cluster_mean(vals, [e["game"] for e in rows])
    if rows:
        n = len(rows)
        hv = [[v for v, e in zip(vals, rows) if (e["start"] < med) == f] for f in (True, False)]
        c.update({"mean_q": sum(e["q"] for e in rows) / n, "win": sum(e["pay"] for e in rows) / n,
                  "half1": sum(hv[0]) / len(hv[0]) if hv[0] else float("nan"),
                  "half2": sum(hv[1]) / len(hv[1]) if hv[1] else float("nan"),
                  "usd_median": statistics.median(e["usd"] for e in rows),
                  "p": norm_sf(c["t"]) if c["t"] == c["t"] else float("nan")})
    return c


def report() -> dict:
    gs, drop = games()
    ents, used = [], 0
    for g in gs:
        c = clock(g)
        if isinstance(c, str):
            drop[c] = drop.get(c, 0) + 1
            continue
        used += 1
        ents.extend(score_game(g, *c))
    med = statistics.median(s for _, s in {(e["game"], e["start"]) for e in ents})
    out = {"matches": used, "dropped": drop, "cells": {}, "control": {}, "maker": {}, "lead2": {}, "us": {}}
    for st in ("lead1", "tied", "lead2+"):
        for m in MINUTES:
            def sub(role, kind):
                return [e for e in ents if e["state"] == st and e["m"] == m and e["role"] == role and e["kind"] == kind]
            k = f"{st}|{m}"
            if st == "lead2+":
                out["lead2"][k] = cell(sub("holder", "BUY"), None, med)
                continue
            out["cells"][k] = cell(sub("holder", "BUY"), None, med)
            out["control"][k] = cell(sub("control", "BUY"), None, med)
            out["maker"][k] = cell(sub("holder", "SELL"), 0, med)
            out["us"][k] = {"0.0695": cell(sub("holder", "BUY"), 0.0695, med)["mean"],
                            "0.11": cell(sub("holder", "BUY"), 0.11, med)["mean"]}
    adj = holm({k: v["p"] for k, v in out["cells"].items() if v.get("n")})
    for k, v in out["cells"].items():
        v["holm"] = adj.get(k)
        v["verdict"] = ("INCONCLUSIVE" if v["n"] < 200 else
                        "PASS" if v["mean"] > 0 and (v["holm"] or 1) < 0.05 and v["half1"] > 0 and v["half2"] > 0
                        else "FAIL")
    out["entries_tied"] = [{k: e[k] for k in ("game", "start", "m", "role", "kind", "q", "pay", "rate")}
                           for e in ents if e["state"] == "tied"]
    out["loss_samples"] = [{k: e[k] for k in ("game", "home", "away", "side", "at", "final", "m", "q", "pay")}
                           for e in ents if e["role"] == "holder" and e["kind"] == "BUY" and e["pay"] < 0.5
                           and e["state"] != "lead2+"][:8]
    (DATA / OUT).mkdir(parents=True, exist_ok=True)
    (DATA / OUT / "summary.json").write_text(json.dumps(out, indent=1))
    return out


def show(out: dict) -> None:
    print(out["matches"], out["dropped"])
    for key in ("cells", "control", "maker", "lead2"):
        print(key)
        for k, v in out[key].items():
            if v.get("n"):
                print(f"  {k:10s} n {v['n']:4d} q {v['mean_q']:.3f} win {v['win']:.3f} mean {v['mean']:+6.2f}c se {v['se']:.2f} "
                      f"t {v['t']:+5.1f} h {v['half1']:+.2f}/{v['half2']:+.2f} med$ {v['usd_median']:.0f} "
                      f"{v.get('holm', '')} {v.get('verdict', '')}")
    print("us", {k: {a: round(b, 2) for a, b in v.items()} for k, v in out["us"].items()})
    for e in out["loss_samples"]:
        print("LOSS", e)


if __name__ == "__main__":
    prep() if sys.argv[1:] == ["prep"] else show(report())
