"""PS-008 recorder: Polymarket US books on short-horizon markets that carry a liquidity incentive program.
Every 15 s, levels within 8c of the best on each side; after each window the settled outcome.
Read-only, keyless, no orders. Output: $PS_DATA_DIR/ps008/{books,outcomes}.jsonl (not in git)."""
import json
import os
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

G = "https://gateway.polymarket.us"
OUT = Path(os.environ.get("PS_DATA_DIR", "ps_data")) / "ps008"
OUT.mkdir(parents=True, exist_ok=True)
HOURS = float(sys.argv[1]) if len(sys.argv) > 1 else 1.9
# program key -> (market slug prefix, window seconds)
UPDOWN = {"btc_updown_1h": ("cpc-btc-updown-1h", 3600), "eth_updown_1h": ("cpceth-eth-updown-1h", 3600),
          "sol_updown_1h": ("cpcsol-sol-updown-1h", 3600), "xrp_updown_1h": ("cpcxrp-xrp-updown-1h", 3600),
          "gold_updown_15m": ("cpausp-gold-updown-15m", 900), "gold_updown_1h": ("cpausp-gold-updown-1h", 3600),
          "silver_updown_15m": ("cpagsp-silver-updown-15m", 900), "silver_updown_1h": ("cpagsp-silver-updown-1h", 3600),
          "wti_updown_1h": ("cpwtif-wti-updown-1h", 3600), "natgas_updown_1h": ("cpngf-natgas-updown-1h", 3600)}


def get(path, timeout=4):
    try:
        req = urllib.request.Request(G + path, headers={"User-Agent": "research-reader/1.0", "Accept": "application/json"})
        return json.load(urllib.request.urlopen(req, timeout=timeout))
    except Exception as e:  # a refusal or a miss is recorded, never retried in a loop
        return {"error": str(e)[:80]}


def stamp(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%d-%H%Mz")


def near(side, sign):
    if not side:
        return []
    best = float(side[0]["px"]["value"])
    return [[x["px"]["value"], x["qty"]] for x in side if sign * (best - float(x["px"]["value"])) <= 0.0801]


def book(item):
    prog, slug = item
    j = get(f"/v1/markets/{slug}/book", 3).get("marketData") or {}
    return dict(p=prog, m=slug, t=round(time.time(), 2), b=near(j.get("bids"), 1), o=near(j.get("offers"), -1), tt=j.get("transactTime"), ok=bool(j))


def ladder(expiry):
    """Nine BTC above-hr strikes nearest the index when the hour is first seen."""
    e = get(f"/v1/events/slug/btc-above-hr-{stamp(expiry)}", 8).get("event") or {}
    j = get(f"/v1/asset-prices/history?assets=crypto:btc&from={int(time.time()) - 20}&to=0&bucket=ASSET_PRICE_BUCKET_1S", 8)
    cs = [k for s in j.get("series", []) for k in s.get("candles", [])]
    if not e or not cs:
        return []
    px = float(cs[-1]["close"])
    ms = [(abs(float(m["slug"].rsplit("-", 1)[1]) - px), m["slug"]) for m in e.get("markets", []) if m["slug"].rsplit("-", 1)[1].isdigit()]
    return [s for _, s in sorted(ms)[:9]]


def outcome(prog, slug, event_slug):
    e = get(f"/v1/events/slug/{event_slug}", 8).get("event") or {}
    with (OUT / "outcomes.jsonl").open("a") as f:
        for m in e.get("markets", []):
            if prog != "btc_above_hr" or m["slug"] in slug:
                f.write(json.dumps(dict(p=prog, m=m["slug"], status=m.get("status"), prices=m.get("outcomePrices"), n_markets=len(e.get("markets", [])))) + "\n")


if __name__ == "__main__":
    end = time.time() + HOURS * 3600
    pool = ThreadPoolExecutor(8)
    lad, seen = {}, {}
    PEND = OUT / "pending.json"
    if PEND.exists():  # windows still open when the previous run ended
        seen = {tuple(k): set(v) for k, v in json.loads(PEND.read_text())}
    while time.time() < end:
        tick = time.time()
        items = []
        for prog, (pre, w) in UPDOWN.items():
            start = int(tick) // w * w
            items.append((prog, f"{pre}-{stamp(start)}", start + w, f"{pre.split('-', 1)[1]}-{stamp(start)}"))
        exp = (int(tick) // 3600 + 1) * 3600
        if exp not in lad:
            lad = {exp: []}       # btc_above_hr was scored 2026-12-22 and is no longer read; ladder(exp) records it
        for s in lad[exp]:
            items.append(("btc_above_hr", s, exp, f"btc-above-hr-{stamp(exp)}"))
        with (OUT / "books.jsonl").open("a") as f:
            for r in pool.map(book, [(i[0], i[1]) for i in items]):
                f.write(json.dumps(r) + "\n")
        for prog, slug, close, ev in items:
            if prog == "btc_above_hr":
                seen.setdefault((prog, ev, close), set()).add(slug)
            else:
                seen.setdefault((prog, ev, close), {slug})
        for k in [k for k in seen if time.time() >= k[2] + 300]:
            outcome(k[0], seen.pop(k), k[1])
        time.sleep(max(0, tick + 15 - time.time()))
    PEND.write_text(json.dumps([[list(k), sorted(v)] for k, v in seen.items()]))
    print("finished", flush=True)
