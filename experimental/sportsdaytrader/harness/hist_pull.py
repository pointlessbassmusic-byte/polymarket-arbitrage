"""Finished tennis and table-tennis matches of a date window, with their minute prices. Public reads, about 3 a second; stops on a 429.

  python3 hist_pull.py list 2026-11-22 2026-12-22     ->  data/hist/matches.jsonl
  python3 hist_pull.py prices [tennis|tt]             ->  data/hist/prices-*.jsonl.gz   (restartable)
"""
import gzip
import json
import os
import random
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

from common import DATA, US_GATEWAY, iso_ts, session

OUT = DATA / os.environ.get("HIST", "hist")
ML = "SPORTS_MARKET_TYPE_MONEYLINE"
GAP, lock, stop, nxt = 0.33, threading.Lock(), threading.Event(), [0.0]


def get(path, **kw):
    with lock:                                                # one start every GAP seconds over all threads
        w = max(0.0, nxt[0] - time.time())
        nxt[0] = max(nxt[0], time.time()) + GAP
    time.sleep(w)
    for k in range(3):
        if stop.is_set():
            raise RuntimeError("stopped")
        try:
            r = session().get(US_GATEWAY + path, params=kw, timeout=30)
        except Exception:  # noqa: BLE001
            time.sleep(3 * (k + 1))
            continue
        if r.status_code == 429:
            stop.set()
            raise RuntimeError("429")
        if r.status_code >= 500:
            time.sleep(3 * (k + 1))
            continue
        r.raise_for_status()
        return r.json()
    raise RuntimeError("no answer")


def listing(d0, d1):
    OUT.mkdir(exist_ok=True)
    iso = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    S = {(sp, lg): sid for sp, p in (("tennis", "paper"), ("tt", "tt")) for lg, sid in json.loads((DATA / p / "state.json").read_text())["series"].items()}
    t0, t1 = (int(datetime.fromisoformat(d + "T00:00:00+00:00").timestamp()) for d in (d0, d1))
    seen, f = set(), (OUT / "matches.jsonl").open("w")

    def walk(key, a, b):
        evs = get("/v1/events", seriesId=S[key], limit=100, startTimeMin=iso(a), startTimeMax=iso(b)).get("events", [])
        if len(evs) >= 100 and b - a > 900:
            return walk(key, a, (a + b) // 2) + walk(key, (a + b) // 2, b)
        n = 0
        for e in evs:
            for m in e.get("markets") or []:
                if m.get("sportsMarketTypeV2") != ML:
                    continue
                op = m.get("outcomePrices")
                op = json.loads(op) if isinstance(op, str) else op
                with lock:
                    if m["slug"] in seen:
                        continue
                    seen.add(m["slug"])
                    f.write(json.dumps({"sport": key[0], "lg": key[1], "slug": m["slug"], "start": iso_ts(e.get("startTime")), "fin": iso_ts(e.get("finishedTimestamp")),
                                        "ended": e.get("ended"), "score": e.get("score"), "long": None if not op else float(op[0]), "title": e.get("title")}) + "\n")
                n += 1
        return n
    step = 86400 // 2
    with ThreadPoolExecutor(6) as ex:
        J = {k: [ex.submit(walk, k, t, t + step) for t in range(t0, t1, step)] for k in S}
        for k, js in J.items():
            try:
                print(k, sum(j.result() for j in js), flush=True)
            except Exception as e:  # noqa: BLE001
                print(k, "ERR", repr(e)[:200], flush=True)
    f.close()


def prices(sport):
    M = [json.loads(x) for x in (OUT / "matches.jsonl").open()]
    M = [m for m in M if m["sport"] == sport and m["start"] and (m["long"] in (0.0, 1.0) or m["long"] is not None and m["start"] < time.time() - 2 * 86400)]  # past matches that paid a fraction are voids
    p = OUT / f"prices-{sport}.jsonl"
    done = {json.loads(x)["slug"] for x in p.open()} if p.exists() else set()
    M = [m for m in M if m["slug"] not in done]
    random.Random(28).shuffle(M)
    print(sport, "to read", len(M), "have", len(done), flush=True)
    f, n, bad = p.open("a"), 0, 0

    def one(m):
        d = get("/v1/price-history", **{"symbol": m["slug"], "timestamp.startTimestamp": m["start"] - 2 * 3600,
                                        "timestamp.endTimestamp": m["start"] + (6 if sport == "tennis" else 3) * 3600, "fidelity": 1})
        h = [(x["timestamp"], x.get("longPrice"), x.get("shortPrice")) for x in d.get("history") or []]
        k = [r for i, r in enumerate(h) if i == 0 or r[1:] != h[i - 1][1:] or r[0] - h[i - 1][0] > 60]       # drop unchanged minutes
        return {**m, "h": k, "end": h[-1][0] if h else None}
    with ThreadPoolExecutor(8) as ex:
        for i in range(0, len(M), 200):
            for j in [ex.submit(one, m) for m in M[i:i + 200]]:
                try:
                    f.write(json.dumps(j.result()) + "\n")
                    n += 1
                except Exception as e:  # noqa: BLE001
                    bad += 1
                    if bad < 5:
                        print(repr(e)[:160], flush=True)
            f.flush()
            print(time.strftime("%H:%M:%S"), n, bad, flush=True)
            if stop.is_set():
                sys.exit("429: stopped")


if __name__ == "__main__":
    listing(*sys.argv[2:4]) if sys.argv[1] == "list" else prices(sys.argv[2])
