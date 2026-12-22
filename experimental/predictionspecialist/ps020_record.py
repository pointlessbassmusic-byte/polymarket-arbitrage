"""PS-020 recorder: one simultaneous read of the Kalshi and Polymarket US books for the live BTC 15-minute window
every 120 s, for 24 hours (paired read made just after the Polymarket US copy refreshes; see the amendment). Read-only, keyless, no orders. One Kalshi call per poll; the first Kalshi 429 stops the
recorder for good (a STOP file), with no retry. Output: $PS_DATA_DIR/ps020/polls.jsonl (not in git)."""
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

K = "https://api.elections.kalshi.com/trade-api/v2"
G = "https://gateway.polymarket.us"
OUT = Path(os.environ.get("PS_DATA_DIR", "ps_data")) / "ps020"
OUT.mkdir(parents=True, exist_ok=True)
HOURS = float(sys.argv[1]) if len(sys.argv) > 1 else 1.9
STOP, T0 = OUT / "STOP", OUT / "t0"
if not T0.exists():
    T0.write_text(str(int(time.time())))
LAST = int(T0.read_text()) + 24 * 3600
ET = ZoneInfo("America/New_York")


def get(url):
    t = time.time()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "research-reader/1.0", "Accept": "application/json"})
        return dict(sent=round(t, 3), got=None, j=json.load(urllib.request.urlopen(req, timeout=6)))
    except urllib.error.HTTPError as e:
        return dict(sent=round(t, 3), err=e.code)
    except Exception as e:
        return dict(sent=round(t, 3), err=str(e)[:80])


end = min(time.time() + HOURS * 3600, LAST)
while time.time() < end and not STOP.exists():
    t = (int(time.time() - 30) // 120 + 1) * 120 + 30     # a fixed 120 s grid, so restarts never add calls
    if t > end:
        break
    time.sleep(max(0, t - time.time()))
    w = (t // 900) * 900
    if not (60 <= t - w <= 800):                          # first and final minute of the window are not polled
        continue
    # 2026-12-22 amendment: the keyless Polymarket US book is a copy refreshed every 30 s. Read it once a second
    # (no Kalshi call) until its transactTime changes, then make the paired read at once, so the copy is fresh.
    pslug = "cpc-" + datetime.fromtimestamp(w, timezone.utc).strftime("btc-updown-15m-%Y-%m-%d-%H%Mz")
    first, waited = None, 0
    while waited < 36:
        tt = ((get(f"{G}/v1/markets/{pslug}/book").get("j") or {}).get("marketData") or {}).get("transactTime")
        if first is None:
            first = tt
        elif tt and tt != first:
            break
        waited += 1
        time.sleep(1.0)
    close = datetime.fromtimestamp(w + 900, ET)
    tick = "KXBTC15M-" + close.strftime("%y%b%d%H%M").upper() + close.strftime("-%M")
    slug = "cpc-" + datetime.fromtimestamp(w, timezone.utc).strftime("btc-updown-15m-%Y-%m-%d-%H%Mz")
    res = {}

    def run(name, url):
        r = get(url)
        r["got"] = round(time.time(), 3)
        res[name] = r

    th = [threading.Thread(target=run, args=("k", f"{K}/markets/{tick}/orderbook")),
          threading.Thread(target=run, args=("p", f"{G}/v1/markets/{slug}/book"))]
    [x.start() for x in th]
    [x.join() for x in th]
    pm = (res["p"].get("j") or {}).get("marketData") or {}
    row = dict(t=t, w=w, tick=tick, k=res["k"], waited=waited,
               p=dict(tt=pm.get("transactTime"), sent=res["p"]["sent"], got=res["p"]["got"], err=res["p"].get("err"),
                      bids=[[x["px"]["value"], x["qty"]] for x in (pm.get("bids") or [])[:5]],
                      offers=[[x["px"]["value"], x["qty"]] for x in (pm.get("offers") or [])[:5]]))
    with (OUT / "polls.jsonl").open("a") as f:
        f.write(json.dumps(row) + "\n")
    if res["k"].get("err") == 429:
        STOP.write_text(f"429 at {t}")
        print("429: stopped for good", t, flush=True)
        break
print("finished", flush=True)
