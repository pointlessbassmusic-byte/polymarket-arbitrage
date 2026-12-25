"""PS-033/PS-034 fetch: Polymarket US 5-minute Up/Down windows: results (20 to a call) and stored one-minute prices.
BTC ETH SOL XRP 2026-10-24..12-24; DOGE BNB HYPE ZEC from 2026-12-18 (listed that week). Keyless, read-only, resume-safe.
A 401, 403 or 429 stops the run. Output $PS_DATA_DIR/ps033 (not in git)."""
import json
import os
import threading
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

G = "https://gateway.polymarket.us"
ts = lambda m, d: int(datetime(2026, m, d, tzinfo=timezone.utc).timestamp())
T1 = ts(12, 25)
START = {**{c: ts(10, 24) for c in ("btc", "eth", "sol", "xrp")}, **{c: ts(12, 18) for c in ("doge", "bnb", "hype", "zec")}}
OUT = Path(os.environ.get("PS_DATA_DIR", "ps_data")) / "ps033"
PACE = 0.16            # seconds between call starts, all threads together: about 6 a second
lock, stop, stats, nxt = threading.Lock(), threading.Event(), dict(calls=0, err=0, gave_up=0), [0.0]


def get(path):
    for i in range(6):
        if stop.is_set():
            return None
        with lock:
            t = max(time.time(), nxt[0])
            nxt[0] = t + PACE
            stats["calls"] += 1
        time.sleep(max(0, t - time.time()))
        try:
            req = urllib.request.Request(G + path, headers={"User-Agent": "research-reader/1.0", "Accept": "application/json"})
            return json.load(urllib.request.urlopen(req, timeout=20))
        except urllib.error.HTTPError as e:
            if e.code in (401, 403, 429):
                stop.set()
                print("REFUSED", e.code, "- stopping", flush=True)
                return None
            if e.code == 404:
                return {}
            with lock:
                stats["err"] += 1
            time.sleep(3 * (i + 1))
        except Exception:
            with lock:
                stats["err"] += 1
            time.sleep(3 * (i + 1))
    with lock:
        stats["gave_up"] += 1
    return None


def slug(c, w):
    return f"{c}-updown-5m-{datetime.fromtimestamp(w, timezone.utc).strftime('%Y-%m-%d-%H%Mz')}"


def results(k):
    c, w = k
    want = {slug(c, w + 300 * i): w + 300 * i for i in range(20)}
    j = get("/v1/events?limit=100&" + "&".join("slug=" + s for s in want))
    if j is None:
        return None
    rows = []
    for e in j.get("events", []):
        if e.get("slug") in want:
            m = (e.get("markets") or [{}])[0]
            a = m.get("assetPriceTerms") or {}
            rows.append([want[e["slug"]], (a.get("priceToBeat") or {}).get("value"), (a.get("settlementPrice") or {}).get("value"), m.get("outcomePrices")])
    return dict(k=[c, w], rows=rows)


def prices(k):
    c, w = k
    j = get(f"/v1/price-history?symbol={'cpc' if c == 'btc' else 'cpc' + c}-{slug(c, w)}&timestamp.startTimestamp={w - 30}&timestamp.endTimestamp={w + 330}&fidelity=1")
    return None if j is None else dict(k=[c, w], ph=[[x["timestamp"] - w, x.get("longPrice"), x.get("shortPrice")] for x in j.get("history", [])])


def run(fname, keys, fn):
    f = OUT / fname
    done = set()
    if f.exists():
        done = {tuple(json.loads(l)["k"]) for l in f.read_text().splitlines()}
    todo = [k for k in keys if k not in done]
    print(time.strftime("%H:%M:%S"), fname, "todo", len(todo), flush=True)
    with ThreadPoolExecutor(4) as ex, f.open("a") as fh:
        for n, r in enumerate(ex.map(fn, todo), 1):
            if r is not None:
                fh.write(json.dumps(r) + "\n")
            if n % 2000 == 0:
                fh.flush()
                print(time.strftime("%H:%M:%S"), fname, n, "/", len(todo), stats, flush=True)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    run("results.jsonl", [(c, w) for c in START for w in range(START[c], T1, 6000)], results)
    # judged coins first, newest coins last
    run("prices.jsonl", [(c, w) for g in (("btc", "eth", "sol"), ("xrp",), ("doge", "bnb", "hype", "zec")) for w in range(START[g[0]], T1, 300) for c in g], prices)
    print("stopped early" if stop.is_set() else "finished", stats, flush=True)
