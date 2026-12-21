"""30-minute bars with high and low, regular session, from Alpaca market data (read-only; keys injected by the proxy
for data.alpaca.markets; no trading endpoint). Output is git-ignored."""
import gzip, json, os, sys, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(HERE), "ideas3"))
from fetch3 import alpaca_get
for s in sys.argv[1:]:
    tok, n, calls = None, 0, 0
    with gzip.open(os.path.join(HERE, "data", f"alpaca_30mhl_{s}.jsonl.gz"), "wt") as f:
        while True:
            q = {"symbols": s, "timeframe": "30Min", "start": "2016-01-04", "end": "2026-12-01", "adjustment": "all", "feed": "sip", "limit": 10000}
            if tok:
                q["page_token"] = tok
            d = json.loads(alpaca_get("https://data.alpaca.markets/v2/stocks/bars?" + urllib.parse.urlencode(q))); calls += 1
            for b in (d.get("bars") or {}).get(s, []):
                if "13:30" <= b["t"][11:16] <= "20:30":      # UTC window covering 09:30-16:00 New York in both DST states
                    f.write(json.dumps({k: b[k] for k in "tohlcv"}) + "\n"); n += 1
            tok = d.get("next_page_token")
            if not tok:
                break
    print(s, n, "bars", calls, "calls", flush=True)
