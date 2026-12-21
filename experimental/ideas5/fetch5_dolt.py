"""Program 5 batch 2 fetcher: DIA/XBI/KRE (batch02.md amendment A1) put quotes from DoltHub (public, keyless, CC BY-SA 4.0, post-no-preference).
One point query per snapshot date (split per fund if the 1000-row cap is hit); polite pause; a refusal (403/429) stops
the run. Output is committed with attribution: 'post-no-preference via DoltHub', same licence."""
import datetime as dt, gzip, json, os, sys, time, urllib.parse, urllib.request, urllib.error
HERE = os.path.dirname(os.path.abspath(__file__)); EXP = os.path.dirname(HERE); ROOT = os.path.dirname(EXP)
SYMS = ["DIA", "XBI", "KRE"]
OUT = os.path.join(HERE, "data", "dolt_puts_dia_xbi_kre.jsonl.gz")
want = sorted({json.loads(l)["date"] for l in gzip.open(os.path.join(EXP, "ideas4", "data", "dolt_sector_puts.jsonl.gz"), "rt")})


def run(d, syms):
    d0 = dt.date.fromisoformat(d)
    q = ("SELECT act_symbol, expiration, strike, bid, ask, delta FROM option_chain WHERE date='%s' AND act_symbol IN (%s) "
         "AND call_put='Put' AND expiration >= '%s' AND expiration <= '%s' AND delta <= -0.03 AND delta >= -0.40"
         % (d, ",".join("'%s'" % s for s in syms), d0 + dt.timedelta(18), d0 + dt.timedelta(49)))
    time.sleep(1.5)
    try:
        r = json.loads(urllib.request.urlopen(urllib.request.Request("https://www.dolthub.com/api/v1alpha1/post-no-preference/options/master?q=" + urllib.parse.quote(q), headers={"User-Agent": "research-reader"}), timeout=90).read())
    except urllib.error.HTTPError as e:
        print("stopping:", e.code, d, flush=True); sys.exit(2)
    return r.get("query_execution_status"), r.get("rows") or []


have = {json.loads(l)["date"] for l in gzip.open(OUT, "rt")} if os.path.exists(OUT) else set()
only = sys.argv[1:] or None
with gzip.open(OUT, "at") as f:
    for d in want:
        if d in have or (only and d not in only):
            continue
        st, rows = run(d, SYMS)
        if st == "RowLimit":
            rows = []
            for s in SYMS:
                st2, r2 = run(d, [s]); rows += r2
                if st2 == "RowLimit":
                    st = "RowLimit-" + s
            if st == "RowLimit":
                st = "Success-split"
        elif st != "Success":
            print("skip", d, st, flush=True); continue
        f.write(json.dumps({"date": d, "status": st, "rows": [[x["act_symbol"], x["expiration"], float(x["strike"]), float(x["bid"]), float(x["ask"]), float(x["delta"])] for x in rows]}) + "\n"); f.flush()
        print(d, st, len(rows), flush=True)
print("done", len(want), "dates")
