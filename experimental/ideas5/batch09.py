"""Program 5 batch 9 scorer (batch09.md): resting limits at VIX-implied one-day levels."""
import batch03_lib as b3
from intraday5 import three, finish, mt, wt, np, arch
import datetime as dt, math
SL = b3.SLOTS; Y21 = b3.Y21; bp = 1e4; COST = {"SPY": 0.1, "QQQ": 0.2}; KM = {"SPY": 1.0, "QQQ": 1.25}
vix = {dt.date.fromisoformat(x["value"]["day"]): x["value"]["close"] for x in arch("cboe-VIX-history")}
fmt = lambda x: f"{x[0]:+.2f} bp, t {x[1]:+.2f}, n {x[2]}"


def run(sym, side, k, exit_next=False):
    H = b3.hl(sym); ds = sorted(H); rows = []
    for i in range(1, len(ds)):
        d0, d = ds[i - 1], ds[i]; x = H[d]
        if d0 not in vix:
            continue
        sg = vix[d0] / 100 / math.sqrt(252) * k * KM[sym]; L = x["prev"] * (1 - side * sg); f = None
        for j, s in enumerate(SL):
            if s not in x:
                continue
            o, h, l, c = x[s]
            if j == 0 and ((side > 0 and o < L) or (side < 0 and o > L)):
                f = (o, True); break
            if (side > 0 and l < L) or (side < 0 and h > L):
                f = (L, False); break
        if not f:
            continue
        if exit_next:
            if i + 1 >= len(ds):
                continue
            e = H[ds[i + 1]]["15:30"][3]
        else:
            e = x["15:30"][3]
        rows.append((d, side * (e / f[0] - 1) * bp - COST[sym], f[1]))
    return rows, len(ds) - 1


def P(rows, lo=None):
    return mt([r for d, r, g in rows if lo is None or d >= lo])


def rep(rows, n):
    g = [r for d, r, gp in rows if gp]; s = [r for d, r, gp in rows if not gp]
    return f"filled on {len(rows)} of {n} days; fills at the open {fmt(mt(g)) if len(g) > 2 else len(g)}; fills inside the session {fmt(mt(s))}"


sb, n = run("SPY", 1, 1); qb, _ = run("QQQ", 1, 1)
three("9.1", "buy the one-sigma (VIX-implied) drop with a resting limit, exit 16:00, net; A SPY, B QQQ, C SPY 2021-2026", P(sb), P(qb), P(sb, Y21), "SPY " + rep(sb, n))
ss, _ = run("SPY", -1, 1); qs, _ = run("QQQ", -1, 1)
three("9.2", "sell the one-sigma rise with a resting limit, exit 16:00, net; A SPY, B QQQ, C SPY 2021-2026", P(ss), P(qs), P(ss, Y21), "SPY " + rep(ss, n))
sn, _ = run("SPY", 1, 1, True); qn, _ = run("QQQ", 1, 1, True)
H = b3.hl("SPY"); ds = sorted(H); cc = [(H[b]["15:30"][3] / H[a]["15:30"][3] - 1) * bp for a, b in zip(ds[:-1], ds[1:])]
three("9.3", "buy the one-sigma drop, exit the next session's 16:00, net; A SPY, B QQQ, C SPY minus the unconditional daily mean", P(sn), P(qn), wt([r for d, r, g in sn], cc),
      f"SPY unconditional close-to-close {np.mean(cc):+.2f} bp a day")


def pooled(exit_next):
    a, _ = run("SPY", 1, 2, exit_next); b, _ = run("QQQ", 1, 2, exit_next); by = {}
    for d, r, g in a + b:
        by.setdefault(d, []).append(r)
    return {d: float(np.mean(v)) for d, v in by.items()}
p2 = pooled(False); p2n = pooled(True)
three("9.4", "buy the two-sigma drop, exit 16:00, SPY and QQQ pooled by day; B 2021-2026; C exit next 16:00", mt(list(p2.values())), mt([v for d, v in p2.items() if d >= Y21]), mt(list(p2n.values())),
      f"days with a two-sigma fill {len(p2)}")
finish(9)
