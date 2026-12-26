"""Development: do things about the players (not the price path) add to the last pre-start price? Search month 2026-10-23..11-21,
check month 11-22..12-21, both with every feature known before the start. Players by name from the event title (long side first)."""
import json, math
from collections import defaultdict
from common import DATA
from hist_score import at, fee, stats
DIRS = ("hist2", "hist")
CUT = 1795305600                                              # 2026-11-22T00:00Z
lg = lambda p: math.log(p / (1 - p)); sg = lambda x: 1 / (1 + math.exp(-max(-30, min(30, x))))
def load(sport):
    R = []
    for d in DIRS:
        for l in (DATA / d / f"prices-{sport}.jsonl").open():
            m = json.loads(l)
            if " vs. " not in (m["title"] or "") or m["long"] is None: continue
            h = [r for r in m["h"] if r[1] and r[2] and 0 < r[1] + r[2] - 1 <= .05 + 1e-9]
            r = at(h, m["start"])
            a, b = (x.strip().lower() for x in m["title"].split(" vs. ", 1))
            R.append((m["start"], m["fin"] or m["start"] + 5400, a, b, m["long"], (r[1], r[2]) if r and .03 < r[1] < .98 else None, m["lg"]))
    return sorted(R, key=lambda r: (r[0], r[2], r[3]))
def feats(R, sport):
    """Queue results by finish time, so nothing unfinished is used."""
    H, E, pend, out = defaultdict(list), defaultdict(float), [], []
    import heapq
    for i, (t, fin, a, b, w, q, g) in enumerate(R):
        while pend and pend[0][0] <= t - 60:
            f, j = heapq.heappop(pend); _, _, x, y, v, pq, _ = R[j]
            if v not in (0.0, 1.0): continue                  # a void is no result
            p = (pq[0] + 1 - pq[1]) / 2 if pq else None
            e = .15 * (v - sg(E[x] - E[y])); E[x] += e; E[y] -= e
            H[x].append((f, v, p, y)); H[y].append((f, 1 - v, None if p is None else 1 - p, x))
        if q:
            p = (q[0] + 1 - q[1]) / 2
            def one(x, y):
                h = H[x]; day = [z for z in h if z[0] > t - 12 * 3600]; r10 = [z for z in h[-10:] if z[2] is not None]; r30 = [z for z in h[-30:] if z[2] is not None]
                h2 = [z for z in h if z[3] == y]
                return dict(resid10=sum(z[1] - z[2] for z in r10) / 5, resid30=sum(z[1] - z[2] for z in r30) / 10, today=sum(z[1] - (z[2] or .5) for z in day), ntoday=len(day) / 5,
                            last=(h[-1][1] - .5) if h else 0, rest=min(3, (t - h[-1][0]) / 86400) if h else 0, n=len(h),
                            h2h=sum(z[1] - (z[2] if z[2] is not None else .5) for z in h2) / 2, remday=sum(z[1] - .5 for z in h2 if z[0] > t - 12 * 3600))
            A, B = one(a, b), one(b, a)
            F = {k: A[k] - B[k] for k in A if k != "n"}; F["elo"] = E[a] - E[b]; F["price"] = lg(p) - 0
            F["elogap"] = (E[a] - E[b]) - lg(p) if min(A["n"], B["n"]) >= 10 else 0
            out.append((t, q, w, F, min(A["n"], B["n"]), g))
        heapq.heappush(pend, (fin, i))
    return out
def fit(D, ks, ridge=1e-6):
    k = len(ks); b = [0.0] * k
    for _ in range(12):
        g = [0.0] * k; H = [[ridge * (i == j) for j in range(k)] for i in range(k)]
        for t, q, w, F, n, _ in D:
            if w not in (0.0, 1.0): continue
            x = [F[c] for c in ks]; p = sg(sum(u * v for u, v in zip(b, x))); s = p * (1 - p)
            for i in range(k):
                g[i] += (w - p) * x[i]
                for j in range(i, k): H[i][j] += s * x[i] * x[j]
        for i in range(k):
            for j in range(i): H[i][j] = H[j][i]
        A = [r[:] + [float(i == j) for j in range(k)] for i, r in enumerate(H)]
        for i in range(k):
            pv = A[i][i]; A[i] = [v / pv for v in A[i]]
            for j in range(k):
                if j != i: z = A[j][i]; A[j] = [u - z * v for u, v in zip(A[j], A[i])]
        inv = [r[k:] for r in A]; b = [bi + sum(u * v for u, v in zip(r, g)) for bi, r in zip(b, inv)]
    return b, [math.sqrt(inv[i][i]) for i in range(k)]
def main(sport):
    D = [d for d in feats(load(sport), sport) if d[4] >= 5]
    dev, chk = [d for d in D if d[0] < CUT], [d for d in D if d[0] >= CUT]
    print("=====", sport, "search", len(dev), "check", len(chk))
    for f in ("resid10", "resid30", "today", "ntoday", "last", "rest", "h2h", "remday", "elo"):
        o = []
        for Z in (dev, chk):
            b, s = fit(Z, ["price", f]); o.append(f"{b[1]:+.3f} t{b[1]/s[1]:+.2f}")
        print(f"  {f:8s} given price: search {o[0]:16s} check {o[1]}")
    ks = ["price", "resid10", "resid30", "today", "ntoday", "last", "rest", "h2h", "elo"]
    b, s = fit(dev, ks, 1.0)
    for th in (0, .01, .02, .04):
        r = []
        for Z in (dev, chk):
            X = []
            for t, q, w, F, n, _ in Z:
                p = sg(sum(u * F[c] for u, c in zip(b, ks)))
                for a, pp, v in ((q[0], p, w), (q[1], 1 - p, 1 - w)):
                    if pp - a - fee(a) >= th: X.append(v - a - fee(a))
            n, m, t_, _ = stats(X); r.append(f"n{n:5d} {100*m:+.2f}c t{t_:+.2f}")
        print(f"  all together, edge >= {th}: search {r[0]:26s} check {r[1]}")


def tilt(D, k, lo, hi, maker=False):
    """Buy the side with the better form when the gap in feature k is in [lo, hi)."""
    X = []
    for t, q, w, F, n, _ in D:
        g = F[k]
        if not lo <= abs(g) < hi: continue
        a, o, v = (q[0], q[1], w) if g > 0 else (q[1], q[0], 1 - w)
        X.append(v - (1 - o) if maker else v - a - fee(a))
    n, m, t_, _ = stats(X); return f"n{n:5d} {100*m:+6.2f}c t{t_:+.2f}"


def second(sport):
    D = [d for d in feats(load(sport), sport)]
    print("=====", sport, "better recent form against price; at the ask | at the bid if filled")
    for need in (5, 20):
        Z = [d for d in D if d[4] >= need]; dev, chk = [d for d in Z if d[0] < CUT], [d for d in Z if d[0] >= CUT]
        for k, cuts in (("resid10", (0, .25, .5, .75, 1.0, 1.4)), ("resid30", (0, .2, .4, .6, .9)), ("today", (0, .5, 1, 1.5, 2.5))):
            for lo, hi in zip(cuts, cuts[1:] + (99,)):
                print(f"  min {need:2d} matches {k} gap {lo:.2f}-{hi:<5} search {tilt(dev,k,lo,hi):24s} check {tilt(chk,k,lo,hi):24s} | bid search {tilt(dev,k,lo,hi,True):24s} check {tilt(chk,k,lo,hi,True)}")


if __name__ == "__main__":
    import sys
    (second if sys.argv[1] == "2" else main)(sys.argv[2])
