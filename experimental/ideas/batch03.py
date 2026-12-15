"""Batch 3 scorer (batch03.md)."""
import datetime as dt, json, math, os, sys
from collections import defaultdict
import numpy as np
from lib import *   # noqa
sys.argv = sys.argv[:1] + ["none"]
import p3                         # noqa: E402
from recency import load, preholiday, tom, month_end   # noqa: E402
rng = np.random.default_rng(20261215)
QS = np.logspace(-8, -1, 40)


def local_level(z, qs=QS):
    """filtered level at the end and concentrated log-likelihood for each q (vectorised over q)."""
    z = np.asarray(z, float); a = np.full(len(qs), z[0]); P = qs + 1.0
    sv = np.zeros(len(qs)); slf = np.zeros(len(qs))
    for x in z[1:]:
        F = P + 1.0; v = x - a; K_ = P / F
        sv += v * v / F; slf += np.log(F)
        a = a + K_ * v; P = P * (1 - K_) + qs
    n = len(z) - 1
    ll = -0.5 * slf - 0.5 * n * np.log(sv / n)
    return a, ll


# ---------- 3.1 W1 ----------
rows = []
for f, name, pairs in p3.instances():
    s1, s2, s3 = p3.thirds(pairs); is_ = s1 + s2
    dis, nis = p3.dstat(is_)
    if dis * math.sqrt(nis) < 2:
        continue
    sd = float(np.std(is_, ddof=1)); a, ll = local_level(np.array(is_) / sd)
    j = int(np.argmax(ll)); d3, n3 = p3.dstat(s3)
    rows.append({"name": name, "family": f, "p_kal": float(a[j]), "p_k": 0.44 * dis, "d3": d3, "w": n3, "q": float(QS[j])})
mk = p3.wmse([r["p_kal"] for r in rows], [r["d3"] for r in rows], [r["w"] for r in rows])
mo = p3.wmse([r["p_k"] for r in rows], [r["d3"] for r in rows], [r["w"] for r in rows])
br = []
for _ in range(2000):
    pk = [rows[i] for i in rng.integers(0, len(rows), len(rows))]
    br.append(p3.wmse([r["p_kal"] for r in pk], [r["d3"] for r in pk], [r["w"] for r in pk]) / p3.wmse([r["p_k"] for r in pk], [r["d3"] for r in pk], [r["w"] for r in pk]))
br = np.array(br)
r31 = {"id": "3.1", "idea": "W1 (Watson): rule edge as a local level, Kalman-filtered, vs the 0.44 discount",
       "stat": f"MSE ratio {mk/mo:.3f} (95th pct {np.percentile(br,95):.3f}); median q {np.median([r['q'] for r in rows]):.2e}; {len(rows)} rules",
       "p": float((br >= 1).mean()), "own_pass": mk / mo < 1 and np.percentile(br, 95) < 1, "detail": rows}

# ---------- 3.2 W2 ----------
import kalshi_cb as K            # noqa: E402
from p2_kalshi import bars       # noqa: E402
ev = K.events(); ser = []
for k, e in ev.items():
    bb = bars(e); T = e["D"] - 48 * 3600
    last = {}
    for t, a, b, m in bb:
        if t <= T and a is not None and b is not None:
            last[m["ticker"]] = ((a + b) / 2, m)
    if not last:
        continue
    mid, m = max(last.values(), key=lambda z: z[0])
    path = [min(max((a + b) / 2, 0.005), 0.995) for t, a, b, mm in bb if mm["ticker"] == m["ticker"] and t <= T and a is not None and b is not None]
    if len(path) >= 5:
        ser.append({"D": e["D"], "y": int(m["result"] == "yes"), "raw": path[-1], "lg": np.log(np.array(path) / (1 - np.array(path)))})
ser.sort(key=lambda s: s["D"]); half = len(ser) // 2
tot = np.zeros(len(QS))
for s in ser[:half]:
    tot += local_level(s["lg"])[1]
qj = int(np.argmax(tot)); d32 = []
for s in ser[half:]:
    a, _ = local_level(s["lg"], QS[qj:qj + 1]); pf = 1 / (1 + math.exp(-a[0]))
    d32.append((pf - s["y"]) ** 2 - (s["raw"] - s["y"]) ** 2)
d32 = np.array(d32); t32 = float(d32.mean() / (d32.std(ddof=1) / math.sqrt(len(d32))))
r32 = {"id": "3.2", "idea": "W2 (Watson): Kalman-filtered Kalshi favourite price vs raw mid at D-48h",
       "stat": f"Brier filtered - raw {d32.mean():+.5f}, t {t32:+.2f}, {len(d32)} meetings, q {QS[qj]:.1e}", "p": p_from_t(-t32), "own_pass": d32.mean() < 0 and t32 <= -2}

# ---------- 3.3-3.5 calendar ----------
def cc_all(sym):
    r = load(sym)
    return [(r[i][0], (r[i][3] / r[i - 1][3] - 1) * 1e4) for i in range(1, len(r))]


def welch(a, b):
    a, b = np.array(a), np.array(b)
    t = (a.mean() - b.mean()) / math.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    return float(a.mean() - b.mean()), float(t)


me = month_end("IEF")
q_ = [x for d, x in me if d.month in (3, 6, 9, 12)]; o_ = [x for d, x in me if d.month not in (3, 6, 9, 12)]
dif, t = welch(q_, o_)
r33 = {"id": "3.3", "idea": "IEF month end: quarter ends stronger than other month ends", "stat": f"{dif:+.2f} bp ({len(q_)} quarter ends vs {len(o_)}), t {t:+.2f}", "p": p_from_t(t), "own_pass": t >= 2}
ph = {d for d, _ in preholiday("TLT")}; allt = cc_all("TLT")
dif, t = welch([x for d, x in allt if d in ph], [x for d, x in allt if d not in ph])
r34 = {"id": "3.4", "idea": "TLT on the session before a holiday", "stat": f"{dif:+.2f} bp ({len(ph)} events), t {t:+.2f}", "p": p_from_t(t), "own_pass": t >= 2}
tm = {d for d, _ in tom("GLD")}; allg = cc_all("GLD")
dif, t = welch([x for d, x in allg if d in tm], [x for d, x in allg if d not in tm])
r35 = {"id": "3.5", "idea": "GLD on turn-of-month days -4..+3", "stat": f"{dif:+.2f} bp a day, t {t:+.2f}", "p": p_from_t(t), "own_pass": t >= 2}

allr = record(3, [r31, r32, r33, r34, r35])
for r in [r31, r32, r33, r34, r35]:
    x = next(z for z in allr["tests"] if z["id"] == r["id"])
    print(x["id"], "own", x["own_pass"], "BH", x["bh_survives"], "|", x["idea"], "|", x["stat"], "| p", None if x["p"] is None else round(x["p"], 4))
print("program:", allr["n_tests"], "tests; recommended:", [t["id"] for t in allr["tests"] if t["recommend"]])
