"""Forward capture of Alpaca indicative option quotes: the whole near chain, so the same contract is there next time.
===============================================================================================================
    python harness/capture.py            # acts only within 10 minutes after 12:30 or 15:30 New York time on a session day
    python harness/capture.py --test     # any time; writes to data/capture_test/, never used by a test

One capture = SPY stock snapshot, SPY calls and puts expiring within 21 days with strikes within 5% of the last trade,
USO stock snapshot, USO puts expiring 25-50 days out with strikes 80%-102% of the last trade. About 6-8 calls.
The contracts opened at the last 15:30 are asked for by name when they have left that window (one more call).
After a 13:00 early close, or when no option quote is under 10 minutes old, nothing is written.
GLD and TLT are left to the paper box, which already journals T-568's legs.
Rows are EXPLORATORY while this runs from a research session (it sleeps when the session does). The module needs only
the two credential headers and the standard library, so a box can host it unchanged; hosted rows are the ones that count.
A refusal (403, 429) stops the run with no retry. Raw rows stay in data/ (gitignored)."""
import json, os, sys, time, urllib.parse, urllib.request
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NY = ZoneInfo("America/New_York")
SLOTS = ((12, 30), (15, 30))
H = {"APCA-API-KEY-ID": os.environ.get("ALPACA_API_KEY_ID", "placeholder"),
     "APCA-API-SECRET-KEY": os.environ.get("ALPACA_API_SECRET_KEY", "placeholder")}
D = "https://data.alpaca.markets"
# NYSE sessions that close at 13:00 New York time (published calendar). Extend before 2029.
EARLY_CLOSE = {"2026-11-27", "2026-12-24", "2027-11-26", "2028-07-03", "2028-11-24"}
STALE_MIN = 10                                    # newest SPY option quote older than this: the options market is shut
calls = 0


def get(path, **params):
    global calls
    calls += 1
    time.sleep(1.3)                                             # under 50 calls a minute
    req = urllib.request.Request(D + path + "?" + urllib.parse.urlencode(params), headers=H)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        if e.code in (403, 429):
            sys.exit(f"refused ({e.code}): stopping, no retry")
        raise


def chain(sym, spot, lo, hi, d0, d1, kind=None):
    out, tok = {}, None
    while True:
        p = dict(feed="indicative", limit=1000, strike_price_gte=round(spot * lo, 2), strike_price_lte=round(spot * hi, 2),
                 expiration_date_gte=d0, expiration_date_lte=d1)
        if kind:
            p["type"] = kind
        if tok:
            p["page_token"] = tok
        j = get(f"/v1beta1/options/snapshots/{sym}", **p)
        for k, v in (j.get("snapshots") or {}).items():
            q = v.get("latestQuote") or {}
            out[k] = [q.get("bp"), q.get("ap"), q.get("bs"), q.get("as"), q.get("t")]
        tok = j.get("next_page_token")
        if not tok or len(out) > 6000:
            return out


def held(day):
    """Contracts of the last 15:30 row: they must be priced again even if the strike has left the 5% window."""
    p = os.path.join(HERE, "forward", "captures.jsonl")
    rs = [json.loads(l) for l in open(p)] if os.path.exists(p) else []
    r = next((r for r in reversed(rs) if r["slot"] == "1530" and r["day"] < day and r.get("kind") != "correction"), None) or {}
    s = [(r.get("A") or {}).get("sym")] + [(r.get(k) or {}).get(x) for k, x in
                                           (("B", "short"), ("B", "long"), ("straddle", "call"), ("straddle", "put"))]
    return [x for x in s if x and f"20{x[-15:-13]}-{x[-13:-11]}-{x[-11:-9]}" >= day]


def after_early_close(now):
    return now.date().isoformat() in EARLY_CLOSE and now.hour >= 13


def stale(ch, now):
    ts = [q[4][:19] for q in ch.values() if q[4]]
    return not ts or now.astimezone(ZoneInfo("UTC")) - datetime.fromisoformat(max(ts) + "+00:00") > timedelta(minutes=STALE_MIN)


def slot(now):
    for h, m in SLOTS:
        s = now.replace(hour=h, minute=m, second=0, microsecond=0)
        if s <= now < s + timedelta(minutes=10):
            return f"{h:02d}{m:02d}"
    return None


def main(test=False):
    now = datetime.now(NY)
    sl = "test" if test else slot(now)
    if sl is None:
        print("outside the 12:30 and 15:30 New York slots: nothing done"); return
    if not test and after_early_close(now):
        print("market closed at 13:00 today: nothing done"); return
    st = get("/v2/stocks/snapshots", symbols="SPY,USO", feed="iex")
    if not test and st["SPY"]["latestTrade"]["t"][:10] != now.astimezone(ZoneInfo("UTC")).strftime("%Y-%m-%d"):
        print("no SPY trade today: not a session, nothing done"); return
    day = now.date()
    row = {"captured_at": now.isoformat(timespec="seconds"), "slot": sl, "label": "exploratory: session-hosted", "stock": {}}
    for s in ("SPY", "USO"):
        b = st[s]
        row["stock"][s] = {"last": b["latestTrade"]["p"], "last_t": b["latestTrade"]["t"], "day": b.get("dailyBar")}
    spy, uso = row["stock"]["SPY"]["last"], row["stock"]["USO"]["last"]
    row["SPY"] = chain("SPY", spy, 0.95, 1.05, day.isoformat(), (day + timedelta(days=21)).isoformat())
    if not test and stale(row["SPY"], now):
        print(f"no SPY option quote in the last {STALE_MIN} minutes: options market shut, nothing done"); return
    gone = [k for k in held(day.isoformat()) if k not in row["SPY"]]
    if gone:
        for k, v in (get("/v1beta1/options/snapshots", feed="indicative", symbols=",".join(gone)).get("snapshots") or {}).items():
            q = v.get("latestQuote") or {}
            row["SPY"][k] = [q.get("bp"), q.get("ap"), q.get("bs"), q.get("as"), q.get("t")]
    row["USO"] = chain("USO", uso, 0.80, 1.02, (day + timedelta(days=25)).isoformat(), (day + timedelta(days=50)).isoformat(), "put")
    row["calls"] = calls
    out = os.path.join(HERE, "data", "capture_test" if test else "capture")
    os.makedirs(out, exist_ok=True)
    p = os.path.join(out, f"{day.isoformat()}_{sl}.json")
    if os.path.exists(p) and not test:
        print("already captured:", p); return
    json.dump(row, open(p, "w"))
    print(f"{p}: SPY {len(row['SPY'])} contracts, USO {len(row['USO'])}, {calls} calls")


if __name__ == "__main__":
    main("--test" in sys.argv)
