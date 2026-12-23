"""Forward paper record for the SPY bull put spread at real quotes (PUTSPREAD.md). `run` enters or settles; `read` reports."""
import datetime as dt, json, math, os, sys, time, urllib.parse, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "PUTSPREAD.jsonl")
DATA = "https://data.alpaca.markets"; FIRST_MONTH = (2027, 1)


def get(path, q):
    time.sleep(0.4)
    url = DATA + path + "?" + urllib.parse.urlencode(q)
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-reader"}), timeout=60) as r:   # keys added by the proxy
        return json.load(r)


def spy_bars(start):
    d = get("/v2/stocks/SPY/bars", {"timeframe": "1Day", "start": start, "adjustment": "raw", "feed": "sip", "limit": 10000})
    return [(b["t"][:10], b["c"]) for b in d.get("bars") or []]


def rows():
    return [json.loads(l) for l in open(OUT)] if os.path.exists(OUT) else []


def write(r):
    r["logged_ts"] = dt.datetime.now(dt.timezone.utc).isoformat()
    with open(OUT, "a") as f:
        f.write(json.dumps(r) + "\n")
    print(r["kind"], {k: r[k] for k in r if k not in ("logged_ts",)})


def parse(sym):   # SPY270115P00600000
    return dt.date(2000 + int(sym[3:5]), int(sym[5:7]), int(sym[7:9])), int(sym[-8:]) / 1000


def run():
    today = dt.datetime.now(dt.timezone.utc).date(); R = rows()
    bars = spy_bars(str(today - dt.timedelta(days=60)))
    if not bars:
        print("no SPY bars; nothing logged"); return
    closes = dict(bars)
    # settle open positions whose expiry has a close
    settled = {r["entry_id"] for r in R if r["kind"] == "settle"}
    for r in R:
        if r["kind"] == "entry" and r["entry_id"] not in settled and r["expiry"] in closes:
            ST = closes[r["expiry"]]; pnl = r["credit"] - max(r["k_short"] - ST, 0) + max(r["k_long"] - ST, 0)
            write({"kind": "settle", "entry_id": r["entry_id"], "spy_close": ST, "pnl": pnl, "settle_basis": "model price: intrinsic value at the SPY close on expiry; no assignment or broker closeout", "ret_on_max_loss": pnl / (r["k_short"] - r["k_long"] - r["credit"])})
    month = (today.year, today.month)
    if month < FIRST_MONTH or any(r["kind"] in ("entry", "skip") and r["month"] == f"{month[0]}-{month[1]:02d}" for r in R):
        return
    first_td = min((d for d in closes if d >= f"{month[0]}-{month[1]:02d}-01"), default=None)
    if first_td is None:
        return            # no trading day of this month has closed yet
    S_date, S = bars[-1]
    lo, hi = today + dt.timedelta(days=21), today + dt.timedelta(days=45)
    snaps, tok = {}, None
    while True:
        q = {"feed": "indicative", "type": "put", "expiration_date_gte": str(lo), "expiration_date_lte": str(hi),
             "strike_price_gte": round(S * 0.85), "strike_price_lte": round(S * 1.0), "limit": 1000}
        if tok:
            q["page_token"] = tok
        d = get(f"/v1beta1/options/snapshots/SPY", q); snaps.update(d.get("snapshots") or {}); tok = d.get("next_page_token")
        if not tok:
            break
    mid = f"{month[0]}-{month[1]:02d}"
    if not snaps:
        write({"kind": "skip", "month": mid, "reason": "no option snapshots"}); return
    exps = sorted({parse(s)[0] for s in snaps}, key=lambda e: abs((e - today).days - 30)); e = exps[0]
    ch = {parse(s)[1]: v.get("latestQuote") or {} for s, v in snaps.items() if parse(s)[0] == e}
    ks = min(ch, key=lambda k: abs(k - 0.95 * S)); kl = min(ch, key=lambda k: abs(k - 0.90 * S))
    bid, ask = ch[ks].get("bp"), ch[kl].get("ap")
    if not bid or not ask or ks <= kl:
        write({"kind": "skip", "month": mid, "reason": "missing quote or strikes", "k_short": ks, "k_long": kl, "bid": bid, "ask": ask}); return
    credit = bid - ask
    if credit <= 0 or credit >= ks - kl:
        write({"kind": "skip", "month": mid, "reason": "credit out of range", "credit": credit}); return
    write({"kind": "entry", "entry_id": mid, "month": mid, "spy_close_date": S_date, "spy_close": S, "expiry": str(e), "k_short": ks, "k_long": kl,
           "bid_short": bid, "ask_long": ask, "credit": credit, "quote_ts_short": ch[ks].get("t"), "quote_ts_long": ch[kl].get("t"), "feed": "indicative"})


def read():
    s = [r["ret_on_max_loss"] for r in rows() if r["kind"] == "settle"]
    n = len(s); print(f"settled {n} of 24")
    if n >= 2:
        m = sum(s) / n; sd = math.sqrt(sum((x - m) ** 2 for x in s) / (n - 1)); t = m / (sd / math.sqrt(n))
        print(f"mean {m*100:+.2f}% of max loss, t {t:+.2f}" + ("" if n < 24 else f": {'PASS' if m > 0 and t >= 2 else 'FAIL'}"))


if __name__ == "__main__":
    {"run": run, "read": read}[sys.argv[1] if len(sys.argv) > 1 else "run"]()
