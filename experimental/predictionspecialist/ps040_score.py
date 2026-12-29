"""PS-040 score: does the streak rule's own recent record (last 1, 2, 3 or 24 hours) say anything about the next streak bet?
Written before any PS-040 number was read.
Usage: python3 ps040_score.py check | fit | holdout | price | now
fit: 2023-2025, stand-in outcomes (ps030). holdout: 2026-01-01 to 10-15. price: Polymarket US quotes 2026-10-16 to 12-20 (ps012).
now: description of the latest days only (ps040/ files), never judged."""
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

import ps030_score as g

RAW = Path(os.environ.get("PS_DATA_DIR", "ps_data"))
STEP, HOURS = 900, (1, 2, 3, 24)
MIN_CALLS = {1: 1, 2: 2, 3: 3, 24: 20}
BAR_FIT, BAR_HOLD = 2.73, 2.0          # two-sided 5% over eight cells; one look
COINS = ("BTC", "ETH", "SOL")


def calls(up):
    """up: {coin: {window: 0/1}}. One row per coin-window that opens after a run of 3+: hit = the run ended, plus both forms.
    Form 'record': share of all streak calls (three coins) in windows opening in the last H hours, before this one, that hit.
    Form 'choppy': share of all coin-windows there that went against the window before, this coin's current run left out."""
    lo = min(min(v) for v in up.values()); hi = max(max(v) for v in up.values())
    n = (hi - lo) // STEP + 1
    U = np.full((len(COINS), n), -1, int)
    for i, c in enumerate(COINS):
        for w, x in up[c].items():
            U[i, (w - lo) // STEP] = int(x)
    run = np.zeros_like(U)             # length of the run that ended just before each window
    for i in range(len(COINS)):
        for t in range(1, n):
            p = U[i, t - 1]
            run[i, t] = 0 if p < 0 else (run[i, t - 1] + 1 if t > 1 and U[i, t - 2] == p else 1)
    prev = np.roll(U, 1, 1); prev[:, 0] = -1
    known = (U >= 0) & (prev >= 0)
    flip = known & (U != prev)
    call = known & (run >= 3)
    cs = lambda a: np.concatenate([[0], np.cumsum(a)])
    Ck, Ch = cs(call.sum(0)), cs((call & flip).sum(0))
    Fk, Fh = cs(known.sum(0)), cs(flip.sum(0))
    own = [(cs(known[i]), cs(flip[i])) for i in range(len(COINS))]
    R = []
    for i, t in zip(*np.nonzero(call)):
        r = dict(c=i, w=lo + int(t) * STEP, n=int(run[i, t]), hit=int(flip[i, t]), up=int(U[i, t]))
        for h in HOURS:
            a = max(0, t - 4 * h)
            k = Ck[t] - Ck[a]
            r["record", h] = (Ch[t] - Ch[a]) / k if k >= MIN_CALLS[h] else np.nan
            b = max(a, t - run[i, t] + 1)       # this coin's windows that continued the current run
            k = Fk[t] - Fk[a] - (own[i][0][t] - own[i][0][b])
            r["choppy", h] = (Fh[t] - Fh[a] - (own[i][1][t] - own[i][1][b])) / k if k >= 4 * h else np.nan
        R.append(r)
    return R


def slope(y, x, strata, day):
    """Slope of y on x inside coin-by-run-length strata, standard error clustered by UTC day (wider than by window)."""
    y, x = y.astype(float).copy(), x.astype(float).copy()
    for s in np.unique(strata):
        m = strata == s
        y[m] -= y[m].mean(); x[m] -= x[m].mean()
    xx = (x * x).sum()
    if xx <= 0 or len(y) < 50:
        return 0.0, np.inf
    b = (x * y).sum() / xx
    _, d = np.unique(day, return_inverse=True)
    u = np.bincount(d, x * (y - b * x))
    return b, np.sqrt((u * u).sum() * len(u) / (len(u) - 1)) / xx


def table(R, y, only=None):
    """Slope per 10 points of form, and y in the low, middle and high third of form."""
    out = {}
    st = np.array([10 * r["c"] + min(r["n"], 5) for r in R]); dy = np.array([r["w"] // 86400 for r in R])
    for k in ("record", "choppy"):
        for h in HOURS:
            if only and (k, h) not in only:
                continue
            x = np.array([r[k, h] for r in R], float); m = ~np.isnan(x)
            b, se = slope(y[m], x[m], st[m], dy[m])
            o = np.argsort(x[m], kind="stable"); q = np.quantile(x[m], [1 / 3, 2 / 3])
            low, high = x[m] <= q[0], x[m] > q[1]
            th = [100 * y[m][s].mean() if s.any() else np.nan for s in (low, ~low & ~high, high)]
            out[k, h] = dict(n=int(m.sum()), b=10 * b, t=b / se, thirds=th, nt=[int(low.sum()), int((~low & ~high).sum()), int(high.sum())])
            r = out[k, h]
            print(f"{k:7s} last {h:2d} h: n {r['n']:6d}  slope {r['b']:+.2f}c per 10 points of form, t {r['t']:+.2f} | low/middle/high third " + " / ".join(f"{v:.2f}" for v in th) + f"  (n {r['nt']})")
    return out


def outcomes(lo, hi):
    mv = g.moves()
    return {c: {w: x >= 0 for w, x in mv[c].items() if lo <= w < hi} for c in COINS}


def span(lo, hi, only=None):
    R = [r for r in calls(outcomes(lo - 2 * 86400, hi)) if r["w"] >= lo]
    print(f"calls {len(R)}, reversed {100 * np.mean([r['hit'] for r in R]):.2f}%")
    return table(R, np.array([r["hit"] for r in R]), only)


def fake(seed, regime, days=500):
    rng = np.random.default_rng(seed); up = {}
    lift = np.repeat(rng.choice([-1, 1], days // 2 + 1), 192)[: days * 96] * regime     # two-day regimes
    for c in COINS:
        v = np.zeros(days * 96, int); r = 1
        for t in range(1, days * 96):
            p = .5 + (.05 + lift[t] if r >= 3 else 0)
            v[t] = 1 - v[t - 1] if rng.random() < p else v[t - 1]
            r = 1 if v[t] != v[t - 1] else r + 1
        up[c] = {t * STEP: v[t] for t in range(days * 96)}
    return up


def main(mode):
    T, S = g.T, HERE_SEL
    if mode == "check":
        a = calls(fake(1, 0)); r = table(a, np.array([x["hit"] for x in a]))
        assert max(abs(v["t"]) for v in r.values()) < 3.5, "form found where none was planted"
        a = calls(fake(2, .08)); r = table(a, np.array([x["hit"] for x in a]))
        assert r["record", 24]["t"] > 3, "planted form missed"
        print("ok")
    elif mode == "fit":
        r = span(T(2023, 1, 1), T(2026, 1, 1))
        sel = [list(k) for k, v in r.items() if abs(v["t"]) >= BAR_FIT]
        S.write_text(json.dumps({"selected": sel, "sign": [float(np.sign(r[tuple(k)]["b"])) for k in sel]}))
        print("selected", sel)
    elif mode == "holdout":
        sel = json.loads(S.read_text())
        if not sel["selected"]:
            return print("nothing selected; hold-out not read")
        r = span(T(2026, 1, 1), T(2026, 10, 16), {tuple(k) for k in sel["selected"]})
        for k, s in zip(sel["selected"], sel["sign"]):
            print(k, "PASS" if s * r[tuple(k)]["t"] >= BAR_HOLD else "FAIL")
    elif mode == "price":
        import ps012_score as p
        dt = p.Data(T(2026, 10, 14), T(2026, 12, 21))
        R = calls({c: {w: r["up"] for (k, w), r in dt.w.items() if k == c.lower()} for c in COINS})
        X = []
        for r in R:
            k = (COINS[r["c"]].lower(), r["w"])
            pt = dt.w[k]["ph"].get(60)
            if pt:
                yes = r["up"] == 1 if r["hit"] else r["up"] == 0      # reversal side is Up when the run was Down
                a = pt[0 if yes else 1]; b = 1 - pt[1 if yes else 0]
                X.append((r, r["hit"] - (a + b) / 2, r["hit"] - a - .0695 * a * (1 - a)))
        rows = [x[0] for x in X]
        print(f"calls with a price {len(X)}")
        for lab, j in (("result less the middle price", 1), ("bought at the ask, after the fee", 2)):
            print(lab); table(rows, np.array([x[j] for x in X]))
    elif mode == "now":
        up = {}
        for c in COINS:
            v = {a[0]: a[1] for f in sorted((RAW / "ps040").glob(f"{c}_*.json")) for a in json.loads(f.read_text())}
            up[c] = {w: x >= v[w - STEP] for w, x in v.items() if w - STEP in v}
        R = calls(up); end = max(max(v) for v in up.values()) + STEP
        print("to", time.strftime("%Y-%m-%d %H:%MZ", time.gmtime(end)))
        for h in (1, 2, 3, 6, 12, 24, 48, 168):
            x = [r["hit"] for r in R if r["w"] >= end - 3600 * h]
            print(f"last {h:3d} h: {sum(x)} of {len(x)} reversed" + (f" ({100 * np.mean(x):.0f}%)" if x else ""))


HERE_SEL = Path(__file__).parent / "ps040_selected.json"
if __name__ == "__main__":
    main(sys.argv[1])
