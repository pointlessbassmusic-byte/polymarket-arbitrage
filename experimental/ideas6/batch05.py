"""Program 6 batch 5 scorer (batch05.md): resting orders on the closed-end fund reversal. Prints nothing until all tests are computed."""
from batch04 import *            # noqa: F401,F403
from lib import cluster_t
rows.clear()


class Orders(Panel):
    def __init__(self, cols, tag, minimum):
        super().__init__(cols, f"alpaca_{tag}_daily.jsonl.gz", f"alpaca_{tag}_vwap.jsonl.gz", f"alpaca_{tag}_quotes.jsonl", minimum)
        si = {s: j for j, s in enumerate(self.sy)}; self.Hi = np.full(self.F.shape, np.nan); self.Lo = self.Hi.copy(); self.raw = np.full(self.F.shape, np.nan)
        for l in gzip.open(os.path.join(D, f"alpaca_{tag}_hilo.jsonl.gz"), "rt"):
            s, d, h, lo, c = json.loads(l)
            if s in si and d in IX:
                self.Hi[IX[d], si[s]] = h; self.Lo[IX[d], si[s]] = lo
        for l in gzip.open(os.path.join(D, f"alpaca_{tag}_vwap.jsonl.gz"), "rt"):
            s, d, w, c = json.loads(l)
            if s in si and d in IX:
                self.raw[IX[d], si[s]] = c

    def trades(self, sig, look, maxhold=91, force=False):
        """force: every buy is filled at its limit (shows the adverse selection). Returns trades and order counts."""
        pos, out, n = {}, [], {"orders": 0, "fills": 0, "sales": 0, "limit_sales": 0}
        for a in sig:
            if a - look < 0 or a + 1 >= T:
                continue
            for c in self.C:
                e = self.el(a, c, look)
                if len(e) < self.min:
                    continue
                s = self.F[a, e] / self.F[a - look, e] - 1; od = np.argsort(s, kind="stable"); low, half = {int(e[z]) for z in od[:max(1, len(e) // 5)]}, {int(e[z]) for z in od[:len(e) // 2]}
                x = a + 1
                for j in [j for j, p in pos.items() if p["c"] == c and (j not in half or (DT[a] - DT[p["i"]]).days > maxhold)]:
                    p = pos.pop(j); hs = self.S[j] / 2e4; lim = self.F[a, j] * (1 + hs); tick = 0.01 * self.F[x, j] / self.raw[x, j] if np.isfinite(self.raw[x, j]) else 0.01; n["sales"] += 1
                    if np.isfinite(self.Hi[x, j]) and self.Hi[x, j] >= lim + tick:
                        sale = lim; n["limit_sales"] += 1
                    else:
                        sale = self.F[x, j] * (1 - hs)
                    if (np.abs(self.R[p["i"] + 1:x + 1, j]) > 0.4).any():
                        continue
                    cls = self.idx[c][a] / self.idx[c][p["i"]] - 1
                    out.append({"d": DT[p["i"]], "w": p["i"], "c": c, "r": (sale / p["px"] - 1 - cls) * 1e4, "days": (DT[x] - DT[p["i"]]).days})
                for j in low - set(pos):
                    lim = self.F[a, j] * (1 - self.S[j] / 2e4); tick = 0.01 * self.F[x, j] / self.raw[x, j] if np.isfinite(self.raw[x, j]) else 0.01; n["orders"] += 1
                    if force or (np.isfinite(self.Lo[x, j]) and self.Lo[x, j] <= lim - tick):
                        pos[j] = {"i": x, "px": lim, "c": c}; n["fills"] += 1
        return out, n

    def index(self):
        """Equal-weight class index, daily, over funds with a bar on both days and enough volume at the last month end."""
        self.idx = {}
        for c in self.C:
            v = np.ones(T); el = self.C[c]
            for i in range(1, T):
                if i - 1 in MS:
                    e = self.el(i - 1, c, 70); el = e if len(e) else el
                k = el[self.H[i, el] & self.H[i - 1, el]]; r = self.R[i, k]; r = r[np.abs(r) < 0.4]; v[i] = v[i - 1] * (1 + (r.mean() if len(r) else 0))
            self.idx[c] = v


MS = set(months)


def stat(tr, lo=2016, hi=2026, cls=None):
    w = {}
    for t in tr:
        if lo <= t["d"].year <= hi and cls in (None, t["c"]):
            w.setdefault(t["w"], []).append(t["r"])
    k = sorted(w); m, t, g = cluster_t([float(np.mean(w[i])) for i in k], [(DT[i].year, DT[i].month) for i in k]); return float(m), float(t), len(k)


if __name__ == "__main__":
    old, new = Orders(CEF, "cef", 15), Orders(FRESH, "fresh", 10); old.index(); new.index()
    for rid, name, sig, look, mh in (("5.1", "one-week", weeks, 5, 91), ("5.2", "three-month", months, 63, 91)):
        o, no = old.trades(sig, look, mh); f, nf = new.trades(sig, look, mh); of, _ = old.trades(sig, look, mh, True); ff, _ = new.trades(sig, look, mh, True)
        d = lambda tr, n: (f"{len(tr)} trades, {n['fills'] / n['orders']:.0%} of orders filled, {n['limit_sales'] / max(1, n['sales']):.0%} sold at the limit, {np.mean([t['days'] for t in tr]):.0f} days held; by class "
                           + ", ".join(f"{c} {s3(stat(tr, cls=c))}" for c in CEF))
        three(rid, f"closed-end fund reversal with resting orders, {name} signal, excess over class a trade (A old funds 2021-26, B 2016-20, C fresh funds)", stat(o, 2021), stat(o, hi=2020), stat(f),
              f"old: {d(o, no)}; if every buy filled {s3(stat(of))} | fresh: {d(f, nf)}; if every buy filled {s3(stat(ff))}")
    a = lib6.record(5, rows)
    for r in rows:
        print(r["id"], r["idea"][:90], "|", r["stat"], f"| p {r['p']:.4f}", "PASS" if r["own_pass"] else "fail"); print("     ", r["reported"])
    print("program 6 tests", a["n_tests"], "BH", a["bh_cutoff_rank"], "| joint", a["joint_n"], a["joint_cutoff_rank"], "| rec", [t["id"] for t in a["tests"] if t["recommend"]])
