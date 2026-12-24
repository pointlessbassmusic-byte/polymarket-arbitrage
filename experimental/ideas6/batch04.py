"""Program 6 batch 4 scorer (batch04.md). Prints nothing until all tests are computed."""
import gzip, json, math, os, sys, datetime as dt
import numpy as np
MY = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, MY); sys.path.insert(0, os.path.join(os.path.dirname(MY), "ideas4"))
import cef, lib6
from cef import DAYS, DT, IX, T, D, weeks, months
from funds import CEF
from funds_fresh import FRESH
from lib import p_from_t


class Panel:
    def __init__(self, cols, daily, vwap, quotes, minimum):
        px, vol, vw = {}, {}, {}
        for l in gzip.open(os.path.join(D, daily), "rt"):
            s, d, o, c, v = json.loads(l)
            if d in IX:
                px.setdefault(s, {})[IX[d]] = c; vol.setdefault(s, {})[IX[d]] = c * v
        for l in gzip.open(os.path.join(D, vwap), "rt"):
            s, d, w, c = json.loads(l)
            if d in IX and w and c:
                vw.setdefault(s, {})[IX[d]] = w / c
        self.sy = sorted(s for v in cols.values() for s in v if s in px); si = {s: j for j, s in enumerate(self.sy)}; n = len(self.sy); self.min = minimum
        P = np.full((T, n), np.nan); V = np.zeros((T, n)); W = np.full((T, n), np.nan)
        for s, j in si.items():
            for i, c in px[s].items():
                P[i, j] = c; V[i, j] = vol[s][i]; W[i, j] = c * vw.get(s, {}).get(i, np.nan)
            ii = np.where(np.isfinite(P[:, j]))[0]; g = np.where(np.diff(ii) > 15)[0]
            if len(g):
                P[ii[g[0]] + 1:, j] = np.nan; W[ii[g[0]] + 1:, j] = np.nan
        W[np.abs(W / P - 1) > 0.15] = np.nan                       # a vw far from the close is a bad print; the close is used below
        self.H = np.isfinite(P); self.V = V; self.F = self._ff(P); self.W = self._ff(np.where(np.isfinite(W), W, P))
        self.R = np.vstack([np.full(n, np.nan), self.F[1:] / self.F[:-1] - 1]); self.C = {c: np.array([si[s] for s in v if s in si]) for c, v in cols.items()}
        q = {}
        for l in open(os.path.join(D, quotes)):
            s, d, b, a = json.loads(l)
            if b and a and a > b > 0 and (a - b) / b < 0.1:
                q.setdefault(s, []).append((a - b) / ((a + b) / 2) * 1e4)
        self.S = np.full(n, np.nan)
        for c, k in self.C.items():
            m = {j: float(np.median(q[self.sy[j]])) for j in k if len(q.get(self.sy[j], [])) >= 3}; p75 = float(np.percentile(list(m.values()), 75))
            for j in k:
                self.S[j] = m.get(j, p75)

    @staticmethod
    def _ff(A):
        A = A.copy()
        for i in range(1, T):
            A[i] = np.where(np.isfinite(A[i]), A[i], A[i - 1])
        return A

    def el(self, i, c, look):
        k = self.C[c]
        if i + 1 >= T or i < max(look, 70):
            return k[:0]
        ok = self.H[i, k] & self.H[i + 1, k] & np.isfinite(self.F[i - look, k]) & (self.H[i - look:i + 1, k].mean(0) >= 0.9) & (np.median(self.V[i - 59:i + 1, k], axis=0) >= 3e5)
        return k[ok]

    def run(self, sig, look, lag=1, price="vw", buffer=False):
        """per period: date, {class: (long, winners, class mean, full-spread turnover cost)} in bp"""
        X = self.W if price == "vw" else self.F; prev, held, out = {}, {}, []
        for a, b in zip(sig[:-1], sig[1:]):
            if a - look < 0 or b + lag >= T:
                continue
            o = {}
            for c in self.C:
                e = self.el(a, c, look)
                if len(e):
                    e = e[~(np.abs(self.R[a + 2:b + lag + 1][:, e]) > 0.4).any(0)]
                if len(e) < self.min:
                    prev.pop(c, None); held.pop(c, None); continue
                s = self.F[a, e] / self.F[a - look, e] - 1; r = (X[b + lag, e] / X[a + lag, e] - 1) * 1e4; od = np.argsort(s, kind="stable"); k = max(1, len(e) // 5)
                L = [int(z) for z in od[:k]]
                if buffer:
                    half = {int(z) for z in od[:len(e) // 2]}; L = sorted(set(L) | {z for z in half if e[z] in held.get(c, set())}); held[c] = {e[z] for z in L}
                w = {e[z]: 1 / len(L) for z in L}; p = prev.get(c, {}); cost = sum(abs(w.get(j, 0) - p.get(j, 0)) * self.S[j] / 2 for j in set(w) | set(p)); prev[c] = w
                o[c] = (r[L].mean(), r[od[-k:]].mean(), r.mean(), cost)
            if o:
                out.append((DT[a], o))
        return out


def mt(x):
    x = np.asarray(x, float); return float(x.mean()), float(x.mean() / (x.std(ddof=1) / math.sqrt(len(x)))), len(x)


def st(res, kind, lo=2016, hi=2026, share=1.0, cls=None):
    f = {"ls": lambda v: v[0] - v[1], "long": lambda v: v[0] - v[2] - share * v[3]}[kind]
    x = [np.mean([f(v) for c, v in o.items() if cls in (None, c)]) for d, o in res if lo <= d.year <= hi and (cls is None or cls in o)]
    return mt(x)


rows = []


def three(rid, idea, A, B, C, rep):
    rows.append({"id": rid, "idea": idea, "stat": " | ".join(f"{k} {v[0]:+.2f} t {v[1]:+.2f} n {v[2]}" for k, v in zip("ABC", (A, B, C))), "p": p_from_t(A[1]), "p_B": p_from_t(B[1]),
                 "p_C": p_from_t(C[1]), "own_pass": bool(A[1] >= 2 and B[1] >= 1 and C[1] >= 1), "reported": rep})


s3 = lambda z: f"{z[0]:+.1f} (t {z[1]:+.2f})"
rep = lambda res: "long minus class, all years, at 0 / half / full spread: " + " / ".join(s3(st(res, "long", share=h)) for h in (0, .5, 1)) + "; full spread by class: " + ", ".join(f"{c} {s3(st(res, 'long', cls=c))}" for c in CEF if any(c in o for _, o in res))
if __name__ == "__main__":
    old = Panel(CEF, "alpaca_cef_daily.jsonl.gz", "alpaca_cef_vwap.jsonl.gz", "alpaca_cef_quotes.jsonl", 15)
    new = Panel(FRESH, "alpaca_fresh_daily.jsonl.gz", "alpaca_fresh_vwap.jsonl.gz", "alpaca_fresh_quotes.jsonl", 10)
    m1, m2, f1 = old.run(months, 63), old.run(months, 63, lag=2), new.run(months, 63)
    three("4.1", "closed-end funds, 3-month losers held a month, average-price fills: losers minus class net (A 2021-26, B 2016-20, C one more day of delay)", st(m1, "long", 2021), st(m1, "long", hi=2020), st(m2, "long"), rep(m1))
    three("4.2", "the same on fresh funds, average-price fills (A losers minus winners, B losers minus class net, C the same 2021-26)", st(f1, "ls"), st(f1, "long"), st(f1, "long", 2021), rep(f1))
    w1, w2 = old.run(weeks, 5, buffer=True), new.run(weeks, 5, buffer=True)
    three("4.3", "one-week reversal with a holding buffer, average-price fills, losers minus class net (A 2021-26, B 2016-20, C fresh funds)", st(w1, "long", 2021), st(w1, "long", hi=2020), st(w2, "long"), "old: " + rep(w1) + " | fresh: " + rep(w2))
    g1, g2 = old.run(weeks, 5), new.run(weeks, 5)
    three("4.4", "one-week reversal at average prices, gross, description only (losers minus class; A 2021-26, B 2016-20, C fresh funds)", st(g1, "long", 2021, share=0), st(g1, "long", hi=2020, share=0), st(g2, "long", share=0), "old: " + rep(g1) + " | fresh: " + rep(g2))
    a = lib6.record(4, rows)
    for r in rows:
        print(r["id"], r["idea"][:90], "|", r["stat"], f"| p {r['p']:.4f}", "PASS" if r["own_pass"] else "fail"); print("     ", r["reported"])
    print("funds old", {c: len(v) for c, v in old.C.items()}, "fresh", {c: len(v) for c, v in new.C.items()}, "fresh eligible mid-sample", {c: [len(new.el(i, c, 70)) for i in months[6::18]] for c in new.C})
    print("spreads fresh", {c: round(float(np.median(new.S[v])), 1) for c, v in new.C.items()}, "| program 6 tests", a["n_tests"], "BH", a["bh_cutoff_rank"], "| joint", a["joint_n"], a["joint_cutoff_rank"], "| rec", [t["id"] for t in a["tests"] if t["recommend"]])
