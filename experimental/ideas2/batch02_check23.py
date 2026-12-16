"""Description only: what drives 2.3's opposite-sign slope (written after scoring; not a test)."""
import json, sys
import numpy as np
src = open("batch02.py").read().split("# 2.1 SEP")[0]
exec(src)
ev = K.events()
pts = []
for e in ev.values():
    if e["bank"] != "Fed":
        continue
    d = dt.date.fromisoformat(e["date"]); T = e["D"] - 48 * 3600; last = {}
    for t, a, b, m in bars(e):
        if t <= T and a is not None and b is not None:
            last[m["ticker"]] = (a + b) / 2
    if last and d in basket:
        pts.append((str(d), round(1 - max(last.values()), 3), round(basket[d], 1)))
pts.sort(key=lambda z: -z[1])
U = np.array([p[1] for p in pts]); Y = np.array([p[2] for p in pts])
out = {"top uncertainty meetings": pts[:6], "slope": ols_slope_t(Y, U)}
for drop in (1, 2, 3):
    keep = np.argsort(-np.abs(Y - Y.mean()))[drop:]
    out[f"without {drop} largest |basket|"] = ols_slope_t(Y[keep], U[keep])
out["median basket, u > 0.2"] = float(np.median(Y[U > 0.2])) if (U > 0.2).any() else None
out["median basket, u <= 0.2"] = float(np.median(Y[U <= 0.2]))
json.dump(out, open("batch02_check23.json", "w"), indent=1); print(json.dumps(out, indent=0))
