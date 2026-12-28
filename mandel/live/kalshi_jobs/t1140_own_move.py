"""T-1140 and T-1142 job: does the price underrate a coin's own move, and are gaps where the coin itself stood still the bad ones?

    job(reader, out_dir)     sends NO request: it reads the prices T-1139's job left under out_dir/raw/t1139.

Needs t1139_gap_rule.py with its own companions and t1140_moves.json beside it. Research only: files in, one summary out.

T-1140  coin-windows outside runs of three, minute 3, the coin's own book 3c wide or less. (result - mid) on a constant, z_own and z_common,
        clustered by window. z_common = mean z of the other two coins, z_own = the coin's z less that. Bar: z_own slope above zero with t of
        2.0 or more, z_own less z_common the same, both signs the same in both halves and in two of three coins, 30,000 rows.
T-1142  T-1139's signals, so it stays empty until that verdict exists. Left behind: the coin's |z| under half of the size of its peers' mean z. Own
        move: the reverse. Mean (result - mid) of the first less the second, inside 10c bands of the leaning side's mid, weighted by the
        left-behind count. Bar: 500 in each group, -3c or less, t of -2.0 or less, same sign in both halves, left-behind mean below zero.
"""
import json
import math
from collections import defaultdict
from pathlib import Path

import t1139_gap_rule as G

MOVES = Path(__file__).parent / "t1140_moves.json"
COINS, STEP = G.COINS, G.STEP
MIN_ROWS, MIN_GROUP = 30_000, 500


def load_moves(f=None):
    """{(coin, minute): list of z or None by window}."""
    j = json.loads((f or MOVES).read_text())
    if j["t0"] != G.T0 or j["step"] != STEP or tuple(j["looks"]) != G.LOOKS or j["unit"] != 0.05:
        raise ValueError("t1140_moves.json is not the registered one")
    out = {}
    for c in COINS:
        b = bytes.fromhex(j["codes"][c])
        for i, m in enumerate(G.LOOKS):
            out[(c, m)] = [(x - 128) * 0.05 if x else None for x in b[i::len(G.LOOKS)]]
    return out


def split(Z, c, m, t):
    """(own part, common part) of the move at minute m, or None."""
    i = (t - G.T0) // STEP
    z = {x: Z[(x, m)][i] if 0 <= i < len(Z[(x, m)]) else None for x in COINS}
    if None in z.values():
        return None
    common = sum(z[x] for x in COINS if x != c) / 2
    return z[c] - common, common


def solve(A):
    """Inverse of a small symmetric matrix (Gauss-Jordan)."""
    n = len(A)
    M = [list(r) + [float(i == j) for j in range(n)] for i, r in enumerate(A)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(M[r][i]))
        if abs(M[p][i]) < 1e-12:
            return None
        M[i], M[p] = M[p], M[i]
        d = M[i][i]
        M[i] = [x / d for x in M[i]]
        for r in range(n):
            if r != i:
                f = M[r][i]
                M[r] = [x - f * y for x, y in zip(M[r], M[i])]
    return [r[n:] for r in M]


def fit(R, y):
    """OLS of y(r) on 1, own, common, clustered by window: slopes, their difference, and a t for each."""
    if len(R) < 30:
        return dict(n=len(R))
    X = [(1.0, r["own"], r["common"]) for r in R]
    Y = [y(r) for r in R]
    V = solve([[sum(x[i] * x[j] for x in X) for j in range(3)] for i in range(3)])
    if V is None:
        return dict(n=len(R))
    xy = [sum(x[i] * v for x, v in zip(X, Y)) for i in range(3)]
    b = [sum(V[i][j] * xy[j] for j in range(3)) for i in range(3)]
    g = defaultdict(lambda: [0.0] * 3)
    for r, x, v in zip(R, X, Y):
        e = v - sum(p * q for p, q in zip(b, x))
        s = g[r["t"]]
        for i in range(3):
            s[i] += e * x[i]
    k = len(g) / max(len(g) - 1, 1)

    def t(w):
        a = [sum(w[i] * V[i][j] for i in range(3)) for j in range(3)]
        se = math.sqrt(k * sum(sum(p * q for p, q in zip(a, s)) ** 2 for s in g.values()))
        return round(sum(p * q for p, q in zip(w, b)) / se, 2) if se > 0 else None
    return dict(n=len(R), windows=len(g), own=round(b[1], 5), own_t=t((0, 1, 0)), common=round(b[2], 5), common_t=t((0, 0, 1)),
                own_less_common=round(b[1] - b[2], 5), own_less_common_t=t((0, 1, -1)))


def rows(W, Q, Z, m, run=False):
    out = []
    for (c, t), q in Q.items():
        p, w = G.mid(q, m), W.get((c, t))
        if p is None or w is None or G.in_run(W, c, t) is not run:
            continue
        z = split(Z, c, m, t)
        if z:
            gap = [G.mid(Q.get((x, t)), m) for x in COINS if x != c]
            out.append(dict(c=c, t=t, p=p, up=w[1], own=z[0], common=z[1], before=split(Z, c, m, t - STEP),
                            gap=None if None in gap else abs(p - sum(gap) / 2)))
    return out


def t1140(W, Q, Z):
    R = rows(W, Q, Z, 3)
    over, half = (lambda r: r["up"] - r["p"]), (G.T0 + G.T1) // 2
    a = fit(R, over)
    halves = [fit([r for r in R if (r["t"] < half) == x], over) for x in (True, False)]
    coins = {c: fit([r for r in R if r["c"] == c], over) for c in COINS}
    logit = fit(R, lambda r: math.log(r["p"] / (1 - r["p"])))
    real = fit(R, lambda r: r["up"])
    ratio = lambda f: round(f["common"] / f["own"], 3) if f.get("own") else None
    out = dict(judged=a, first_half=halves[0], second_half=halves[1], by_coin=coins, minute_2=fit(rows(W, Q, Z, 2), over), minute_4=fit(rows(W, Q, Z, 4), over),
               after_runs_of_three=fit(rows(W, Q, Z, 3, True), over), gaps_of_20c=fit([r for r in R if r["gap"] is not None and r["gap"] + G.E >= G.GAP], over),
               placebo_window_before=fit([dict(r, own=r["before"][0], common=r["before"][1]) for r in R if r["before"]], over),
               weight_of_the_peers_against_the_own_move=dict(in_the_price=ratio(logit), in_the_results=ratio(real)))
    ok = lambda f: f.get("own", -9) > 0 and f.get("own_less_common", -9) > 0
    if a["n"] < MIN_ROWS:
        out["VERDICT"] = "TOO FEW"
    else:
        out["VERDICT"] = "PASS" if ok(a) and min(a["own_t"] or 0, a["own_less_common_t"] or 0) >= 2.0 and all(map(ok, halves)) and sum(map(ok, coins.values())) >= 2 else "NOT SUPPORTED"
    return out


def compare(A, B):
    """Mean over of A less that of B inside 10c bands of the mid, weighted by A's count, clustered by window, cents."""
    band = lambda r: min(int(r["p"] * 10 + G.E), 9)
    a, b = defaultdict(list), defaultdict(list)
    for r in A:
        a[band(r)].append(r)
    for r in B:
        b[band(r)].append(r)
    use = [k for k in a if k in b]
    n = sum(len(a[k]) for k in use)
    if not n:
        return dict(n=0)
    d, g = 0.0, defaultdict(float)
    for k in use:
        for v, s in ((a[k], 1), (b[k], -1)):
            mu = sum(r["over"] for r in v) / len(v)
            d += s * mu * len(a[k]) / n
            for r in v:
                g[r["t"]] += s * (r["over"] - mu) * len(a[k]) / n / len(v)
    se = math.sqrt(sum(x * x for x in g.values()) * len(g) / max(len(g) - 1, 1))
    return dict(n=n, no_match=len(A) - n, mean_c=round(100 * d, 3), se_c=round(100 * se, 3), t=round(d / se, 2) if se else None)


def t1142(W, Q, Z):
    S, _ = G.rows(W, Q)
    kind = defaultdict(list)
    for r in S:
        i = (r["t"] - G.T0) // STEP
        z = {x: Z[(x, r["m"])][i] for x in COINS}
        if None in z.values():
            kind["unknown"].append(r)
            continue
        own, peers = abs(z[r["c"]]), abs(sum(z[x] for x in COINS if x != r["c"]) / 2)
        kind["left" if own < peers / 2 else "own" if own > 2 * peers else "other"].append(r)
    show = lambda v: G.two([(r["over"], r["t"]) for r in v])
    A, B, half = kind["left"], kind["own"], (G.T0 + G.T1) // 2
    d = compare(A, B)
    h = [compare([r for r in A if (r["t"] < half) == x], [r for r in B if (r["t"] < half) == x]) for x in (True, False)]
    out = dict(difference=d, first_half=h[0], second_half=h[1], left_behind=show(A), own_move=show(B), other=show(kind["other"]), unknown=len(kind["unknown"]))
    if min(len(A), len(B)) < MIN_GROUP:
        out["VERDICT"] = "TOO FEW"
    else:
        out["VERDICT"] = "PASS" if d["mean_c"] <= -3 and (d["t"] or 0) <= -2.0 and all(x.get("mean_c", 9) < 0 for x in h) and out["left_behind"]["mean_c"] < 0 else "NOT SUPPORTED"
    return out


def job(reader, out_dir):
    out_dir, f = Path(out_dir), Path(out_dir) / "summary" / "t1139.json"
    first = json.loads(f.read_text()) if f.exists() else {}
    out = dict(test="T-1140 T-1142", status="waiting: T-1139 has no verdict yet")
    if first.get("status") == "complete" and "VERDICT" in first.get("score", {}):
        Z = load_moves()
        W, Q = G.stored(out_dir)
        out = dict(test="T-1140 T-1142", status="complete", t1140=t1140(W, Q, Z), t1142=t1142(W, Q, Z))
    f.parent.mkdir(parents=True, exist_ok=True)
    (out_dir / "summary" / "t1140.json").write_text(json.dumps(out, indent=1))
    return out
