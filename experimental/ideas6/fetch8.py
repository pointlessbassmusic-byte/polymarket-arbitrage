"""Program 6 batch 8 fetch (read-only market data; the proxy adds the keys; at most 50 calls a minute). Modes: events | funds | bars"""
import gzip, json, os, sys, time, urllib.parse, urllib.request
from fetch6 import get, D


def events():
    for typ, key, name in (("forward_split", "forward_splits", "alpaca_splits.jsonl.gz"), ("cash_dividend", "cash_dividends", "alpaca_dividends.jsonl.gz")):
        n = c = 0
        with gzip.open(os.path.join(D, name) + ".tmp", "wt") as f:
            for y in range(2016, 2027):
                for a, b in (("01-01", "06-30"), ("07-01", "12-31" if y < 2026 else "11-30")):
                    tok = None
                    while True:
                        q = {"types": typ, "start": f"{y}-{a}", "end": f"{y}-{b}", "limit": 1000}
                        if tok:
                            q["page_token"] = tok
                        d = get("/v1/corporate-actions", q); n += 1
                        for r in (d.get("corporate_actions") or {}).get(key, []):
                            c += 1; f.write(json.dumps([r["symbol"], r["ex_date"], r.get("rate"), r.get("special"), r.get("foreign")] if typ == "cash_dividend" else [r["symbol"], r["ex_date"], r["new_rate"], r["old_rate"]]) + "\n")
                        tok = d.get("next_page_token")
                        if not tok:
                            break
                print(typ, y, "calls", n, "rows", c, flush=True)
        os.replace(os.path.join(D, name) + ".tmp", os.path.join(D, name))


def funds():
    out = {}; last = ""
    while True:
        q = f"SELECT act_symbol, is_etf FROM symbol WHERE act_symbol > '{last}' ORDER BY act_symbol LIMIT 1000"; time.sleep(2)
        d = json.loads(urllib.request.urlopen("https://www.dolthub.com/api/v1alpha1/post-no-preference/stocks/master?" + urllib.parse.urlencode({"q": q}), timeout=90).read())
        r = d.get("rows") or []; print(d.get("query_execution_status"), len(r), flush=True)
        for x in r:
            out[x["act_symbol"]] = x["is_etf"]
        if len(r) < 1000:
            break
        last = r[-1]["act_symbol"]
    json.dump(out, open(os.path.join(D, "dolt_is_etf.json"), "w")); print("symbols", len(out), "funds", sum(str(v) in ("1", "true", "True") for v in out.values()))


def bars():
    from batch08 import NEED
    path = os.path.join(D, "alpaca_events_daily.jsonl.gz"); part = path + ".tmp"; mark = part + ".done"; done = int(open(mark).read()) if os.path.exists(mark) else 0; n = 0
    for i in range(done, len(NEED), 40):
        tok = None; buf = []
        while True:
            q = {"symbols": ",".join(NEED[i:i + 40]), "timeframe": "1Day", "start": "2015-12-01", "end": "2026-11-30", "adjustment": "all", "feed": "sip", "limit": 10000}
            if tok:
                q["page_token"] = tok
            d = get("/v2/stocks/bars", q); n += 1
            buf += [json.dumps([s, b["t"][:10], b["c"], b["v"]]) + "\n" for s, bs in (d.get("bars") or {}).items() for b in bs]; tok = d.get("next_page_token")
            if not tok:
                break
        with gzip.open(part, "at") as f:                       # one whole gzip member per block of 40 names, so a stop loses nothing
            f.writelines(buf)
        open(mark, "w").write(str(i + 40)); print(i + 40, "of", len(NEED), "calls", n, flush=True)
    os.replace(part, path); os.remove(mark); print("done", flush=True)
    from batch08 import spec
    from fetch6 import vwap
    vwap(sorted({x[1] for x in spec}), "alpaca_special_raw.jsonl.gz")


if __name__ == "__main__":
    {"events": events, "funds": funds, "bars": bars}[sys.argv[1]]()
