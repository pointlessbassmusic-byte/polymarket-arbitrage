"""Program 7 batch 2 scorer (batch02.md). Prints nothing until all tests are computed."""
import batch01 as b                       # computes batch 1 in memory; records only when run as a script
from batch01 import *                     # noqa: F401,F403
rows.clear(); Y = json.load(gzip.open(os.path.join(D, "month_ends2.json.gz"), "rt")); EP, SA = defaultdict(dict), defaultdict(dict)
for m, s, p, c, r, h, l in Y["eps"]:
    EP[m][(s, p)] = (c, r, h, l)
for m, s, p, pe, c in Y["sales"]:
    SA[m][(s, p)] = (pe, c)


def sales(m, back=3):
    k = ME.index(m); out = {}
    if k >= back:
        o = SA[ME[k - back]]
        for (s, p), (pe, c) in SA[m].items():
            if p == "C":
                old = [o[(s, q)][1] for q in "CN" if (s, q) in o and o[(s, q)][0] == pe]
                if old and old[0] > 0:
                    out[s] = c / old[0] - 1
    return out


def agree(m):
    return {s: -(h - l) / max(abs(c), 0.10) for (s, p), (c, r, h, l) in EP[m].items() if p == "Y" and h is not None and l is not None}


def newest(m):
    out = {}
    for s in {s for s, _ in EP[m]}:
        for p in "QY":
            v = EP[m].get((s, p))
            if v and v[1] is not None:
                out[s] = (v[1] - v[0]) / max(abs(v[0]), 0.10); break
    return out


def pct(x):
    x = np.asarray(x, float); o = np.argsort(np.argsort(x, kind="stable"), kind="stable").astype(float); u, inv = np.unique(x, return_inverse=True); return (np.bincount(inv, o) / np.bincount(inv))[inv] / max(1, len(x) - 1)


SIG = {m: {"2.1": revision(m, 3), "2.2": sales(m), "2.3": agree(m), "2.4": newest(m)} for m in ME}
for m in ME:
    U = universe(m); R = defaultdict(list)
    for k in ("2.1", "2.2", "2.3", "2.4"):
        q = [s for s in U if s in SIG[m][k]]
        if len(q) >= 200:
            for s, v in zip(q, pct([SIG[m][k][s] for s in q])):
                R[s].append(v)
    SIG[m]["2.5"] = {s: float(np.mean(v)) for s, v in R.items() if len(v) >= 3}
NAME = {"2.1": "three-month revision of the earnings forecast", "2.2": "three-month revision of the sales forecast", "2.3": "analyst agreement", "2.4": "newest forecast ahead of the average", "2.5": "all four together"}


def fm(key, lo=2e6, hi=1e18):
    sl, lg, sp, sl0, prev, tv, nn = {}, {}, {}, {}, {}, [], []
    for m, m2 in zip(ME, ME[1:]):
        i, x = ix[m], ix[m2] + 1
        if x >= T or i < 252:
            continue
        q = [s for s in universe(m) if s in SIG[m][key] and lo <= dv(i)[sy[s]] < hi and H[i - 252:i + 1, sy[s]].sum() >= 230 and np.isfinite(F[i - 252, sy[s]])]
        if len(q) < 150:
            continue
        j = np.array([sy[s] for s in q]); r = (F[x, j] / F[i + 1, j] - 1).astype(float) * 1e4; d1 = F[i - 59:i + 1, j] / F[i - 60:i, j] - 1; g = pct([SIG[m][key][s] for s in q])
        Xm = np.column_stack([np.ones(len(q)), g, pct(F[i - 21, j] / F[i - 252, j]), pct(F[i, j] / F[i - 21, j]), pct(d1.std(0)), pct(dv(i)[j])]); k = days[i + 1][:7]
        sl[k] = float(np.linalg.lstsq(Xm, r, rcond=None)[0][1]); sl0[k] = float(np.linalg.lstsq(Xm[:, :2], r, rcond=None)[0][1]); o = np.argsort(-g, kind="stable")[:max(1, len(q) // 10)]; w = {q[z]: 1 / len(o) for z in o}
        t = sum(abs(w.get(s, 0) - prev.get(s, 0)) for s in set(w) | set(prev)) / 2; prev = w; lg[k] = r[o].mean() - r.mean() - 20 * t; sp[k] = r[o].mean() - 20 * t - float(S[x] / S[i + 1] - 1) * 1e4; tv.append(t); nn.append(len(q))
    return sl, lg, sp, sl0, tv, nn


for key in NAME:
    sl, lg, sp, sl0, tv, nn = fm(key); a, c = fm(key, 2e6, 2e7), fm(key, 2e7)
    three(key, NAME[key] + " (monthly slope with controls, bp from worst to best; A 2022-26, B 2018-21, C top tenth minus universe, net)", sl, lg, (("2022", "2026"), ("2017", "2021")),
          f"names {np.mean(nn):.0f}, months {len(sl)}, turnover of the top tenth {np.mean(tv):.0%}; slope without controls {f3(nw(sl0, '2017', '2026'))}, with {f3(nw(sl, '2017', '2026'))}; top tenth net against SPY {f3(nw(sp, '2017', '2026'))}; net against universe 2022 on {f3(nw(lg, '2022', '2026'))}; "
          f"$2-20m: slope {f3(nw(a[0], '2017', '2026'))}, top net {f3(nw(a[1], '2017', '2026'))}; above $20m: {f3(nw(c[0], '2017', '2026'))}, {f3(nw(c[1], '2017', '2026'))}")
if __name__ == "__main__":
    a = lib7.record(1, []) and lib7.record(2, rows)
    for r in rows:
        print(r["id"], r["idea"][:70], "|", r["stat"], f"| p {r['p']:.4f}", "PASS" if r["own_pass"] else "fail"); print("     ", r["reported"])
    print("program 7 tests", a["n_tests"], "BH", a["bh_cutoff_rank"], "| joint", a["joint_n"], a["joint_cutoff_rank"])
