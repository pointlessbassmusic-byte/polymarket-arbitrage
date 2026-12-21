"""SDT-006 in-play latency: NHL goals, soccer goals and red cards.
See prereg/SDT-006_inplay_latency_nhl_soccer.md.   python3 latency.py
"""
from __future__ import annotations

import bisect
import json
import re
import statistics
import unicodedata
from concurrent.futures import ThreadPoolExecutor

import espn
from common import DATA, SOCCER, cluster_mean, fee_rate, get_json, holm, iso_ts, jlist, norm_sf, taker_fee, trades_back_to
from post_final import moneylines

ESPN_SOCCER = {"epl": "soccer/eng.1", "lal": "soccer/esp.1", "bun": "soccer/ger.1", "sea": "soccer/ita.1",
               "fl1": "soccer/fra.1", "ucl": "soccer/uefa.champions"}
LAGS = (0, 5, 10, 20, 30)


def words(name: str) -> set[str]:
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return {w for w in re.findall(r"[a-z]+", s) if len(w) >= 4 and w not in {"club", "real", "city", "united", "athletic", "sporting"}} \
        or set(re.findall(r"[a-z]+", s))


def soccer_games() -> list[dict]:
    out = {}
    for lg in SOCCER:
        for m in moneylines(lg):
            ev = (m.get("events") or [{}])[0]
            start = (m.get("gameStartTime") or "").replace(" ", "T")[:10]
            title = str(ev.get("title") or "")
            if not ("2026-11-21" <= start < "2026-12-20") or " vs. " not in title:
                continue
            home, away = (s.strip() for s in title.split(" vs. ", 1))
            g = out.setdefault(ev["slug"], {"league": lg, "slug": ev["slug"], "home": home, "away": away,
                                            "start_ts": iso_ts(m.get("gameStartTime")), "mk": {}})
            side = "home" if m.get("groupItemTitle") == home else "away" if m.get("groupItemTitle") == away else None
            try:
                res = float(jlist(m.get("outcomePrices"))[0])
            except (ValueError, IndexError):
                continue
            if side:
                g["mk"][side] = {"cond": m["conditionId"], "yes": str(jlist(m.get("clobTokenIds"))[0]),
                                 "rate": fee_rate(m), "res": res}
    return [g for g in out.values() if len(g["mk"]) == 2 and g["start_ts"]]


def soccer_events(g: dict):
    from datetime import datetime, timezone
    day = datetime.fromtimestamp(g["start_ts"], timezone.utc).strftime("%Y%m%d")
    sb = get_json(f"{espn.BASE}/{ESPN_SOCCER[g['league']]}/scoreboard", {"dates": day}, cache="espn_sb_soccer")
    hits = []
    for e in sb.get("events") or []:
        comp = (e.get("competitions") or [{}])[0]
        t = {c.get("homeAway"): c.get("team") or {} for c in comp.get("competitors") or []}
        if abs((iso_ts(e.get("date")) or 0) - g["start_ts"]) > 600 or "home" not in t or "away" not in t:
            continue
        if words(g["home"]) & words(str(t["home"].get("displayName"))) and words(g["away"]) & words(str(t["away"].get("displayName"))):
            hits.append((e["id"], str(t["home"].get("id")), str(t["away"].get("id"))))
    if len(hits) != 1:
        return None
    eid, hid, aid = hits[0]
    s = get_json(f"{espn.BASE}/{ESPN_SOCCER[g['league']]}/summary", {"event": eid}, cache="espn_sum_soccer")
    out = []
    for k in s.get("keyEvents") or []:
        ts, text = iso_ts(k.get("wallclock")), str((k.get("type") or {}).get("text", ""))
        tid = str((k.get("team") or {}).get("id"))
        if ts is None or tid not in (hid, aid) or int((k.get("period") or {}).get("number", 0) or 0) > 2:
            continue
        team = "home" if tid == hid else "away"
        if k.get("scoringPlay") and "own" not in text.lower() and not k.get("shootout"):
            out.append({"ts": ts, "cls": "soccer_goal", "buy": team})
        elif "red card" in text.lower():
            out.append({"ts": ts, "cls": "soccer_red", "buy": "away" if team == "home" else "home"})
    return out


def nhl_games() -> list[dict]:
    rows = []
    for m in moneylines("nhl"):
        start = (m.get("gameStartTime") or "").replace(" ", "T")[:10]
        outs = jlist(m.get("outcomes"))
        try:
            res = [float(x) for x in jlist(m.get("outcomePrices"))]
        except ValueError:
            continue
        if "2026-12-05" <= start < "2026-12-20" and len(outs) == 2 and len(res) == 2:
            rows.append({"league": "nhl", "slug": m["conditionId"], "outs": outs, "start_ts": iso_ts(m.get("gameStartTime")),
                         "vol": float(m.get("volumeNum") or 0),
                         "mk": {i: {"cond": m["conditionId"], "yes": str(jlist(m.get("clobTokenIds"))[i]),
                                    "rate": fee_rate(m), "res": res[i]} for i in (0, 1)}})
    return sorted(rows, key=lambda r: -r["vol"])[:60]


def nhl_events(g: dict):
    ev = espn.find_event("nhl", g["start_ts"], g["outs"])
    if ev is None:
        return None
    s = espn.summary("nhl", ev["id"])
    ids = {}
    for c in ((s.get("header") or {}).get("competitions") or [{}])[0].get("competitors") or []:
        name = str((c.get("team") or {}).get("name") or "").lower()
        for i, o in enumerate(g["outs"]):
            if o.lower() == name:
                ids[str((c.get("team") or {}).get("id"))] = i
    out = []
    for p in s.get("plays") or []:
        ts, tid = iso_ts(p.get("wallclock")), str((p.get("team") or {}).get("id"))
        if p.get("scoringPlay") and ts and tid in ids and int((p.get("period") or {}).get("number", 0) or 0) <= 4:
            out.append({"ts": ts, "cls": "nhl_goal", "buy": ids[tid]})
    return out if len(ids) == 2 else None


def score(g: dict, events: list[dict], tapes: dict) -> tuple[list[dict], list[float]]:
    rows, half = [], []
    for e in events:
        mk = g["mk"][e["buy"]]
        tape = tapes[mk["cond"]]
        ts = [int(t["timestamp"]) for t in tape]
        px = [float(t["price"]) if str(t["token_id"]) == mk["yes"] else 1 - float(t["price"]) for t in tape]
        row = {"game": g["slug"], "cls": e["cls"], "start": g["start_ts"], "lag": {}}
        for lag in LAGS:
            lo, hi = bisect.bisect_left(ts, e["ts"] + lag), bisect.bisect_right(ts, e["ts"] + lag + 60)
            k = next((i for i in range(lo, hi) if tape[i]["side"] == "BUY" and str(tape[i]["token_id"]) == mk["yes"]), None)
            if k is None or px[k] >= 0.99:
                continue
            a, b = bisect.bisect_left(ts, ts[k] + 60), bisect.bisect_right(ts, ts[k] + 180)
            if b - a < 2:
                continue
            cost = px[k] + taker_fee(px[k], mk["rate"])
            row["lag"][lag] = (statistics.median(px[a:b]) - cost, mk["res"] - cost)
        rows.append(row)
        pre = px[bisect.bisect_left(ts, e["ts"] - 90):bisect.bisect_left(ts, e["ts"] - 20)]
        post = px[bisect.bisect_left(ts, e["ts"] + 120):bisect.bisect_right(ts, e["ts"] + 300)]
        if len(pre) >= 2 and len(post) >= 2:
            p0, p1 = statistics.median(pre), statistics.median(post)
            if p1 - p0 >= 0.04:
                i0 = bisect.bisect_left(ts, e["ts"] - 20)
                hit = next((ts[i] for i in range(i0, len(ts)) if px[i] >= p0 + 0.5 * (p1 - p0)), None)
                if hit is not None:
                    half.append((e["cls"], hit - e["ts"]))
    return rows, half


def study() -> dict:
    games = [(g, soccer_events) for g in soccer_games()] + [(g, nhl_events) for g in nhl_games()]
    meta = {"games": len(games), "no_espn_match": 0, "tape_short": 0, "used": 0}

    def prep(item):
        g, fn = item
        try:
            evs = fn(g)
        except Exception:  # noqa: BLE001
            evs = None
        if evs is None:
            return g, None, "no_espn_match"
        tapes = {}
        for mk in g["mk"].values():
            if mk["cond"] in tapes:
                continue
            t, ok = trades_back_to(mk["cond"], g["start_ts"] - 300, max_pages=150, cache="tape_full")
            if not ok:
                return g, None, "tape_short"
            tapes[mk["cond"]] = t
        return g, (evs, tapes), ""
    rows, halves = [], []
    with ThreadPoolExecutor(3) as ex:
        for g, r, why in ex.map(prep, games):
            if r is None:
                meta[why] += 1
                continue
            meta["used"] += 1
            a, b = score(g, *r)
            rows += a
            halves += b
    cells, pv = {}, {}
    for cls in ("nhl_goal", "soccer_goal", "soccer_red"):
        cr = [r for r in rows if r["cls"] == cls]
        starts = sorted({r["start"] for r in cr})
        mid = starts[len(starts) // 2] if starts else 0
        hs = sorted(h for c, h in halves if c == cls)
        meta[cls] = {"events": len(cr), "games": len({r["game"] for r in cr}),
                     "half_move_s": {"n": len(hs), "median": statistics.median(hs) if hs else None,
                                     "p25": hs[len(hs) // 4] if hs else None, "p75": hs[3 * len(hs) // 4] if hs else None}}
        for lag in LAGS:
            have = [r for r in cr if lag in r["lag"]]
            c = cluster_mean([100 * r["lag"][lag][0] for r in have], [r["game"] for r in have])
            st = cluster_mean([100 * r["lag"][lag][1] for r in have], [r["game"] for r in have])
            h1 = [100 * r["lag"][lag][0] for r in have if r["start"] < mid]
            h2 = [100 * r["lag"][lag][0] for r in have if r["start"] >= mid]
            c.update(settle=st["mean"], settle_t=st["t"], half1=sum(h1) / len(h1) if h1 else None,
                     half2=sum(h2) / len(h2) if h2 else None)
            cells[f"{cls}|{lag}"] = c
            pv[f"{cls}|{lag}"] = norm_sf(c["t"]) if c["t"] == c["t"] else 1.0
    for k, p in holm(pv).items():
        c = cells[k]
        c["p_holm"] = p
        enough = c["n"] >= 200 and c["g"] >= 40
        ok = c["mean"] > 0 and p < 0.05 and (c["half1"] or 0) > 0 and (c["half2"] or 0) > 0
        c["verdict"] = "INCONCLUSIVE" if not enough else "PASS" if ok else "FAIL"
    return {"meta": meta, "cells": cells}


if __name__ == "__main__":
    res = study()
    (DATA / "latency").mkdir(parents=True, exist_ok=True)
    (DATA / "latency" / "summary.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res["meta"]))
    for k, c in res["cells"].items():
        print(f"{k:<16} n {c['n']:4d} g {c['g']:3d} markout {c['mean']:+6.2f}c se {c['se']:.2f} t {c['t']:+.2f} "
              f"settle {c['settle']:+6.2f}c (t {c['settle_t']:+.2f}) h1 {c['half1'] and round(c['half1'],2)} h2 {c['half2'] and round(c['half2'],2)} "
              f"holm {c['p_holm']:.3f} {c['verdict']}")
