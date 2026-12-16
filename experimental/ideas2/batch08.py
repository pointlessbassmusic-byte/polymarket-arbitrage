"""Program 2 batch 8 scorer (batch08.md)."""
import datetime as dt, gzip, json, math, os
import numpy as np
exec(open("batch01.py").read().split("FOMC = sorted")[0])   # rows_of, welch, record, stats


def ohlc(sym, y0):
    out = []
    with gzip.open(os.path.join(ROOT, f"mandel/archive/data/daily-history-{sym}.jsonl.gz"), "rt") as f:
        for l in f:
            v = json.loads(l)["value"]
            if None in (v.get("high"), v.get("low"), v.get("close"), v.get("adjclose")) or v["close"] <= 0:
                continue
            d = dt.datetime.fromtimestamp(v["t"], dt.timezone.utc).date()
            if y0 <= d.year and d <= dt.date(2026, 9, 30):
                out.append((d, v["high"], v["low"], v["close"], v["adjclose"]))
    out.sort(); return out


def ibs_excess(sym, y0):
    r = ohlc(sym, y0); ex, dates = [], []
    nxt = [(r[i + 1][4] / r[i][4] - 1) * 1e4 for i in range(len(r) - 1)]
    mu = float(np.mean(nxt))
    for i in range(len(r) - 1):
        h, l, c = r[i][1], r[i][2], r[i][3]
        if h > l and (c - l) / (h - l) < 0.2:
            ex.append(nxt[i] - mu); dates.append(r[i][0])
    return ex, dates


rows = []
ex, ds = [], []
for s in ("XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"):
    e, d = ibs_excess(s, 2000); ex += e; ds += d
m, t, G = cluster_t(ex, ds)
rows.append({"id": "8.1", "idea": "IBS < 0.2 reversal on sector SPDRs pooled (variation of T-332)", "stat": f"next-day excess {m:+.2f} bp, t {t:+.2f}, {len(ex)} signals / {G} dates",
             "p": p_from_t(t), "own_pass": t >= 2})
for rid, s, y0 in (("8.2", "TLT", 2003), ("8.3", "GLD", 2005)):
    e, _ = ibs_excess(s, y0); e = np.array(e); t = float(e.mean() / (e.std(ddof=1) / math.sqrt(len(e))))
    rows.append({"id": rid, "idea": f"IBS < 0.2 reversal on {s} (variation of T-332)", "stat": f"next-day excess {e.mean():+.2f} bp, t {t:+.2f}, {len(e)} signals",
                 "p": p_from_t(t), "own_pass": t >= 2})


def idx(name):
    return {dt.date.fromisoformat(x["value"]["day"]): x["value"]["close"] for x in rows_of(name) if x["value"].get("close")}


vix = idx("cboe-VIX-history")
for rid, name, y0 in (("8.4", "cboe-OVX-history", 2010), ("8.5", "cboe-VXTLT-history", 2008)):
    o = idx(name); ds_ = sorted(d for d in o if d in vix)
    lr = np.array([math.log(o[d] / vix[d]) for d in ds_]); X, Y = [], []
    i = 252
    while i + 20 < len(ds_):
        if ds_[i].year >= y0:
            w = lr[i - 252:i]; z = (lr[i] - w.mean()) / w.std(ddof=1)
            X.append(z); Y.append(lr[i + 20] - lr[i])
        i += 20
    b, t = ols_slope_t(Y, X)
    rows.append({"id": rid, "idea": f"{name.split('-')[1]}/VIX ratio reversion (variation of T-514)", "stat": f"slope {b:+.4f} per z, t {t:+.2f}, {len(X)} windows",
                 "p": p_from_t(-t), "own_pass": t <= -2})
for r in rows:
    assert r["p"] == r["p"] and "nan" not in r["stat"], r     # finite p and non-empty groups (PROGRAM rule)
    print(r["id"], r["stat"], f"p {r['p']:.3f}", "PASS" if r["own_pass"] else "fail")
a = record(8, rows)
print("program 2 tests", a["n_tests"], "BH rank", a["bh_cutoff_rank"], "| joint", a["joint_n"], a["joint_cutoff_rank"], "| recommended", [t["id"] for t in a["tests"] if t["recommend"]])
