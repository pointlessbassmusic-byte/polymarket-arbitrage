"""Correction 3.2c to 3.2 (bug: series with no price change give sv = 0, an infinite likelihood that forced q to the
grid's smallest value for every meeting). Fix: series with zero variance are left out of the q fit; their filtered value
equals the raw price, so they score 0. Otherwise as registered in batch03.md."""
import json, math, sys
import numpy as np
from lib import *   # noqa
sys.argv = sys.argv[:1] + ["none"]
import kalshi_cb as K           # noqa: E402
from p2_kalshi import bars      # noqa: E402
QS = np.logspace(-8, -1, 40)
def local_level(z, qs=QS):      # identical to batch03.local_level
    z = np.asarray(z, float); a = np.full(len(qs), z[0]); P = qs + 1.0
    sv = np.zeros(len(qs)); slf = np.zeros(len(qs))
    for x in z[1:]:
        F = P + 1.0; v = x - a; K_ = P / F
        sv += v * v / F; slf += np.log(F)
        a = a + K_ * v; P = P * (1 - K_) + qs
    n = len(z) - 1
    return a, -0.5 * slf - 0.5 * n * np.log(sv / n)
ev = K.events(); ser = []      # identical construction to batch03 3.2
for k, e in ev.items():
    bb = bars(e); T = e["D"] - 48 * 3600; last = {}
    for t, a, b, m in bb:
        if t <= T and a is not None and b is not None:
            last[m["ticker"]] = ((a + b) / 2, m)
    if not last:
        continue
    mid, m = max(last.values(), key=lambda z: z[0])
    path = [min(max((a + b) / 2, 0.005), 0.995) for t, a, b, mm in bb if mm["ticker"] == m["ticker"] and t <= T and a is not None and b is not None]
    if len(path) >= 5:
        ser.append({"D": e["D"], "y": int(m["result"] == "yes"), "raw": path[-1], "lg": np.log(np.array(path) / (1 - np.array(path)))})
ser.sort(key=lambda s: s["D"])
half = len(ser) // 2; tot = np.zeros(len(QS))
for s in ser[:half]:
    if np.var(s["lg"]) > 0:
        tot += local_level(s["lg"])[1]
qj = int(np.argmax(tot)); d = []
for s in ser[half:]:
    if np.var(s["lg"]) > 0:
        a, _ = local_level(s["lg"], QS[qj:qj + 1]); pf = 1 / (1 + math.exp(-a[0]))
    else:
        pf = s["raw"]
    d.append((pf - s["y"]) ** 2 - (s["raw"] - s["y"]) ** 2)
d = np.array(d); t = float(d.mean() / (d.std(ddof=1) / math.sqrt(len(d))))
allr = json.load(open(RES))
for x in allr["tests"]:
    if x["id"] == "3.2":
        x["superseded_by"] = "3.2c"
json.dump(allr, open(RES, "w"), indent=1)
row = {"id": "3.2c", "idea": "W2 corrected: Kalman-filtered Kalshi favourite price vs raw mid (flat series excluded from the q fit)", "corrects": "3.2",
       "stat": f"Brier filtered - raw {d.mean():+.5f}, t {t:+.2f}, {len(d)} meetings, q {QS[qj]:.1e}", "p": p_from_t(-t), "own_pass": d.mean() < 0 and t <= -2}
allr = record(3, [row])
x = next(z for z in allr["tests"] if z["id"] == "3.2c"); print(x)
print("program:", allr["n_tests"], "tests counted; recommended:", [t["id"] for t in allr["tests"] if t["recommend"]])
