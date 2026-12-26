"""Every winner market on Polymarket US outside tennis, table tennis and futures: list a window, then minute prices.

  python3 other_pull.py list 2026-12-08 2026-12-22  |  prices [cap per league]      ->  data/$HIST/
"""
import json
import random
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import hist_pull as H
from common import iso_ts

SKIP = {"utr", "itfme", "itfwo", "itfm", "itfw", "atp", "wta", "atpdb", "wtadb", "atpcq", "setkameua", "setkamemd", "setkamecz", "setkawoua", "czechligapro", "ttelite",
        "ttcup", "wtt", "ittf", "russialigapro", "setkacup", "ttchallenger", "pga", "test", "testcr"}
KINDS = {"SPORTS_MARKET_TYPE_MONEYLINE", "SPORTS_MARKET_TYPE_DRAWABLE_OUTCOME"}


def listing(d0, d1):
    H.OUT.mkdir(exist_ok=True)
    iso = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    t0, t1 = (int(datetime.fromisoformat(d + "T00:00:00+00:00").timestamp()) for d in (d0, d1))
    S = {s["sport"]: s["series"] for s in H.get("/v1/sports").get("sports", []) if s.get("series") and s["sport"] not in SKIP}
    rows = {}

    def walk(lg, a, b):
        evs = H.get("/v1/events", seriesId=S[lg], limit=100, startTimeMin=iso(a), startTimeMax=iso(b)).get("events", [])
        if len(evs) >= 100 and b - a > 900:
            c = (a + b) // 2
            return walk(lg, a, c) + walk(lg, c, b)
        for e in evs:
            for m in e.get("markets") or []:
                if m.get("sportsMarketTypeV2") in KINDS:
                    op = m.get("outcomePrices")
                    op = json.loads(op) if isinstance(op, str) else op
                    rows[m["slug"]] = {"lg": lg, "ev": str(e.get("id")), "slug": m["slug"], "kind": m["sportsMarketTypeV2"][19:], "start": iso_ts(e.get("startTime")),
                                       "fin": iso_ts(e.get("finishedTimestamp")), "score": e.get("score"), "long": None if not op else float(op[0]), "title": e.get("title"),
                                       "q": m.get("question"), "out": m.get("outcomes")}
        return len(evs)
    with ThreadPoolExecutor(8) as ex:
        J = {lg: ex.submit(walk, lg, t0, t1) for lg in S}
        for lg, j in J.items():
            try:
                j.result()
            except Exception as e:  # noqa: BLE001
                print(lg, repr(e)[:120], flush=True)
    with (H.OUT / "matches.jsonl").open("w") as f:
        for r in rows.values():
            f.write(json.dumps(r) + "\n")
    print("markets", len(rows), "events", len({r["ev"] for r in rows.values()}), flush=True)


def prices(cap):
    M, by = [json.loads(x) for x in (H.OUT / "matches.jsonl").open()], {}
    for m in M:
        if m["start"] and m["long"] is not None:
            by.setdefault(m["lg"], {}).setdefault(m["ev"], []).append(m)
    p, rng, todo = H.OUT / "prices.jsonl", random.Random(28), []
    done = {json.loads(x)["slug"] for x in p.open()} if p.exists() else set()
    for lg, E in sorted(by.items()):
        ids = sorted(E)
        rng.shuffle(ids)
        todo += [m for i in ids[:cap] for m in E[i] if m["slug"] not in done]     # whole events, so three-way books stay together
    rng.shuffle(todo)
    print("to read", len(todo), flush=True)

    def one(m):
        d = H.get("/v1/price-history", **{"symbol": m["slug"], "timestamp.startTimestamp": m["start"] - 7200, "timestamp.endTimestamp": m["start"] + 4 * 3600, "fidelity": 1})
        h = [(x["timestamp"], x.get("longPrice"), x.get("shortPrice")) for x in d.get("history") or []]
        return {**m, "h": [r for i, r in enumerate(h) if i == 0 or r[1:] != h[i - 1][1:] or r[0] - h[i - 1][0] > 60], "end": h[-1][0] if h else None}
    n = bad = 0
    with p.open("a") as f, ThreadPoolExecutor(8) as ex:
        for i in range(0, len(todo), 200):
            for j in [ex.submit(one, m) for m in todo[i:i + 200]]:
                try:
                    f.write(json.dumps(j.result()) + "\n")
                    n += 1
                except Exception as e:  # noqa: BLE001
                    bad += 1
                    if bad < 5:
                        print(repr(e)[:160], flush=True)
            f.flush()
            print(time.strftime("%H:%M:%S"), n, bad, flush=True)
            if H.stop.is_set():
                sys.exit("429: stopped")


if __name__ == "__main__":
    listing(*sys.argv[2:4]) if sys.argv[1] == "list" else prices(int(sys.argv[2]) if len(sys.argv) > 2 else 600)
