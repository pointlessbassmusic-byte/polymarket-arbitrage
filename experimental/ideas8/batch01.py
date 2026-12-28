"""Program 8 batch 1 (batch01.md). Uses program 6's panel and data; prints nothing until all is computed."""
import os, sys
MY = os.path.dirname(os.path.abspath(__file__)); EXP = os.path.dirname(MY); sys.path.insert(0, os.path.join(EXP, "ideas6"))
from batch04 import *            # noqa: F401,F403   Panel, CEF, FRESH, months, DAYS, DT, T, D, p_from_t
sys.path.insert(0, MY)
import lib8
one, two = Panel({"muni": CEF["muni"]}, "alpaca_cef_daily.jsonl.gz", "alpaca_cef_vwap.jsonl.gz", "alpaca_cef_quotes.jsonl", 1), Panel({"muni": FRESH["muni"]}, "alpaca_fresh_daily.jsonl.gz", "alpaca_fresh_vwap.jsonl.gz", "alpaca_fresh_quotes.jsonl", 1)
k1, k2 = one.C["muni"], two.C["muni"]; F, HH, V, SPR, R = (np.concatenate([getattr(one, a)[..., k1], getattr(two, a)[..., k2]], axis=-1) for a in ("F", "H", "V", "S", "R")); NAMES = [one.sy[j] for j in k1] + [two.sy[j] for j in k2]
RAWP = np.full_like(F, np.nan)
for f, pos in (("alpaca_cef_vwap.jsonl.gz", {one.sy[j]: i for i, j in enumerate(k1)}), ("alpaca_fresh_vwap.jsonl.gz", {two.sy[j]: i + len(k1) for i, j in enumerate(k2)})):
    for l in gzip.open(os.path.join(D, f), "rt"):
        s, d, w, c = json.loads(l)
        if s in pos and d in IX:
            RAWP[IX[d], pos[s]] = c
bench = {}
for f in ("alpaca_cef_daily.jsonl.gz", "alpaca_slow_daily.jsonl.gz"):
    for l in gzip.open(os.path.join(D, f), "rt"):
        if l[2:5] in ("SPY", "MUB", "TLT"):
            s, d, o, c, v = json.loads(l)
            if d in IX and s in ("SPY", "MUB", "TLT"):
                bench.setdefault(s, np.full(T, np.nan))[IX[d]] = c
rfd = {}
for l in gzip.open(os.path.join(os.path.dirname(EXP), "mandel/archive/data/french-ff3-daily.jsonl.gz"), "rt"):
    v = json.loads(l)["value"]; rfd[v["day"]] = v["RF"] / 100
last = rfd[max(rfd)]; RF = np.cumprod([1 + rfd.get(d, last) for d in DAYS])


def eligible(i, look=63):
    return np.array([j for j in range(len(NAMES)) if HH[i, j] and HH[i + 1, j] and np.isfinite(F[i - look, j]) and HH[i - look:i + 1, j].mean() >= 0.9 and np.median(V[i - 59:i + 1, j]) >= 3e5])


SIGS = [(a, b) for a, b in zip(months, months[1:]) if a >= 70 and b + 1 < T]; CACHE = {}
for a, b in SIGS:
    e = eligible(a); e = e[~(np.abs(R[a + 2:b + 2][:, e]) > 0.4).any(0)]; s = F[a, e] / F[a - 63, e] - 1; CACHE[a] = e[np.argsort(s, kind="stable")]


def rule(size):
    """size: None = a fifth, 'all' = every fund held, or a number. Returns net monthly returns."""
    prev, out = {}, []
    for a, b in SIGS:
        o = CACHE[a]; p = o if size == "all" else o[:len(o) // 5 if size is None else size]; w = {j: 1 / len(p) for j in p}; r = F[b + 1, p] / F[a + 1, p] - 1
        c = 0 if size == "all" else sum(abs(w.get(j, 0) - prev.get(j, 0)) * SPR[j] / 2e4 for j in set(w) | set(prev)); prev = w; out.append(r.mean() - c)
    return np.array(out)


per = lambda x: np.array([x[b + 1] / x[a + 1] - 1 for a, b in SIGS]); rf, mub, tlt, spy = per(RF), per(bench["MUB"]), per(bench["TLT"]), per(bench["SPY"]); yr = np.array([DT[a + 1].year for a, _ in SIGS])


def alpha(x, lo, hi):
    k = (yr >= lo) & (yr <= hi); z = np.column_stack([np.ones(k.sum()), mub[k] - rf[k], tlt[k] - rf[k]]); y = x[k] - rf[k]; b = np.linalg.lstsq(z, y, rcond=None)[0]; e = (y - z @ b)[:, None] * z; s = e.T @ e
    for L in range(1, 4):
        g = e[L:].T @ e[:-L]; s += (1 - L / 4) * (g + g.T)
    v = np.linalg.inv(z.T @ z); v = v @ s @ v; return float(b[0]) * 1e4, float(b[0] / math.sqrt(v[0, 0])), int(k.sum()), [round(float(q), 2) for q in b[1:]]


def line(x):
    c = np.concatenate([[1], np.cumprod(1 + x)]); y = {q: np.prod(1 + x[yr == q]) - 1 for q in sorted(set(yr))}; w = min(y, key=y.get); return f"{(c[-1] ** (12 / len(x)) - 1) * 100:+.1f}% a year, worst fall {(c / np.maximum.accumulate(c) - 1).min():.0%}, worst year {w} {y[w]:+.0%}"


def account(start, n=5):
    """whole shares at raw closes; fund total returns on the shares held; each trade pays half the fund's own spread"""
    cash, pos, path, paid = float(start), {}, [], 0.0
    for a, b in SIGS:
        x = a + 1; o = CACHE[a]; tgt = [j for j in o[:n]]; val = cash + sum(pos.values()); want = {}
        for j in tgt:
            q = math.floor(val / n * 0.998 / RAWP[x, j]) if np.isfinite(RAWP[x, j]) else 0; want[j] = q * RAWP[x, j]
        for j in set(pos) | set(want):
            old, new = pos.get(j, 0.0), want.get(j, 0.0)
            if j in want and old and abs(new - old) < 0.25 * new:              # leave a holding alone when it is within a quarter of its target
                want[j] = old; continue
            fee = abs(new - old) * SPR[j] / 2e4; paid += fee; cash -= new - old + fee
        pos = {j: v for j, v in want.items() if v}; cash *= RF[b + 1] / RF[x]; pos = {j: v * F[b + 1, j] / F[x, j] for j, v in pos.items()}; path.append(cash + sum(pos.values()))
    p = np.array([start] + path); return p[-1], (p / np.maximum.accumulate(p) - 1).min(), paid


fifth, five, avg = rule(None), rule(5), rule("all"); rows, st3 = [], lambda z: f"{z[0]:+.2f} t {z[1]:+.2f} n {z[2]}"


def test(rid, idea, A, B, C, rep):
    rows.append({"id": rid, "idea": idea, "stat": f"A {st3(A)} | B {st3(B)} | C {st3(C)}", "p": p_from_t(A[1]), "p_B": p_from_t(B[1]), "p_C": p_from_t(C[1]), "own_pass": bool(A[1] >= 2 and B[1] >= 1 and C[1] >= 1), "reported": rep})


A = alpha(fifth, 2016, 2026); G = alpha(avg, 2016, 2026)
test("1.1", "municipal laggard rule against bonds: monthly intercept over MUB and TLT, net, bp (A the fifth, all months; B 2016-20; C five funds, all months)", A, alpha(fifth, 2016, 2020), alpha(five, 2016, 2026), f"weights on MUB and TLT {A[3]}; the fifth 2021 on {st3(alpha(fifth, 2021, 2026))}")
test("1.2", "the average municipal closed-end fund against bonds, bp a month (A all months, B 2016-20, C 2021-26)", G, alpha(avg, 2016, 2020), alpha(avg, 2021, 2026), f"weights on MUB and TLT {G[3]}")
rng = np.random.default_rng(20261228)
g5 = np.array([(F[b + 1, CACHE[a][:len(CACHE[a]) // 5]] / F[a + 1, CACHE[a][:len(CACHE[a]) // 5]] - 1).mean() for a, b in SIGS]); draws = [np.prod([1 + (F[b + 1, q] / F[a + 1, q] - 1).mean() for a, b in SIGS for q in [rng.choice(CACHE[a], len(CACHE[a]) // 5, replace=False)]]) for _ in range(500)]
if __name__ == "__main__":
    a = lib8.record(1, rows)
    for r in rows:
        print(r["id"], r["idea"][:70], "|", r["stat"], f"| p {r['p']:.4f}", "PASS" if r["own_pass"] else "fail", "|", r["reported"])
    print("months", len(SIGS), DAYS[SIGS[0][0] + 1], "to", DAYS[SIGS[-1][1] + 1], "funds a month", [len(CACHE[a]) for a, _ in SIGS][::20]); print("1.3 before costs the rule beats", f"{np.mean(np.array(draws) < np.prod(1 + g5)):.1%} of 500 random picks")
    for n, x in (("rule, a fifth", fifth), ("rule, five funds", five), ("average fund", avg), ("MUB", mub), ("SPY", spy), ("T-bills", rf)):
        print(f"  {n:18s}", line(x))
    for s0 in (2000, 5000, 10000):
        e, dd, paid = account(s0); print(f"  ${s0:,} in five funds -> ${e:,.0f}, worst fall {dd:.0%}, spreads paid ${paid:,.0f}; MUB ${s0 * np.prod(1 + mub):,.0f}, average fund ${s0 * np.prod(1 + avg):,.0f}, T-bills ${s0 * np.prod(1 + rf):,.0f}, SPY ${s0 * np.prod(1 + spy):,.0f}")
    print("program 8 tests", a["n_tests"], "| joint", a["joint_n"], a["joint_cutoff_rank"])
