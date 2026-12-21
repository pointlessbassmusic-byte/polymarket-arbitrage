"""Program 7 (DT-9a/b): one-day winners and losers across coins. See PROGRAM-7.md."""
import datetime as dt
import json
import sys
import time
import urllib.error
import urllib.request

import numpy as np

from experimental.daytrader.program1 import HERE, OUT, nw_t, p_one, holm, dsr

P7 = HERE / "data" / "p7"
COINS = "AAVE AVAX BAT BCH BTC CRV DOGE DOT ETH GRT LINK LTC MKR SHIB SOL SUSHI UNI XRP XTZ YFI".split()
START = dt.date(2020, 7, 1)
IS0, OOS0 = dt.date(2020, 8, 1), dt.date(2024, 1, 1)
K, COST, COST_HI = 3, 30.0, 50.0


def fetch(coin):
    f = P7 / f"{coin}.json"
    if f.exists():
        return json.loads(f.read_text())
    out = {}
    end = dt.datetime.now(dt.timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    today = end.date().isoformat()
    floor = dt.datetime(START.year, START.month, START.day, tzinfo=dt.timezone.utc)
    while end > floor:
        st = max(floor, end - dt.timedelta(days=299))
        url = (f"https://api.exchange.coinbase.com/products/{coin}-USD/candles?granularity=86400"
               f"&start={st.isoformat()}&end={end.isoformat()}")
        try:
            data = json.loads(urllib.request.urlopen(
                urllib.request.Request(url, headers={"User-Agent": "research-client"}), timeout=30).read())
        except urllib.error.HTTPError as e:
            if e.code == 429:
                time.sleep(3); continue
            raise
        for t, lo, hi, op, cl, vol in data:
            out[dt.datetime.fromtimestamp(t, dt.timezone.utc).date().isoformat()] = [cl, cl * vol]
        end = st - dt.timedelta(days=1)
        time.sleep(0.4)
    out.pop(today, None)
    P7.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(out, sort_keys=True))
    return out


def panel(data):
    days = sorted({d for v in data.values() for d in v})
    d0, d1 = dt.date.fromisoformat(days[0]), dt.date.fromisoformat(days[-1])
    cal = [d0 + dt.timedelta(days=i) for i in range((d1 - d0).days + 1)]
    px = np.full((len(cal), len(COINS)), np.nan); dv = px.copy()
    for j, c in enumerate(COINS):
        for i, d in enumerate(cal):
            v = data[c].get(d.isoformat())
            if v:
                px[i, j], dv[i, j] = v
    return cal, px, dv


def run(cal, px, dv, which, half=None, k=K):
    """Per day: (gross bp, fraction of names replaced, universe gross bp). which: 'top' or 'bottom'."""
    out = {}
    prev = None
    for t in range(31, len(cal)):
        ok = ~np.isnan(px[t - 31:t + 1]).any(axis=0)  # 30 days before d, plus d-... and d itself
        idx = np.where(ok)[0]
        if len(idx) < 10:
            prev = None
            continue
        uni = idx
        if half is not None:
            vol = dv[t - 30:t, idx].mean(axis=0)
            order = idx[np.argsort(-vol, kind="stable")]
            h = len(order) // 2
            uni = order[:h] if half == "large" else order[h:]
        sig = px[t - 1, uni] / px[t - 2, uni] - 1
        o = uni[np.argsort(sig, kind="stable")]
        pick = set((o[-k:] if which == "top" else o[:k]).tolist())
        ret = 1e4 * np.mean([px[t, j] / px[t - 1, j] - 1 for j in pick])
        new = 1.0 if prev is None else len(pick - prev) / k
        out[cal[t]] = (float(ret), new, float(1e4 * np.mean(px[t, idx] / px[t - 1, idx] - 1)))
        prev = pick
    return out


def stats(x):
    if len(x) < 30:
        return {"n": len(x)}
    a = np.array(x)
    return {"n": len(x), "mean_bp": round(float(a.mean()), 2), "t": round(nw_t(list(x)), 2),
            "hit": round(float((a > 0).mean()), 3), "worst_bp": round(float(a.min()), 1), "sd_bp": round(float(a.std()), 1)}


def claim(cal, px, dv, which):
    R = run(cal, px, dv, which)
    net = lambda r, c, lo, hi=dt.date(2100, 1, 1): [g - c * n for d, (g, n, u) in r.items() if lo <= d < hi]
    o = net(R, COST, OOS0)
    res = {"oos": stats(o), "oos_gross": stats(net(R, 0, OOS0)), "oos_50bp": stats(net(R, COST_HI, OOS0)),
           "in_sample": stats(net(R, COST, IS0, OOS0)), "in_sample_gross": stats(net(R, 0, IS0, OOS0)),
           "oos_excess_over_universe": stats([g - COST * n - u for d, (g, n, u) in R.items() if d >= OOS0]),
           "oos_universe_gross": stats([u for d, (g, n, u) in R.items() if d >= OOS0]),
           "oos_large_half": stats(net(run(cal, px, dv, which, "large", 2), COST, OOS0)),
           "oos_small_half": stats(net(run(cal, px, dv, which, "small", 2), COST, OOS0)),
           "oos_turnover": round(float(np.mean([n for d, (g, n, u) in R.items() if d >= OOS0])), 3),
           "dsr_n44": round(dsr(o, 44), 3),
           "by_year_net_bp": {str(y): round(float(np.mean(net(R, COST, dt.date(y, 1, 1), dt.date(y + 1, 1, 1)))), 1)
                              for y in range(2020, 2027)}}
    return res


def main():
    data = {c: fetch(c) for c in COINS}
    cal, px, dv = panel(data)
    out = {"days": [cal[0].isoformat(), cal[-1].isoformat()], "coin_days": {c: len(data[c]) for c in COINS},
           "DT-9a": claim(cal, px, dv, "top"), "DT-9b": claim(cal, px, dv, "bottom")}
    adj = holm({k: p_one(out[k]["oos"]["t"]) for k in ("DT-9a", "DT-9b")})
    out["verdicts"] = {}
    for k in ("DT-9a", "DT-9b"):
        r = out[k]
        checks = [bool(x) for x in (
            r["oos"]["mean_bp"] > 0 and adj[k] < 0.05, r["in_sample"]["mean_bp"] > 0,
            r["oos_excess_over_universe"]["mean_bp"] > 0 and r["oos_excess_over_universe"]["t"] >= 2,
            r["oos_large_half"]["mean_bp"] > 0 and r["oos_small_half"]["mean_bp"] > 0, r["dsr_n44"] >= 0.95)]
        v = "supported" if all(checks) else ("not_supported" if r["oos"]["mean_bp"] <= 0 or r["oos"]["t"] < 1 else "inconclusive")
        out["verdicts"][k] = {"verdict": v, "holm_p": round(adj[k], 4), "checks": checks}
    (OUT / "program7.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    sys.exit(main())
