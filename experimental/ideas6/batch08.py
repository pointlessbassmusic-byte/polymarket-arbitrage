"""Program 6 batch 8 scorer (batch08.md). Importing it builds the event lists (no prices); running it scores."""
import bisect, datetime as dt, gzip, json, math, os, re, sys
from collections import defaultdict
import numpy as np
MY = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, MY); D = os.path.join(MY, "data")
from funds import CLS
from funds_fresh import SYMS as FS
from slow import SYMS as SS
rd = lambda n: [json.loads(l) for l in gzip.open(os.path.join(D, n), "rt")]
ETFQ = {k for k, v in json.load(open(os.path.join(D, "dolt_is_etf.json"))).items() if str(v).lower() in ("1", "true")}; NOT = ETFQ | set(CLS) | set(FS) | set(SS)
co = lambda s: bool(re.fullmatch(r"[A-Z]{1,4}|[A-Z]{4}[A-OS-V]", s)) and s not in NOT       # five letters ending in P, Q, W, X, Y, Z, R are preferreds, bankrupt names, warrants, funds, foreign lines, rights
SPLITS = sorted({(e, s) for s, e, a, b in rd("alpaca_splits.jsonl.gz") if co(s) and b and a / b >= 1.5})
reg, spec = defaultdict(dict), []
for s, e, r, sp, fo in rd("alpaca_dividends.jsonl.gz"):
    if co(s) and r and r > 0:
        if sp:
            spec.append((e, s, r))
        else:
            reg[s][e] = reg[s].get(e, 0) + r
O = dt.date.fromisoformat; PAY = {}
for s, m in reg.items():
    k = sorted(m)
    if len(k) >= 6:
        g = [(O(b) - O(a)).days for a, b in zip(k, k[1:])]
        if 80 <= np.median(g) <= 100 and np.mean([abs(m[b] / m[a] - 1) < 1e-6 for a, b in zip(k, k[1:])]) >= 0.5:
            PAY[s] = [(e, m[e]) for e in k]
spec = sorted(set(spec)); NEED = sorted({s for _, s in SPLITS} | {s for _, s, _ in spec} | set(PAY))


def main():
    import lib6
    from lib import p_from_t
    spy = {}
    for r in gzip.open(os.path.join(D, "alpaca_cef_daily.jsonl.gz"), "rt"):
        s, d, o, c, v = json.loads(r)
        if s == "SPY":
            spy[d] = c
    days = sorted(spy); ix = {d: i for i, d in enumerate(days)}; T = len(days); sy = {s: j for j, s in enumerate(NEED)}
    F = np.full((T, len(NEED)), np.nan, np.float32); V = np.zeros((T, len(NEED)), np.float32)
    for r in gzip.open(os.path.join(D, "alpaca_events_daily.jsonl.gz"), "rt"):
        s, d, c, v = json.loads(r); i = ix.get(d)
        if i is not None and s in sy:
            F[i, sy[s]] = c; V[i, sy[s]] = c * v
    H = np.isfinite(F); RAW = {}
    for r in gzip.open(os.path.join(D, "alpaca_special_raw.jsonl.gz"), "rt"):
        s, d, w, c = json.loads(r); RAW[(s, d)] = c
    for i in range(1, T):
        F[i] = np.where(H[i], F[i], F[i - 1])
    global SPLITS, spec, PAY                  # amendment A2: calm names are notes and preferreds
    with np.errstate(all="ignore"):
        Z = np.where(H[1:] & H[:-1], F[1:] / F[:-1] - 1, np.nan); Z[np.abs(Z) > 0.2] = np.nan; sd = np.nanstd(Z, axis=0)
    calm = {s for s in NEED if not sd[sy[s]] >= 0.008}; before = len(PAY)
    SPLITS = [x for x in SPLITS if x[1] not in calm]; spec = [x for x in spec if x[1] not in calm]; PAY = {s: k for s, k in PAY.items() if s not in calm}
    S = np.array([spy[d] for d in days]); payj = np.array([sy[s] for s in PAY])

    def okay(i, j):
        return i >= 60 and i < T and H[i, j] and np.median(V[i - 59:i + 1, j]) >= 1e6
    at = lambda e: bisect.bisect_left(days, e)

    def ev(lst, enter, hold):
        """[(entry index, exit index, column, extra)] for liquid names; a hold must end inside the sample"""
        out = []
        for x in lst:
            a = at(x[0]) + enter; b = a + hold; j = sy[x[1]]
            if 0 <= a and b < T and okay(a, j):
                out.append((a, b, j, x))
        return out
    ret = lambda a, b, j: float(F[b, j] / F[a, j] - 1) * 1e4; mk = lambda a, b: float(S[b] / S[a] - 1) * 1e4; cache = {}

    def payers(a, b):
        if (a, b) not in cache:
            k = [j for j in payj if okay(a, j)]; cache[(a, b)] = float(np.mean(F[b, k] / F[a, k] - 1)) * 1e4
        return cache[(a, b)]

    def series(pairs):                        # [(entry index, value)] -> month -> mean
        m = defaultdict(list)
        for a, v in pairs:
            m[days[a][:7]].append(v)
        return {k: float(np.mean(v)) for k, v in sorted(m.items())}

    def nw(m, lo, hi, L):
        x = np.array([v for k, v in m.items() if lo <= k[:4] <= hi]); n = len(x); e = x - x.mean(); s = e @ e
        for q in range(1, L + 1):
            s += 2 * (1 - q / (L + 1)) * (e[q:] @ e[:-q])
        return float(x.mean()), float(x.mean() / math.sqrt(s / n / n)), n
    rows = []

    def test(rid, idea, gross, net, L, evs, extra=""):
        g, c = series(gross), series(net); A, B, C = nw(g, "2021", "2026", L), nw(g, "2016", "2020", L), nw(c, "2016", "2026", L)
        big = [(a, v) for (a, v), (_, _, j, _) in zip(gross, evs) if np.median(V[a - 59:a + 1, j]) >= 2e7] if evs else []
        rows.append({"id": rid, "idea": idea + " (excess, bp an event; A 2021-26, B 2016-20, C net against SPY)", "stat": " | ".join(f"{k} {v[0]:+.2f} t {v[1]:+.2f} n {v[2]}" for k, v in zip("ABC", (A, B, C))), "p": p_from_t(A[1]),
                     "p_B": p_from_t(B[1]), "p_C": p_from_t(C[1]), "own_pass": bool(A[1] >= 2 and B[1] >= 1 and C[1] >= 1), "reported": f"{len(gross)} events, {len(g)} months, {np.mean([v > 0 for v in g.values()]):.0%} of months above zero"
                     + (f"; large names {'%+.0f t %+.2f n %d months' % nw(series(big), '2016', '2026', L)}" if len(series(big)) > 12 else "") + extra})
    E = ev(SPLITS, 1, 60); test("8.1", "forward splits, 60 sessions after, against SPY", [(a, ret(a, b, j) - mk(a, b)) for a, b, j, _ in E], [(a, ret(a, b, j) - mk(a, b) - 20) for a, b, j, _ in E], 3, E)

    SP = [x for x in spec if 0 < at(x[0]) < T and 0.02 <= x[2] / RAW.get((x[1], days[at(x[0]) - 1]), 1e9) <= 0.25]; E = ev(SP, 1, 60); test("8.2", "special dividends, 60 sessions after, against regular payers", [(a, ret(a, b, j) - payers(a, b)) for a, b, j, _ in E], [(a, ret(a, b, j) - mk(a, b) - 20) for a, b, j, _ in E], 3, E,
                                                         f"; payers minus SPY {np.mean([payers(a, b) - mk(a, b) for a, b, _, _ in E]):+.0f}")
    E = ev(SP, -1, 1); test("8.3", "special dividends, the ex-day itself with the dividend, against regular payers", [(a, ret(a, b, j) - payers(a, b)) for a, b, j, _ in E], [(a, ret(a, b, j) - mk(a, b) - 20) for a, b, j, _ in E], 1, E)
    up, flat = [], []
    for s, k in PAY.items():
        for (e0, r0), (e1, r1) in zip(k, k[1:]):
            if 60 <= (O(e1) - O(e0)).days <= 120:
                (up if r1 / r0 >= 1.1 else flat if abs(r1 / r0 - 1) < 1e-6 else []).append((e1, s))
    U, N = ev(up, 1, 60), ev(flat, 1, 60); cm = defaultdict(list)
    for a, b, j, _ in N:
        cm[days[a][:7]].append(ret(a, b, j) - mk(a, b))
    cm = {k: float(np.mean(v)) for k, v in cm.items()}; U = [u for u in U if days[u[0]][:7] in cm]
    test("8.4", "dividend rises of 10% or more, 60 sessions after, against unchanged payers", [(a, ret(a, b, j) - mk(a, b) - cm[days[a][:7]]) for a, b, j, _ in U], [(a, ret(a, b, j) - mk(a, b) - 20) for a, b, j, _ in U], 3, U, f"; unchanged payers minus SPY {np.mean(list(cm.values())):+.0f}")
    me = [i for i in range(T - 1) if days[i][:7] != days[i + 1][:7]]; exm = {s: {e[:7] for e, _ in k} for s, k in PAY.items()}; g, c = [], []; prev = set(); sizes = []
    for a, b in zip(me, me[1:] + [T - 1]):
        y, m = map(int, days[a][:7].split("-")); nx = (y, m + 1) if m < 12 else (y + 1, 1); want = f"{nx[0] - 1}-{nx[1]:02d}"
        if want < "2016-01":
            continue
        L_ = [s for s in PAY if okay(a, sy[s])]; hot = [s for s in L_ if want in exm[s]]; cold = [s for s in L_ if want not in exm[s] and min(exm[s]) <= want]
        if len(hot) < 20 or len(cold) < 20:
            continue
        h = np.mean([ret(a, b, sy[s]) for s in hot]); k = np.mean([ret(a, b, sy[s]) for s in cold]); turn = 1 - len(set(hot) & prev) / len(hot); prev = set(hot); g.append((a + 1, h - k)); c.append((a + 1, h - mk(a, b) - 20 * turn)); sizes.append((len(hot), len(cold)))
    test("8.5", "regular payers in their expected dividend month, against other payers", g, c, 1, None, f"; names held {np.mean([x for x, _ in sizes]):.0f}, control {np.mean([x for _, x in sizes]):.0f}")
    a = lib6.record(8, rows)
    for r in rows:
        print(r["id"], r["idea"][:80], "|", r["stat"], f"| p {r['p']:.4f}", "PASS" if r["own_pass"] else "fail"); print("     ", r["reported"])
    print("names", len(NEED), "with bars", int(H.any(0).sum()), "calm or no bars, dropped", len(calm), "payers", before, "->", len(PAY), "| program 6 tests", a["n_tests"], "BH", a["bh_cutoff_rank"], "| joint", a["joint_n"], a["joint_cutoff_rank"])


if __name__ == "__main__":
    main()
