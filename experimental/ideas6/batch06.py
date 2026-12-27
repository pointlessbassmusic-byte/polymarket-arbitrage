"""Program 6 batch 6 scorer (batch06.md). Prints nothing until all tests are computed."""
import datetime as dt, gzip, json, math, os, sys
import numpy as np
MY = os.path.dirname(os.path.abspath(__file__)); EXP = os.path.dirname(MY); sys.path.insert(0, MY)
import lib6
from lib import p_from_t
AR = os.path.join(os.path.dirname(EXP), "mandel/archive/data")
rd = lambda n: [json.loads(l) for l in gzip.open(os.path.join(AR, n + ".jsonl.gz"), "rt")]
ff = {r["value"]["day"]: r["value"] for r in rd("french-ff3-daily")}; ind = {r["value"]["day"]: r["value"] for r in rd("french-industry49-daily")}
NAMES = sorted({k for v in list(ind.values())[-300:] for k in v if k != "day"}); days = sorted(set(ff) & set(ind)); M = sorted({d[:7] for d in days}); mi = {m: i for i, m in enumerate(M)}
R = np.ones((len(M), len(NAMES))); cnt = np.zeros_like(R); mk = np.ones(len(M)); rf = np.ones(len(M)); nd = np.zeros(len(M))
for d in days:
    i = mi[d[:7]]; f = ff[d]; mk[i] *= 1 + (f["Mkt-RF"] + f["RF"]) / 100; rf[i] *= 1 + f["RF"] / 100; nd[i] += 1
    for j, n in enumerate(NAMES):
        x = ind[d].get(n)
        if x is not None and x > -99:
            R[i, j] *= 1 + x / 100; cnt[i, j] += 1
R = np.where(cnt >= nd[:, None] * 0.9, R - 1, np.nan); mk -= 1; rf -= 1; n = len(M)
I = np.full((n + 1, len(NAMES)), np.nan)                          # index at the end of month i is I[i + 1]
for j in range(len(NAMES)):
    for i in range(n):
        if np.isfinite(R[i, j]):
            I[i + 1, j] = (I[i, j] if np.isfinite(I[i, j]) else 1.0) * (1 + R[i, j])
I = I[1:]; K = np.cumprod(1 + mk)


def sma(X, i, k):
    w = X[i - k + 1:i + 1]; return np.where(np.isfinite(w).all(0), w.mean(0), np.nan)


def book(W, cost):
    """W[i] = weights decided at the end of month i, held in i + 1; the rest in T-bills. Returns gross, net and turnover by month."""
    g, c, tv = np.full(n, np.nan), np.full(n, np.nan), np.zeros(n); prev = np.zeros(len(NAMES))
    for i in range(n - 1):
        if W[i] is None:
            continue
        w = np.where(np.isfinite(R[i + 1]), W[i], 0.0); r = np.where(np.isfinite(R[i + 1]), R[i + 1], 0.0); t = np.abs(w - prev).sum()
        g[i + 1] = (w * r).sum() + (1 - w.sum()) * rf[i + 1]; c[i + 1] = g[i + 1] - t * cost; tv[i + 1] = t; prev = w * (1 + r) / (1 + g[i + 1])
    return g, c, tv


def switch(S, cost=2e-4):
    g, c, tv = np.full(n, np.nan), np.full(n, np.nan), np.zeros(n); p = None
    for i in range(n - 1):
        if S[i] is None:
            continue
        s = float(S[i]); g[i + 1] = s * mk[i + 1] + (1 - s) * rf[i + 1]; t = abs(s - p) if p is not None else 0; c[i + 1] = g[i + 1] - t * cost; tv[i + 1] = t; p = s
    return g, c, tv


def alpha(x, lo, hi):
    k = [i for i in range(n) if lo <= M[i] <= hi and np.isfinite(x[i])]; y = (x[k] - rf[k]) * 1e4; z = np.column_stack([np.ones(len(k)), (mk[k] - rf[k]) * 1e4]); b = np.linalg.lstsq(z, y, rcond=None)[0]; e = (y - z @ b)[:, None] * z
    s = e.T @ e
    for L in range(1, 7):
        q = e[L:].T @ e[:-L]; s += (1 - L / 7) * (q + q.T)
    v = np.linalg.inv(z.T @ z); v = v @ s @ v; return float(b[0]), float(b[0] / math.sqrt(v[0, 0])), len(k)


def desc(x, tv, lo="1990-01", hi="2026-10"):
    k = [i for i in range(n) if lo <= M[i] <= hi and np.isfinite(x[i])]; sh = lambda r: (r - rf[k]).mean() / (r - rf[k]).std(ddof=1) * 12 ** .5
    def dd(r):
        c = np.cumprod(1 + r); return (c / np.maximum.accumulate(np.maximum(c, 1)) - 1).min()
    return (f"1990 on: {((np.prod(1 + x[k])) ** (12 / len(k)) - 1) * 100:.1f}% a year against {((np.prod(1 + mk[k])) ** (12 / len(k)) - 1) * 100:.1f}% for the market; Sharpe {sh(x[k]):.2f} against {sh(mk[k]):.2f}; worst fall {dd(x[k]):.0%} against {dd(mk[k]):.0%}; "
            f"turnover {tv[k].sum() / (len(k) / 12):.2f} a year; alpha 1990-2007 {'%+.1f t %+.2f n %d' % alpha(x, '1990-01', '2007-12')}, 2008-26 {'%+.1f t %+.2f n %d' % alpha(x, '2008-01', '2026-10')}")


rows = []


def test(rid, idea, r):
    g, c, tv = r; A, B, C = alpha(g, "1990-01", "2026-10"), alpha(g, "1927-01", "1989-12"), alpha(c, "2005-01", "2026-10")
    rows.append({"id": rid, "idea": idea + " (monthly alpha to the market, bp; A 1990-2026, B 1927-89, C 2005-26 net)", "stat": " | ".join(f"{k} {v[0]:+.2f} t {v[1]:+.2f} n {v[2]}" for k, v in zip("ABC", (A, B, C))),
                 "p": p_from_t(A[1]), "p_B": p_from_t(B[1]), "p_C": p_from_t(C[1]), "own_pass": bool(A[1] >= 2 and B[1] >= 1 and C[1] >= 1), "reported": desc(g, tv)})


W1, W2, W3, S5 = [None] * n, [None] * n, [None] * n, [None] * n; on = np.zeros(len(NAMES), bool); bought = {}; w3 = None
for i in range(n):
    live = np.isfinite(I[i])
    if i >= 12:
        a10 = sma(I, i, 10); hi = np.isfinite(I[i - 12:i + 1]).all(0) & (I[i] >= np.nanmax(np.where(np.isfinite(I[i - 12:i + 1]), I[i - 12:i + 1], -1), axis=0)); on = (on & (I[i] >= np.where(np.isfinite(a10), a10, np.inf)) | hi) & live
        W1[i] = on / live.sum(); ok = np.isfinite(a10); S5[i] = (I[i][ok] > a10[ok]).mean() >= 0.5
    if i >= 60:
        top = np.nanmax(np.where(np.isfinite(I[i - 60:i + 1]), I[i - 60:i + 1], -1), axis=0); full = np.isfinite(I[i - 60])
        for j in np.where(full & live & (I[i] <= 0.6 * top))[0]:
            bought.setdefault(j, []).append(i)
        held = np.array([any(i - b < 12 for b in bought.get(j, [])) for j in range(len(NAMES))]) & live; W2[i] = held / max(1, held.sum())
        if M[i][5:] == "06":
            r = np.where(full & live, I[i - 12] / I[i - 60] - 1, np.nan); k = np.argsort(np.where(np.isfinite(r), r, np.inf))[:10]; w3 = np.zeros(len(NAMES)); w3[k] = 0.1; W3[i] = w3
g3, c3, t3 = np.full(n, np.nan), np.full(n, np.nan), np.zeros(n); w = np.zeros(len(NAMES)); started = False          # 6.3 drifts for a year between rebalances
for i in range(n - 1):
    t = 0.0
    if W3[i] is not None:
        t = np.abs(W3[i] - w).sum(); w = W3[i].copy(); started = True
    if started:
        r = np.where(np.isfinite(R[i + 1]), R[i + 1], 0.0); g3[i + 1] = (w * r).sum() + (1 - w.sum()) * rf[i + 1]; c3[i + 1] = g3[i + 1] - t * 1e-3; t3[i + 1] = t; w = w * (1 + r) / (1 + g3[i + 1])
U = sorted((r["available_at"][:10], r["value"]["day"], r["value"]["value"]) for r in rd("alfred-UNRATE") if r["value"]["value"] is not None); S4 = [None] * n; known = {}; p = 0
last = {d[:7]: d for d in days}
for i in range(n):
    while p < len(U) and U[p][0] <= last[M[i]]:
        known[U[p][1]] = U[p][2]; p += 1
    k = sorted(known)
    if len(k) >= 13 and i >= 10 and M[i] >= "1960-12":
        S4[i] = not (known[k[-1]] > np.mean([known[q] for q in k[-13:-1]]) and K[i] < K[i - 9:i + 1].mean())
test("6.1", "industry breakouts, long only", book(W1, 1e-3)); test("6.2", "fallen industries (40% below the 5-year high), held a year", book(W2, 1e-3)); test("6.3", "ten long-term loser industries, rebalanced each June", (g3, c3, t3))
test("6.4", "market unless unemployment is rising and price is below its 10-month average", switch(S4)); test("6.5", "market while half the industries are above their 10-month averages", switch(S5))
if __name__ == "__main__":
    a = lib6.record(6, rows)
    for r in rows:
        print(r["id"], r["idea"][:80], "|", r["stat"], f"| p {r['p']:.4f}", "PASS" if r["own_pass"] else "fail"); print("     ", r["reported"])
    print("industries", len(NAMES), M[0], M[-1], "| program 6 tests", a["n_tests"], "BH", a["bh_cutoff_rank"], "| joint", a["joint_n"], a["joint_cutoff_rank"])
