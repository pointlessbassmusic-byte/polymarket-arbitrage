"""SDT-009 resting bid on the in-play leader. See prereg/SDT-009_resting_bid_inplay_leader.md.

`fetch` walks tapes (cache data/tape_nc); the default run scores the registered cells.
"""
from __future__ import annotations

import json
import statistics
import sys
from concurrent.futures import ThreadPoolExecutor

import near_certainty as nc
from common import DATA, GAMMA, SOCCER, cluster_mean, fee_rate, get_json, holm, iso_ts, jlist, norm_sf, taker_fee
from post_final import TAGS, resolution

WINDOW = ("2026-03-01", "2026-09-01")
THROUGH_S = 60


def population() -> tuple[list[dict], dict]:
    rows, dropped, seen = [], {}, set()
    for league, tag in TAGS.items():
        offset = 0
        while True:
            page = get_json(f"{GAMMA}/markets", {"closed": "true", "sports_market_types": "moneyline", "tag_id": tag,
                                                 "limit": 100, "offset": offset,
                                                 "end_date_min": "2026-02-20T00:00:00Z",
                                                 "end_date_max": "2026-09-10T00:00:00Z"}, cache="gamma_ml9")
            if not page:
                break
            for m in page:
                ev = (m.get("events") or [{}])[0]
                day = (m.get("gameStartTime") or "").replace(" ", "T")[:10]
                if not str(ev.get("slug", "")).startswith(league + "-") or not (WINDOW[0] <= day < WINDOW[1]):
                    continue
                if m["conditionId"] in seen:
                    continue
                seen.add(m["conditionId"])
                res, fin, start = resolution(m), iso_ts(ev.get("finishedTimestamp")), iso_ts(m.get("gameStartTime"))
                toks = [str(t) for t in jlist(m.get("clobTokenIds"))]
                why = ("no payout" if res is None or len(toks) != 2 else
                       "no final stamp" if fin is None or start is None else
                       "short game" if fin <= start + nc.MIN_LEN else "")
                if why:
                    dropped[why] = dropped.get(why, 0) + 1
                    continue
                rows.append({"league": league, "group": "soccer" if league in SOCCER else league,
                             "game": ev.get("slug"), "cond": m["conditionId"], "tokens": toks, "res": res,
                             "start": start, "fin": fin, "rate": fee_rate(m), "q": m.get("question"),
                             "score": ev.get("score"), "outs": jlist(m.get("outcomes"))})
            offset += 100
            if len(page) < 100:
                break
    return rows, dropped


def fetch() -> None:
    rows, dropped = population()
    print("population", len(rows), "games", len({r["game"] for r in rows}), "dropped", dropped, flush=True)
    done = short = 0
    with ThreadPoolExecutor(3) as ex:
        for _, ok in ex.map(nc.tape, rows):
            done += 1
            short += ok is not True
            if done % 200 == 0:
                print(done, "walked", short, "short", flush=True)
    print("done", done, "short", short, flush=True)


def fills(r: dict, prints: list[dict]) -> list[dict]:
    lo, hi = r["start"] + nc.SKIP_START, r["fin"] - nc.SKIP_END
    live = [(int(t["timestamp"]), str(t["token_id"]), t["side"], float(t["price"]), float(t["size"]))
            for t in prints if lo <= int(t["timestamp"]) < hi and str(t["token_id"]) in r["tokens"]]
    out, seen = [], set()
    for i, (ts, tok, side, q, size) in enumerate(live):
        b = nc.band(q)
        if b is None or side not in ("BUY", "SELL") or (tok, side, b) in seen:
            continue
        seen.add((tok, side, b))
        pay = r["res"][r["tokens"].index(tok)]
        through = any(t2 <= ts + THROUGH_S and k2 == tok and q2 < q - 1e-9 for t2, k2, _, q2, _ in live[i + 1:i + 400]
                      if t2 <= ts + THROUGH_S)
        out.append({"game": r["game"], "group": r["group"], "band": b, "side": side, "q": q, "pay": pay,
                    "through": through, "rate": r["rate"], "usd": size * q, "start": r["start"],
                    "question": r["q"], "score": r["score"], "outcome": r["outs"][r["tokens"].index(tok)]})
    return out


def cell(rows: list[dict], vals: list[float], med: float) -> dict:
    c = cluster_mean(vals, [e["game"] for e in rows])
    if not rows:
        return c
    n = len(rows)
    h = [[v for v, e in zip(vals, rows) if (e["start"] < med) == first] for first in (True, False)]
    losses = sum(1 for e in rows if e["pay"] < 0.5)
    c.update({"mean_q": sum(e["q"] for e in rows) / n, "losses": losses, "loss_rate": losses / n,
              "half1": sum(h[0]) / len(h[0]) if h[0] else float("nan"),
              "half2": sum(h[1]) / len(h[1]) if h[1] else float("nan"),
              "usd_median": statistics.median(e["usd"] for e in rows), "usd_total": sum(e["usd"] for e in rows),
              "p": norm_sf(c["t"]) if c["t"] == c["t"] else float("nan")})
    return c


def report() -> dict:
    rows, dropped = population()
    ents, short, games = [], 0, set()
    for r in rows:
        prints, ok = nc.tape(r)
        if ok is not True:
            short += 1
            continue
        games.add(r["game"])
        ents.extend(fills(r, prints))
    out = {"markets": len(rows) - short, "games": len(games), "dropped": dropped, "tape_short": short,
           "games_with_entry": len({e["game"] for e in ents}), "cells": {}, "by_sport": {}, "taker_twin": {}}
    if not ents:
        return out
    med = statistics.median(s for _, s in {(e["game"], e["start"]) for e in ents})
    sells = [e for e in ents if e["side"] == "SELL"]
    for b, _, _ in nc.BANDS:
        for rule in ("touch", "through"):
            sub = [e for e in sells if e["band"] == b and (rule == "touch" or e["through"])]
            out["cells"][f"{b}|{rule}"] = cell(sub, [100 * (e["pay"] - e["q"]) for e in sub], med)
            for g in ("nba", "nfl", "nhl", "soccer"):
                s2 = [e for e in sub if e["group"] == g]
                out["by_sport"][f"{g}|{b}|{rule}"] = cell(s2, [100 * (e["pay"] - e["q"]) for e in s2], med)
        buys = [e for e in ents if e["side"] == "BUY" and e["band"] == b]
        out["taker_twin"][b] = cell(buys, [100 * (e["pay"] - e["q"] - taker_fee(e["q"], e["rate"])) for e in buys], med)
    adj = holm({k: v["p"] for k, v in out["cells"].items() if v.get("n")})
    for k, v in out["cells"].items():
        v["holm"] = adj.get(k)
        v["verdict"] = ("INCONCLUSIVE" if v["n"] < 300 or v["g"] < 200 else
                        "PASS" if v["mean"] > 0 and (v["holm"] or 1) < 0.05 and v["half1"] > 0 and v["half2"] > 0
                        else "FAIL")
    out["loss_samples"] = [{k: e[k] for k in ("game", "question", "outcome", "score", "q", "pay", "band")}
                           for e in sells if e["pay"] < 0.5][:8]
    (DATA / "resting_bid").mkdir(parents=True, exist_ok=True)
    (DATA / "resting_bid" / "summary.json").write_text(json.dumps(out, indent=1))
    return out


def show(out: dict) -> None:
    print({k: out[k] for k in ("markets", "games", "dropped", "tape_short", "games_with_entry")})
    for key in ("cells", "taker_twin", "by_sport"):
        print(key)
        for k, v in out[key].items():
            if not v.get("n"):
                continue
            print(f"  {k:20s} n {v['n']:5d} g {v['g']:4d} q {v['mean_q']:.3f} mean {v['mean']:+6.2f}c se {v['se']:.2f} "
                  f"t {v['t']:+5.1f} loss {100*v['loss_rate']:.1f}% h {v['half1']:+.2f}/{v['half2']:+.2f} "
                  f"med$ {v['usd_median']:.0f} tot$ {v['usd_total']:.0f} {v.get('holm', '')} {v.get('verdict', '')}")
    for e in out.get("loss_samples", []):
        print("LOSS", e)


if __name__ == "__main__":
    fetch() if sys.argv[1:] == ["fetch"] else show(report())
