"""Batch 9 (batch09.md). `python3 batch09.py fetch` downloads the Kalshi candles; `python3 batch09.py score` scores."""
import os, sys
MODE9 = sys.argv[1] if len(sys.argv) > 1 else "score"
sys.argv = sys.argv[:1] + ["helpers"]
HERE = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(HERE, "batch06.py")).read().split('if MODE == "fetch"')[0])   # helpers: inx_plan, spy_hourly, at, rows_of, ET
FOMC = {dt.date.fromisoformat(x["value"]["decision_day"]) for x in rows_of("fomc-meetings")
        if x["value"].get("scheduled") and not x["value"].get("future")}


def plan94():
    used = {x["day"] for x in inx_plan()}
    ms = [m for m in K.list_markets("KXINX") if m.get("result") in ("yes", "no") and "H1600" in m["event_ticker"]]
    ev = defaultdict(list)
    for m in ms:
        ev[m["event_ticker"]].append(m)
    byday = {}
    for e, mm in ev.items():
        D = K.ts(mm[0]["close_time"]); byday[dt.datetime.fromtimestamp(D, dt.timezone.utc).astimezone(ET).date()] = (e, D, mm)
    H = spy_hourly(); spy = {x[0]: x[2] for x in load("SPY")}; gs = {x[0]: x[2] for x in load("-GSPC")}
    v1 = {dt.date.fromisoformat(x["value"]["day"]): x["value"]["close"] for x in rows_of("cboe-VIX1D-history")}
    sd = sorted(spy); cand = []
    for d in sorted(byday):
        if not (dt.date(2023, 11, 15) <= d <= dt.date(2026, 9, 30)) or str(d) in used or (d, 9, 30) not in H:
            continue
        prev = [x for x in sd if x < d]
        if prev and prev[-1] in gs and prev[-1] in v1:
            cand.append((d, prev[-1]))
    med = float(np.median([v1[p] for _, p in cand]))
    hi = [(d, p) for d, p in cand if v1[p] > med]
    pick = sorted(np.random.default_rng(20261216).choice(len(hi), 30, replace=False))
    out = []
    for i in pick:
        d, p = hi[i]; e, D, mm = byday[d]; L = H[(d, 9, 30)] * gs[p] / spy[p]
        bk = sorted([m for m in mm if m.get("strike_type") == "between"], key=lambda m: m["floor_strike"])
        k0 = next((k for k, m in enumerate(bk) if m["floor_strike"] <= L <= m["cap_strike"] + 1e-4), None)
        buy = [] if k0 is None else [bk[k0 + o] for o in (-3, 3) if 0 <= k0 + o < len(bk)]
        out.append({"day": str(d), "D": D, "buy": buy})
    return out


P94 = plan94()
if MODE9 == "fetch":
    print("9.4 days", len(P94), "markets", sum(len(x["buy"]) for x in P94), flush=True)
    for x in P94:
        for m in x["buy"]:
            K.candles("KXINX", m, x["D"])
    print("done", flush=True); sys.exit()


def welch(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    se = math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return float(a.mean() - b.mean()), float((a.mean() - b.mean()) / se)


rows = []
# 9.1 FX 1994-1998
fx = defaultdict(dict)
for x in rows_of("fx-spot-g10"):
    v = x["value"]
    if v.get("usd_per_unit"):
        fx[dt.date.fromisoformat(v["day"])][v["ccy"]] = v["usd_per_unit"]
fxd = [d for d in sorted(fx) if 1994 <= d.year <= 1998]; ev, ot = [], []
for i in range(1, len(fxd)):
    a, b = fxd[i - 1], fxd[i]
    c = [math.log(fx[b][k] / fx[a][k]) * 1e4 for k in fx[a] if k in fx[b]]
    if c:
        (ev if b in FOMC else ot).append(float(np.mean(c)))
d, t = welch(ev, ot)
rows.append({"id": "9.1", "idea": "fresh data for 5.4c: dollar into FOMC, 1994-1998 meetings", "stat": f"FOMC - other {d:+.1f} bp, t {t:+.2f}, {len(ev)} meetings",
             "p": p_from_t(t), "own_pass": t >= 2})


def pair_on_fomc(a_sym, b_sym, y0):
    a = load(a_sym); b = {x[0]: x[3] for x in load(b_sym)}; ev, ot = [], []
    for i in range(1, len(a)):
        d, d0 = a[i][0], a[i - 1][0]
        if d.year < y0 or d not in b or d0 not in b:
            continue
        (ev if d in FOMC else ot).append((a[i][3] / a[i - 1][3] - b[d] / b[d0]) * 1e4)
    return ev, ot


for rid, x, y, lab in (("9.2", "DBC", "SPY", "DBC minus SPY on FOMC days (fresh asset for the dollar thesis)"),
                       ("9.3", "SLV", "GLD", "SLV minus GLD on FOMC days (fresh asset for the dollar thesis)")):
    ev, ot = pair_on_fomc(x, y, 2006); d, t = welch(ev, ot)
    rows.append({"id": rid, "idea": lab, "stat": f"FOMC - other {d:+.1f} bp, t {t:+.2f}, {len(ev)} meetings", "p": p_from_t(t), "own_pass": t >= 2})
# 9.4
r, c = [], []
for x in P94:
    for m in x["buy"]:
        b, a = at(K.candles("KXINX", m, x["D"]), x["D"] - 5 * 3600)
        if b is None or a is None or a - b >= 0.05 or a > 0.97:
            continue
        r.append((1.0 if m["result"] == "yes" else 0.0) / (a + K.fee(a)) - 1); c.append(x["day"])
wins = sum(1 for v in r if v > 0)
if len(set(c)) > 1 and wins:
    m_, t, G = cluster_t(r, c)
    rows.append({"id": "9.4", "idea": "reverse of 6.2 on fresh volatile days: buy S&P tail buckets (book gate)",
                 "stat": f"return {m_*100:+.1f}% per $, t {t:+.2f}, {len(r)} buys / {G} days, {wins} won", "p": p_from_t(t), "own_pass": t >= 2})
else:
    rows.append({"id": "9.4", "idea": "reverse of 6.2 on fresh volatile days: buy S&P tail buckets (book gate)",
                 "stat": f"{len(r)} buys passed the gate, {wins} won", "p": None, "own_pass": False})
# 9.5
by = defaultdict(list)
for sym in ("VNQ", "XLU"):
    s = load(sym); last = {}
    for i in range(1, len(s)):
        last[(s[i][0].year, s[i][0].month)] = (s[i][3] / s[i - 1][3] - 1) * 1e4
    last.pop(max(last))
    for k, v in last.items():
        if k[0] >= 2005:
            by[k].append(v)
q = [np.mean(v) for k, v in by.items() if k[1] % 3 == 0]; o = [np.mean(v) for k, v in by.items() if k[1] % 3]
d, t = welch(q, o)
rows.append({"id": "9.5", "idea": "quarter-end last session weaker in bond-like stocks (VNQ, XLU)", "stat": f"quarter end - other {d:+.1f} bp, t {t:+.2f}, {len(q)} / {len(o)}",
             "p": p_from_t(-t), "own_pass": t <= -2})

for r_ in rows:
    print(r_["id"], r_["stat"], "" if r_["p"] is None else f"p {r_['p']:.3f}", "PASS" if r_["own_pass"] else "fail")
if MODE9 == "score":
    allr = record(9, rows)
    print("tests", allr["n_tests"], "BH rank", allr["bh_cutoff_rank"], "recommended", [t["id"] for t in allr["tests"] if t["recommend"]])
