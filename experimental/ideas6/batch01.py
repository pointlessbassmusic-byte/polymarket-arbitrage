"""Program 6 batch 1 scorer (batch01.md). Prints nothing until every test is computed."""
import os, sys, json, math, datetime as dt
import numpy as np
MY = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, MY)
from cef import *   # noqa: F401,F403
import lib6
sys.path.insert(0, os.path.join(os.path.dirname(MY), "ideas4"))
from lib import p_from_t
Q = {}
for l in open(os.path.join(D, "alpaca_cef_quotes.jsonl")):
    s, d, b, a = json.loads(l)
    if b and a and a > b > 0 and (a - b) / b < 0.1:
        Q.setdefault(s, []).append((a - b) / ((a + b) / 2) * 1e4)
SP = np.full(len(SY), np.nan)
for c, cols in COL.items():
    m = {j: float(np.median(Q[SY[j]])) for j in cols if len(Q.get(SY[j], [])) >= 3}; p75 = float(np.percentile(list(m.values()), 75))
    for j in cols:
        SP[j] = m.get(j, p75)
SPMED = {c: float(np.median(SP[cols])) for c, cols in COL.items()}


def mt(x):
    x = np.asarray(x, float); return float(x.mean()), float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))), len(x)


rows = []


def three(rid, idea, A, B, C, rep):
    rows.append({"id": rid, "idea": idea, "stat": " | ".join(f"{k} {v[0]:+.2f} t {v[1]:+.2f} n {v[2]}" for k, v in zip("ABC", (A, B, C))), "p": p_from_t(A[1]), "p_B": p_from_t(B[1]),
                 "p_C": p_from_t(C[1]), "own_pass": bool(A[1] >= 2 and B[1] >= 1 and C[1] >= 1), "reported": rep})


def sort_period(i, x, sig0, look, prev):
    """Signal at session i over sessions sig0..i; hold from close i+1 to close x. Per class: (loser, winner, mean, cost), bp."""
    out = {}; dropped = 0
    for c, cols in COL.items():
        el = eligible(i, cols, look); el = el[np.isfinite(F[sig0, el])]
        bad = (np.abs(R1[i + 2:x + 1][:, el]) > 0.4).any(0); dropped += int(bad.sum()); el = el[~bad]
        if len(el) < 15:
            prev.pop(c, None); continue
        s = F[i, el] / F[sig0, el] - 1; r = (F[x, el] / F[i + 1, el] - 1) * 1e4; o = np.argsort(s, kind="stable"); k = max(1, len(el) // 5)
        L, W = o[:k], o[-k:]; w = {el[a]: 1 / k for a in L}; p = prev.get(c, {})
        cost = sum(abs(w.get(j, 0) - p.get(j, 0)) * SP[j] / 2 for j in set(w) | set(p)); prev[c] = w
        out[c] = (r[L].mean(), r[W].mean(), r.mean(), cost)
    return out, dropped


def run(sig, look):
    prev, res, drop = {}, [], 0
    for a, b in zip(sig[:-1], sig[1:]):
        if a - look < 0 or b + 1 >= T:
            continue
        o, n = sort_period(a, b + 1, a - look, look, prev); drop += n
        if o:
            res.append((DT[a], o))
    return res, drop


av = lambda o, f: float(np.mean([f(v) for v in o.values()]))
LS, LONG, NET = (lambda v: v[0] - v[1]), (lambda v: v[0] - v[2]), (lambda v: v[0] - v[2] - v[3])


def rep(res, drop):
    per = "; ".join(f"{c} LS {m:+.1f} t {t:+.2f}, long net {m2:+.1f} t {t2:+.2f}" for c in COL for (m, t, _), (m2, t2, _) in [(mt([LS(o[c]) for _, o in res if c in o]), mt([NET(o[c]) for _, o in res if c in o]))])
    return (f"long gross {np.mean([av(o, LONG) for _, o in res]):+.1f}, turnover cost {np.mean([av(o, lambda v: v[3]) for _, o in res]):.1f} bp a period; winners minus class {np.mean([av(o, lambda v: v[1] - v[2]) for _, o in res]):+.1f}; "
            f"net 2021 on {'%+.1f t %+.2f n %d' % mt([av(o, NET) for d, o in res if d.year >= 2021])}; {per}; dropped fund-periods {drop}; median spreads { {c: round(v, 1) for c, v in SPMED.items()} }")


for rid, name, sig, look in (("1.1", "one-week reversal", weeks, 5), ("1.2", "three-month reversal, one-month hold", months, 63), ("1.3", "twelve-month reversal, one-month hold", months, 252)):
    res, dr = run(sig, look)
    three(rid, f"closed-end funds: {name}, losers minus winners inside a class (A 2021-26, B 2016-20, C losers minus class, net)",
          mt([av(o, LS) for d, o in res if d.year >= 2021]), mt([av(o, LS) for d, o in res if d.year < 2021]), mt([av(o, NET) for _, o in res]), rep(res, dr))

last = lambda y, m, d: max(i for i in range(T) if DT[i] <= dt.date(y, m, d))
wA, wJ = [], []
for y in range(2016, 2026):
    base = last(y - 1, 12, 31) if y > 2016 else 0
    for sm, em, ey, out in ((12, 1, y + 1, wA), (6, 7, y, wJ)):
        i = last(y, sm, 15); x = last(ey, em, 31); o, _ = sort_period(i, x, base, i - base, {}); out.append(o)
full = [SP[j] for j in range(len(SY)) if np.isfinite(SP[j])]
net = lambda v: v[0] - v[2] - 2 * v[3]          # v[3] from an empty book is half a spread: entry only, so a round trip is twice that
three("1.4", "closed-end funds: December tax selling, the year's losers bought in mid-December to end of January (A losers minus winners, B minus a June placebo, C losers minus class, net)",
      mt([av(o, LS) for o in wA]), mt([av(a, LS) - av(b, LS) for a, b in zip(wA, wJ)]), mt([av(o, net) for o in wA]),
      "by winter LS " + str([round(av(o, LS)) for o in wA]) + "; losers minus class net " + str([round(av(o, net)) for o in wA]) + "; June " + str([round(av(o, LS)) for o in wJ]))

series = {}
for c, cols in COL.items():
    e = SI[ETF[c]]; W = weeks; sigr, holdr = [], []
    for a, b in zip(W[:-1], W[1:]):
        el = eligible(a, cols, 70) if a >= 70 else cols[:0]
        if len(el) < 15 or b + 1 >= T:
            sigr.append((np.nan,) * 2); holdr.append((np.nan,) * 2); continue
        ok = ~(np.abs(R1[a + 1:b + 2][:, el]) > 0.4).any(0); el = el[ok]
        sigr.append((float((F[b, el] / F[a, el] - 1).mean()), F[b, e] / F[a, e] - 1)); holdr.append((float((F[b + 1, el] / F[a + 1, el] - 1).mean()), F[b + 1, e] / F[a + 1, e] - 1))
    sigr, holdr = np.array(sigr), np.array(holdr); out = {}; pos0 = 0
    beta = np.full(len(sigr), np.nan); resid = np.full(len(sigr), np.nan)
    for k in range(len(sigr)):
        h = sigr[max(0, k - 104):k]; h = h[np.isfinite(h[:, 0])]
        if len(h) >= 52 and np.isfinite(sigr[k, 0]):
            beta[k] = np.cov(h[:, 0], h[:, 1])[0, 1] / h[:, 1].var(ddof=1); resid[k] = sigr[k, 0] - beta[k] * sigr[k, 1]
    for k in range(4, len(sigr)):
        s = resid[k - 4:k]
        if np.isfinite(s).all() and np.isfinite(holdr[k, 0]) and np.isfinite(beta[k]):
            p = -np.sign(s.sum()); r = (holdr[k, 0] - beta[k] * holdr[k, 1]) * 1e4; lp = 1 if p > 0 else 0
            out[W[k]] = (p * r, r - SPMED[c] * abs(lp - pos0) if lp else None, lp); pos0 = lp
    series[c] = out
wk = sorted(set().union(*series.values()))
g = lambda lo, hi: [np.mean([series[c][w][0] for c in series if w in series[c]]) for w in wk if lo <= DT[w].year <= hi]
lo = [np.mean([series[c][w][1] for c in series if w in series[c] and series[c][w][1] is not None]) for w in wk if any(w in series[c] and series[c][w][1] is not None for c in series)]
three("1.5", "closed-end fund class discounts revert: minus the sign of the last 4 weekly residuals, next week's residual (A 2021-26, B 2017-20, C long weeks only, net)",
      mt(g(2021, 2026)), mt(g(2016, 2020)), mt(lo), "; ".join(f"{c} {'%+.1f t %+.2f n %d' % mt([v[0] for v in series[c].values()])}" for c in series))
if __name__ == "__main__":
    a = lib6.record(1, rows)
    for r in rows:
        print(r["id"], r["idea"][:90], "|", r["stat"], f"| p {r['p']:.4f}", "PASS" if r["own_pass"] else "fail"); print("     ", r["reported"])
    print("program 6 tests", a["n_tests"], "BH", a["bh_cutoff_rank"], "| joint", a["joint_n"], a["joint_cutoff_rank"], "| rec", [t["id"] for t in a["tests"] if t["recommend"]])
