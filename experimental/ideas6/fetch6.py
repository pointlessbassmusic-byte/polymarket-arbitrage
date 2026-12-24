"""Program 6 fetch: daily bars and sample quotes from data.alpaca.markets (read-only; the proxy adds the keys). Modes: bars | quotes"""
import datetime as dt, gzip, json, os, sys, time, urllib.parse, urllib.request, urllib.error
from zoneinfo import ZoneInfo
from funds import CEF, ETF
HERE = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(HERE, "data"); ET = ZoneInfo("America/New_York")
SYMS = sorted({s for v in CEF.values() for s in v} | set(ETF.values()))


def get(path, q):
    for k in range(8):
        time.sleep(1.25)
        try:
            with urllib.request.urlopen(urllib.request.Request("https://data.alpaca.markets" + path + "?" + urllib.parse.urlencode(q), headers={"User-Agent": "research-reader"}), timeout=60) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(30); continue
            print("stopping:", e.code, e.read()[:200], flush=True); sys.exit(2)
        except Exception:
            time.sleep(5)
    sys.exit("network")


def bars(syms=SYMS, name="alpaca_cef_daily.jsonl.gz", adj="all"):
    n = 0; got = set(); path = os.path.join(D, name)
    with gzip.open(path + ".tmp", "wt") as f:
        for i in range(0, len(syms), 40):
            tok = None
            while True:
                q = {"symbols": ",".join(syms[i:i + 40]), "timeframe": "1Day", "start": "2015-12-01", "end": "2026-11-30", "adjustment": adj, "feed": "sip", "limit": 10000}
                if tok:
                    q["page_token"] = tok
                d = get("/v2/stocks/bars", q); n += 1
                for s, bs in (d.get("bars") or {}).items():
                    got.add(s)
                    for b in bs:
                        f.write(json.dumps([s, b["t"][:10], b["o"], b["c"], b["v"]]) + "\n")
                tok = d.get("next_page_token")
                if not tok:
                    break
    os.replace(path + ".tmp", path); print("calls", n, "symbols", len(got), "none:", sorted(set(syms) - got), flush=True)


def vwap(syms, name):
    """[symbol, day, raw vw, raw close] from raw bars."""
    path = os.path.join(D, name)
    with gzip.open(path + ".tmp", "wt") as f:
        for i in range(0, len(syms), 40):
            tok = None
            while True:
                q = {"symbols": ",".join(syms[i:i + 40]), "timeframe": "1Day", "start": "2015-12-01", "end": "2026-11-30", "adjustment": "raw", "feed": "sip", "limit": 10000}
                if tok:
                    q["page_token"] = tok
                d = get("/v2/stocks/bars", q)
                for s, bs in (d.get("bars") or {}).items():
                    for b in bs:
                        f.write(json.dumps([s, b["t"][:10], b["vw"], b["c"]]) + "\n")
                tok = d.get("next_page_token")
                if not tok:
                    break
    os.replace(path + ".tmp", path); print("vwap done", name, flush=True)


def hilo(syms, name):
    path = os.path.join(D, name)
    with gzip.open(path + ".tmp", "wt") as f:
        for i in range(0, len(syms), 40):
            tok = None
            while True:
                q = {"symbols": ",".join(syms[i:i + 40]), "timeframe": "1Day", "start": "2015-12-01", "end": "2026-11-30", "adjustment": "all", "feed": "sip", "limit": 10000}
                if tok:
                    q["page_token"] = tok
                d = get("/v2/stocks/bars", q)
                for s, bs in (d.get("bars") or {}).items():
                    for b in bs:
                        f.write(json.dumps([s, b["t"][:10], b["h"], b["l"], b["c"]]) + "\n")
                tok = d.get("next_page_token")
                if not tok:
                    break
    os.replace(path + ".tmp", path); print("hilo done", name, flush=True)


def quotes(syms=SYMS, name="alpaca_cef_quotes.jsonl"):
    path = os.path.join(D, name); have = {(r[0], r[1]) for r in map(json.loads, open(path))} if os.path.exists(path) else set(); n = 0
    with open(path, "a") as f:
        for y in (2023, 2024, 2025, 2026):
            for m in (2, 8):
                d = [dt.date(y, m, k) for k in range(1, 29) if dt.date(y, m, k).weekday() == 2][2]
                t = dt.datetime(d.year, d.month, d.day, 15, 50, tzinfo=ET).astimezone(dt.timezone.utc)
                for s in syms:
                    if (s, str(d)) in have:
                        continue
                    r = get(f"/v2/stocks/{s}/quotes", {"start": (t - dt.timedelta(minutes=30)).strftime("%Y-%m-%dT%H:%M:%SZ"), "end": t.strftime("%Y-%m-%dT%H:%M:%SZ"), "limit": 1, "sort": "desc", "feed": "sip"})
                    q = (r.get("quotes") or [None])[0]; f.write(json.dumps([s, str(d), q and q["bp"], q and q["ap"]]) + "\n"); n += 1
                f.flush(); print(d, n, flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    if sys.argv[1] == "batch5":
        from funds_fresh import SYMS as FS
        hilo(SYMS, "alpaca_cef_hilo.jsonl.gz"); hilo(FS, "alpaca_fresh_hilo.jsonl.gz")
    elif sys.argv[1] == "batch4":
        from funds_fresh import SYMS as FS
        bars(FS, "alpaca_fresh_daily.jsonl.gz"); vwap(SYMS, "alpaca_cef_vwap.jsonl.gz"); vwap(FS, "alpaca_fresh_vwap.jsonl.gz")
        have = sorted({json.loads(l)[0] for l in gzip.open(os.path.join(D, "alpaca_fresh_daily.jsonl.gz"), "rt")}); quotes(have, "alpaca_fresh_quotes.jsonl")
    elif len(sys.argv) > 2:
        from slow import SYMS as PS
        {"bars": lambda: bars(PS, "alpaca_slow_daily.jsonl.gz"), "quotes": lambda: quotes(PS, "alpaca_slow_quotes.jsonl")}[sys.argv[1]]()
    else:
        {"bars": bars, "quotes": quotes}[sys.argv[1]]()
