"""Program 7: daily bars for names not already fetched in program 6 (read-only market data; at most 50 calls a minute). Resumable."""
import gzip, json, os, sys
MY = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(MY, "data"); sys.path.insert(0, os.path.join(os.path.dirname(MY), "ideas6"))
from fetch6 import get
from batch08 import NEED
want = [s for s in json.load(open(os.path.join(D, "names.json"))) if s not in set(NEED)]
path = os.path.join(D, "alpaca_analyst_daily.jsonl.gz"); part = path + ".tmp"; mark = part + ".done"; done = int(open(mark).read()) if os.path.exists(mark) else 0; n = 0
print("names to fetch", len(want), "from", done, flush=True)
for i in range(done, len(want), 40):
    tok = None; buf = []
    while True:
        q = {"symbols": ",".join(want[i:i + 40]), "timeframe": "1Day", "start": "2017-06-01", "end": "2026-11-30", "adjustment": "all", "feed": "sip", "limit": 10000}
        if tok:
            q["page_token"] = tok
        d = get("/v2/stocks/bars", q); n += 1
        buf += [json.dumps([s, b["t"][:10], b["c"], b["v"]]) + "\n" for s, bs in (d.get("bars") or {}).items() for b in bs]; tok = d.get("next_page_token")
        if not tok:
            break
    with gzip.open(part, "at") as f:
        f.writelines(buf)
    open(mark, "w").write(str(i + 40)); print(i + 40, "calls", n, flush=True)
os.replace(part, path); os.remove(mark); print("done", flush=True)
