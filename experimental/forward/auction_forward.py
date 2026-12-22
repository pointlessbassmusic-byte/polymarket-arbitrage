"""Forward record for AUCTION.md. `log` appends rows for auction days after the freeze; `read` reports against the bar.
Read-only Alpaca market data (keys injected by the proxy for data.alpaca.markets); auction calendar from Mandel's branch."""
import datetime as dt, gzip, io, json, math, os, subprocess, sys, urllib.parse
from zoneinfo import ZoneInfo
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "ideas3")); sys.path.insert(0, os.path.join(os.path.dirname(HERE), "ideas4"))
from fetch3 import alpaca_get   # noqa: E402
OUT = os.path.join(HERE, "AUCTION.jsonl"); FREEZE = dt.date(2026, 12, 21); ET = ZoneInfo("America/New_York"); NEED = 68


def auction_days():
    raw = subprocess.run(["git", "-C", ROOT, "show", "origin/claude/mandel-genesis:mandel/archive/data/treasury-auctions.jsonl.gz"], capture_output=True, check=True).stdout
    out = set()
    for l in gzip.open(io.BytesIO(raw), "rt"):
        x = json.loads(l); v = x["value"]
        if v.get("inflation_index_security") != "No" or v.get("floating_rate") != "No" or v.get("security_type") not in ("Note", "Bond"):
            continue
        if v.get("closing_time_comp") != "01:00 PM" or not v.get("auction_date"):
            continue
        if int(v["security_term"].split("-Year")[0]) >= 9:
            out.add(dt.date.fromisoformat(v["auction_date"]))
    return out


def early_close(d):
    if d.month == 11 and d.weekday() == 4 and 23 <= d.day <= 29:
        return True
    return (d.month, d.day) in ((12, 24), (7, 3)) and d.weekday() <= 3


def log():
    subprocess.run(["git", "-C", ROOT, "fetch", "-q", "origin", "claude/mandel-genesis"], check=True)
    seen = {json.loads(l)["session"] for l in open(OUT)} if os.path.exists(OUT) else set()
    today = dt.datetime.now(ET).date(); new = []
    for d in sorted(auction_days()):
        if d <= FREEZE or d >= today or str(d) in seen or early_close(d):
            continue
        q = {"symbols": "TLT", "timeframe": "30Min", "start": f"{d}T13:00:00Z", "end": f"{d}T22:00:00Z", "adjustment": "all", "feed": "sip", "limit": 100}
        b = {}
        for x in (json.loads(alpaca_get("https://data.alpaca.markets/v2/stocks/bars?" + urllib.parse.urlencode(q))).get("bars") or {}).get("TLT", []):
            t = dt.datetime.strptime(x["t"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc).astimezone(ET)
            if t.date() == d:
                b[t.strftime("%H:%M")] = (x["o"], x["c"])
        if not all(k in b for k in ("09:30", "13:00", "15:30")):
            print("no row for", d, "(bars missing)"); continue
        am = (b["13:00"][0] / b["09:30"][0] - 1) * 1e4; pm = (b["15:30"][1] / b["13:00"][0] - 1) * 1e4
        new.append({"session": str(d), "am_bp": am, "pm_bp": pm, "net_bp": pm - am - 4.0})
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    with open(OUT, "a") as f:
        for r in new:
            r["logged_ts"] = now; f.write(json.dumps(r) + "\n")
    print(f"auction record: logged {len(new)} new rows")


def read():
    x = [json.loads(l)["net_bp"] for l in open(OUT)] if os.path.exists(OUT) else []
    if len(x) < 2:
        print(f"auction days: {len(x)} of {NEED} rows"); return
    m = sum(x) / len(x); sd = math.sqrt(sum((v - m) ** 2 for v in x) / (len(x) - 1)); t = m / (sd / math.sqrt(len(x)))
    print(f"auction days: {len(x)} of {NEED} rows, mean net {m:+.2f} bp, t {t:+.2f}:", ("PASS" if m > 0 and t >= 2 else "FAIL") if len(x) >= NEED else "not read yet")


if __name__ == "__main__":
    {"log": log, "read": read}[sys.argv[1]]()
    if sys.argv[1] == "read":
        import auction_gold_read; auction_gold_read.main()
