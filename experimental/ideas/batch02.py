"""Batch 2 scorer (batch02.md): 2.1-2.4 now; 2.5 at batch 10."""
import csv, datetime as dt, json, math, os, re, sys
from collections import defaultdict
import numpy as np
from lib import *   # noqa
sys.argv = sys.argv[:1] + ["none"]
import kalshi_cb as K           # noqa: E402
from p2_kalshi import bars      # noqa: E402
ROOT = os.path.dirname(os.path.dirname(HERE))
rng = np.random.default_rng(20261215)
ev = K.events()


def mids_at(bb, T):
    last = {}
    for t, a, b, m in bb:
        if t <= T and a is not None and b is not None:
            last[m["ticker"]] = ((a + b) / 2, m)
    return last


BB = {k: bars(e) for k, e in ev.items()}

# ---------- 2.1 blend ----------
lg = lambda p: math.log(min(max(p, 1e-4), 1 - 1e-4) / (1 - min(max(p, 1e-4), 1 - 1e-4)))
band = lambda p: "0.5-0.8" if p < 0.8 else ("0.8-0.9" if p < 0.9 else "0.9-1")
meet = []
for k, e in ev.items():
    m48 = mids_at(BB[k], e["D"] - 48 * 3600)
    if not m48:
        continue
    mid, m = max(m48.values(), key=lambda z: z[0])
    if mid >= 0.5:
        meet.append({"D": e["D"], "group": e["group"], "p": min(mid, 0.995), "y": int(m["result"] == "yes")})
meet.sort(key=lambda x: x["D"])
diffs = []
for i, x in enumerate(meet):
    prior = [z for z in meet[:i] if z["D"] < x["D"] - 3600]
    if i >= 40 and len(prior) >= 20:
        cell = [z for z in prior if z["group"] == x["group"] and band(z["p"]) == band(x["p"])]
        if not cell:
            cell = [z for z in prior if z["group"] == x["group"]]
        model = (sum(z["y"] for z in cell) + 0.5) / (len(cell) + 1) if cell else x["p"]
        blend = 1 / (1 + math.exp(-(lg(model) + lg(x["p"])) / 2))
        diffs.append((blend - x["y"]) ** 2 - (x["p"] - x["y"]) ** 2)
d = np.array(diffs); t21 = float(d.mean() / (d.std(ddof=1) / math.sqrt(len(d))))
r21 = {"id": "2.1", "idea": "our forecast (past win rates by group and price band) blended with the price", "stat": f"Brier blend - price {d.mean():+.5f}, t {t21:+.2f}, {len(d)} meetings",
       "p": p_from_t(-t21), "own_pass": d.mean() < 0 and t21 <= -2}

# ---------- 2.2 2-year yield ----------
dgs = {}
for row in csv.DictReader(open(os.path.join(HERE, "fred_DGS2.csv"))):
    try:
        dgs[dt.date.fromisoformat(row["observation_date"])] = float(row["DGS2"])
    except ValueError:
        pass
def bp_of(m):
    s = m["ticker"].rsplit("-", 1)[-1]
    if s in ("H0", "HOLD", "T0"):
        return 0
    mm = re.match(r"^T?([HC])(\d+)(P?)$", s)
    if not mm:
        return None
    size = int(mm.group(2)); size = 50 if (size > 25 or mm.group(3)) else 25
    return size if mm.group(1) == "H" else -size
X1, X2, Y = [], [], []
for k, e in ev.items():
    if e["bank"] != "Fed":
        continue
    D = dt.datetime.fromtimestamp(e["D"], dt.timezone.utc)
    pts = []
    for back in range(7, 0, -1):
        day = (D - dt.timedelta(days=back)).date(); T = dt.datetime(day.year, day.month, day.day, 21, tzinfo=dt.timezone.utc).timestamp()
        if T > e["D"] - 3600:
            continue
        mm = mids_at(BB[k], T)
        if not mm:
            continue
        vals = [(mid, bp_of(m)) for mid, m in mm.values()]
        if any(v[1] is None for v in vals):
            continue
        tot = sum(v[0] for v in vals)
        pts.append((day, sum(v[0] * v[1] for v in vals) / tot if tot else None))
    for (d0, i0), (d1, i1), (d2, i2) in zip(pts, pts[1:], pts[2:]):
        prev = max((x for x in dgs if x < d1), default=None)
        if None in (i0, i1, i2) or d1 not in dgs or prev is None:
            continue
        X1.append((dgs[d1] - dgs[prev]) * 100); X2.append(i1 - i0); Y.append(i2 - i1)
Xm = np.column_stack([np.ones(len(Y)), X1, X2]); y = np.array(Y)
b = np.linalg.lstsq(Xm, y, rcond=None)[0]; e_ = y - Xm @ b; XtXi = np.linalg.inv(Xm.T @ Xm)
V = XtXi @ (Xm.T * e_ ** 2) @ Xm @ XtXi * len(y) / (len(y) - 3); t22 = float(b[1] / math.sqrt(V[1, 1]))
r22 = {"id": "2.2", "idea": "today's 2-year Treasury move predicts tomorrow's move in the Kalshi Fed buckets' implied rate",
       "stat": f"coef {b[1]:+.3f} bp per bp, t {t22:+.2f}, {len(y)} day pairs", "p": p_from_t(t22), "own_pass": b[1] > 0 and t22 >= 2}

# ---------- 2.3 soil screen rolling origin ----------
th = json.load(open(os.path.join(ROOT, "mandel/theories/registry.json")))["theories"]
num = lambda t: int(re.sub(r"\D", "", t) or 0)
dec = sorted([t for t in th if t["status"] in ("supported", "not_supported")], key=lambda t: num(t["id"]))
toks = lambda t: {x.strip().lower() for x in re.split(r"[,;]", str(t.get("trial", {}).get("data", "") or "")) if x.strip()}
def fit(train):
    cnt = defaultdict(int)
    for t in train:
        for x in toks(t):
            cnt[x] += 1
    vocab = sorted(x for x, c in cnt.items() if c >= 5); kinds = sorted({t["kind"] for t in train}); prefs = sorted({o.split(":")[0] for t in train for o in t.get("origin", [])})
    def f(t):
        v = [1.0] + [1.0 if t["kind"] == k else 0.0 for k in kinds]; op = {o.split(":")[0] for o in t.get("origin", [])}
        v += [1.0 if p in op else 0.0 for p in prefs] + [1.0 if t.get(k) else 0.0 for k in ("parent", "web_sweep", "supersedes")]
        try:
            v += [math.log10(max(float(t.get("trial", {}).get("min_n")), 1.0)), 0.0]
        except (TypeError, ValueError):
            v += [0.0, 1.0]
        tk = toks(t); return v + [1.0 if x in tk else 0.0 for x in vocab]
    X = np.array([f(t) for t in train]); yy = np.array([t["status"] == "supported" for t in train], float)
    w = np.zeros(X.shape[1]); lam = np.eye(len(w)); lam[0, 0] = 0
    for _ in range(100):
        p = 1 / (1 + np.exp(-X @ w)); st = np.linalg.solve(X.T @ (X * (p * (1 - p))[:, None]) + lam, X.T @ (p - yy) + lam @ w); w -= st
        if np.abs(st).max() < 1e-9:
            break
    names = ["intercept"] + [f"kind={k}" for k in kinds] + [f"origin={p}" for p in prefs] + ["has_parent", "has_web_sweep", "has_supersedes", "log10_min_n", "min_n_missing"] + [f"data={x}" for x in vocab]
    return f, w, yy.mean(), names
gains = []
n = len(dec)
for a_, b_ in ((0.4, 0.6), (0.6, 0.8), (0.8, 1.0)):
    tr, te = dec[: int(a_ * n)], dec[int(a_ * n): int(b_ * n)]
    f, w, base, _ = fit(tr)
    for t in te:
        p = min(max(1 / (1 + math.exp(-np.dot(f(t), w))), 1e-9), 1 - 1e-9); yv = t["status"] == "supported"
        ll = lambda q: -(math.log2(q) if yv else math.log2(1 - q))
        gains.append(ll(base) - ll(p))
g = np.array(gains); boots = [g[rng.integers(0, len(g), len(g))].mean() for _ in range(2000)]
p5 = float(np.percentile(boots, 5)); p23 = float(np.mean(np.array(boots) <= 0))
r23 = {"id": "2.3", "idea": "soil screen (E1 model) on a rolling origin, three later blocks", "stat": f"gain {g.mean():+.4f} bits a theory, 5th pct {p5:+.4f}, {len(g)} theories",
       "p": p23, "own_pass": g.mean() > 0 and p5 > 0}
f, w, base, names = fit(dec)
json.dump({"fitted_on": f"{len(dec)} decided theories, registry at {dt.date.today()}", "base_rate": base, "coefficients": dict(zip(names, map(float, w))),
           "use": "E9: score theories registered from 2026-12-16; bottom third against the rest at 60 decided"}, open(os.path.join(HERE, "soil_frozen.json"), "w"), indent=1)

# ---------- 2.4 maker upper bound ----------
def low_of(c):
    pr = c.get("price") or {}
    v = pr.get("low_dollars", pr.get("low"))
    try:
        v = float(v); return v / 100 if v > 1.5 else v
    except (TypeError, ValueError):
        return None
mk, tk_ = [], []
for k, e in ev.items():
    first = next(((t, a, b, m) for t, a, b, m in BB[k] if a is not None and b is not None and (a + b) / 2 >= 0.85 and t <= e["D"] - 24 * 3600), None)
    if not first:
        continue
    t0, a0, b0, m0 = first
    cs = [c for c in K.candles(e["series"], m0, e["D"]) if t0 < c["end_period_ts"] <= t0 + 24 * 3600]
    won = m0["result"] == "yes"
    ca = a0 + K.fee(a0); tk_.append(((1 / ca - 1) if won else -1.0, e["event"]))
    if any((low_of(c) is not None and low_of(c) <= b0) for c in cs):
        fee_m = math.ceil(0.0175 * b0 * (1 - b0) * 100 - 1e-9) / 100; cb = b0 + fee_m
        mk.append(((1 / cb - 1) if won else -1.0, e["event"]))
mm_, t24, G = cluster_t([x[0] for x in mk], [x[1] for x in mk]) if len(mk) > 2 else (float("nan"), float("nan"), 0)
tm, tt, _ = cluster_t([x[0] for x in tk_], [x[1] for x in tk_])
r24 = {"id": "2.4", "idea": "maker bid on central-bank favourites (front-of-queue upper bound)", "stat": f"maker {mm_*100:+.2f}% per $ on {len(mk)} fills (t {t24:+.2f}); taker at the same bar {tm*100:+.2f}% on {len(tk_)}",
       "p": p_from_t(t24) if t24 == t24 else None, "own_pass": mm_ > 0 and t24 >= 2}

# ---------- description: gate thresholds ----------
fires = []
for k, e in ev.items():
    f0 = next(((t, a, b, m) for t, a, b, m in BB[k] if a is not None and a >= 0.90), None)
    if f0:
        t, a, b, m = f0; fires.append({"spread": (a - b) if b is not None else 1.0, "won": int(m["result"] == "yes"), "group": e["group"]})
curve = {}
for th_ in (0.02, 0.03, 0.05, 0.08):
    w_ = [f for f in fires if f["spread"] >= th_]; n_ = [f for f in fires if f["spread"] < th_]
    curve[str(th_)] = {"wide_n": len(w_), "wide_loss_rate": round(1 - np.mean([f["won"] for f in w_]), 3) if w_ else None,
                       "narrow_n": len(n_), "narrow_loss_rate": round(1 - np.mean([f["won"] for f in n_]), 3) if n_ else None}
allr = record(2, [r21, r22, r23, r24])
json.dump({"gate_threshold_curve_all_ask_fires": curve}, open(os.path.join(HERE, "batch02_description.json"), "w"), indent=1)
for r in [r21, r22, r23, r24]:
    x = next(z for z in allr["tests"] if z["id"] == r["id"])
    print(x["id"], "own", x["own_pass"], "BH", x["bh_survives"], "|", x["idea"], "|", x["stat"], "| p", None if x["p"] is None else round(x["p"], 4))
print("gate curve", curve)
