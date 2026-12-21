"""Program 4 fetcher: 30-minute bars, all hours, from Alpaca market data (read-only; keys injected by the proxy).
Usage: fetch4.py <SYM,SYM,...> <start> <end>. One file per symbol in data/ (git-ignored). Skips symbols already on disk; resumes a partial file."""
import gzip, json, os, sys, urllib.parse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(HERE), "ideas3"))
from fetch3 import alpaca_get   # waits out our own 429; stops on anything else
OUT = os.path.join(HERE, "data")
for sym in sys.argv[1].split(","):
    path = os.path.join(OUT, f"alpaca_30m_{sym}.jsonl.gz")
    if os.path.exists(path):
        print(sym, "on disk", flush=True); continue
    tok, n, start, last = None, 0, sys.argv[2], ""
    if os.path.exists(path + ".part"):                      # resume an interrupted download from its last whole bar
        good = []
        try:
            for l in gzip.open(path + ".part", "rt"):
                good.append(json.loads(l)["t"])
        except Exception:
            pass
        with gzip.open(path + ".part", "rt") as f, gzip.open(path + ".tmp", "wt") as g:
            for i, l in enumerate(f):
                if i >= len(good):
                    break
                g.write(l)
        os.replace(path + ".tmp", path + ".part")
        if good:
            last = good[-1]; start = last; n = len(good)
    with gzip.open(path + ".part", "at") as f:
        while True:
            q = {"symbols": sym, "timeframe": "30Min", "start": start, "end": sys.argv[3], "adjustment": "all", "feed": "sip", "limit": 10000}
            if tok:
                q["page_token"] = tok
            d = json.loads(alpaca_get("https://data.alpaca.markets/v2/stocks/bars?" + urllib.parse.urlencode(q)))
            for b in (d.get("bars") or {}).get(sym, []):
                if b["t"] > last:
                    f.write(json.dumps({"t": b["t"], "o": b["o"], "c": b["c"], "v": b["v"]}) + "\n"); n += 1
            f.flush()
            tok = d.get("next_page_token")
            if not tok:
                break
    os.rename(path + ".part", path); print(sym, n, "bars", flush=True)
