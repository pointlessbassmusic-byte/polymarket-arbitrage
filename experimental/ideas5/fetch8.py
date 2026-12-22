"""Program 5 batch 8 fetchers (batch08.md). Modes: cal | bars | opts. DoltHub is public and keyless (a 403/429 stops the
run; a 5xx is waited out once). Alpaca is read-only market data (keys injected by the proxy; no trading endpoint)."""
import bisect, datetime as dt, gzip, json, os, sys, time, urllib.parse, urllib.request, urllib.error
HERE = os.path.dirname(os.path.abspath(__file__)); EXP = os.path.dirname(HERE); ROOT = os.path.dirname(EXP)
sys.path.insert(0, os.path.join(EXP, "ideas3"))
D = os.path.join(HERE, "data")
DOW = ["MMM", "AXP", "AAPL", "BA", "CAT", "CVX", "CSCO", "KO", "DIS", "XOM", "GS", "HD", "IBM", "INTC", "JNJ", "JPM", "MCD", "MRK", "MSFT", "NKE", "PFE", "PG", "TRV", "UNH", "VZ", "V", "WMT", "WBA"]
CAL = os.path.join(D, "dolt_earnings_dow28.jsonl"); OPT = os.path.join(D, "dolt_earnings_straddles.jsonl.gz")


def dolt(db, q):
    for k in range(3):
        time.sleep(1.5)
        try:
            r = json.loads(urllib.request.urlopen(urllib.request.Request(f"https://www.dolthub.com/api/v1alpha1/post-no-preference/{db}/master?q=" + urllib.parse.quote(q), headers={"User-Agent": "research-reader"}), timeout=120).read())
            return r.get("query_execution_status"), r.get("rows") or []
        except urllib.error.HTTPError as e:
            if e.code in (403, 429):
                print("refused", e.code, "- stopping", flush=True); sys.exit(2)
            time.sleep(60)
        except Exception:
            time.sleep(30)
    print("giving up on a query after three server errors", flush=True); sys.exit(3)


def snapshots():
    """sorted (quote_date, snapshot_date) from Mandel's archived SPY chain."""
    s = {}
    for l in gzip.open(os.path.join(ROOT, "mandel/archive/data/dolt-chain-SPY.jsonl.gz"), "rt"):
        v = json.loads(l)["value"]; s[v["quote_date"]] = v["snapshot_date"]
    return sorted(s.items())


def events():
    ev = [json.loads(l) for l in open(CAL)]
    return sorted((r["act_symbol"], r["date"]) for r in ev if "2020-02-01" <= r["date"] <= "2026-10-31")


def plan():
    """{snapshot_date: {(symbol, kind, ref_date, quote_date)}}; kind e = earnings entry, p = placebo."""
    sn = snapshots(); qd = [a for a, _ in sn]; out = {}
    for s, d in events():
        i = bisect.bisect_left(qd, d) - 1
        if i >= 0 and (dt.date.fromisoformat(d) - dt.date.fromisoformat(qd[i])).days <= 6:
            out.setdefault(sn[i][1], set()).add((s, "e", d, qd[i]))
        j = bisect.bisect_left(qd, str(dt.date.fromisoformat(d) + dt.timedelta(40)))
        if j < len(qd) and (dt.date.fromisoformat(qd[j]) - dt.date.fromisoformat(d)).days <= 50:
            out.setdefault(sn[j][1], set()).add((s, "p", qd[j], qd[j]))
    return out


def cal():
    st, rows = dolt("earnings", "SELECT act_symbol, date, `when` FROM earnings_calendar WHERE act_symbol IN (%s) AND date <= '2026-11-30'" % ",".join("'%s'" % s for s in DOW))
    assert st == "Success" and rows, st
    with open(CAL, "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    print("calendar rows", len(rows))


def bars():
    from fetch3 import alpaca_get
    for adj in ("raw", "split", "all"):
        n = 0
        with gzip.open(os.path.join(D, f"alpaca_dow28_{adj}.jsonl.gz"), "wt") as f:
            for i in range(0, 29, 10):
                chunk = (DOW + ["SPY"])[i:i + 10]; tok = None
                while True:
                    q = {"symbols": ",".join(chunk), "timeframe": "1Day", "start": "2019-12-01", "end": "2026-12-01", "adjustment": adj, "feed": "sip", "limit": 10000}
                    if tok:
                        q["page_token"] = tok
                    d = json.loads(alpaca_get("https://data.alpaca.markets/v2/stocks/bars?" + urllib.parse.urlencode(q)))
                    for s, bs in (d.get("bars") or {}).items():
                        for b in bs:
                            f.write(json.dumps([s, b["t"][:10], b["c"]]) + "\n"); n += 1
                    tok = d.get("next_page_token")
                    if not tok:
                        break
        print(adj, n, flush=True)


def opts():
    P = plan(); good = []
    if os.path.exists(OPT):            # keep whole lines only: a stopped run leaves a truncated gzip tail
        try:
            for l in gzip.open(OPT, "rt"):
                json.loads(l); good.append(l)
        except Exception:
            pass
        with gzip.open(OPT, "wt") as f:
            f.writelines(good)
    have = {json.loads(l)["date"] for l in good}
    print("snapshot dates", len(P), "already have", len(have), flush=True)
    with gzip.open(OPT, "at") as f:
        for sd in sorted(P):
            if sd in have:
                continue
            syms = sorted({x[0] for x in P[sd]}); rows = []; d0 = dt.date.fromisoformat(sd); stt = "Success"
            for i in range(0, len(syms), 8):
                q = ("SELECT act_symbol, expiration, strike, call_put, bid, ask FROM option_chain WHERE date='%s' AND act_symbol IN (%s) AND expiration <= '%s' "
                     "AND ((delta >= 0.30 AND delta <= 0.70) OR (delta <= -0.30 AND delta >= -0.70))" % (sd, ",".join("'%s'" % s for s in syms[i:i + 8]), d0 + dt.timedelta(47)))
                st, r = dolt("options", q)
                if st not in ("Success", "RowLimit"):
                    stt = st; break
                if st == "RowLimit":
                    stt = "RowLimit"
                rows += r
            if stt not in ("Success", "RowLimit"):
                print("skip", sd, stt, flush=True); continue
            f.write(json.dumps({"date": sd, "status": stt, "need": sorted(P[sd]), "rows": [[x["act_symbol"], x["expiration"], float(x["strike"]), x["call_put"][0], float(x["bid"]), float(x["ask"])] for x in rows]}) + "\n"); f.flush()
            print(sd, stt, len(syms), len(rows), flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    {"cal": cal, "bars": bars, "opts": opts}[sys.argv[1]]()
