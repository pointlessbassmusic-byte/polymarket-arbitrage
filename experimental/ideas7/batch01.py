"""Program 7 batch 1 scorer (batch01.md). Prints nothing until all tests are computed."""
import bisect, datetime as dt, gzip, json, math, os, sys
from collections import defaultdict
import numpy as np
MY = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, MY)
import lib7, panel7
from lib import p_from_t
Z = panel7.load(); F, H, V, S = Z["F"], Z["H"], Z["V"], Z["S"]; days = list(Z["days"]); names = list(Z["names"]); sy = {s: j for j, s in enumerate(names)}; T = len(days); D = panel7.D
X = json.load(gzip.open(os.path.join(D, "month_ends.json.gz"), "rt")); ix = {d: i for i, d in enumerate(days)}
E = defaultdict(dict); RK = defaultdict(dict)
for m, s, p, d, pe, c, n in X["est"]:
    if s in sy:
        E[m][(s, p)] = (pe, c, n)
for m, s, d, r in X["rank"]:
    if s in sy:
        RK[m][s] = r
ME = sorted(m for m in E if m in ix)
med = {}


def dv(i):
    if i not in med:
        med[i] = np.median(V[max(0, i - 59):i + 1], axis=0)
    return med[i]


def universe(m):
    i = ix[m]
    if i < 60 or i + 1 >= T:
        return []
    ok = H[i] & H[i + 1] & (H[i - 59:i + 1].mean(0) >= 0.9) & (dv(i) >= 2e6); return [s for (s, p), (pe, c, n) in E[m].items() if p == "C" and n >= 3 and ok[sy[s]]]


def revision(m, back):
    k = ME.index(m)
    if k < back:
        return {}
    o = ME[k - back]; out = {}
    for s in universe(m):
        pe, c, n = E[m][(s, "C")]; old = [E[o][(s, p)][1] for p in "CN" if (s, p) in E[o] and E[o][(s, p)][0] == pe]
        if old:
            out[s] = (c - old[0]) / max(abs(old[0]), 0.10)
    return out


def nw(m, lo, hi, L=3):
    x = np.array([v for k, v in sorted(m.items()) if lo <= k[:4] <= hi]); n = len(x); e = x - x.mean(); s = e @ e
    for q in range(1, L + 1):
        s += 2 * (1 - q / (L + 1)) * (e[q:] @ e[:-q])
    return float(x.mean()), float(x.mean() / math.sqrt(s / n / n)), n


rows = []
f3 = lambda z: f"{z[0]:+.0f} (t {z[1]:+.2f})"


def three(rid, idea, ls, lg, eras, rep):
    A, B, C = nw(ls, *eras[0]), nw(ls, *eras[1]), nw(lg, "2017", "2026")
    rows.append({"id": rid, "idea": idea, "stat": " | ".join(f"{k} {v[0]:+.2f} t {v[1]:+.2f} n {v[2]}" for k, v in zip("ABC", (A, B, C))), "p": p_from_t(A[1]), "p_B": p_from_t(B[1]), "p_C": p_from_t(C[1]),
                 "own_pass": bool(A[1] >= 2 and B[1] >= 1 and C[1] >= 1), "reported": rep})


def monthly(rid, idea, pick):
    """pick(month, names allowed) -> (long, short) lists"""
    def run(lo, hi):
        ls, lg, sp, tv, nn, prev = {}, {}, {}, [], [], {}
        for m, m2 in zip(ME, ME[1:]):
            i, x = ix[m] + 1, ix[m2] + 1
            if x >= T:
                continue
            U = [s for s in universe(m) if lo <= dv(ix[m])[sy[s]] < hi]; L, Sh = pick(m, U)
            if len(L) < 10 or len(Sh) < 10:
                continue
            r = lambda q: float(np.mean(F[x, [sy[s] for s in q]] / F[i, [sy[s] for s in q]] - 1)) * 1e4; w = {s: 1 / len(L) for s in L}; t = sum(abs(w.get(s, 0) - prev.get(s, 0)) for s in set(w) | set(prev)) / 2; prev = w
            a, b, u = r(L), r(Sh), r(U); k = days[i][:7]; ls[k] = a - b; lg[k] = a - u - 20 * t; sp[k] = a - 20 * t - float(S[x] / S[i] - 1) * 1e4; tv.append(t); nn.append((len(L), len(Sh)))
        return ls, lg, sp, tv, nn
    ls, lg, sp, tv, nn = run(2e6, 1e18); a, b = run(2e6, 2e7), run(2e7, 1e18); v = sorted(ls.values()); drop = {k: x for k, x in ls.items() if x not in (v[0], v[-1])}
    three(rid, idea + " (bp a month; A 2022-26, B 2018-21, C long side minus universe, net)", ls, lg, (("2022", "2026"), ("2017", "2021")),
          f"names {np.mean([x for x, _ in nn]):.0f} long, {np.mean([y for _, y in nn]):.0f} short; turnover {np.mean(tv):.0%} a month; long side net against SPY {f3(nw(sp, '2017', '2026'))}; $2-20m names: long-short {f3(nw(a[0], '2017', '2026'))}, long net {f3(nw(a[1], '2017', '2026'))}; "
          f"above $20m: {f3(nw(b[0], '2017', '2026'))}, {f3(nw(b[1], '2017', '2026'))}; all years without the best and worst month {f3(nw(drop, '2017', '2026'))}")


def tenths(back):
    memo = {m: revision(m, back) for m in ME}

    def pick(m, U):
        q = [(memo[m][s], s) for s in U if s in memo[m]]
        if len(q) < 100:
            return [], []
        q.sort(); k = len(q) // 10; return [s for _, s in q[-k:]], [s for _, s in q[:k]]
    return pick


monthly("1.1", "one-month forecast revision, top minus bottom tenth", tenths(1)); monthly("1.2", "three-month forecast revision, top minus bottom tenth", tenths(3))
monthly("1.3", "Zacks Strong Buy minus Strong Sell", lambda m, U: ([s for s in U if RK[m].get(s) == "Strong Buy"], [s for s in U if RK[m].get(s) == "Strong Sell"]))

uni = {m: np.array([sy[s] for s in universe(m)]) for m in ME}; keys = [m for m in ME if len(uni[m])]; ub = {}


def ubar(a, b):
    """universe average return from session a to b, names of the last month end before a"""
    if (a, b) not in ub:
        k = keys[max(0, bisect.bisect_left(keys, days[a]) - 1)]; j = uni[k]; ub[(a, b)] = (float(np.nanmean(F[b, j] / F[a, j] - 1)) * 1e4, set(j.tolist()))
    return ub[(a, b)]


EV = []
for s, d, pe, rep, est in json.load(gzip.open(os.path.join(D, "earnings_events.json.gz"), "rt")):
    j = sy[s]; q = bisect.bisect_left(days, d); a = q + 2; b = a + 60
    if q >= 62 and b < T and H[a, j] and H[q - 1, j] and dv(q - 1)[j] >= 2e6 and j in ubar(a, b)[1]:
        EV.append({"d": d, "a": a, "j": j, "s": (rep - est) / max(abs(est), 0.10), "r": float(F[b, j] / F[a, j] - 1) * 1e4 - ubar(a, b)[0], "re": float(F[min(q + 1, T - 1), j] / F[q - 1, j] - 1) * 1e4 - ubar(q - 1, q + 1)[0], "spy": float(F[b, j] / F[a, j] - 1) * 1e4 - float(S[b] / S[a] - 1) * 1e4, "v": float(dv(q - 1)[j])})
EV.sort(key=lambda e: e["d"]); DD = [e["d"] for e in EV]; ord_ = lambda d: dt.date.fromisoformat(d)
for i, e in enumerate(EV):
    lo = bisect.bisect_left(DD, str(ord_(e["d"]) - dt.timedelta(90))); hi = bisect.bisect_left(DD, e["d"]); w = EV[lo:hi]
    if len(w) >= 200:
        q = np.array([x["s"] for x in w]); z = np.array([x["re"] for x in w]); e["ps"] = float((q < e["s"]).mean() + (q == e["s"]).mean() / 2); e["pr"] = float((z < e["re"]).mean())


def events(rid, idea, up, dn):
    ok = [e for e in EV if "ps" in e]; mon = lambda q, f: (lambda m: {k: float(np.mean(v)) for k, v in m.items()})((lambda m: [m[days[e["a"]][:7]].append(f(e)) for e in q] and m)(defaultdict(list)))
    def ls(q):
        U, N = mon([e for e in q if up(e)], lambda e: e["r"]), mon([e for e in q if dn(e)], lambda e: e["r"]); return {k: U[k] - N[k] for k in U if k in N}
    U = [e for e in ok if up(e)]; N = [e for e in ok if dn(e)]; L = mon(U, lambda e: e["r"] - 20); Q = ls(ok); v = sorted(Q.values()); drop = {k: x for k, x in Q.items() if x not in (v[0], v[-1])}; sm = [e for e in ok if e["v"] < 2e7]; bg = [e for e in ok if e["v"] >= 2e7]
    three(rid, idea + " (bp over 60 sessions; A 2023-26, B 2020-22, C long side minus universe, net)", Q, L, (("2023", "2026"), ("2020", "2022")),
          f"{len(U)} long events, {len(N)} short; long side net against SPY {f3(nw(mon(U, lambda e: e['spy'] - 20), '2017', '2026'))}; long median {np.median([e['r'] for e in U]):+.0f}, short median {np.median([e['r'] for e in N]):+.0f}; $2-20m long-short {f3(nw(ls(sm), '2017', '2026'))}, above $20m {f3(nw(ls(bg), '2017', '2026'))}; without best and worst month {f3(nw(drop, '2017', '2026'))}")


events("1.4", "earnings surprise, top minus bottom tenth", lambda e: e["ps"] >= 0.9, lambda e: e["ps"] < 0.1)
events("1.5", "earnings surprise confirmed by the price reaction, both top third minus both bottom third", lambda e: e["ps"] >= 2 / 3 and e["pr"] >= 2 / 3, lambda e: e["ps"] < 1 / 3 and e["pr"] < 1 / 3)
if __name__ == "__main__":
    a = lib7.record(1, rows)
    for r in rows:
        print(r["id"], r["idea"][:90], "|", r["stat"], f"| p {r['p']:.4f}", "PASS" if r["own_pass"] else "fail"); print("     ", r["reported"])
    print("universe a month", [len(uni[m]) for m in keys[::18]], "events", len(EV), "| program 7 tests", a["n_tests"], "BH", a["bh_cutoff_rank"], "| joint", a["joint_n"], a["joint_cutoff_rank"])
