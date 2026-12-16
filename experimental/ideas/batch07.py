"""Batch 7 (batch07.md). `python3 batch07.py fetch` downloads the Kalshi candles; `python3 batch07.py score` scores."""
import datetime as dt, math, os, sys
from collections import defaultdict
import numpy as np
MODE = sys.argv[1] if len(sys.argv) > 1 else "score"
sys.argv = sys.argv[:1] + ["none"]
from lib import *   # noqa
from recency import load   # noqa: E402
import kalshi_cb as K   # noqa: E402
import gzip, json   # noqa: E402
from zoneinfo import ZoneInfo   # noqa: E402
from recency import ROOT   # noqa: E402
ET = ZoneInfo("America/New_York"); D0 = os.path.join(ROOT, "mandel/archive/data")


def rows_of(name):
    with gzip.open(os.path.join(D0, name + ".jsonl.gz"), "rt") as f:
        for l in f:
            yield json.loads(l)


def q(c, side):
    a = (c.get("yes_" + side) or {})
    v = a.get("close_dollars", a.get("close"))
    try:
        v = float(v)
    except (TypeError, ValueError):
        return None
    if v > 1.5:
        v /= 100
    return v if 0 < v < 1 else None


def at(cs, T, lag=3 * 3600):
    """book (bid, ask) of the last candle ending at or before T, no older than lag (same as batch06)."""
    best = None
    for c in cs:
        e = c.get("end_period_ts")
        if e and T - lag <= e <= T and (best is None or e > best["end_period_ts"]):
            best = c
    return (q(best, "bid"), q(best, "ask")) if best else (None, None)


def et_epoch(d, h):
    return dt.datetime(d.year, d.month, d.day, h, 0, tzinfo=ET).timestamp()


def ladder(series):
    ev = defaultdict(list)
    for m in K.list_markets(series):
        if m.get("result") in ("yes", "no"):
            ev[m["event_ticker"]].append(m)
    out = {}
    for e, mm in ev.items():
        D = K.ts(mm[0]["close_time"]); d = dt.datetime.fromtimestamp(D, dt.timezone.utc).astimezone(ET)
        bk = sorted([m for m in mm if m.get("strike_type") == "between"], key=lambda m: m["floor_strike"])
        out[e] = {"D": D, "d": d.date(), "hour": d.hour, "open": min(K.ts(m["open_time"]) for m in mm), "bk": bk}
    return out


def pick(bk, ref, offs):
    k0 = next((k for k, m in enumerate(bk) if m["floor_strike"] <= ref <= m["cap_strike"] + 1e-9), None)
    return [] if k0 is None else [bk[k0 + o] for o in offs if 0 <= k0 + o < len(bk)]


def plan71():
    fomc = {dt.date.fromisoformat(x["value"]["decision_day"]) for x in rows_of("fomc-meetings")
            if x["value"].get("scheduled") and not x["value"].get("future")}
    eur = {dt.date.fromisoformat(x["value"]["day"]): x["value"]["usd_per_unit"] for x in rows_of("fx-spot-g10")
           if x["value"]["ccy"] == "EUR" and x["value"].get("usd_per_unit")}
    out = []
    for e, v in ladder("KXEURUSD").items():
        if v["hour"] != 10 or v["d"] not in fomc:
            continue
        prev = max((d for d in eur if d < v["d"]), default=None)
        if prev is None or (v["d"] - prev).days > 4:
            continue
        T = et_epoch(prev, 15)
        if T < v["open"]:
            continue
        out.append({"event": e, "D": v["D"], "T": T, "ref": eur[prev], "buy": pick(v["bk"], eur[prev], (1, 2))})
    return out


def plan72():
    ief = [x[0] for x in load("IEF")]
    y10 = {dt.date.fromisoformat(x["value"]["day"]): x["value"]["value"] for x in rows_of("fred-DGS10") if x["value"].get("value") is not None}
    lastday = {}
    for i in range(len(ief) - 1):
        if ief[i].month != ief[i + 1].month:
            lastday[ief[i]] = ief[i - 1]          # L -> session before L (entry day)
    ev = ladder("KXTNOTEW"); out = []
    for L, d0 in lastday.items():
        for e, v in ev.items():
            if 0 <= (v["d"] - L).days <= 4 and v["d"].isocalendar()[:2] == L.isocalendar()[:2]:
                T = et_epoch(d0, 15)
                prev = max((d for d in y10 if d < d0), default=None)
                if T < v["open"] or prev is None:
                    continue
                out.append({"event": e, "month": str(L)[:7], "D": v["D"], "T": T, "ref": y10[prev], "buy": pick(v["bk"], y10[prev], (-1, -2))})
    return out


if MODE == "fetch":
    for name, series, p in (("7.1", "KXEURUSD", plan71()), ("7.2", "KXTNOTEW", plan72())):
        print(name, "events", len(p), "markets", sum(len(x["buy"]) for x in p), flush=True)
        for x in p:
            for m in x["buy"]:
                K.candles(series, m, x["D"])
    print("done", flush=True); sys.exit()


def kalshi_rows(series, plan, key):
    r, c = [], []
    for x in plan:
        for m in x["buy"]:
            b, a = at(K.candles(series, m, x["D"]), x["T"])
            if a is None or a > 0.97:
                continue
            r.append((1.0 if m["result"] == "yes" else 0.0) / (a + K.fee(a)) - 1); c.append(x[key])
    return r, c


rows = []
for rid, idea, series, p, key in (("7.1", "X7: pre-FOMC dollar weakness, buy EUR/USD buckets above noon rate on Kalshi", "KXEURUSD", plan71(), "event"),
                                   ("7.2", "X4: month-end Treasury rally, buy KXTNOTEW buckets below yesterday's 10Y", "KXTNOTEW", plan72(), "month")):
    r, c = kalshi_rows(series, p, key)
    wins = sum(1 for v in r if v > 0)
    if len(set(c)) > 1:
        m, t, G = cluster_t(r, c)
        rows.append({"id": rid, "idea": idea, "stat": f"return {m*100:+.1f}% per $, t {t:+.2f}, {len(r)} buys / {G} clusters, {wins} won",
                     "p": p_from_t(t), "own_pass": t >= 2 and wins < len(r)})
    else:
        rows.append({"id": rid, "idea": idea, "stat": f"{len(r)} buys", "p": None, "own_pass": False})


def welch(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    se = math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return float(a.mean() - b.mean()), float((a.mean() - b.mean()) / se)


# 7.3 first session of a quarter, bonds
by = defaultdict(list)
for sym in ("TLT", "AGG", "MBB", "IEF"):
    r = load(sym)
    for i in range(1, len(r)):
        if r[i][0].month != r[i - 1][0].month:
            by[(r[i][0].year, r[i][0].month)].append((r[i][3] / r[i - 1][3] - 1) * 1e4)
qs = [np.mean(v) for k, v in by.items() if k[1] in (1, 4, 7, 10) and k[0] >= 2002]
os_ = [np.mean(v) for k, v in by.items() if k[1] not in (1, 4, 7, 10) and k[0] >= 2002]
d, t = welch(qs, os_)
rows.append({"id": "7.3", "idea": "bonds rebound on a quarter's first session (TLT, AGG, MBB, IEF)",
             "stat": f"quarter start - other {d:+.1f} bp, t {t:+.2f}, {len(qs)} / {len(os_)}", "p": p_from_t(t), "own_pass": t >= 2})
# 7.4 GLD quarter end
g = load("GLD"); last = {}
for i in range(1, len(g)):
    last[(g[i][0].year, g[i][0].month)] = (g[i][3] / g[i - 1][3] - 1) * 1e4
last.pop(max(last))
qe = [v for k, v in last.items() if k[1] % 3 == 0 and k[0] >= 2005]; oe = [v for k, v in last.items() if k[1] % 3 and k[0] >= 2005]
d, t = welch(qe, oe)
rows.append({"id": "7.4", "idea": "GLD weaker on a quarter's last session", "stat": f"quarter end - other {d:+.1f} bp, t {t:+.2f}, {len(qe)} / {len(oe)}",
             "p": p_from_t(-t), "own_pass": t <= -2})
# 7.5 dollar into quarter end
fx = defaultdict(dict)
for x in rows_of("fx-spot-g10"):
    v = x["value"]
    if v.get("usd_per_unit"):
        fx[dt.date.fromisoformat(v["day"])][v["ccy"]] = v["usd_per_unit"]
fxd = [d for d in sorted(fx) if 1999 <= d.year]
bm = defaultdict(list)
for d in fxd:
    bm[(d.year, d.month)].append(d)
qv, ov = [], []
for k in sorted(bm)[:-1]:
    ds = bm[k]
    if len(ds) < 5:
        continue
    a, b = ds[-4], ds[-1]
    c = [math.log(fx[b][x] / fx[a][x]) * 1e4 for x in fx[a] if x in fx[b]]
    (qv if k[1] % 3 == 0 else ov).append(float(np.mean(c)))
d, t = welch(qv, ov)
rows.append({"id": "7.5", "idea": "dollar stronger into quarter end (funding squeeze)", "stat": f"quarter end - other {d:+.1f} bp (USD per unit), t {t:+.2f}, {len(qv)} / {len(ov)}",
             "p": p_from_t(-t), "own_pass": t <= -2})

for r in rows:
    print(r["id"], r["stat"], "" if r["p"] is None else f"p {r['p']:.3f}", "PASS" if r["own_pass"] else "fail")
if MODE == "score":
    allr = record(7, rows)
    print("tests", allr["n_tests"], "BH rank", allr["bh_cutoff_rank"], "recommended", [t["id"] for t in allr["tests"] if t["recommend"]])
