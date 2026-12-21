"""Program 4 batch 5 fetcher: one NBBO quote per symbol per clock time per night, from Alpaca historical quotes (read-only;
keys injected by the proxy). Usage: fetch4_quotes.py <part> <parts>. Output data/alpaca_quotes_<part>.jsonl (git-ignored).
Our own rate limit (429) is waited out; anything else stops the run."""
import datetime as dt, json, os, sys, time, urllib.parse, urllib.request
from zoneinfo import ZoneInfo
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from intraday import full   # noqa: E402
ET = ZoneInfo("America/New_York"); UTC = dt.timezone.utc
WANT = [("GLD", "16:00", 1), ("GLD", "18:00", 10), ("GLD", "19:55", 10), ("SLV", "16:00", 1), ("SLV", "19:55", 10), ("IAU", "16:00", 1), ("IAU", "19:55", 10)]
part, parts = int(sys.argv[1]), int(sys.argv[2])
out = os.path.join(HERE, "data", f"alpaca_quotes_{part}.jsonl")
have = {(r["d"], r["s"], r["t"]) for r in map(json.loads, open(out))} if os.path.exists(out) else set()
iso = lambda t: t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def get(url):
    for k in range(6):
        time.sleep(1.05)   # about 45 calls a minute per stream: the limit is shared with other sessions
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-reader"}), timeout=60) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 429 and k < 5:
                time.sleep(20); continue
            print("stopping:", e.code, flush=True); sys.exit(2)
        except Exception as e:                      # a dropped connection: one more try after a pause
            if k < 5:
                time.sleep(5); continue
            raise


days = [d for i, d in enumerate(full("SPY")) if i % parts == part]; n = 0
with open(out, "a") as f:
    for d in days:
        for s, hm, win in WANT:
            if (str(d), s, hm) in have:
                continue
            end = dt.datetime(d.year, d.month, d.day, int(hm[:2]), int(hm[3:]), tzinfo=ET); start = end - dt.timedelta(minutes=win)
            q = {"symbols": s, "start": iso(start), "end": iso(end), "limit": 1, "sort": "desc", "feed": "sip"}
            r = (get("https://data.alpaca.markets/v2/stocks/quotes?" + urllib.parse.urlencode(q)).get("quotes") or {}).get(s, [])
            row = {"d": str(d), "s": s, "t": hm, "bp": r[0]["bp"], "ap": r[0]["ap"], "qt": r[0]["t"]} if r else {"d": str(d), "s": s, "t": hm, "bp": None, "ap": None, "qt": None}
            f.write(json.dumps(row) + "\n"); n += 1
            if n % 500 == 0:
                f.flush(); print(part, d, n, flush=True)
print("done", part, n, flush=True)
