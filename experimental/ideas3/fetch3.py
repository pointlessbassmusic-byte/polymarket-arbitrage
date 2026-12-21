"""Keyless fetchers for program 3. Writes compact extracts to experimental/ideas3/data/ (gzip JSON lines).
Polite: one request at a time, a pause between requests, no retry against a refusal (HTTP 403/429 stops the run).
Modes: fiscal | finra | coinbase"""
import datetime as dt, gzip, json, os, sys, time, urllib.parse, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "data"); UA = {"User-Agent": "research-reader"}


def get(url, pause=1.0):
    time.sleep(pause)
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.read()
    except urllib.error.HTTPError as e:
        if e.code in (403, 429):
            print("refused", e.code, url[:90], "- stopping (refusal honoured)", flush=True); sys.exit(2)
        if e.code == 404:
            return None
        raise


def fiscal():
    base = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/"
    for name, path, flt, fields in (
            ("bills", "od/auctions_query", "security_type:eq:Bill", "auction_date,issue_date,maturity_date,security_term,offering_amt,total_accepted,bid_to_cover_ratio,high_investment_rate"),
            ("tga", "dts/operating_cash_balance", None, "record_date,account_type,close_today_bal,open_today_bal")):
        rows, page = [], 1
        while True:
            q = {"sort": "-" + fields.split(",")[0], "page[size]": "10000", "page[number]": str(page), "fields": fields}
            if flt:
                q["filter"] = flt
            d = json.loads(get(base + path + "?" + urllib.parse.urlencode(q, safe=":,[]"), 0.5))
            rows += d["data"]
            if page >= d["meta"]["total-pages"]:
                break
            page += 1
        with gzip.open(os.path.join(OUT, f"fiscal_{name}.jsonl.gz"), "wt") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
        print(name, len(rows), flush=True)


FINRA_SYMS = {"XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY", "TLT", "IEF", "GLD", "SLV", "IWM", "QQQ", "EFA", "SPY"}


def finra(start, end):
    path = os.path.join(OUT, "finra_shortvol.jsonl.gz"); have = set()
    if os.path.exists(path):
        have = {json.loads(l)["date"] for l in gzip.open(path, "rt")}
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "web2"))
    from recency import load
    days = [x[0] for x in load("SPY") if dt.date.fromisoformat(start) <= x[0] <= dt.date.fromisoformat(end)]   # trading days only:
    n = 0                                                    # a missing holiday file answers 403, which must not be mistaken for a refusal
    with gzip.open(path, "at") as f:
        for d in days:
            if str(d) not in have:
                raw = get(f"https://cdn.finra.org/equity/regsho/daily/CNMSshvol{d:%Y%m%d}.txt", 0.6)
                if raw:
                    for line in raw.decode("latin-1").splitlines()[1:]:
                        p = line.split("|")
                        if len(p) >= 5 and p[1] in FINRA_SYMS:
                            f.write(json.dumps({"date": str(d), "sym": p[1], "short": float(p[2]), "total": float(p[4])}) + "\n")
                    n += 1
                    if n % 50 == 0:
                        print("finra", d, n, flush=True)
    print("finra done", n, flush=True)


def coinbase(product, start, end):
    path = os.path.join(OUT, f"coinbase_{product}_1h.jsonl.gz"); have = set()
    if os.path.exists(path):
        have = {json.loads(l)["t"] for l in gzip.open(path, "rt")}
    t = int(dt.datetime.fromisoformat(start + "T00:00:00+00:00").timestamp()); te = int(dt.datetime.fromisoformat(end + "T00:00:00+00:00").timestamp())
    with gzip.open(path, "at") as f:
        while t < te:
            t2 = min(t + 300 * 3600, te)
            url = (f"https://api.exchange.coinbase.com/products/{product}/candles?granularity=3600&start="
                   f"{dt.datetime.fromtimestamp(t, dt.timezone.utc):%Y-%m-%dT%H:%M:%SZ}&end={dt.datetime.fromtimestamp(t2, dt.timezone.utc):%Y-%m-%dT%H:%M:%SZ}")
            for c in json.loads(get(url, 0.5) or b"[]"):
                if c[0] not in have:      # [time, low, high, open, close, volume]; time = bar START (Coinbase convention)
                    f.write(json.dumps({"t": c[0], "o": c[3], "c": c[4], "v": c[5]}) + "\n"); have.add(c[0])
            t = t2
    print("coinbase", product, len(have), flush=True)


def withheld():
    base = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v1/accounting/dts/"
    out = []
    for path, flt, dcol, vcol in (("federal_tax_deposits", "tax_deposit_type:eq:Withheld Income and Employment Taxes", "record_date", "tax_deposit_today_amt"),
                                  ("deposits_withdrawals_operating_cash", "transaction_catg:eq:Taxes - Withheld Individual/FICA", "record_date", "transaction_today_amt")):
        page = 1
        while True:
            q = {"filter": flt, "fields": f"{dcol},{vcol},src_line_nbr", "page[size]": "10000", "page[number]": str(page), "sort": dcol}
            d = json.loads(get(base + path + "?" + urllib.parse.urlencode(q, safe=":,[]"), 0.5))
            out += [{"src": path, "date": r[dcol], "amt": r[vcol], "line": r["src_line_nbr"]} for r in d["data"]]
            if page >= d["meta"]["total-pages"]:
                break
            page += 1
    with gzip.open(os.path.join(OUT, "fiscal_withheld.jsonl.gz"), "wt") as f:
        for r in out:
            f.write(json.dumps(r) + "\n")
    print("withheld", len(out), flush=True)


def alpaca_get(url, tries=3):
    """Our own account's rate limit (HTTP 429): wait out the window, then go on; three in a row stops the run."""
    for k in range(tries):
        time.sleep(1.2)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 429 and k < tries - 1:
                wait = int(e.headers.get("Retry-After") or 0) or 65
                print("rate limit, waiting", wait, "s", flush=True); time.sleep(wait); continue
            print("stopping:", e.code, url[:80], flush=True); sys.exit(2)


def alpaca(symbols, start, end, name):
    """Daily bars from Alpaca market data (paper keys injected by the proxy for data.alpaca.markets; read-only)."""
    path = os.path.join(OUT, f"alpaca_{name}.jsonl.gz"); n = 0
    with gzip.open(path, "wt") as f:
        for i in range(0, len(symbols), 50):
            chunk = symbols[i:i + 50]; tok = None
            while True:
                q = {"symbols": ",".join(chunk), "timeframe": "1Day", "start": start, "end": end, "adjustment": "all", "feed": "sip", "limit": 10000}
                if tok:
                    q["page_token"] = tok
                d = json.loads(alpaca_get("https://data.alpaca.markets/v2/stocks/bars?" + urllib.parse.urlencode(q)))
                for sym, bars in (d.get("bars") or {}).items():
                    for b in bars:
                        f.write(json.dumps({"s": sym, "d": b["t"][:10], "o": b["o"], "c": b["c"]}) + "\n"); n += 1
                tok = d.get("next_page_token")
                if not tok:
                    break
            print("alpaca", i + len(chunk), "symbols", n, "bars", flush=True)


if __name__ == "__main__":
    m = sys.argv[1]
    if m == "fiscal":
        fiscal()
    elif m == "finra":
        finra(sys.argv[2], sys.argv[3])
    elif m == "withheld":
        withheld()
    elif m == "alpaca":
        alpaca(sys.argv[2].split(","), sys.argv[3], sys.argv[4], sys.argv[5])
    elif m == "coinbase":
        coinbase(sys.argv[2], sys.argv[3], sys.argv[4])
