"""Program 6 batch 7 (batch07.md). Self-contained: python3 batch07.py ARCHIVE_DATA_DIR country|sector
Reads daily-history-<FUND>.jsonl.gz and french-ff3-daily.jsonl.gz from the directory; writes nothing; prints one JSON line."""
import gzip, json, math, os, sys
import numpy as np
SETS = {"country": "EWA EWC EWD EWG EWH EWI EWJ EWK EWL EWM EWN EWO EWP EWQ EWS EWT EWU EWW EWY EWZ EZA FXI ECH".split(), "sector": "XLB XLE XLF XLI XLK XLP XLU XLV XLY".split()}
AR, which = sys.argv[1], sys.argv[2]; END = "2026-10"
rd = lambda n: (json.loads(l) for l in gzip.open(os.path.join(AR, n + ".jsonl.gz"), "rt"))
mk, rf = {}, {}
for r in rd("french-ff3-daily"):
    v = r["value"]; m = v["day"][:7]; mk[m] = mk.get(m, 1) * (1 + (v["Mkt-RF"] + v["RF"]) / 100); rf[m] = rf.get(m, 1) * (1 + v["RF"] / 100)
P, missing = {}, []
for s in SETS[which]:
    if not os.path.exists(os.path.join(AR, f"daily-history-{s}.jsonl.gz")):
        missing.append(s); continue
    e = {}
    for r in rd("daily-history-" + s):
        if r["value"].get("adjclose"):
            d = r["observed_at"][:10]
            if d >= e.get(d[:7], ("", 0))[0]:
                e[d[:7]] = (d, r["value"]["adjclose"])
    P[s] = {m: c for m, (d, c) in e.items()}
M = sorted(m for m in mk if min(min(p) for p in P.values()) <= m <= END); F = sorted(P); X = np.array([[P[s].get(m, np.nan) for s in F] for m in M]); n = len(M)
MK, RF = np.array([mk[m] - 1 for m in M]), np.array([rf[m] - 1 for m in M]); on = np.zeros(len(F), bool); prev = np.zeros(len(F)); rows = []
for i in range(12, n - 1):
    w13 = X[i - 12:i + 1]; ok = np.isfinite(w13).all(0) & np.isfinite(X[i + 1]); hi = ok & (X[i] >= np.where(ok, w13.max(0), np.inf)); a10 = np.where(ok, X[i - 9:i + 1].mean(0), np.inf); on = ok & (hi | (on & (X[i] >= a10)))
    k = ok.sum()
    if k < 5:
        continue
    r = np.where(ok, X[i + 1] / X[i] - 1, 0.0); w = on / k; g = (w * r).sum() + (1 - w.sum()) * RF[i + 1]; t = np.abs(w - prev).sum(); prev = w * (1 + r) / (1 + g); rows.append((M[i + 1], g, g - t * 1e-3, r[ok].mean(), MK[i + 1], RF[i + 1], t, w.sum()))


def alpha(col, bench, lo="0"):
    q = [x for x in rows if x[0] >= lo]; y = np.array([x[col] - x[5] for x in q]) * 1e4; b = np.array([x[bench] - x[5] for x in q]) * 1e4; z = np.column_stack([np.ones(len(q)), b]); c = np.linalg.lstsq(z, y, rcond=None)[0]; e = (y - z @ c)[:, None] * z; s = e.T @ e
    for L in range(1, 7):
        h = e[L:].T @ e[:-L]; s += (1 - L / 7) * (h + h.T)
    v = np.linalg.inv(z.T @ z); v = v @ s @ v; return [round(float(c[0]), 2), round(float(c[0] / math.sqrt(v[0, 0])), 2), len(q)]


def line(col):
    r = np.array([x[col] for x in rows]); f = np.array([x[5] for x in rows]); c = np.cumprod(1 + r); return {"a_year": round(float(c[-1] ** (12 / len(r)) - 1), 4), "sharpe": round(float((r - f).mean() / (r - f).std(ddof=1) * 12 ** .5), 2), "worst_fall": round(float((c / np.maximum.accumulate(np.maximum(c, 1)) - 1).min()), 3)}


A, B, C = alpha(1, 3), alpha(1, 4), alpha(2, 3, "2010-01")
print(json.dumps({"set": which, "funds": len(F), "missing": missing, "first": rows[0][0], "last": rows[-1][0], "A": A, "B": B, "C": C, "pass": A[1] >= 2 and B[1] >= 1 and C[1] >= 1, "rule": line(1), "basket": line(3), "market": line(4),
                  "turnover_a_year": round(sum(x[6] for x in rows) / len(rows) * 12, 2), "invested": round(float(np.mean([x[7] for x in rows])), 2), "A_to_2009": alpha(1, 3) if rows[0][0] > "2009" else None}))
