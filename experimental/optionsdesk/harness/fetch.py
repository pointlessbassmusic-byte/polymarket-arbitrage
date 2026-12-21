"""Pull what OD-001..OD-003 need into data/ (gitignored). DoltHub: keyless public SQL API, one call at a time, 1.5 s apart.
Alpaca: one call for SPY daily bars; the cloud proxy supplies the credentials, the headers here are placeholders.
A refusal (403, 429) stops the run: no retry."""
import gzip, json, os, sys, time, urllib.parse, urllib.request
from datetime import date, timedelta

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(HERE, "data")
os.makedirs(DATA, exist_ok=True)
UNIVERSE = ("AAPL MSFT NVDA AMZN GOOGL META TSLA AMD NFLX AVGO JPM BAC XOM WMT DIS INTC BA CRM ORCL COST HD UNH V MA PYPL "
            "MU QCOM CSCO C GS").split()
CALLS = {"dolt": 0, "alpaca": 0}


def _get(url, headers=None):
    req = urllib.request.Request(url, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=90) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        if e.code in (403, 429):
            sys.exit(f"refused ({e.code}) by {urllib.parse.urlparse(url).netloc}: stopping, no retry")
        raise


def dolt(db, sql):
    CALLS["dolt"] += 1
    time.sleep(1.5)
    d = _get(f"https://www.dolthub.com/api/v1alpha1/post-no-preference/{db}/master?q=" + urllib.parse.quote(sql))
    return d.get("query_execution_status"), d.get("rows") or []


def spy_bars():
    p = os.path.join(DATA, "spy_bars.json")
    if not os.path.exists(p):
        CALLS["alpaca"] += 1
        d = _get("https://data.alpaca.markets/v2/stocks/bars?symbols=SPY&timeframe=1Day&start=2024-12-01&end=2026-12-18"
                 "&feed=sip&adjustment=raw&limit=10000", {"APCA-API-KEY-ID": "placeholder", "APCA-API-SECRET-KEY": "placeholder"})
        assert not d.get("next_page_token")
        json.dump(d["bars"]["SPY"], open(p, "w"))
    return json.load(open(p))


def earnings():
    p = os.path.join(DATA, "earnings.json")
    if not os.path.exists(p):
        syms = ",".join(f"'{s}'" for s in UNIVERSE)
        st, rows = dolt("earnings", f"SELECT act_symbol, date, `when` FROM earnings_calendar WHERE act_symbol IN ({syms}) "
                                    f"AND date >= '2025-01-06' AND date <= '2026-12-11' ORDER BY date")
        assert st == "Success", st
        json.dump(rows, open(p, "w"))
    return json.load(open(p))


def events(sessions, cal):
    """(symbol, D, when, P, E, X) or a reason. ``sessions``: sorted list of ISO session dates."""
    ix = {d: i for i, d in enumerate(sessions)}
    out, skipped = [], []
    for r in cal:
        s, D, w = r["act_symbol"], r["date"][:10], r.get("when")
        if w not in ("After market close", "Before market open"):
            skipped.append((s, D, f"flag {w!r}")); continue
        if D not in ix:
            skipped.append((s, D, "date is not a session")); continue
        e = ix[D] if w == "After market close" else ix[D] - 1
        if e - 5 < 0 or e + 1 >= len(sessions):
            skipped.append((s, D, "outside the session calendar")); continue
        out.append(dict(sym=s, D=D, when=w, P=sessions[e - 5], E=sessions[e], X=sessions[e + 1]))
    return out, skipped


def _one_date(d, syms, cdir):
    p = os.path.join(cdir, d + ".json")
    have = json.load(open(p)) if os.path.exists(p) else {}
    need = sorted(set(syms) - set(have))
    g = 8 if d < "2025-10-01" else 4
    todo = [need[i:i + g] for i in range(0, len(need), g)]
    while todo:
        grp = todo.pop()
        st, rows = dolt("options", "SELECT act_symbol, expiration, strike, call_put, bid, ask, delta FROM option_chain "
                                   f"WHERE date = '{d}' AND act_symbol IN ({','.join(repr(s) for s in grp)})")
        if st == "RowLimit" and len(grp) > 1:
            todo += [grp[:len(grp) // 2], grp[len(grp) // 2:]]; continue
        if st not in ("Success", "RowLimit"):
            print("  ", d, grp, st, flush=True); continue          # not cached: a later run asks again
        for s in grp:
            have[s] = [[r["expiration"][:10], float(r["strike"]), r["call_put"][0], float(r["bid"]), float(r["ask"]),
                        float(r["delta"])] for r in rows if r["act_symbol"] == s]
            if st == "RowLimit":
                have[s + ":truncated"] = True
        json.dump(have, open(p, "w"))
    return d


def chains(pairs, workers=4):
    """pairs: set of (symbol, date). Cached as data/chain/<date>.json: {symbol: [rows]}; an empty list is a recorded miss.
    Each DoltHub query takes about 50 s whatever its size (measured 2026-12-21), so four run side by side."""
    from concurrent.futures import ThreadPoolExecutor
    cdir = os.path.join(DATA, "chain"); os.makedirs(cdir, exist_ok=True)
    by_date = {}
    for s, d in pairs:
        by_date.setdefault(d, set()).add(s)
    with ThreadPoolExecutor(workers) as ex:
        for n, d in enumerate(ex.map(lambda d: _one_date(d, by_date[d], cdir), sorted(by_date))):
            if n % 20 == 0:
                print(n, len(by_date), d, CALLS, flush=True)


if __name__ == "__main__":
    bars = spy_bars()
    sessions = [b["t"][:10] for b in bars]
    ev, sk = events(sessions, earnings())
    print("events", len(ev), "skipped", len(sk))
    pairs = {("SPY", d) for d in sessions if "2026-10-15" <= d <= "2026-12-18"}   # earlier SPY days: Mandel's archive bundle
    for e in ev:
        pairs |= {(e["sym"], e["P"]), (e["sym"], e["E"]), (e["sym"], e["X"])}
    print("pairs", len(pairs))
    chains(pairs)
    print("done", CALLS)
