"""Program 2 batch 3 scorer (batch03.md)."""
import datetime as dt, json, math
from collections import defaultdict
import numpy as np
src = open("batch01.py").read().split("PAIRS = [")[0]; exec(src)   # helpers: rows_of, welch, load, record, p_from_t, ...
rows = []


def mt(x):
    x = np.asarray(x, float); return float(x.mean()), float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))), len(x)


def mom(monthly, y0, top):
    """monthly: {ym: {name: return}}; long top, short bottom by t-12..t-2."""
    ks = sorted(monthly); out = []
    for j in range(12, len(ks)):
        if ks[j][0] < y0:
            continue
        names = [n for n in monthly[ks[j]] if all(n in monthly[ks[i]] for i in range(j - 12, j - 1))]
        if len(names) < 2 * top:
            continue
        past = {n: np.prod([1 + monthly[ks[i]][n] for i in range(j - 12, j - 1)]) for n in names}
        o = sorted(names, key=lambda n: past[n])
        out.append(np.mean([monthly[ks[j]][n] for n in o[-top:]]) - np.mean([monthly[ks[j]][n] for n in o[:top]]))
    return out


# 3.1
ind = defaultdict(lambda: defaultdict(lambda: 1.0)); bad = defaultdict(set)
for x in rows_of("french-industry49-daily"):
    v = x["value"]; ym = (int(v["day"][:4]), int(v["day"][5:7]))
    for k, r in v.items():
        if k == "day":
            continue
        if r is None or r <= -99:
            bad[ym].add(k)
        else:
            ind[ym][k] *= 1 + r / 100
indm = {ym: {k: g - 1 for k, g in d.items() if k not in bad[ym]} for ym, d in ind.items()}
m, t, n = mt(mom(indm, 2000, 5))
rows.append({"id": "3.1", "idea": "industry momentum (49 industries, 12-1, top 5 - bottom 5), 2000-2026", "stat": f"{m*100:+.2f}% a month, t {t:+.2f}, {n} months",
             "p": p_from_t(t), "own_pass": t >= 2})
# 3.2
sec = {}
for s in ("XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"):
    r = load(s); last = {}
    for x in r:
        last[(x[0].year, x[0].month)] = x[3]
    ks = sorted(last)
    for i in range(1, len(ks) - 1):            # drop the possibly incomplete last month
        sec.setdefault(ks[i], {})[s] = last[ks[i]] / last[ks[i - 1]] - 1
m, t, n = mt(mom(sec, 2000, 3))
rows.append({"id": "3.2", "idea": "sector SPDR momentum (12-1, top 3 - bottom 3), 2000-2026", "stat": f"{m*100:+.2f}% a month, t {t:+.2f}, {n} months",
             "p": p_from_t(t), "own_pass": t >= 2})


def monthly_last(name):
    out = {}
    for x in rows_of(name):
        v = x["value"]
        if v.get("value") is not None:
            out[(int(v["day"][:4]), int(v["day"][5:7]))] = v["value"]
    return out


def rel(a_sym, b_sym):
    out = {}
    for s in (a_sym, b_sym):
        r = load(s); last = {}
        for x in r:
            last[(x[0].year, x[0].month)] = x[3]
        ks = sorted(last)
        out[s] = {ks[i]: last[ks[i]] / last[ks[i - 1]] - 1 for i in range(1, len(ks) - 1)}
    return {k: out[a_sym][k] - out[b_sym][k] for k in out[a_sym] if k in out[b_sym]}


def lead(sig, target, y0, rid, label):
    ks = sorted(sig); X, Y = [], []
    for i in range(1, len(ks)):
        m0, m1 = ks[i - 1], ks[i]
        nxt = (m1[0] + (m1[1] == 12), m1[1] % 12 + 1)
        if m1[0] >= y0 and nxt in target:
            X.append(sig[m1] - sig[m0]); Y.append(target[nxt] * 100)
    b, t = ols_slope_t(Y, X)
    rows.append({"id": rid, "idea": label, "stat": f"slope {b:+.2f}% per 1 pt, t {t:+.2f}, {len(X)} months", "p": p_from_t(t), "own_pass": t >= 2})


d10, d2, r10 = monthly_last("fred-DGS10"), monthly_last("fred-DGS2"), monthly_last("fred-DFII10")
lead({k: d10[k] - d2[k] for k in d10 if k in d2}, rel("XLF", "SPY"), 1999, "3.3", "curve steepening leads XLF minus SPY next month")
lead({k: d10[k] - r10[k] for k in d10 if k in r10}, rel("DBC", "SPY"), 2006, "3.4", "breakeven rise leads DBC minus SPY next month")
# 3.5 Polymarket sports favourites
ms = {}
for x in rows_of("polymarket-closed-markets"):
    v = x["value"]; ms[v["id"]] = v
hist = defaultdict(list)
for x in rows_of("polymarket-price-history-daily"):
    v = x["value"]; hist[v["market_id"]].append(v)
SP = ("nba", "fifwc", "premier", "champions", "nfl", "mlb", "nhl", "ufc")
res, cl = [], []
for mid, h in hist.items():
    v = ms.get(mid)
    if not v:
        continue
    ev = (v.get("events") or [{}])[0]; slug = ev.get("slug", "")
    if not slug.startswith(SP):
        continue
    try:
        toks = json.loads(v["clobTokenIds"]); pr = json.loads(v["outcomePrices"]); yes_won = float(pr[0]) > 0.5
        close = dt.datetime.fromisoformat(v["closedTime"].replace(" ", "T").replace("+00", "+00:00")).timestamp()
    except Exception:
        continue
    yh = [z for z in h if z["token"] == toks[0] and z["t"] <= close - 86400]
    if not yh:
        continue
    p = max(yh, key=lambda z: z["t"])["p"]
    if 0.60 <= p <= 0.90:
        res.append(float(yes_won) - p); cl.append(ev.get("id", slug))
if len(set(cl)) > 1:
    m, t, G = cluster_t(res, cl)
    rows.append({"id": "3.5", "idea": "Polymarket sports favourites (0.60-0.90, >= 24 h before close) under-priced", "stat": f"outcome - price {m:+.3f}, t {t:+.2f}, {len(res)} markets / {G} events",
                 "p": p_from_t(t), "own_pass": t >= 2})
else:
    rows.append({"id": "3.5", "idea": "Polymarket sports favourites", "stat": f"{len(res)} markets", "p": None, "own_pass": False})
for r in rows:
    print(r["id"], r["stat"], "" if r["p"] is None else f"p {r['p']:.3f}", "PASS" if r["own_pass"] else "fail")
a = record(3, rows)
print("program 2 tests", a["n_tests"], "BH rank", a["bh_cutoff_rank"], "| joint", a["joint_n"], a["joint_cutoff_rank"], "| recommended", [t["id"] for t in a["tests"] if t["recommend"]])
