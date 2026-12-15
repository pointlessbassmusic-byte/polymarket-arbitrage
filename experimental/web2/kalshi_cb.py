"""N1-N3 (experimental/web2/PREREGISTRATION.md @ 2dcc4e4): Kalshi central-bank decision buckets.

python3 experimental/web2/kalshi_cb.py fetch   # keyless reads, cached under $CACHE (default: scratch dir)
python3 experimental/web2/kalshi_cb.py score   # writes experimental/web2/results/N1_N3.json and fires.csv

Polite: one request at a time, 0.35 s apart, backs off on HTTP 429. Read-only.
"""
import csv, json, math, os, sys, time, urllib.parse, urllib.request, urllib.error
from collections import defaultdict
from datetime import datetime, timezone
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get("CACHE", "/tmp/claude-0/s/323588995902/scratchpad/kalshi_cache")
B = "https://api.elections.kalshi.com/trade-api/v2"
SEED = 20261215
SER = json.load(open(os.path.join(HERE, "kalshi_series.json")))


def get(path, tries=60):
    url = B + path
    for i in range(tries):
        try:
            time.sleep(5.2 if "candlesticks" in path else 0.35)   # candle calls cost 50 of a 600 budget
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-reader"}), timeout=40) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 429:   # shared budget: wait the reset Kalshi reports, plus a margin
                try:
                    wait = float(e.headers.get("x-ratelimit-reset") or 3)
                except ValueError:
                    wait = 3
                time.sleep(wait + 2 + i % 5); continue
            if e.code == 404:
                return None
            print("http", e.code, path[:90], flush=True)
            raise
        except Exception as e:
            print("err", type(e).__name__, path[:90], flush=True)
            time.sleep(2 * (i + 1))
    raise RuntimeError("failed " + url)


def cached(name, fn):
    p = os.path.join(CACHE, name)
    if os.path.exists(p):
        return json.load(open(p))
    d = fn()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(d, open(p, "w"))
    return d


def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp() if s else None


def list_markets(series):
    def fn():
        out = []
        for base in ("/historical/markets", "/markets"):
            cur = ""
            while True:
                q = f"{base}?series_ticker={series}&limit=1000" + (f"&cursor={cur}" if cur else "")
                if base == "/markets":
                    q += "&status=settled"
                d = get(q) or {}
                out += d.get("markets", [])
                cur = d.get("cursor") or ""
                if not cur:
                    break
        seen = {}
        for m in out:
            seen[m["ticker"]] = m
        return list(seen.values())
    return cached(f"markets_{series}.json", fn)


def candles(series, m, D):
    t = urllib.parse.quote(m["ticker"], safe=""); s, e = int(D - 170 * 3600), int(D)
    def fn():
        d = get(f"/historical/markets/{t}/candlesticks?start_ts={s}&end_ts={e}&period_interval=60")
        if not d or not d.get("candlesticks"):
            d = get(f"/series/{series}/markets/{t}/candlesticks?start_ts={s}&end_ts={e}&period_interval=60")
        return (d or {}).get("candlesticks", [])
    return cached(f"c/{m['ticker'].replace('/', '_')}.json", fn)


def bank_of(series):
    return SER["g10"].get(series) or SER["non_g10"].get(series)


def group_of(series):
    b = bank_of(series)
    return "Fed" if b == "Fed" else ("G10 other" if series in SER["g10"] else "non-G10")


def events():
    """meetings: one per bank and decision date, keeping the higher-volume event."""
    ev = {}
    for series in list(SER["g10"]) + list(SER["non_g10"]):
        ms = [m for m in list_markets(series) if m.get("result") in ("yes", "no")]
        by = defaultdict(list)
        for m in ms:
            by[m["event_ticker"]].append(m)
        for et, mm in by.items():
            D = min(x for m in mm for x in (ts(m.get("close_time")), ts(m.get("occurrence_datetime"))) if x)
            vol = sum(float(m.get("volume_fp") or m.get("volume") or 0) for m in mm)
            key = (bank_of(series), datetime.fromtimestamp(D, timezone.utc).date().isoformat())
            if key not in ev or vol > ev[key]["vol"]:
                ev[key] = {"series": series, "event": et, "D": D, "vol": vol, "markets": mm, "bank": key[0], "date": key[1], "group": group_of(series)}
    return ev


def ask(c):
    a = c.get("yes_ask") or {}
    v = a.get("close_dollars", a.get("close"))
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    if v > 1.5:          # integer cents in some old candles
        v /= 100
    return v if 0 < v <= 0.99 else None


def fee(p):
    return math.ceil(0.07 * p * (1 - p) * 100 - 1e-9) / 100


def fires(ev, lo, hi):
    out = []
    for k, e in sorted(ev.items()):
        D = e["D"]; bars = []
        for m in e["markets"]:
            for c in candles(e["series"], m, D):
                t = c["end_period_ts"]
                if D - 168 * 3600 <= t <= D - 3600:
                    a = ask(c)
                    if a is not None:
                        bars.append((t, a, m))
        bars.sort(key=lambda x: (x[0], -x[1]))
        hit = next((b for b in bars if b[1] >= lo), None)
        if not hit or hit[1] >= hi:
            continue
        t, p, m = hit
        c = p + fee(p); settle = 1.0 if m["result"] == "yes" else 0.0
        out.append({"bank": e["bank"], "group": e["group"], "date": e["date"], "event": e["event"], "ticker": m["ticker"],
                    "entry_ts": datetime.fromtimestamp(t, timezone.utc).isoformat(), "hours_before": round((D - t) / 3600, 1),
                    "ask": p, "cost": round(c, 4), "won": int(settle), "r": settle / c - 1, "event_volume": e["vol"]})
    return out


def summ(rows, rng):
    r = np.array([x["r"] for x in rows])
    if len(r) == 0:
        return {"n": 0}
    boots = np.array([r[rng.integers(0, len(r), len(r))].mean() for _ in range(10000)])
    return {"n": len(r), "losses": int(sum(1 - x["won"] for x in rows)), "mean_r": float(r.mean()),
            "lower_95_one_sided": float(np.percentile(boots, 5)), "mean_ask": float(np.mean([x["ask"] for x in rows])),
            "first": min(x["date"] for x in rows), "last": max(x["date"] for x in rows),
            "sd_r": float(r.std(ddof=1)) if len(r) > 1 else None}


def fisher_one_sided(a, b, c, d):
    """P(X >= a) for table [[a,b],[c,d]], X = losses in group 1."""
    n1, n2, k = a + b, c + d, a + c
    from math import comb
    tot = comb(n1 + n2, k)
    return sum(comb(n1, x) * comb(n2, k - x) for x in range(a, min(n1, k) + 1)) / tot


def score(part="all"):
    ev = events()
    if part == "fed_g10":       # same rules, scored when Fed and G10 are complete; non-G10 and the depth contrast follow
        ev = {k: e for k, e in ev.items() if e["group"] in ("Fed", "G10 other")}
    rng = np.random.default_rng(SEED)
    n1 = fires(ev, 0.90, 2.0)
    n2 = fires(ev, 0.80, 0.90)
    g = lambda rows, gs: [x for x in rows if x["group"] in gs]
    res = {"meetings_settled": {gname: sum(1 for e in ev.values() if e["group"] == gname) for gname in ("Fed", "G10 other", "non-G10")}}
    res["N1a_Fed"] = summ(g(n1, {"Fed"}), rng)
    res["N1b_G10_other"] = summ(g(n1, {"G10 other"}), rng)
    res["N1c_non_G10"] = summ(g(n1, {"non-G10"}), rng)
    pooled = summ(g(n1, {"Fed", "G10 other"}), rng)
    res["N1_Fed_plus_G10"] = pooled
    res["N1_verdict"] = "PASS" if pooled.get("n") and pooled["mean_r"] > 0 and pooled["lower_95_one_sided"] > 0 else "FAIL"
    a = res["N1c_non_G10"].get("losses", 0); b = res["N1c_non_G10"].get("n", 0) - a
    c = pooled.get("losses", 0); d = pooled.get("n", 0) - c
    p = fisher_one_sided(a, b, c, d) if (a + b) and (c + d) else None
    res["depth_contrast"] = {"non_G10_loss_rate": a / (a + b) if a + b else None, "G10_loss_rate": c / (c + d) if c + d else None,
                             "fisher_one_sided_p": p, "verdict": "PASS" if p is not None and p < 0.05 and a / (a + b) > c / (c + d) else "FAIL"}
    if part == "fed_g10":
        res["depth_contrast"] = {"verdict": "pending: non-G10 still downloading"}
    p2 = summ(g(n2, {"Fed", "G10 other"}), rng)
    res["N2_band_080_090_Fed_plus_G10"] = p2
    res["N2_verdict"] = "PASS" if p2.get("n") and p2["mean_r"] > 0 and p2["lower_95_one_sided"] > 0 else "FAIL"
    res["N2_non_G10_description"] = summ(g(n2, {"non-G10"}), rng)
    fg = g(n1, {"Fed", "G10 other"})
    res["N3_description"] = {"1_to_24h": summ([x for x in fg if x["hours_before"] <= 24], rng),
                             "over_24h": summ([x for x in fg if x["hours_before"] > 24], rng)}
    res["scored_at"] = datetime.now(timezone.utc).isoformat()
    res["preregistration"] = "experimental/web2/PREREGISTRATION.md @ 2dcc4e4"
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    out = os.path.join(HERE, "results", "N1_N3.json" if part == "all" else f"N1_N3_{part}.json")
    res["part"] = part
    if os.path.exists(out):
        print("exists, not overwritten"); return
    json.dump(res, open(out, "w"), indent=1)
    with open(os.path.join(HERE, "results", "fires.csv" if part == "all" else f"fires_{part}.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["rule"] + list(n1[0].keys()) if n1 else ["rule"])
        w.writeheader()
        for x in n1:
            w.writerow({"rule": "N1", **x})
        for x in n2:
            w.writerow({"rule": "N2", **x})
    print(json.dumps({k: v for k, v in res.items() if not k.startswith("N3")}, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        ev = events()
        print("meetings", len(ev))
        order = sorted(ev.items(), key=lambda kv: ({"Fed": 0, "G10 other": 1}.get(kv[1]["group"], 2), kv[0]))
        print("markets to fetch", sum(len(e["markets"]) for _, e in order), flush=True)
        for i, (k, e) in enumerate(order):
            for m in e["markets"]:
                candles(e["series"], m, e["D"])
            if i % 20 == 0:
                print(i, k, flush=True)
        print("done")
    else:
        score(sys.argv[2] if len(sys.argv) > 2 else "all")
