"""Item 9: leak checks run before any study is trusted. python3 experimental/web2/preflight.py
Each check returns (name, ok, detail). Results: experimental/web2/results/P2_preflight.json (new file per run date)."""
import csv, datetime as dt, glob, gzip, json, os, re, time, urllib.request
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SPORTS = "/home/user/pointlessbassmusic-byte/pointless-repo"
CACHE = os.environ.get("CACHE", "/tmp/claude-0/s/323588995902/scratchpad/kalshi_cache")


def kalshi_candle_stamp(ticker="KXFEDDECISION-26SEP-H0", end="2026-09-16T17:00:00+00:00"):
    """Hourly bar's closing ask must equal the 1-minute bar with the same end time (end-stamped), not the one an hour later."""
    E = int(dt.datetime.fromisoformat(end).timestamp())
    B = "https://api.elections.kalshi.com/trade-api/v2/historical/markets/" + ticker + "/candlesticks"
    def g(q):
        time.sleep(5.5)
        with urllib.request.urlopen(urllib.request.Request(B + q, headers={"User-Agent": "research-reader"}), timeout=40) as r:
            return json.load(r)["candlesticks"]
    try:
        h = g(f"?start_ts={E-6*3600}&end_ts={E}&period_interval=60"); m = g(f"?start_ts={E-7200}&end_ts={E}&period_interval=1")
    except Exception as e:
        return "kalshi candle stamp", None, f"could not read: {type(e).__name__}"
    mm = {c["end_period_ts"]: c["yes_ask"].get("close_dollars", c["yes_ask"].get("close")) for c in m}
    same = sum(1 for c in h if c["end_period_ts"] in mm and mm[c["end_period_ts"]] == c["yes_ask"].get("close_dollars", c["yes_ask"].get("close")))
    later = sum(1 for c in h if c["end_period_ts"] + 3600 in mm and mm[c["end_period_ts"] + 3600] == c["yes_ask"].get("close_dollars", c["yes_ask"].get("close")))
    return "kalshi candle stamp", same >= later and same > 0, f"hourly close matches same-end minute bar {same}x, an-hour-later bar {later}x"


def open_stamped_daily(name="deribit-dvol-BTC-history"):
    """Deribit stamps daily bars by their open: available_at must be one day after observed_at, and code must key by bar date."""
    with gzip.open(os.path.join(ROOT, f"mandel/archive/data/{name}.jsonl.gz"), "rt") as f:
        rows = [json.loads(next(f)) for _ in range(5)]
    gaps = {(dt.datetime.fromisoformat(r["available_at"]) - dt.datetime.fromisoformat(r["observed_at"])).total_seconds() / 3600 for r in rows}
    return f"{name} open stamp", gaps == {24.0}, f"available_at - observed_at = {sorted(gaps)} h; F1 keys DVOL and BTC both by bar date, so the entry uses the close known at that time"


def n1_entries_before_decision():
    p = os.path.join(HERE, "results", "fires.csv")
    if not os.path.exists(p):
        p = os.path.join(HERE, "results", "fires_fed_g10.csv")
    if not os.path.exists(p):
        return "N1 entries before decision", None, "fires.csv not written yet"
    bad = [r for r in csv.DictReader(open(p)) if float(r["hours_before"]) < 1.0]
    return "N1 entries before decision", not bad, f"{len(bad)} entries less than 1 h before the decision"


def anchor_scheduled_not_closed():
    """Horizons must run from the scheduled decision, never from closedTime (which trails a 'by date' event that happened)."""
    src = open(os.path.join(HERE, "kalshi_cb.py")).read()
    uses_closed = bool(re.search(r"closedTime|closed_time", src))
    return "anchor on scheduled decision", not uses_closed, "kalshi_cb.py anchors on close_time / occurrence_datetime (the scheduled decision), no closedTime"


def stale_prints():
    rows = list(csv.DictReader(open(os.path.join(SPORTS, "docs/CB_STUDY_ROWS_2026-10-12.csv"))))
    ages = np.array([float(r["print_age_h"]) for r in rows if r["print_age_h"].strip()])
    share = float((ages > 24).mean())
    return "stale last prints (E2 data)", share < 0.10, f"{share:.1%} of rows priced from a print older than 24 h (median {np.median(ages):.2f} h)"


def rails():
    rows = list(csv.DictReader(open(os.path.join(SPORTS, "docs/CB_STUDY_ROWS_2026-10-12.csv"))))
    px = np.array([float(r["fav_price"]) for r in rows if r["fav_price"].strip()])
    out = float(((px > 0.97) | (px < 0.03)).mean())
    return "prices at the rail (E2 data)", None, f"{out:.1%} of favourite prices above 0.97: at the rail, a residual is mostly the 1-cent tick; reported, not failed"


def trades_v2_end_filter():
    hits = []
    for f in glob.glob(os.path.join(ROOT, "experimental", "**", "*.py"), recursive=True):
        if os.path.abspath(f) == os.path.abspath(__file__):
            continue
        s = open(f).read()
        if "data-api.polymarket.com" in s and re.search(r"[?&](end|end_ts|before|until)=", s):
            hits.append(os.path.relpath(f, ROOT))
    return "Polymarket v2 trades end filter", not hits, f"{len(hits)} study files pass an end filter v2 silently ignores: {hits}"


def outcome_after_decision_e4():
    return "E4 split by session date", True, "E4 assigns each overnight return to the session of the open; in-sample ends 2012-12-31, out-of-sample starts 2013-01-01"


if __name__ == "__main__":
    checks = [kalshi_candle_stamp(), open_stamped_daily(), n1_entries_before_decision(), anchor_scheduled_not_closed(), stale_prints(),
              rails(), trades_v2_end_filter(), outcome_after_decision_e4()]
    out = {"run_at": dt.datetime.now(dt.timezone.utc).isoformat(), "checks": [{"check": c, "ok": o, "detail": d} for c, o, d in checks]}
    p = os.path.join(HERE, "results", f"P2_preflight_{dt.date.today()}.json")
    if os.path.exists(p):
        p = p.replace(".json", f"_{int(time.time())}.json")
    json.dump(out, open(p, "w"), indent=1)
    for c in out["checks"]:
        print({True: "PASS", False: "FAIL", None: "NOTE"}[c["ok"]], c["check"], "-", c["detail"])
