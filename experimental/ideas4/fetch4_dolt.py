"""Program 4 batch 4 fetcher: sector-SPDR put quotes from DoltHub (public, keyless, CC BY-SA 4.0, post-no-preference).
One point query per snapshot date; polite pause; a refusal (403/429) stops the run. Output is committed (licence allows
redistribution with attribution: 'post-no-preference via DoltHub', same licence)."""
import datetime as dt, gzip, json, os, sys, time, urllib.parse, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
SYMS = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]
OUT = os.path.join(HERE, "data", "dolt_sector_puts.jsonl.gz")
snap = {}
for l in gzip.open(os.path.join(ROOT, "mandel/archive/data/dolt-chain-SPY.jsonl.gz"), "rt"):
    v = json.loads(l)["value"]
    if v.get("bid") is not None and v.get("ask") is not None and not v.get("stale"):
        snap[dt.date.fromisoformat(v["quote_date"])] = v["snapshot_date"]
by = {}
for q in sorted(snap):
    by.setdefault((q.year, q.month), []).append(q)
want = sorted({snap[qs[0]] for qs in by.values()} | {snap[min(qs, key=lambda d: abs(d.day - 15))] for qs in by.values()})
have = set()
if os.path.exists(OUT):
    have = {json.loads(l)["date"] for l in gzip.open(OUT, "rt")}
with gzip.open(OUT, "at") as f:
    for d in want:
        if d in have:
            continue
        d0 = dt.date.fromisoformat(d)
        q = ("SELECT date, act_symbol, expiration, strike, bid, ask, delta FROM option_chain WHERE date='%s' AND act_symbol IN (%s) "
             "AND call_put='Put' AND expiration >= '%s' AND expiration <= '%s'" % (d, ",".join("'%s'" % s for s in SYMS), d0 + dt.timedelta(18), d0 + dt.timedelta(49)))
        time.sleep(1.5)
        try:
            r = json.loads(urllib.request.urlopen(urllib.request.Request("https://www.dolthub.com/api/v1alpha1/post-no-preference/options/master?q=" + urllib.parse.quote(q), headers={"User-Agent": "research-reader"}), timeout=90).read())
        except urllib.error.HTTPError as e:
            print("stopping:", e.code, d, flush=True); sys.exit(2)
        st = r.get("query_execution_status"); rows = r.get("rows") or []
        if st not in ("Success", "RowLimit"):
            print("skip", d, st, flush=True); continue
        f.write(json.dumps({"date": d, "status": st, "rows": [[x["act_symbol"], x["expiration"], float(x["strike"]), float(x["bid"]), float(x["ask"]), float(x["delta"])] for x in rows]}) + "\n"); f.flush()
        print(d, st, len(rows), flush=True)
print("done", len(want), "dates")
