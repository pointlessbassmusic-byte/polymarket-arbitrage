"""Forward paper record for program 2's two FORWARD candidates (experimental/ideas2/SUMMARY.md).
Frozen 2026-12-17: only sessions on or after FREEZE are ever logged; nothing before it is backfilled.
Data: Alpaca daily bars (SIP feed, split- and dividend-adjusted; paper market-data keys injected by the proxy for
data.alpaca.markets only) from 2026-12-21; Mandel's archive (read-only via git show) is the fallback if Alpaca fails.
The FOMC calendar still comes from Mandel's archive.
Append-only: experimental/forward/P2_forward.jsonl, one row per (rule, session), written once.
Rules:
  metals_overnight: buy GLD and SLV at the close, sell at the next open; row = mean of the two overnight returns
      (dividends added back), minus 2 bp round trip. Read at 250 sessions: pass if mean > 0 with t >= 2.
  fomc_xly_xlp: on each scheduled FOMC decision day, XLY minus XLP close to close. Read at 16 decision days (about two
      years): pass if mean > 0 with t >= 2. Reported alongside Mandel's T-858, not merged into it.
`log` appends new rows; `read` reports both against their bars."""
import datetime as dt, gzip, io, json, math, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(HERE, "P2_forward.jsonl"); REF = "origin/claude/mandel-genesis"; FREEZE = dt.date(2026, 12, 17)


def archive(name):
    raw = subprocess.run(["git", "-C", ROOT, "show", f"{REF}:mandel/archive/data/{name}.jsonl.gz"], capture_output=True, check=True).stdout
    return [json.loads(l) for l in gzip.open(io.BytesIO(raw), "rt")]


def alpaca_bars(sym):
    import time, urllib.parse, urllib.request
    q = {"timeframe": "1Day", "start": str(FREEZE - dt.timedelta(days=15)), "adjustment": "all", "feed": "sip", "limit": 10000}
    time.sleep(0.4)
    url = "https://data.alpaca.markets/v2/stocks/" + sym + "/bars?" + urllib.parse.urlencode(q)
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-reader"}), timeout=60) as r:
        d = json.load(r)
    # adjusted series: open/close already carry dividends and splits, so adjclose = close
    return {dt.date.fromisoformat(b["t"][:10]): (b["o"], b["c"], b["c"]) for b in d.get("bars") or []}


def bars(sym):
    try:
        out = alpaca_bars(sym)
        if out:
            return out
    except Exception as e:
        print("alpaca failed for", sym, type(e).__name__, "- using Mandel's archive")
    out = {}
    for x in archive(f"daily-history-{sym}"):
        v = x["value"]
        if None in (v.get("open"), v.get("close"), v.get("adjclose")) or v["close"] <= 0:
            continue
        out[dt.datetime.fromtimestamp(v["t"], dt.timezone.utc).date()] = (v["open"], v["close"], v["adjclose"])
    return out


def log():
    subprocess.run(["git", "-C", ROOT, "fetch", "-q", "origin", "claude/mandel-genesis"], check=True)
    seen = set()
    if os.path.exists(OUT):
        seen = {(r["rule"], r["session"]) for r in map(json.loads, open(OUT))}
    new = []
    g, s = bars("GLD"), bars("SLV")
    days = sorted(set(g) & set(s))
    for i in range(1, len(days)):
        d, d0 = days[i], days[i - 1]
        if d < FREEZE or ("metals_overnight", str(d)) in seen:
            continue
        r = []
        for b in (g, s):
            o, c, a = b[d]; _, c0, a0 = b[d0]
            r.append((o / c0 * (a / c) / (a0 / c0) - 1) * 1e4)
        new.append({"rule": "metals_overnight", "session": str(d), "prev_session": str(d0), "gld_bp": r[0], "slv_bp": r[1], "net_bp": sum(r) / 2 - 2.0})
    fomc = {dt.date.fromisoformat(x["value"]["decision_day"]) for x in archive("fomc-meetings") if x["value"].get("scheduled")}
    y, p = bars("XLY"), bars("XLP"); dd = sorted(set(y) & set(p))
    for i in range(1, len(dd)):
        d, d0 = dd[i], dd[i - 1]
        if d < FREEZE or d not in fomc or ("fomc_xly_xlp", str(d)) in seen:
            continue
        new.append({"rule": "fomc_xly_xlp", "session": str(d), "bp": (y[d][2] / y[d0][2] - p[d][2] / p[d0][2]) * 1e4})
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    with open(OUT, "a") as f:
        for r in new:
            r["logged_ts"] = now; f.write(json.dumps(r) + "\n")
    last = max(days) if days else None
    print(f"logged {len(new)} new rows; price data has GLD/SLV through {last}")


def read():
    rows = [json.loads(l) for l in open(OUT)] if os.path.exists(OUT) else []
    for rule, key, need in (("metals_overnight", "net_bp", 250), ("fomc_xly_xlp", "bp", 16)):
        x = [r[key] for r in rows if r["rule"] == rule]
        if len(x) < 2:
            print(f"{rule}: {len(x)} of {need} rows"); continue
        m = sum(x) / len(x); sd = math.sqrt(sum((v - m) ** 2 for v in x) / (len(x) - 1)); t = m / (sd / math.sqrt(len(x)))
        verdict = ("PASS" if m > 0 and t >= 2 else "FAIL") if len(x) >= need else "not read yet"
        print(f"{rule}: {len(x)} of {need} rows, mean {m:+.2f} bp, t {t:+.2f}: {verdict}")


if __name__ == "__main__":
    {"log": log, "read": read}[sys.argv[1] if len(sys.argv) > 1 else "log"]()
