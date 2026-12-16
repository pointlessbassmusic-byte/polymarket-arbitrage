"""Batch 8 (batch08.md). `python3 batch08.py fetch` downloads the Kalshi candles; `python3 batch08.py score` scores."""
import os, sys
MODE8 = sys.argv[1] if len(sys.argv) > 1 else "score"
sys.argv = sys.argv[:1] + ["helpers"]
HERE = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(HERE, "batch07.py")).read().split('if MODE == "fetch"')[0])   # helpers: ladder, pick, at, rows_of, et_epoch, ET
import numpy as np   # noqa: E402
RNG = np.random.default_rng(20261216)
FOMC = {dt.date.fromisoformat(x["value"]["decision_day"]) for x in rows_of("fomc-meetings")
        if x["value"].get("scheduled") and not x["value"].get("future")}
OFFS = (-2, -1, 1, 2)


def plan81():
    eur = {dt.date.fromisoformat(x["value"]["day"]): x["value"]["usd_per_unit"] for x in rows_of("fx-spot-g10")
           if x["value"]["ccy"] == "EUR" and x["value"].get("usd_per_unit")}
    eurd = sorted(eur); cand = []
    for e, v in sorted(ladder("KXEURUSD").items()):
        d = v["d"]
        if v["hour"] != 10 or d in FOMC or any(0 < (f - d).days <= 3 for f in FOMC):
            continue
        prev = max((x for x in eurd if x < d), default=None)
        if prev is None or (d - prev).days > 4 or et_epoch(prev, 15) < v["open"]:
            continue
        cand.append({"event": e, "D": v["D"], "T": et_epoch(prev, 15), "ref": eur[prev], "buy": pick(v["bk"], eur[prev], OFFS), "key": str(d)})
    return [cand[i] for i in sorted(RNG.choice(len(cand), 30, replace=False))]


def plan82():
    ief = [x[0] for x in load("IEF")]
    y10 = {dt.date.fromisoformat(x["value"]["day"]): x["value"]["value"] for x in rows_of("fred-DGS10") if x["value"].get("value") is not None}
    last = {ief[i] for i in range(len(ief) - 1) if ief[i].month != ief[i + 1].month}
    lastweeks = {d.isocalendar()[:2] for d in last}
    cand = []
    for e, v in sorted(ladder("KXTNOTEW").items()):
        d = v["d"]
        if d.isocalendar()[:2] in lastweeks or d not in ief:
            continue
        i = ief.index(d)
        if i < 4:
            continue
        d0 = ief[i - 3]; prev = max((x for x in y10 if x < d0), default=None)
        T = et_epoch(d0, 15)
        if prev is None or T < v["open"]:
            continue
        cand.append({"event": e, "D": v["D"], "T": T, "ref": y10[prev], "buy": pick(v["bk"], y10[prev], OFFS), "key": str(d)})
    return [cand[i] for i in sorted(RNG.choice(len(cand), 30, replace=False))]


P81, P82 = plan81(), plan82()
if MODE8 == "fetch":
    for name, series, p in (("8.1", "KXEURUSD", P81), ("8.2", "KXTNOTEW", P82)):
        print(name, "events", len(p), "markets", sum(len(x["buy"]) for x in p), flush=True)
        for x in p:
            for m in x["buy"]:
                K.candles(series, m, x["D"])
    print("done", flush=True); sys.exit()

rows = []
from overlooked import beta_ppf   # noqa: E402
for rid, idea, series, p in (("8.1", "inverse of 7.1 on fresh days: sell off-centre EUR/USD buckets (NO, book gate)", "KXEURUSD", P81),
                             ("8.2", "inverse of 7.2 on fresh weeks: sell off-centre 10Y buckets (NO, book gate)", "KXTNOTEW", P82)):
    r, c, prices = [], [], []
    for x in p:
        for m in x["buy"]:
            b, a = at(K.candles(series, m, x["D"]), x["T"])
            if b is None or a is None or a - b >= 0.05:
                continue
            na = 1 - b
            if na > 0.97:
                continue
            r.append((1.0 if m["result"] == "no" else 0.0) / (na + K.fee(na)) - 1); c.append(x["key"]); prices.append(na)
    losses = sum(1 for v in r if v < 0)
    if len(set(c)) > 1:
        mm, t, G = cluster_t(r, c)
        ub = beta_ppf(0.95, losses + 0.5, len(r) - losses + 0.5); be = 1 - float(np.mean([pp + K.fee(pp) for pp in prices]))
        ok = (t >= 2) if losses else (ub < be)
        rows.append({"id": rid, "idea": idea, "stat": f"return {mm*100:+.2f}% per $, t {t:+.2f}, {len(r)} buys / {G} days, {losses} losses; "
                     f"Jeffreys upper loss {ub:.3f} vs breakeven {be:.3f}", "p": p_from_t(t) if losses else None, "own_pass": bool(ok)})
    else:
        rows.append({"id": rid, "idea": idea, "stat": f"{len(r)} buys passed the gate", "p": None, "own_pass": False})


def welch(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    se = math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return float(a.mean() - b.mean()), float((a.mean() - b.mean()) / se)


# 8.3 EFA - SPY on FOMC days
spy = {x[0]: x[3] for x in load("SPY")}; efa = load("EFA"); ev, ot = [], []
for i in range(1, len(efa)):
    d, d0 = efa[i][0], efa[i - 1][0]
    if d.year < 2002 or d not in spy or d0 not in spy:
        continue
    v = (efa[i][3] / efa[i - 1][3] - spy[d] / spy[d0]) * 1e4
    (ev if d in FOMC else ot).append(v)
dd, t = welch(ev, ot)
rows.append({"id": "8.3", "idea": "EFA minus SPY on FOMC decision days (dollar channel)", "stat": f"FOMC - other {dd:+.1f} bp, t {t:+.2f}, {len(ev)} meetings",
             "p": p_from_t(t), "own_pass": t >= 2})
# FX
fx = defaultdict(dict)
for x in rows_of("fx-spot-g10"):
    v = x["value"]
    if v.get("usd_per_unit"):
        fx[dt.date.fromisoformat(v["day"])][v["ccy"]] = v["usd_per_unit"]
fxd = [d for d in sorted(fx) if d.year >= 1999]
chg = {}
for i in range(1, len(fxd)):
    a, b = fxd[i - 1], fxd[i]
    c = [math.log(fx[b][k] / fx[a][k]) * 1e4 for k in fx[a] if k in fx[b]]
    if c:
        chg[b] = (a, float(np.mean(c)))       # change from the previous FX day's noon to this day's noon
# 8.4 noon d -> noon next day, d = FOMC
post, oth = [], []
for b, (a, v) in chg.items():
    (post if a in FOMC else oth).append(v)
dd, t = welch(post, oth)
rows.append({"id": "8.4", "idea": "dollar after the FOMC statement (noon to next noon): reversal", "stat": f"post-FOMC - other {dd:+.1f} bp, t {t:+.2f}, {len(post)} meetings",
             "p": p_from_t(-t), "own_pass": t <= -2})
# 8.5 CPI / payrolls
rel = {dt.date.fromisoformat(x["value"]["day"]) for f in ("macro-release-cpi", "macro-release-employment-situation") for x in rows_of(f)}
ev, quiet = [], []
for b, (a, v) in chg.items():
    if b in rel:
        ev.append(v)
    elif b not in FOMC and a not in FOMC:
        quiet.append(v)
dd, t = welch(ev, quiet)
rows.append({"id": "8.5", "idea": "dollar weaker into CPI and payroll releases (noon to noon)", "stat": f"release - quiet {dd:+.1f} bp, t {t:+.2f}, {len(ev)} releases",
             "p": p_from_t(t), "own_pass": t >= 2})

for r in rows:
    print(r["id"], r["stat"], "" if r["p"] is None else f"p {r['p']:.3f}", "PASS" if r["own_pass"] else "fail")
if MODE8 == "score":
    allr = record(8, rows)
    print("tests", allr["n_tests"], "BH rank", allr["bh_cutoff_rank"], "recommended", [t["id"] for t in allr["tests"] if t["recommend"]])
