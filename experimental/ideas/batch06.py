"""Batch 6 (batch06.md). `python3 batch06.py fetch` downloads the Kalshi candles; `python3 batch06.py score` scores."""
import datetime as dt, gzip, json, math, os, sys
from collections import defaultdict
from zoneinfo import ZoneInfo
import numpy as np
MODE = sys.argv[1] if len(sys.argv) > 1 else "score"
sys.argv = sys.argv[:1] + ["none"]
from lib import *   # noqa
from recency import load, ROOT   # noqa: E402
import kalshi_cb as K   # noqa: E402
ET = ZoneInfo("America/New_York"); D0 = os.path.join(ROOT, "mandel/archive/data")
SEED = 20261215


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
    """book (bid, ask) of the last candle ending at or before T, no older than lag."""
    best = None
    for c in cs:
        e = c.get("end_period_ts")
        if e and T - lag <= e <= T and (best is None or e > best["end_period_ts"]):
            best = c
    return (q(best, "bid"), q(best, "ask")) if best else (None, None)


# ---------- KXFED (6.3) ----------
def fed_plan():
    ms = [m for m in K.list_markets("KXFED") if m.get("result") in ("yes", "no")]
    ev = defaultdict(list)
    for m in ms:
        ev[m["event_ticker"]].append(m)
    order = sorted(ev, key=lambda e: K.ts(ev[e][0]["close_time"])); plan = []
    for j in range(1, len(order)):
        try:
            U = float(ev[order[j - 1]][0]["expiration_value"])
        except (TypeError, ValueError):
            continue
        D = K.ts(ev[order[j]][0]["close_time"])
        for m in ev[order[j]]:
            if m.get("floor_strike") is not None and any(abs(m["floor_strike"] - (U + k)) < 1e-6 for k in (-0.5, -0.25, 0.0)):
                plan.append((order[j], D, m))
    return plan


# ---------- KXINX (6.1, 6.2) ----------
def spy_hourly():
    h = {}
    for x in rows_of("hourly-SPY"):
        v = x["value"]; t = dt.datetime.fromtimestamp(v["t"], dt.timezone.utc).astimezone(ET)
        h[(t.date(), t.hour, t.minute)] = v["close"]
    return h


def inx_plan():
    ms = [m for m in K.list_markets("KXINX") if m.get("result") in ("yes", "no") and "H1600" in m["event_ticker"]]
    ev = defaultdict(list)
    for m in ms:
        ev[m["event_ticker"]].append(m)
    byday = {}
    for e, mm in ev.items():
        D = K.ts(mm[0]["close_time"]); d = dt.datetime.fromtimestamp(D, dt.timezone.utc).astimezone(ET).date()
        byday[d] = (e, D, mm)
    H = spy_hourly(); hdays = {k[0] for k in H}
    spy = {x[0]: x[2] for x in load("SPY")}; gs = {x[0]: x[2] for x in load("-GSPC")}
    v1 = {dt.date.fromisoformat(x["value"]["day"]): x["value"]["close"] for x in rows_of("cboe-VIX1D-history")}
    sd = sorted(spy)
    days = []
    for d in sorted(byday):
        if not (dt.date(2023, 11, 15) <= d <= dt.date(2026, 9, 30)) or d not in hdays or (d, 12, 30) not in H or (d, 9, 30) not in H:
            continue
        prev = [x for x in sd if x < d]
        if not prev or prev[-1] not in gs or prev[-1] not in v1:
            continue
        days.append(d)
    pick = sorted(np.random.default_rng(SEED).choice(len(days), 40, replace=False))
    plan = []
    for i in pick:
        d = days[i]; e, D, mm = byday[d]; p = [x for x in sd if x < d][-1]
        ratio = gs[p] / spy[p]
        bk = sorted([m for m in mm if m.get("strike_type") == "between"], key=lambda m: m["floor_strike"])
        out = {"day": str(d), "event": e, "D": D, "vix1d": v1[p], "L14": H[(d, 12, 30)] * ratio, "L11": H[(d, 9, 30)] * ratio, "m61": [], "m62": []}
        for key, L, offs in (("m61", out["L14"], (-1, 0, 1)), ("m62", out["L11"], (-3, 3))):
            k0 = next((k for k, m in enumerate(bk) if m["floor_strike"] <= L <= m["cap_strike"] + 1e-4), None)
            if k0 is None:
                continue
            for o in offs:
                if 0 <= k0 + o < len(bk):
                    out[key].append(bk[k0 + o])
        plan.append(out)
    return plan


if MODE == "fetch":
    fp = fed_plan(); print("fed markets", len(fp), flush=True)
    for e, D, m in fp:
        K.candles("KXFED", m, D)
    print("fed done", flush=True)
    ip = inx_plan(); print("inx days", len(ip), "markets", sum(len(x["m61"]) + len(x["m62"]) for x in ip), flush=True)
    for k, x in enumerate(ip):
        for m in x["m61"] + x["m62"]:
            K.candles("KXINX", m, x["D"])
        print(k, x["day"], flush=True)
    print("done", flush=True); sys.exit()

rows = []
# 6.1 / 6.2
ip = inx_plan(); d61, cl61, d62, cl62 = [], [], [], []
for x in ip:
    sdv = x["vix1d"] / 100 / math.sqrt(252) * math.sqrt(2 / 6.5)
    for m in x["m61"]:
        b, a = at(K.candles("KXINX", m, x["D"]), x["D"] - 7200)
        if b is None or a is None:
            continue
        y = int(m["result"] == "yes"); mu = math.log(x["L14"]) - sdv ** 2 / 2
        F = lambda s: 0.5 * math.erfc(-(math.log(s) - mu) / (sdv * math.sqrt(2)))
        pm = F(m["cap_strike"]) - F(m["floor_strike"])
        d61.append((pm - y) ** 2 - ((a + b) / 2 - y) ** 2); cl61.append(x["day"])
    for m in x["m62"]:
        b, a = at(K.candles("KXINX", m, x["D"]), x["D"] - 5 * 3600)
        if b is None:
            continue
        na = 1 - b
        if na > 0.97:
            continue
        cost = na + K.fee(na); d62.append((1.0 if m["result"] == "no" else 0.0) / cost - 1); cl62.append(x["day"])
if d61:
    m, t, G = cluster_t(d61, cl61)
    rows.append({"id": "6.1", "idea": "X1: S&P daily buckets, VIX1D lognormal vs Kalshi mid 2 h before close",
                 "stat": f"Brier model - market {m:+.4f}, t {t:+.2f}, {len(d61)} buckets / {G} days", "p": p_from_t(-t), "own_pass": t <= -2})
if d62:
    m, t, G = cluster_t(d62, cl62)
    rows.append({"id": "6.2", "idea": "X3: buy NO on S&P tail buckets (+-3) at 11 am ET",
                 "stat": f"return {m*100:+.2f}% per $, t {t:+.2f}, {len(d62)} buys / {G} days, losses {sum(1 for v in d62 if v < -0.5)}",
                 "p": p_from_t(t), "own_pass": t >= 2})
# 6.3
r63, c63 = [], []
for e, D, m in fed_plan():
    b, a = at(K.candles("KXFED", m, D), D - 48 * 3600)
    if b is None or a is None or a - b >= 0.05:
        continue
    for price, win in ((a, m["result"] == "yes"), (1 - b, m["result"] == "no")):
        if 0.80 <= price <= 0.97:
            r63.append((1.0 if win else 0.0) / (price + K.fee(price)) - 1); c63.append(e)
if r63:
    m, t, G = cluster_t(r63, c63) if len(set(c63)) > 1 else (float(np.mean(r63)), float("nan"), 1)
    rows.append({"id": "6.3", "idea": "X5 (variation of failed T-378): KXFED near-certain side 48 h before, book gate",
                 "stat": f"return {m*100:+.2f}% per $, t {t:+.2f}, {len(r63)} fires / {G} meetings, losses {sum(1 for v in r63 if v < -0.5)}",
                 "p": p_from_t(t) if t == t else None, "own_pass": t == t and t >= 2})
else:
    rows.append({"id": "6.3", "idea": "X5: KXFED near-certain side 48 h before, book gate", "stat": "no fires", "p": None, "own_pass": False})

# 6.4
vx = {dt.date.fromisoformat(x["value"]["day"]): x["value"]["close"] for x in rows_of("cboe-VXTLT-history")}
tlt = load("TLT"); ds = [x[0] for x in tlt]; diffs = []
me = [i for i in range(len(tlt) - 1) if tlt[i][0].month != tlt[i + 1][0].month]
for i in me:
    d = ds[i]
    if d.year < 2008 or d not in vx or i + 21 >= len(tlt):
        continue
    r = [math.log(tlt[j][3] / tlt[j - 1][3]) for j in range(i + 1, i + 22)]
    rv = math.sqrt(252 / 21 * sum(x * x for x in r)) * 100
    diffs.append(vx[d] ** 2 - rv ** 2)
dd = np.array(diffs); t64 = float(dd.mean() / (dd.std(ddof=1) / math.sqrt(len(dd))))
rows.append({"id": "6.4", "idea": "TLT variance premium: VXTLT^2 above next-21-session realised variance",
             "stat": f"mean {dd.mean():+.1f} vol pts^2, t {t64:+.2f}, {len(dd)} months, share positive {(dd > 0).mean():.2f}",
             "p": p_from_t(t64), "own_pass": t64 >= 2})
# 6.5
ry = {}
for x in rows_of("fred-DFII10"):
    v = x["value"]
    if v.get("value") is not None:
        d = dt.date.fromisoformat(v["day"]); ry[(d.year, d.month)] = v["value"]   # rows are in date order: last of month wins
gld = load("GLD"); gm = {}
for x in gld:
    gm[(x[0].year, x[0].month)] = x[3]
ks = sorted(set(ry) & set(gm)); X, Y = [], []
for j in range(1, len(ks) - 1):
    a, b, c = ks[j - 1], ks[j], ks[j + 1]
    if b[0] < 2005:
        continue
    X.append(ry[b] - ry[a]); Y.append((gm[c] / gm[b] - 1) * 100)
b65, t65 = ols_slope_t(Y, X)
rows.append({"id": "6.5", "idea": "real-yield change (DFII10) predicts GLD next month",
             "stat": f"slope {b65:+.2f}% per 1 pt, t {t65:+.2f}, {len(X)} months", "p": p_from_t(-t65), "own_pass": t65 <= -2})

for r in rows:
    print(r["id"], r["stat"], "" if r["p"] is None else f"p {r['p']:.3f}", "PASS" if r["own_pass"] else "fail")
if MODE == "score":
    allr = record(6, rows)
    print("tests", allr["n_tests"], "BH rank", allr["bh_cutoff_rank"], "recommended", [t["id"] for t in allr["tests"] if t["recommend"]])
