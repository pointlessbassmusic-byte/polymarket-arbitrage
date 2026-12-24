"""Program 6 batch 3 scorer (batch03.md). Prints nothing until all tests are computed."""
import batch01 as b1            # computes batch 1 in memory; it records only when run as a script
from batch01 import *           # noqa: F401,F403
from slow import GROUPS
rows.clear()


def load(name):
    m = {}
    for l in gzip.open(os.path.join(D, name), "rt"):
        s, d, o, c, v = json.loads(l); m.setdefault(s, {})[d] = (o, c, v)
    return m


def spreads(name):
    q = {}
    for l in open(os.path.join(D, name)):
        s, d, b, a = json.loads(l)
        if b and a and a > b > 0 and (a - b) / b < 0.1:
            q.setdefault(s, []).append((a - b) / ((a + b) / 2) * 1e4)
    return {s: float(np.median(v)) for s, v in q.items()}


S = load("alpaca_slow_daily.jsonl.gz"); SQ = spreads("alpaca_slow_quotes.jsonl"); SQ.update({k: v for k, v in spreads("alpaca_cef_quotes.jsonl").items() if k in ETF.values() and k not in SQ})
C = {s: np.array([m[d][1] if d in m else np.nan for d in DAYS]) for s, m in S.items()}
pairs_ = [(a, b) for a, b in zip(weeks[:-1], weeks[1:]) if b + 1 < T]


def weekly_group(funds):
    def f(lo, hi):
        x = [C[s][hi] / C[s][lo] - 1 for s in funds if np.isfinite(C[s][hi]) and np.isfinite(C[s][lo])]
        return float(np.mean(x)) if x else np.nan
    return f


def weekly_class(c):
    def f(lo, hi):
        a = lo if lo in WK else lo - 1; el = eligible(a, COL[c], 70) if a >= 70 else COL[c][:0]
        if len(el) < 15:
            return np.nan
        el = el[~(np.abs(R1[lo + 1:hi + 1][:, el]) > 0.4).any(0)]
        return float((F[hi, el] / F[lo, el] - 1).mean())
    return f


WK = set(weeks)


def leadlag(f, lead, cost):
    """week -> (signed outcome bp, long-only net or None, leader's week, outcome). The signal week ends at pairs_[k][0]."""
    L = C[lead] if lead in C else F[:, SI[lead]]; same = [(f(a, b), L[b] / L[a] - 1) for a, b in pairs_]; out = {}; held = 0; betas = {}
    for k in range(1, len(pairs_)):
        h = np.array([z for z in same[max(0, k - 104):k] if np.isfinite(z[0])])
        if len(h) < 52:
            continue
        a, b = pairs_[k]; beta = np.cov(h[:, 0], h[:, 1])[0, 1] / h[:, 1].var(ddof=1); y = f(a + 1, b + 1)
        if not np.isfinite(y):
            continue
        sig = same[k - 1][1]; r = (y - beta * (L[b + 1] / L[a + 1] - 1)) * 1e4; up = int(sig > 0); full = cost[0] + abs(beta) * cost[1]
        out[a] = [np.sign(sig) * r, (r - full / 2 * (1 - held)) if up else None, sig, r]; betas[a] = beta
        if held and not up and prev in out:
            out[prev][1] -= full / 2                      # the exit half, booked to the last week held
        held = up; prev = a if up else prev if held else a
    return out, betas


def pooled(rid, idea, parts):
    ks = sorted(set().union(*parts.values())); sg = lambda lo, hi: [np.mean([o[w][0] for o in parts.values() if w in o]) for w in ks if lo <= DT[w].year <= hi]
    ln = [np.mean([o[w][1] for o in parts.values() if w in o and o[w][1] is not None]) for w in ks if any(w in o and o[w][1] is not None for o in parts.values())]
    rep_ = []
    for g, o in parts.items():
        x = np.array([v[2] for v in o.values()]); y = np.array([v[3] for v in o.values()]); b = np.cov(x, y)[0, 1] / x.var(ddof=1); e = y - y.mean() - b * (x - x.mean()); t = b / math.sqrt((e ** 2).sum() / (len(x) - 2) / ((x - x.mean()) ** 2).sum())
        m = mt([v[0] for v in o.values()]); q = mt([v[1] for v in o.values() if v[1] is not None]); rep_.append(f"{g} signed {m[0]:+.1f} t {m[1]:+.2f}, long net {q[0]:+.1f} t {q[1]:+.2f}, slope {b/1e4:+.3f} t {t:+.2f}")
    three(rid, idea, mt(sg(2021, 2026)), mt(sg(2016, 2020)), mt(ln), "; ".join(rep_))


gc = lambda g: (float(np.median([SQ[s] for s in GROUPS[g][1] if s in SQ])), SQ[GROUPS[g][0]])
G = {g: leadlag(weekly_group(GROUPS[g][1]), GROUPS[g][0], gc(g))[0] for g in GROUPS}
tail = " (sign of the leader's week x next week's beta-hedged return; A 2021-26, B 2016-20, C long weeks net)"
pooled("3.1", "Treasuries lead municipal bond funds" + tail, {"muni": G["muni"]})
pooled("3.2", "junk bonds lead bank-loan funds" + tail, {"loan": G["loan"]})
pooled("3.3", "stocks lead junk, preferred, BDC/mortgage REIT, emerging debt and convertible funds" + tail, {g: G[g] for g in ("junk", "preferred", "bdc_reit", "em_debt", "convert")})
CL = {c: leadlag(weekly_class(c), ETF[c], (SPMED[c], SQ[ETF[c]])) for c in COL}
pooled("3.4", "the class ETF leads closed-end funds" + tail, {c: v[0] for c, v in CL.items()})

O = np.full_like(P, np.nan)
for s, m in load("alpaca_cef_daily.jsonl.gz").items():
    for d, (o, c, v) in m.items():
        if d in IX:
            O[IX[d], SI[s]] = o
day = {c: {} for c in COL}
for c, cols in COL.items():
    e = SI[ETF[c]]; bk = sorted(CL[c][1])
    for i in range(260, T - 1):
        ks = [w for w in bk if w <= i]
        if not ks:
            continue
        h = R1[i - 252:i, e]; r0 = R1[i, e]; lo, hi = np.quantile(h, [.2, .8]); s = 1 if r0 >= hi else -1 if r0 <= lo else 0
        if not s:
            continue
        el = eligible(i, cols, 70); el = el[np.isfinite(O[i + 1, el])]
        if len(el) < 15:
            continue
        x = P[i + 1, el] / O[i + 1, el] - 1; x = x[np.abs(x) < 0.4]; r = (x.mean() - CL[c][1][ks[-1]] * (P[i + 1, e] / O[i + 1, e] - 1)) * 1e4
        day[c][i] = [s * r, r - SPMED[c] - abs(CL[c][1][ks[-1]]) * SQ[ETF[c]] if s > 0 else None, r0, r]
pooled("3.5", "the day after a large move of the class ETF, closed-end funds follow from open to close (A 2021-26, B 2017-20, C top-fifth days long, net)", day)
if __name__ == "__main__":
    a = lib6.record(3, rows)
    for r in rows:
        print(r["id"], r["idea"][:90], "|", r["stat"], f"| p {r['p']:.4f}", "PASS" if r["own_pass"] else "fail"); print("     ", r["reported"])
    print("spreads", {k: round(v, 1) for k, v in SQ.items()}); print("program 6 tests", a["n_tests"], "BH", a["bh_cutoff_rank"], "| joint", a["joint_n"], a["joint_cutoff_rank"], "| rec", [t["id"] for t in a["tests"] if t["recommend"]])
