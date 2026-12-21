"""Program 4 batch 4 scorer (batch04.md and its amendment). Prints nothing until all five tests are recorded."""
from intraday import *   # noqa  (three, mt, wt, rows, finish, arch, ROOT, HERE)
sys.path.insert(0, os.path.join(EXP, "web2"))
from recency import load   # noqa: E402
from collections import defaultdict
SYMS = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY"]; CAND = (0.5, 1, 2, 3, 4)
fmt = lambda x: f"{x[0]:+.4f}, t {x[1]:+.2f}, n {x[2]}"
# calendar: snapshot -> quote date, and the two entry rules (program 3's entries())
snapq, spyc = {}, defaultdict(list)
for x in arch("dolt-chain-SPY"):
    v = x["value"]
    if v.get("bid") is not None and v.get("ask") is not None and not v.get("stale"):
        q = dt.date.fromisoformat(v["quote_date"]); snapq[v["snapshot_date"]] = q
        if v["type"] == "put" and v.get("delta") is not None:
            spyc[q].append((dt.date.fromisoformat(v["expiry"]), v["strike"], v["bid"], v["ask"], v["delta"]))
by = defaultdict(list)
for q in sorted(set(snapq.values())):
    by[(q.year, q.month)].append(q)
ENT = {"first": [qs[0] for _, qs in sorted(by.items())], "mid": [min(qs, key=lambda d: abs(d.day - 15)) for _, qs in sorted(by.items())]}
# sector chains: {sym: {quote date: [(expiry, K, bid, ask, delta)]}}
ch = {s: defaultdict(list) for s in SYMS}
for l in gzip.open(os.path.join(HERE, "data", "dolt_sector_puts.jsonl.gz"), "rt"):
    r = json.loads(l); q = snapq[r["date"]]
    for s, e, K, b, a, dl in r["rows"]:
        ch[s][q].append((dt.date.fromisoformat(e), K, b, a, dl))
ch["SPY"] = spyc
px = {s: {x[0]: x[2] for x in load(s)} for s in SYMS + ["SPY"]}; pd_ = {s: sorted(px[s]) for s in px}
END_ = dt.date(2026, 9, 30); drops = defaultdict(int)


def settle(s, e):
    p = [d for d in pd_[s] if d <= e]
    return px[s][p[-1]] if p and (e - p[-1]).days <= 4 else None


def expiry_rows(s, q):
    ex = {r[0] for r in ch[s].get(q, [])}; ok = [e for e in ex if 21 <= (e - q).days <= 45 and e <= END_]
    if not ok:
        return None, None
    e = min(ok, key=lambda x: abs((x - q).days - 30)); return e, [r for r in ch[s][q] if r[0] == e]


def ratio(s, q):
    e, R = expiry_rows(s, q)
    if not R or q not in px[s]:
        return None
    atm = min(R, key=lambda r: abs(r[4] + 0.5))[1] / px[s][q]; c = min(CAND, key=lambda k: abs(atm / k - 1))
    return c if abs(atm / c - 1) <= 0.06 else None


def setup(s, q):
    """(rows of the chosen expiry, spot, settle price) in chain units, or None (counted)."""
    e, R = expiry_rows(s, q)
    if not R or q not in px[s]:
        drops["no chain or close"] += 1; return None
    k = ratio(s, q)
    if k is None:
        drops["ratio"] += 1; return None
    later = [d for d in sorted(ch[s]) if d >= e]; chk = later[0] if later else sorted(ch[s])[-1]
    k2 = ratio(s, chk)
    if k2 is not None and k2 != k:
        drops["split inside"] += 1; return None
    ST = settle(s, e)
    if ST is None:
        drops["no settle"] += 1; return None
    return R, px[s][q] * k, ST * k


byK = lambda R, K: min(R, key=lambda r: abs(r[1] - K))
byD = lambda R, dl: min(R, key=lambda r: abs(r[4] - dl))


def csp(s, q, pick):
    U = setup(s, q)
    if not U:
        return None
    R, S, ST = U; p = pick(R, S)
    if p[2] <= 0:
        drops["zero bid"] += 1; return None
    return (p[2] - max(p[1] - ST, 0)) / p[1]


def spread(s, q, pick_s, pick_l):
    U = setup(s, q)
    if not U:
        return None
    R, S, ST = U; a, b = pick_s(R, S), pick_l(R, S)
    if a[1] <= b[1]:
        drops["no width"] += 1; return None
    credit = a[2] - b[3]; width = a[1] - b[1]
    if credit <= 0 or credit >= width:
        drops["no credit"] += 1; return None
    return (credit - max(a[1] - ST, 0) + max(b[1] - ST, 0)) / (width - credit)


def monthly(rule, f):
    """one number a month: equal-weight mean over sectors traded; also the per-fund values."""
    out, per = [], {}
    for q in ENT[rule]:
        v = {s: f(s, q) for s in SYMS}; v = {s: x for s, x in v.items() if x is not None}
        if len(v) >= 3:
            out.append(np.mean(list(v.values()))); per[q] = v
    return out, per


otm = lambda o: (lambda R, S: byK(R, S * (1 - o))); dlt = lambda d: (lambda R, S: byD(R, d))
m1 = lambda rule, a, b: mt(monthly(rule, lambda s, q: spread(s, q, a, b))[0])
three("4.1", "sector put spreads at real quotes (5%/10% below spot, ~30 days): monthly mean return on max loss",
      m1("first", otm(0.05), otm(0.10)), m1("mid", otm(0.05), otm(0.10)), m1("first", dlt(-0.20), dlt(-0.10)))
c1 = lambda rule, pk: mt(monthly(rule, lambda s, q: csp(s, q, pk) * 100 if csp(s, q, pk) is not None else None)[0])
three("4.2", "sector cash-secured puts at real bids (5% below spot): monthly mean excess return, % of strike",
      c1("first", otm(0.05)), c1("mid", otm(0.05)), c1("first", dlt(-0.20)))


def idx_minus(rule, d):
    out = []; m, per = monthly(rule, lambda s, q: csp(s, q, dlt(d)))
    for q, v in per.items():
        e, R = expiry_rows("SPY", q); ST = settle("SPY", e) if e else None
        if not R or ST is None:
            continue
        p = byD(R, d)
        if p[2] > 0:
            out.append(((p[2] - max(p[1] - ST, 0)) / p[1] - np.mean(list(v.values()))) * 100)
    return mt(out)


three("4.3", "index put richer than sector puts: SPY minus sector mean, cash-secured excess return, equal delta (-0.20)",
      idx_minus("first", -0.20), idx_minus("mid", -0.20), idx_minus("first", -0.50))
# volatility history
vh = defaultdict(list)
for x in arch("dolt-volhistory"):
    v = x["value"]
    if v.get("iv_current") is not None:
        vh[v["symbol"]].append((dt.date.fromisoformat(v["snapshot_date"]), v))
for s in vh:
    vh[s].sort(key=lambda z: z[0])


def vol(s, q):
    r = [v for d, v in vh[s] if d <= q + dt.timedelta(1) and (q - d).days <= 10]
    return r[-1] if r else None


def ivrank(s, q):
    v = vol(s, q)
    if not v or None in (v.get("iv_year_high"), v.get("iv_year_low")) or v["iv_year_high"] <= v["iv_year_low"]:
        return None
    return (v["iv_current"] - v["iv_year_low"]) / (v["iv_year_high"] - v["iv_year_low"])


def cl_dummy(y, D, g):
    y, D = np.asarray(y, float), np.asarray(D, float); assert D.sum() > 2 and (1 - D).sum() > 2
    X = np.c_[np.ones(len(y)), D]; b = np.linalg.lstsq(X, y, rcond=None)[0]; e = y - X @ b; XtXi = np.linalg.inv(X.T @ X)
    S = np.zeros((2, 2)); G = sorted(set(g))
    for c in G:
        m = np.array([k == c for k in g]); u = X[m].T @ e[m]; S += np.outer(u, u)
    V = XtXi @ S @ XtXi * len(G) / (len(G) - 1)
    return float(b[1]), float(b[1] / math.sqrt(V[1, 1])), len(y)


def rank_test(rule):
    y, D, g = [], [], []
    for q in ENT[rule]:
        for s in SYMS:
            r = ivrank(s, q); v = csp(s, q, otm(0.05)) if r is not None else None
            if v is not None:
                y.append(v * 100); D.append(r >= 0.5); g.append((q.year, q.month))
    return cl_dummy(y, D, g)


def spy_rank():
    hi, lo = [], []
    for q in sorted(set(ENT["first"]) | set(ENT["mid"])):
        r = ivrank("SPY", q); e, R = expiry_rows("SPY", q); ST = settle("SPY", e) if e else None
        if r is None or not R or ST is None or q not in px["SPY"]:
            continue
        p = byK(R, px["SPY"][q] * 0.95)
        if p[2] > 0:
            (hi if r >= 0.5 else lo).append((p[2] - max(p[1] - ST, 0)) / p[1] * 100)
    return wt(hi, lo)


three("4.4", "selling puts when implied vol is high in its own year range pays more (rank >= 0.5 minus < 0.5, % of strike)",
      rank_test("first"), rank_test("mid"), spy_rank())


def xs(rule, pk):
    out = []
    for q in ENT[rule]:
        v = []
        for s in SYMS:
            vv = vol(s, q); r = csp(s, q, pk) if vv and vv.get("hv_current") is not None else None
            if r is not None:
                v.append((vv["iv_current"] - vv["hv_current"], r * 100))
        if len(v) >= 6:
            v.sort(); out.append(np.mean([r for _, r in v[-3:]]) - np.mean([r for _, r in v[:3]]))
    return mt(out)


three("4.5", "across sectors, a wider implied-minus-historical vol gap pays more (top 3 minus bottom 3 put-write, % of strike)",
      xs("first", otm(0.05)), xs("mid", otm(0.05)), xs("first", dlt(-0.50)))
rows[0]["reported"] = "trades not made, all tests and parts together: " + ", ".join(f"{k} {v}" for k, v in sorted(drops.items()))
finish(4)
