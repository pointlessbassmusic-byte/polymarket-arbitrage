"""Raw (unadjusted) daily closes for option settlement, from Alpaca market data (read-only; keys injected by the proxy
for data.alpaca.markets; no trading endpoint). Output is git-ignored."""
import gzip, json, os, sys, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(HERE), "ideas3"))
from fetch3 import alpaca_get
for s in sys.argv[1:]:
    tok, n = None, 0
    with gzip.open(os.path.join(HERE, "data", f"alpaca_rawclose_{s}.jsonl.gz"), "wt") as f:
        while True:
            q = {"symbols": s, "timeframe": "1Day", "start": "2019-01-01", "end": "2026-11-30", "adjustment": "raw", "feed": "sip", "limit": 10000}
            if tok:
                q["page_token"] = tok
            d = json.loads(alpaca_get("https://data.alpaca.markets/v2/stocks/bars?" + urllib.parse.urlencode(q)))
            for b in (d.get("bars") or {}).get(s, []):
                f.write(json.dumps({"d": b["t"][:10], "c": b["c"]}) + "\n"); n += 1
            tok = d.get("next_page_token")
            if not tok:
                break
    print(s, n, flush=True)
