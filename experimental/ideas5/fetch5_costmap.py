"""Program 5 batch 6 M1: one NBBO quote per fund, time and day from Alpaca historical quotes (read-only; keys injected by
the proxy for data.alpaca.markets; no trading endpoint). Output data/alpaca_costmap.jsonl (git-ignored). Resumable."""
import datetime as dt, json, os, sys, time, urllib.parse, urllib.request, urllib.error
from zoneinfo import ZoneInfo
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(HERE), "ideas4"))
from intraday import full   # noqa: E402
ET = ZoneInfo("America/New_York"); UTC = dt.timezone.utc
FUNDS = ["SPY", "QQQ", "IWM", "TLT", "IEF", "GLD", "SLV", "XLY", "XLP", "USO"]
TIMES = [("08:00", 10), ("09:31", 1), ("10:00", 1), ("12:00", 1), ("15:00", 1), ("15:55", 1), ("16:30", 10), ("19:00", 10)]
fs = full("SPY"); seen = set(); days = []
for d in fs:
    if dt.date(2024, 6, 1) <= d <= dt.date(2026, 11, 30) and (d.year, d.month) not in seen:
        seen.add((d.year, d.month)); days.append(d)
out = os.path.join(HERE, "data", "alpaca_costmap.jsonl")
have = {(r["d"], r["s"], r["t"]) for r in map(json.loads, open(out))} if os.path.exists(out) else set()
iso = lambda t: t.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def get(url):
    for k in range(6):
        time.sleep(1.2)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-reader"}), timeout=60) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 429 and k < 5:
                time.sleep(30); continue
            print("stopping:", e.code, flush=True); sys.exit(2)
        except Exception:
            if k < 5:
                time.sleep(5); continue
            raise


n = 0
with open(out, "a") as f:
    for d in days:
        for s in FUNDS:
            for hm, win in TIMES:
                if (str(d), s, hm) in have:
                    continue
                end = dt.datetime(d.year, d.month, d.day, int(hm[:2]), int(hm[3:]), tzinfo=ET); start = end - dt.timedelta(minutes=win)
                q = {"symbols": s, "start": iso(start), "end": iso(end), "limit": 1, "sort": "desc", "feed": "sip"}
                r = (get("https://data.alpaca.markets/v2/stocks/quotes?" + urllib.parse.urlencode(q)).get("quotes") or {}).get(s, [])
                f.write(json.dumps({"d": str(d), "s": s, "t": hm, "bp": r[0]["bp"] if r else None, "ap": r[0]["ap"] if r else None}) + "\n"); n += 1
        f.flush(); print(d, n, flush=True)
print("done", len(days), "days", n, flush=True)
