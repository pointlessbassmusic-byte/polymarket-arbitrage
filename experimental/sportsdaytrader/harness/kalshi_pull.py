"""Public Kalshi reads for the matches in our real-time files: market list, then one-minute candles in batches.
One call every 5 s, stop on a 429. -> data/kalshi/markets.json, candles.jsonl"""
import json
import sys
import time

from common import DATA, session

API = "https://api.elections.kalshi.com/trade-api/v2"
SERIES = ["KXITFMATCH", "KXITFWMATCH", "KXITFDOUBLES", "KXITFWDOUBLES", "KXTTELITEMATCH", "KXTABLETENNIS", "KXCHALLENGERMATCH", "KXATPCHALLENGERMATCH"]
OUT = DATA / "kalshi"
last = 0.0


def get(path, **kw):
    global last
    time.sleep(max(0, 5.1 - (time.time() - last)))
    r = session().get(API + path, params=kw, timeout=30)
    last = time.time()
    if r.status_code == 429:
        sys.exit("429: stopping")
    r.raise_for_status()
    return r.json()


def markets(since: int, series=SERIES):
    OUT.mkdir(exist_ok=True)
    p = OUT / "markets.json"
    M = json.loads(p.read_text()) if p.exists() else {}
    for s in series:
        cur, n = "", 0
        while True:
            d = get("/markets", series_ticker=s, limit=1000, min_close_ts=since, **({"cursor": cur} if cur else {}))
            for m in d.get("markets") or []:
                M[m["ticker"]] = m
                n += 1
            cur = d.get("cursor")
            if not cur or n >= 6000:
                break
        print(s, n, flush=True)
        p.write_text(json.dumps(M))


if __name__ == "__main__":
    markets(int(sys.argv[1]), sys.argv[2:] or SERIES)
