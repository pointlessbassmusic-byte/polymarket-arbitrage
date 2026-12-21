"""Program 19 (DT-21): hourly shocks in coins. See PROGRAM-19.md.

  python3 -m experimental.daytrader.program19 fetch
  python3 -m experimental.daytrader.program19
"""
import datetime as dt
import json
import sys
import time
import urllib.error
import urllib.request

import numpy as np

from experimental.daytrader.program1 import HERE, OUT, nw_t, p_one, holm, dsr

P = HERE / "data" / "p19"
MAIN = ["BTC", "ETH", "SOL"]
SECOND = ["LTC", "LINK", "BCH", "DOGE", "AVAX", "UNI"]
T0 = dt.datetime(2019, 1, 1, tzinfo=dt.timezone.utc)
T1 = dt.datetime(2026, 12, 21, tzinfo=dt.timezone.utc)
OOS0 = int(dt.datetime(2024, 1, 1, tzinfo=dt.timezone.utc).timestamp())
COST, N_TRIALS, WIN = 50.0, 1148, 720


def fetch(coin):
    f = P / f"{coin}.json"
    if f.exists():
        return
    out, end = {}, T1
    while end > T0:
        st = max(T0, end - dt.timedelta(hours=299))
        url = (f"https://api.exchange.coinbase.com/products/{coin}-USD/candles?granularity=3600"
               f"&start={st.isoformat()}&end={end.isoformat()}")
        try:
            data = json.loads(urllib.request.urlopen(
                urllib.request.Request(url, headers={"User-Agent": "research-client"}), timeout=30).read())
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(3); continue
            if e.code == 404:
                break
            raise
        except (urllib.error.URLError, TimeoutError):
            time.sleep(5); continue
        for t, lo, hi, op, cl, vol in data:
            out[int(t)] = cl
        end = st - dt.timedelta(hours=1)
        time.sleep(0.2)
    P.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(sorted(out.items())))
    print(coin, len(out), flush=True)


def load(coin):
    a = np.array(json.loads((P / f"{coin}.json").read_text()), float)
    return a[:, 0].astype(np.int64), a[:, 1]


def trades(ts, px, direction, k, h):
    """[(entry ts, bp)]; consecutive candles only count as an hourly return when 3600 s apart."""
    r = np.diff(np.log(px)); ok = np.diff(ts) == 3600
    r = np.where(ok, r, np.nan)
    out, i, n = [], WIN, len(r)
    while i < n - h - 1:
        w = r[i - WIN:i]
        if r[i] == r[i] and np.isfinite(w).sum() > WIN * 0.9:
            s = np.nanstd(w)
            if (direction == "down" and r[i] <= -k * s) or (direction == "up" and r[i] >= k * s):
                j = int(np.searchsorted(ts, ts[i + 1] + h * 3600))
                if j < len(ts):
                    out.append((int(ts[i + 1]), 1e4 * float(np.log(px[j] / px[i + 1]))))
                    i = max(j - 1, i + 1)
                    continue
        i += 1
    return out


def daily(T, lo, hi):
    by = {}
    for tr in T.values():
        for t, r in tr:
            if lo <= t < hi:
                by.setdefault(t // 86400, []).append(r)
    return [float(np.mean(v)) for _, v in sorted(by.items())]


def st(x, cost=COST):
    x = np.asarray(x, float) - cost
    if len(x) < 30:
        return {"n": int(len(x))}
    return {"n": int(len(x)), "mean_bp": round(float(x.mean()), 1), "gross_bp": round(float(x.mean() + cost), 1),
            "t": round(float(nw_t(list(x))), 2), "hit": round(float((x > 0).mean()), 3)}


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "fetch":
        for c in MAIN + SECOND:
            fetch(c)
        return
    Dm = {c: load(c) for c in MAIN + SECOND}
    cands = {}
    for direction in ("down", "up"):
        for k in (3, 5):
            for h in (1, 4, 12, 24):
                T = {c: trades(*Dm[c], direction, k, h) for c in MAIN}
                cands[(direction, k, h)] = (T, st(daily(T, 0, OOS0)))
    lab = lambda key: f"{key[0]} {key[1]} sigma, hold {key[2]}h"
    out = {"in_sample": {lab(k): v[1] for k, v in cands.items()}, "picked": []}
    picked = []
    for direction in ("down", "up"):
        ok = [k for k, v in cands.items() if k[0] == direction and v[1].get("mean_bp", -1) > 0 and v[1].get("t", 0) >= 3 and v[1]["n"] >= 100]
        if ok:
            picked.append(max(ok, key=lambda k: cands[k][1]["t"]))
    res = {}
    for key in picked:
        T = cands[key][0]
        oo = daily(T, OOS0, 10**12)
        sec = daily({c: trades(*Dm[c], *key) for c in SECOND}, OOS0, 10**12)
        per = {c: round(float(np.mean([r for t, r in T[c] if t >= OOS0] or [np.nan])) - COST, 1) for c in MAIN}
        res[lab(key)] = {"oos": st(oo), "oos_30bp": st(oo, 30), "per_coin_net_bp": per, "second_universe": st(sec),
                         f"dsr_n{N_TRIALS}": round(dsr([v - COST for v in oo], N_TRIALS), 3)}
    adj = holm({k: p_one(v["oos"].get("t", 0)) for k, v in res.items()}) if res else {}
    for k, v in res.items():
        v["holm_p"] = round(adj[k], 4)
        v["confirmed"] = bool(v["oos"].get("mean_bp", -1) > 0 and v["holm_p"] < 0.05 and sum(x > 0 for x in v["per_coin_net_bp"].values()) >= 2
                              and v["second_universe"].get("mean_bp", -1) > 0)
    out["picked"] = res
    out["verdict"] = "see picked" if res else "not supported (nothing passes in sample; out of sample not read)"
    (OUT / "program19.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    sys.exit(main())
