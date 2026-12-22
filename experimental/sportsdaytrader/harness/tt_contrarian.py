"""SDT-021 scorer (contrarian, in play) and the plain inverse of SDT-018 registered in SDT-020.

Reads data/tt/ticks.jsonl and ledger.jsonl; fetches settlements from the venue's event list.
"""
from __future__ import annotations

import json
import time
from bisect import bisect_left
from collections import defaultdict
from datetime import datetime, timezone
from math import sqrt

from common import DATA
from live_paper import _get, fee
from tt_paper import ML, parse_score, series_ids

OUT = DATA / "tt"
REG = json.loads(next(l for l in (DATA.parent / "registry.jsonl").open() if '"SDT-021"' in l and '"prereg"' in l))["ts"]
REG_T = int(datetime.fromisoformat(REG.replace("Z", "+00:00")).timestamp())


def settlements(t0: int, t1: int) -> dict:
    out, iso = {}, lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    def walk(sid, a, b):
        evs = _get("/v1/events", {"seriesId": sid, "limit": 100, "startTimeMin": iso(a), "startTimeMax": iso(b)}).get("events", [])
        if len(evs) >= 100 and b - a > 600:
            walk(sid, a, (a + b) // 2)
            walk(sid, (a + b) // 2, b)
            return
        for e in evs:
            for m in e.get("markets") or []:
                if m.get("sportsMarketTypeV2") == ML and m.get("status") == "MARKET_STATUS_RESOLVED":
                    px = next((float(s["price"]) for s in m["marketSides"] if s.get("long")), None)
                    if px in (0.0, 1.0):
                        out[m["slug"]] = px
    for sid in series_ids().values():
        walk(sid, t0 - 3 * 3600, t1)
    return out


def show(label: str, xs: list) -> None:
    n = len(xs)
    if not n:
        print(f"  {label:<44} n   0")
        return
    r = [x["ret"] for x in xs]
    m = sum(r) / n
    sd = sqrt(sum((v - m) ** 2 for v in r) / (n - 1)) if n > 1 else 0
    print(f"  {label:<44} n {n:>3}  won {sum(x['win'] for x in xs) / n:.2f} at mean ask {sum(x['ask'] for x in xs) / n:.2f}  "
          f"return {100 * m:+.1f}c a share  t {m / (sd / sqrt(n)) if sd else float('nan'):+.2f}  $0.50 stakes {sum(x['usd'] for x in xs):+.2f}")


def main() -> None:
    T = defaultdict(list)
    for line in (OUT / "ticks.jsonl").open():
        r = json.loads(line)
        T[r["slug"]].append(r)
    first = min(v[0]["t"] for v in T.values())
    won = settlements(first, int(time.time()))
    trades, missed, unsettled = [], 0, 0
    mid = lambda r: (r["bid"] + r["ask"]) / 2
    two = lambda r, w: r["bid"] is not None and r["ask"] is not None and 0 < r["ask"] - r["bid"] <= w + 1e-9
    for slug, v in T.items():
        done = set()
        for i in range(1, len(v)):
            a, b = v[i - 1], v[i]
            if b["t"] - a["t"] > 40 or a["score"] != b["score"] or not two(a, .05) or not two(b, .05) or b.get("f") is None:
                continue
            j, f = round(mid(b) - mid(a), 4), b["f"]
            if abs(j) < 0.10:
                continue
            away = abs(mid(b) - f) > abs(mid(a) - f) and abs(mid(b) - f) >= 0.10
            for J in (0.10, 0.15):
                key = (J, away)
                if abs(j) < J or key in done:
                    continue
                done.add(key)
                e = next((r for r in v[i:] if b["t"] + 30 <= r["t"] <= b["t"] + 120 and two(r, .03)), None)
                ask = None if e is None else (e["ask"] if j > 0 else 1 - e["bid"])
                if ask is None or not .08 <= ask <= .92:
                    missed += 1
                    continue
                if slug not in won:
                    unsettled += 1
                    continue
                w = won[slug] if j > 0 else 1 - won[slug]
                late = False
                p = parse_score(str(b["score"] or ""))
                for r in v[i:]:
                    q = parse_score(str(r["score"] or ""))
                    if r["t"] > b["t"] + 45:
                        break
                    if p and q and (q["ta"], q["tb"]) != (p["ta"], p["tb"]):
                        da, db = q["ta"] - p["ta"], q["tb"] - p["tb"]
                        late = da > db if j > 0 else db > da
                        break
                ret = w - ask - fee(ask)
                trades.append({"J": J, "away": away, "t": b["t"], "slug": slug, "lg": b["lg"], "ask": ask, "win": w, "ret": ret,
                               "usd": max(1, int(0.5 / ask + 1e-9)) * ret, "late": late, "move": j})
    print(f"matches {len(T)}, settled {sum(s in won for s in T)}, jumps missed at entry {missed}, unsettled {unsettled}; registered {REG}")
    for name, sel in (("FIRST LOOK (before registration)", lambda x: x["t"] < REG_T), ("COUNTED (after registration)", lambda x: x["t"] >= REG_T)):
        print(name)
        xs = [x for x in trades if sel(x)]
        for J in (0.15, 0.10):
            show(f"contrarian J>={J}{' PRIMARY' if J == .15 else ''}", [x for x in xs if x["J"] == J and x["away"]])
            show("   without late-score tags", [x for x in xs if x["J"] == J and x["away"] and not x["late"]])
            show(f"   control, moved toward model J>={J}", [x for x in xs if x["J"] == J and not x["away"]])
    # plain inverse of SDT-018: other side at its ask on the entry tick, sold at its bid on the closing tick
    op, inv = {}, {"same tick": [], "30 s later": []}
    for line in (OUT / "ledger.jsonl").open():
        r = json.loads(line)
        if r["event"] == "enter":
            op[r["slug"]] = r
            continue
        e, v = op.pop(r["slug"]), T[r["slug"]]
        ts = [x["t"] for x in v]
        for name, lag in (("same tick", 0), ("30 s later", 30)):
            at = lambda t: next((x for x in v[max(0, bisect_left(ts, t + lag - (8 if lag == 0 else 0))):] if x["t"] <= t + lag + 90 and x["bid"] is not None and x["ask"] is not None), None)
            q, y = at(e["t"]), at(r["t"])
            if q is None:
                continue
            opp_long = e["side"] == "short"
            ask = q["ask"] if opp_long else 1 - q["bid"]
            if r["event"] == "settle" or y is None:
                val = 1 - r["value"] if r["event"] == "settle" else None
            else:
                b = y["bid"] if opp_long else 1 - y["ask"]
                val = b - fee(b)
            if val is not None:
                ret = val - ask - fee(ask)
                inv[name].append({"ask": ask, "ret": ret, "win": float(ret > 0), "usd": max(1, int(0.5 / ask + 1e-9)) * ret})
    print("PLAIN INVERSE of every SDT-018 trade ('won' = made money)")
    for k, xs in inv.items():
        show(k, xs)


if __name__ == "__main__":
    main()
