"""Program 7 batch 3: raw month-end closes and splits (read-only market data)."""
import gzip, json, os, sys
MY = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(MY, "data"); sys.path.insert(0, os.path.join(os.path.dirname(MY), "ideas6"))
from fetch6 import get
names = json.load(open(os.path.join(D, "names.json"))); n = 0
with gzip.open(os.path.join(D, "alpaca_splits_all.jsonl.gz"), "wt") as f:
    for y in range(2016, 2027):
        tok = None
        while True:
            q = {"types": "forward_split,reverse_split", "start": f"{y}-01-01", "end": f"{y}-12-31" if y < 2026 else "2026-11-30", "limit": 1000}
            if tok:
                q["page_token"] = tok
            d = get("/v1/corporate-actions", q); n += 1
            for k in ("forward_splits", "reverse_splits"):
                for r in (d.get("corporate_actions") or {}).get(k, []):
                    if r["old_rate"] and r["new_rate"]:
                        f.write(json.dumps([r["symbol"], r["ex_date"], r["new_rate"] / r["old_rate"]]) + "\n")
            tok = d.get("next_page_token")
            if not tok:
                break
with gzip.open(os.path.join(D, "alpaca_month_raw.jsonl.gz"), "wt") as f:
    for i in range(0, len(names), 80):
        tok = None
        while True:
            q = {"symbols": ",".join(names[i:i + 80]), "timeframe": "1Month", "start": "2017-06-01", "end": "2026-11-30", "adjustment": "raw", "feed": "sip", "limit": 10000}
            if tok:
                q["page_token"] = tok
            d = get("/v2/stocks/bars", q); n += 1
            for s, bs in (d.get("bars") or {}).items():
                for b in bs:
                    f.write(json.dumps([s, b["t"][:7], b["c"]]) + "\n")
            tok = d.get("next_page_token")
            if not tok:
                break
print("done", n, "calls")
