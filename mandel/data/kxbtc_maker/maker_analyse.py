# ruff: noqa
# T-933 script (keyless Kalshi reads). The ticker list and windows come from a private trade record kept out of git.
import os
import json, math, re, datetime as dt, zoneinfo, numpy as np, pandas as pd
NY = zoneinfo.ZoneInfo("America/New_York")
MON = {m: i + 1 for i, m in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split())}
def expiry_ts(ticker):
    m = re.match(r"KXBTC(15M|D)-(\d\d)([A-Z]{3})(\d\d)(\d\d)(\d\d)?", ticker)
    if not m: return np.nan
    hh, mm = int(m.group(5)), int(m.group(6) or 0)
    return dt.datetime(2000 + int(m.group(2)), MON[m.group(3)], int(m.group(4)), hh, mm, tzinfo=NY).timestamp()
from pathlib import Path
R = Path(os.environ.get("MANDEL_TRADES_DIR", "mandel/ml_data/user_trades"))
def px(c, k):
    v = c.get(k) or {}; x = v.get("close_dollars", v.get("close"))
    return float(x) if x not in (None, "") else np.nan
C = {}
for l in (R / "candles.jsonl").read_text().splitlines():
    j = json.loads(l)
    a = np.array(sorted((int(c["end_period_ts"]), px(c, "yes_bid"), px(c, "yes_ask")) for c in j["candles"]), dtype=float)
    C[j["ticker"]] = a
spot = {int(k): v for k, v in json.load(open(R / "btc_spot_1m.json")).items()}
sts = np.array(sorted(spot)); spx = np.array([spot[t] for t in sts])
def sp(t):
    i = np.searchsorted(sts, t, side="right") - 1
    return spx[i] if i >= 0 and t - sts[i] <= 120 else np.nan
def mid_after(a, t):
    i = np.searchsorted(a[:, 0], t, side="left")
    if i >= len(a) or a[i, 0] - t > 180: return np.nan
    b, k = a[i, 1], a[i, 2]
    return (b + k) / 2 if b > 0 and k > b else np.nan
rows = []
for l in (R / "public_trades.jsonl").read_text().splitlines():
    j = json.loads(l); a = C.get(j["ticker"])
    if a is None or not len(a): continue
    ser = j["ticker"].split("-")[0]
    for x in j["trades"]:
        t = int(pd.Timestamp(x["created_time"]).timestamp()); y = float(x["yes_price_dollars"]); n = float(x["count_fp"])
        s = 1 if x["taker_side"] == "yes" else -1            # maker is short the taker's side
        r = {"ticker": j["ticker"], "series": ser, "t": t, "n": n, "y": y, "taker": x["taker_side"]}
        p_maker = y if s == 1 else 1 - y                       # price the maker sold the taker's side at, in taker-side terms
        fee = 0.0175 * y * (1 - y)
        r["tte"] = (expiry_ts(j["ticker"]) - t) / 60
        r["fee_c"] = 100 * fee
        for h in (1, 5, 15):
            m = mid_after(a, t + 60 * h)
            mt = m if s == 1 else 1 - m                        # taker-side mid
            r[f"mk{h}"] = 100 * (p_maker - mt - fee) if m == m else np.nan
        pre = sp(t) and 1e4 * math.log(sp(t) / sp(t - 300)) if sp(t) == sp(t) and sp(t - 300) == sp(t - 300) else np.nan
        r["chase"] = (s * pre) >= 5 if pre == pre else None
        r["pb"] = y
        rows.append(r)
o = pd.DataFrame(rows).drop_duplicates()
print("public trades:", len(o), "tickers:", o.ticker.nunique())
def wm(x, col):
    x = x[x[col].notna()]
    if len(x) < 30: return f"n {len(x)}"
    m = np.average(x[col], weights=x.n); g = ((x[col] - m) * x.n).groupby(x.ticker).sum(); se = np.sqrt((g ** 2).sum()) / x.n.sum()
    return f"{m:+.2f}c (t {m / se:.1f}, n {len(x)})"
for name, x in [("ALL", o), ("KXBTCD", o[o.series == "KXBTCD"]), ("KXBTC15M", o[o.series == "KXBTC15M"])]:
    print(f"{name:9s} +1m {wm(x,'mk1')}  +5m {wm(x,'mk5')}  +15m {wm(x,'mk15')}")
print("by taker chasing a >=5bp 5-min spot move:")
for k, x in o.groupby("chase", dropna=True): print("  chase" if k else "  other", "+5m", wm(x, "mk5"))
o["pbin"] = pd.cut(o.pb, [0, .1, .3, .5, .7, .9, 1])
for k, x in o.groupby("pbin", observed=True): print("  yes price", k, "+5m", wm(x, "mk5"))
o["sz"] = pd.cut(o.n, [0, 10, 100, 1e9])
for k, x in o.groupby("sz", observed=True): print("  size", k, "+5m", wm(x, "mk5"))

o["tb"] = pd.cut(o.tte, [-1e9, 1, 5, 15, 60, 1e9])
for k, x in o.groupby("tb", observed=True): print("  minutes to expiry", k, "+5m", wm(x, "mk5"))
# reported variants (verifier 2026-12-21): the series' own maker fee is 0; mid-priced prints away from the last minute; hour clusters
o["mk5_nofee"] = o.mk5 + o.fee_c
print("fee 0 variant  +5m", wm(o, "mk5_nofee"))
v = o[(o.pb >= 0.10) & (o.pb <= 0.90) & (o.tte > 1)]
print("price 0.10-0.90, > 1 min to expiry  +5m", wm(v, "mk5"), " fee 0:", wm(v, "mk5_nofee"))
def wm_hour(x, col):
    x = x[x[col].notna()]; m = np.average(x[col], weights=x.n)
    g = ((x[col] - m) * x.n).groupby(x.t // 3600).sum(); se = np.sqrt((g ** 2).sum()) / x.n.sum()
    return f"{m:+.2f}c (hour-clustered t {m / se:.1f}, hours {len(g)})"
print("ALL +5m, clustered by UTC hour:", wm_hour(o, "mk5"))
print("tte check:", o.tte.describe().round(1).to_dict())
