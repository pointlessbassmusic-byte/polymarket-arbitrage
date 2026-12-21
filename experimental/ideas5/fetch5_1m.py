"""One-minute bars, regular session, from Alpaca market data (read-only; keys injected by the proxy for
data.alpaca.markets; no trading endpoint). Output is git-ignored. Resumable per symbol by month file."""
import datetime as dt, gzip, json, os, sys, urllib.parse
from zoneinfo import ZoneInfo
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(HERE), "ideas3"))
from fetch3 import alpaca_get
ET = ZoneInfo("America/New_York"); UTC = dt.timezone.utc
for s in sys.argv[1:]:
    tok, n, calls = None, 0, 0
    with gzip.open(os.path.join(HERE, "data", f"alpaca_1m_{s}.jsonl.gz"), "wt") as f:
        while True:
            q = {"symbols": s, "timeframe": "1Min", "start": "2016-01-04", "end": "2026-12-01", "adjustment": "all", "feed": "sip", "limit": 10000}
            if tok:
                q["page_token"] = tok
            d = json.loads(alpaca_get("https://data.alpaca.markets/v2/stocks/bars?" + urllib.parse.urlencode(q))); calls += 1
            for b in (d.get("bars") or {}).get(s, []):
                t = dt.datetime.strptime(b["t"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC).astimezone(ET)
                k = t.strftime("%H:%M")
                if "09:30" <= k <= "15:59":
                    f.write(json.dumps([t.strftime("%Y-%m-%d"), k, b["o"], b["h"], b["l"], b["c"]]) + "\n"); n += 1
            tok = d.get("next_page_token")
            if not tok:
                break
    print(s, n, "bars", calls, "calls", flush=True)
