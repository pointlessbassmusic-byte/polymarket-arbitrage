"""daytrader program 1 harness (pre-registered in PROGRAM-1.md, registry.json).

Usage: python3 -m experimental.daytrader.program1 [--fetch-crypto]
Writes experimental/daytrader/out/program1.json and prints a summary.
"""
from __future__ import annotations

import datetime as dt
import gzip
import json
import math
import random
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ARCH = ROOT / "mandel" / "archive" / "data"
HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
START = "2001-04-09"
COST, COST_HI = 2e-4, 4e-4
CCOST, CCOST_HI = 30e-4, 50e-4
ETFS = ["SPY", "QQQ", "IWM"]
N_TRIALS = 7


def rows(name):
    with gzip.open(ARCH / f"{name}.jsonl.gz", "rt") as f:
        for line in f:
            yield json.loads(line)


def daily(sym):
    out = {}
    for r in rows(f"daily-history-{sym}"):
        v = r["value"]
        d = r["observed_at"][:10]
        if not v.get("open") or not v.get("close") or v.get("volume", 0) == 0:
            continue
        out[d] = (v["open"], v["high"], v["low"], v["close"])
    return out


def cboe(key):
    return {r["value"]["day"]: r["value"]["close"] for r in rows(f"cboe-{key}-history")}


# ---------- statistics ----------

def mean(x):
    return sum(x) / len(x) if x else float("nan")


def nw_t(x, lags=5):
    n = len(x)
    if n < 3:
        return float("nan")
    m = mean(x)
    e = [v - m for v in x]
    g0 = sum(v * v for v in e) / n
    s = g0
    for L in range(1, min(lags, n - 1) + 1):
        g = sum(e[i] * e[i - L] for i in range(L, n)) / n
        s += 2 * (1 - L / (lags + 1)) * g
    return m / math.sqrt(s / n) if s > 0 else float("nan")


def plain_t(x):
    return nw_t(x, 0)


def welch_t(a, b):
    ma, mb = mean(a), mean(b)
    va = sum((v - ma) ** 2 for v in a) / (len(a) - 1)
    vb = sum((v - mb) ** 2 for v in b) / (len(b) - 1)
    return (ma - mb) / math.sqrt(va / len(a) + vb / len(b))


def p_one(t):
    return 0.5 * math.erfc(t / math.sqrt(2)) if t == t else 1.0


def holm(ps):
    order = sorted(ps, key=lambda k: ps[k])
    adj, run = {}, 0.0
    m = len(order)
    for i, k in enumerate(order):
        run = max(run, min(1.0, (m - i) * ps[k]))
        adj[k] = run
    return adj


def dsr(x, n_trials):
    """Deflated Sharpe (Bailey-Lopez de Prado) of per-trade returns, trials = n_trials, SR var ~ 1/n."""
    n = len(x)
    m = mean(x)
    sd = math.sqrt(sum((v - m) ** 2 for v in x) / (n - 1))
    sr = m / sd
    sk = sum(((v - m) / sd) ** 3 for v in x) / n
    ku = sum(((v - m) / sd) ** 4 for v in x) / n
    emc = 0.5772156649
    from statistics import NormalDist
    nd = NormalDist()
    sr0 = math.sqrt(1 / n) * ((1 - emc) * nd.inv_cdf(1 - 1 / n_trials) + emc * nd.inv_cdf(1 - 1 / (n_trials * math.e)))
    z = (sr - sr0) * math.sqrt(n - 1) / math.sqrt(1 - sk * sr + (ku - 1) / 4 * sr * sr)
    return nd.cdf(z)


# ---------- calendars ----------

def third_friday(y, m):
    d = dt.date(y, m, 15)
    return d + dt.timedelta(days=(4 - d.weekday()) % 7)


def opex_week_days(days):
    out = set()
    for d in days:
        D = dt.date.fromisoformat(d)
        tf = third_friday(D.year, D.month)
        if tf - dt.timedelta(days=4) <= D <= tf:
            out.add(d)
    return out


def tom_days(days):
    out = set()
    for i, d in enumerate(days):
        if i + 1 < len(days) and days[i + 1][:7] != d[:7]:
            out.add(d)  # day -1
            for k in range(1, 4):
                if i + k < len(days):
                    out.add(days[i + k])
    return out


def fomc_days():
    return {r["value"]["decision_day"] for r in rows("fomc-meetings") if r["value"].get("scheduled")}


def macro_days():
    s = {r["value"]["day"] for r in rows("macro-release-cpi")}
    s |= {r["value"]["realtime_start"] for r in rows("alfred-UNRATE") if r["value"].get("realtime_start")}
    return s


# ---------- DT-1 ----------

def evaluate(signal_sets, bars, all_days, cost, label):
    res = {}
    for key, sig in signal_sets.items():
        sig_days = [d for d in all_days if d in sig[0]]
        non_days = [d for d in all_days if d not in sig[0] and d >= sig[1]]
        sig_days = [d for d in sig_days if d >= sig[1]]

        def basket(d):
            v = [bars[s][d][3] / bars[s][d][0] - 1 for s in ETFS if d in bars[s]]
            return mean(v) if v else None

        def sig_for(s):
            # per-ETF signal set (IBS is per ETF)
            return sig[2][s] if sig[2] else sig[0]

        g = [(d, basket(d)) for d in sig_days]
        g = [(d, v) for d, v in g if v is not None]
        if sig[2]:  # per-ETF signal: basket = mean over ETFs signalled that day
            g = []
            for d in all_days:
                if d < sig[1]:
                    continue
                v = [bars[s][d][3] / bars[s][d][0] - 1 for s in ETFS if d in bars[s] and d in sig[2][s]]
                if v:
                    g.append((d, mean(v)))
            sig_dayset = {d for d, _ in g}
            non_days = [d for d in all_days if d >= sig[1] and d not in sig_dayset]
        gross = [v for _, v in g]
        net = [v - cost for v in gross]
        non = [basket(d) for d in non_days]
        non = [v for v in non if v is not None]
        half = len(net) // 2
        per_etf = {}
        for s in ETFS:
            ss = sig_for(s)
            x = [bars[s][d][3] / bars[s][d][0] - 1 - cost for d in all_days if d >= sig[1] and d in ss and d in bars[s]]
            per_etf[s] = {"n": len(x), "net_bp": round(1e4 * mean(x), 2), "t": round(nw_t(x), 2)}
        post17 = [v for (d, v) in g if d >= "2017-01-01"]
        t = nw_t(net)
        res[key] = {
            "n": len(net), "net_bp": round(1e4 * mean(net), 2), "t_nw": round(t, 2), "p_one": p_one(t),
            "gross_bp": round(1e4 * mean(gross), 2), "non_signal_gross_bp": round(1e4 * mean(non), 2),
            "welch_t_sig_vs_non": round(welch_t(gross, non), 2),
            "half1_net_bp": round(1e4 * mean(net[:half]), 2), "half2_net_bp": round(1e4 * mean(net[half:]), 2),
            "half_split_date": g[half][0] if g else None,
            "post2017_net_bp": round(1e4 * (mean(post17) - cost), 2), "post2017_n": len(post17),
            "hit": round(sum(v > 0 for v in net) / len(net), 3), "worst_bp": round(1e4 * min(net), 1),
            "per_etf": per_etf, "dsr_n7": round(dsr(net, N_TRIALS), 3),
            "start": sig[1],
        }
    return res


def verdict_dt1(r, padj):
    passes = [
        r["net_bp"] > 0 and padj < 0.05,
        r["half1_net_bp"] > 0 and r["half2_net_bp"] > 0,
        sum(v["net_bp"] > 0 for v in r["per_etf"].values()) >= 2,
        r["welch_t_sig_vs_non"] > 0,
        r["n"] >= 150,
    ]
    if all(passes):
        return "supported", passes
    if r["net_bp"] <= 0 or r["t_nw"] < 1:
        return "not_supported", passes
    return "inconclusive", passes


# ---------- crypto ----------

def coinbase_daily(product, cache):
    if cache.exists():
        return json.loads(cache.read_text())
    out = {}
    end = dt.datetime.now(dt.timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
    start_floor = dt.datetime(2015, 1, 1, tzinfo=dt.timezone.utc)
    while end > start_floor:
        st = end - dt.timedelta(days=299)
        url = (f"https://api.exchange.coinbase.com/products/{product}/candles?granularity=86400"
               f"&start={st.isoformat()}&end={end.isoformat()}")
        req = urllib.request.Request(url, headers={"User-Agent": "research-client"})
        data = json.loads(urllib.request.urlopen(req, timeout=30).read())
        if not data:
            break
        for t, lo, hi, op, cl, vol in data:
            d = dt.datetime.fromtimestamp(t, dt.timezone.utc).date().isoformat()
            out[d] = [op, hi, lo, cl, vol]
        end = st - dt.timedelta(days=1)
        time.sleep(0.4)
    today = dt.datetime.now(dt.timezone.utc).date().isoformat()
    out.pop(today, None)  # incomplete day
    cache.parent.mkdir(parents=True, exist_ok=True)
    cache.write_text(json.dumps(out, sort_keys=True))
    return out


def monday_test(bars, cost):
    days = sorted(bars)
    mon = [(d, bars[d][3] / bars[d][0] - 1) for d in days if dt.date.fromisoformat(d).weekday() == 0]
    rest = [bars[d][3] / bars[d][0] - 1 for d in days if dt.date.fromisoformat(d).weekday() != 0]
    g = [v for _, v in mon]
    net = [v - cost for v in g]
    h = len(net) // 2
    t = plain_t(net)
    return {"n": len(net), "first": mon[0][0], "last": mon[-1][0], "net_bp": round(1e4 * mean(net), 1),
            "t": round(t, 2), "p_one": p_one(t), "gross_bp": round(1e4 * mean(g), 1),
            "rest_gross_bp": round(1e4 * mean(rest), 1), "welch_t_mon_vs_rest": round(welch_t(g, rest), 2),
            "half1_net_bp": round(1e4 * mean(net[:h]), 1), "half2_net_bp": round(1e4 * mean(net[h:]), 1),
            "half_split_date": mon[h][0], "dsr_n7": round(dsr(net, N_TRIALS), 3)}


def main():
    bars = {s: daily(s) for s in ETFS}
    all_days = sorted(d for d in set().union(*[set(b) for b in bars.values()]) if d >= START)
    vix, vix3m = cboe("VIX"), cboe("VIX3M")
    prev = {all_days[i]: all_days[i - 1] for i in range(1, len(all_days))}

    ibs = {}
    for s in ETFS:
        ibs[s] = set()
        for d in all_days:
            p = prev.get(d)
            if p and p in bars[s]:
                o, h, l, c = bars[s][p]
                if h > l and (c - l) / (h - l) < 0.2:
                    ibs[s].add(d)
    back = {d for d in all_days if prev.get(d) in vix and prev.get(d) in vix3m and vix[prev[d]] / vix3m[prev[d]] >= 1.0}
    vstart = min(d for d in all_days if prev.get(d) in vix3m)
    rng = random.Random(20261221)
    placebo = {d for d in all_days if rng.random() < 0.2}
    signals = {
        "DT-1a": (set(), START, ibs),
        "DT-1b": (back, vstart, None),
        "DT-1c": (fomc_days(), START, None),
        "DT-1d": (macro_days(), START, None),
        "DT-1e": (opex_week_days(all_days), START, None),
        "DT-1f": (tom_days(all_days), START, None),
        "placebo": (placebo, START, None),
    }
    dt1 = evaluate(signals, bars, all_days, COST, "2bp")
    dt1_hi = evaluate(signals, bars, all_days, COST_HI, "4bp")
    # unconditional daytime and overnight for reference
    allday = [mean([bars[s][d][3] / bars[s][d][0] - 1 for s in ETFS if d in bars[s]]) for d in all_days]

    crypto = {}
    if "--fetch-crypto" in sys.argv or (OUT / "coinbase-ETH-USD-daily.json").exists():
        eth = coinbase_daily("ETH-USD", OUT / "coinbase-ETH-USD-daily.json")
        btc = coinbase_daily("BTC-USD", OUT / "coinbase-BTC-USD-daily.json")
        crypto = {"DT-3a": monday_test(eth, CCOST), "ETH_50bp": monday_test(eth, CCOST_HI),
                  "BTC_30bp": monday_test(btc, CCOST), "BTC_50bp": monday_test(btc, CCOST_HI)}

    ps = {k: v["p_one"] for k, v in dt1.items() if k != "placebo"}
    if "DT-3a" in crypto:
        ps["DT-3a"] = crypto["DT-3a"]["p_one"]
    adj = holm(ps)
    verdicts = {}
    for k, v in dt1.items():
        if k == "placebo":
            continue
        verdicts[k], checks = verdict_dt1(v, adj[k])
        v["holm_p"] = round(adj[k], 4)
        v["checks"] = checks
    pv, _ = verdict_dt1(dt1["placebo"], dt1["placebo"]["p_one"] * N_TRIALS)
    if "DT-3a" in crypto:
        c = crypto["DT-3a"]
        c["holm_p"] = round(adj["DT-3a"], 4)
        checks = [c["net_bp"] > 0 and adj["DT-3a"] < 0.05, c["half1_net_bp"] > 0 and c["half2_net_bp"] > 0,
                  c["welch_t_mon_vs_rest"] > 0, c["n"] >= 300]
        verdicts["DT-3a"] = "supported" if all(checks) else ("not_supported" if c["net_bp"] <= 0 or c["t"] < 1 else "inconclusive")
        c["checks"] = checks
    out = {"window": [all_days[0], all_days[-1]], "n_days": len(all_days),
           "unconditional_daytime_gross_bp": round(1e4 * mean(allday), 2),
           "unconditional_daytime_t": round(nw_t(allday), 2),
           "dt1_2bp": dt1, "dt1_4bp": {k: {kk: v[kk] for kk in ("n", "net_bp", "t_nw")} for k, v in dt1_hi.items()},
           "crypto": crypto, "verdicts": verdicts, "placebo_verdict": pv,
           "harness_ok": pv != "supported"}
    OUT.mkdir(exist_ok=True)
    (OUT / "program1.json").write_text(json.dumps(out, indent=1, default=str))
    print(json.dumps({k: out[k] for k in ("window", "n_days", "unconditional_daytime_gross_bp", "unconditional_daytime_t", "verdicts", "placebo_verdict")}, indent=1))
    for k, v in dt1.items():
        print(k, {kk: v[kk] for kk in ("n", "net_bp", "t_nw", "gross_bp", "non_signal_gross_bp", "welch_t_sig_vs_non", "half1_net_bp", "half2_net_bp", "post2017_net_bp", "hit", "dsr_n7")}, v.get("holm_p"), {s: (e["net_bp"], e["t"]) for s, e in v["per_etf"].items()}, "4bp:", dt1_hi[k]["net_bp"])
    for k, v in crypto.items():
        print(k, v)


if __name__ == "__main__":
    main()
