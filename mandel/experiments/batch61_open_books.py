"""Batch 61, 2026-12-31: T-1184, T-1185 and T-1223 on the stored one-second books of the international venue's 5-minute coin markets, a read-only
reference that US persons may not trade. Written before any of the three numbers was read.

Quotes are tenths of a cent, stamped by whole seconds after the open. Readings fixed here. T-1184: moves in logs over sigma (root mean square of the 288
five-minute returns before the window) times the root of 240 s; coin dummies; a book within three seconds of the mark counts, as in batch 36; windows whose last three
are unknown are left out. T-1185: Binance's value at second s is the close stamped s - 1; the strike is the value at the open; sigma from 5-second changes over the hour before the
look. T-1223: a missing ask counts as 100c and a missing bid as 0; a window is dropped when all four quotes stand still for ten seconds between the order and its mark;
marks are the mid less the bid paid. The two-sided 95% bars already meet Holm's strictest step for the pair T-1184 and T-1185."""

from __future__ import annotations

import numpy as np

from mandel.experiments import batch36_five_minute_books as F
from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch60_seconds import Tape, bundle, day_draws, series
from mandel.experiments.batch6_surf import _out

LATE0, BIG = 1777852800, ("btc", "eth", "sol")                                          # 2026-05-04
PAIR = {c: c.upper() + "USDT" for c in BIG}
N84, N85 = F.NEED, [F.BOOKS] + [bundle(p, m) for p in PAIR.values() for m in ("2026-04", "2026-05")]
JUDGED, SEED = ("btc", "eth", "sol", "xrp"), 1223


def minutes(archive, c: str) -> dict:
    """{stamp: (open, close)}"""
    return {int(r["value"]["t"]): (float(r["value"]["open"]), float(r["value"]["close"])) for m in ("03", "04", "05") for r in archive.load(f"coinbase-1m-{c.upper()}-USD-2026-{m}") if r["value"].get("close")}


def moves(M: dict, B: int) -> tuple | None:
    """(last minute's move before the open, first minute's move), logs over sigma and the root of 240 s."""
    if B - 60 not in M or B not in M:
        return None
    v = [M.get(B - 60 - 300 * i) for i in range(289)]
    if None in v:
        return None
    s = np.sqrt(np.mean(np.diff(np.log([x[1] for x in v])) ** 2) / 300)
    return (np.log(M[B - 60][1] / M[B - 60][0]) / (s * 240 ** 0.5), np.log(M[B][1] / M[B - 60][1]) / (s * 240 ** 0.5)) if s > 0 else None


def ratio(rows: list, seed: int = 1184) -> dict:
    """rows: (day, coin index, quantile of the mid, pre move, post move) -> slope on pre over slope on post, day blocks."""
    R = np.array(rows, float)
    X = np.column_stack([R[:, 3], R[:, 4], *[(R[:, 1] == k) for k in range(3)]])
    k = X.shape[1]
    s, b = day_draws(R[:, 0], np.column_stack([X[:, [i]] * X for i in range(k)] + [X * R[:, [2]]]), seed)
    def solve(q):
        A = q[..., :k * k].reshape(*q.shape[:-1], k, k) + 1e-9 * np.eye(k)
        return np.linalg.solve(A, q[..., k * k:][..., None])[..., 0]
    a, d = solve(s), solve(b)
    r = d[:, 0] / d[:, 1]
    return {"n": len(R), "ratio": float(a[0] / a[1]), "low": float(np.quantile(r, 0.025)), "high": float(np.quantile(r, 0.975)), "slopes": [float(a[0]), float(a[1])]}


def b61_strike_is_one_price(archive):
    if miss := _need(archive, N84):
        return _out({"missing": miss[:5]}, 0, "inconclusive", f"not archived: {len(miss)} bundles (rule 9)")
    from scipy.special import ndtri
    win = F.load(archive)
    bad, _, _ = F.agreement(win, F.directions(archive, min(t for _, t in win), max(t for _, t in win) + 300))
    rn, M = F.runs(win), {c: minutes(archive, c) for c in BIG}
    R: dict = {}
    for (c, t), rec in win.items():
        if c not in BIG or (c, t // 86400) in bad or rn[c, t][0] is None or not (mv := moves(M[c], t)):
            continue
        kind = ("late" if t >= LATE0 else "early") + ("_after_a_run" if rn[c, t][0] >= 3 else "")
        for look in (5, 15, 30, 60):
            q = F.at(rec, look, F.LATE)
            m = q and F.mid(q[1])
            if m and 50 <= m <= 950:
                R.setdefault((kind, look), []).append((t // 86400, BIG.index(c), float(ndtri(m / 1000)), *mv))
    J = ratio(R["late", 60])
    res = {"judged": J, "early": ratio(R["early", 60]), "after_a_run": ratio(R["late_after_a_run", 60]), "by_look": {k: ratio(R["late", k]) for k in (5, 15, 30)}}
    v = "inconclusive" if J["n"] < 7000 else "supported" if J["low"] > -0.10 and J["high"] < 0.10 else "not_supported" if J["low"] > 0.10 or J["high"] < -0.10 else "inconclusive"
    return _out(res, J["n"], v, f"weight in the 60-second mid of the last minute before the open over that of the first minute: {J['ratio']:+.3f} ({J['low']:+.3f} to {J['high']:+.3f}) on {J['n']} windows outside runs; earlier weeks {res['early']['ratio']:+.3f}, after runs {res['after_a_run']['ratio']:+.3f}. Reference venue only")


def b61_quotes_catch_up(archive, share_of=None):
    if miss := _need(archive, N85):
        return _out({"missing": miss[:5]}, 0, "inconclusive", f"not archived: {len(miss)} bundles (rule 9)")
    from scipy.special import ndtr
    win, tapes = F.load(archive), {}
    for c in BIG:
        t0, P, G = series(archive, PAIR[c], "2026-04-05", "2026-05-31")
        tapes[c] = (t0, Tape(P, G, log=True))
    looks, shifts = (5, 10, 20, 40, 65), (0, 1, 2)
    def mid5(rec, sec):
        i = int(np.searchsorted(rec[1], sec))
        if i >= len(rec[1]) or rec[1][i] != sec:
            return None
        b, a = rec[2][i][:2]
        return ((b + a) / 20, (a - b) / 10) if 0 < b < a < 1000 and a - b <= 50 else None
    rows, info = {("late", s, h): {} for s in looks for h in shifts} | {("early", s, h): {} for s in looks for h in shifts}, {s: [] for s in looks}
    for (c, t), rec in win.items():
        if c not in BIG:
            continue
        t0, tp = tapes[c]
        B = t - t0
        if B < 4000 or B + 400 > len(tp.x) or tp.gone(B - 3700, 3800) > 60:
            continue
        for s in looks:
            m0, m1 = mid5(rec, s), mid5(rec, s + 10)
            if not m0 or not m1 or not 10 <= m0[0] <= 90:
                continue
            if t >= LATE0:
                info[s].append(m0[1])
            for h in shifts:
                v = lambda k: tp.x[B + k - 1 - h]
                sig = np.sqrt(tp.squares(B + s - 1 - h, 720) / 720 / 5)
                if sig <= 0:
                    continue
                sd = sig * (300 - s) ** 0.5
                z = (v(s) - v(0)) / sd
                d = 100 * np.exp(-z * z / 2) / (2 * np.pi) ** 0.5 / sd
                rows["late" if t >= LATE0 else "early", s, h][c, t] = (d * (v(s) - v(s - 5)), d * (v(s + 10) - v(s)), m1[0] - m0[0])
    def shares(part, h, pair=(5, 65)):
        A = [rows[part, s, h] for s in pair]
        keys = sorted(set(A[0]) & set(A[1]))
        day = np.array([t // 86400 for _, t in keys])
        cols = []
        for q in A:
            x = np.array([q[k] for k in keys])
            X = np.column_stack([x[:, 0], x[:, 1], np.ones(len(x))])
            cols += [X[:, [i]] * X for i in range(3)] + [X * x[:, [2]]]
        s, b = day_draws(day, np.column_stack(cols), 1185)
        def f(q):
            out = []
            for j in (0, 12):
                w = np.linalg.solve(q[..., j:j + 9].reshape(*q.shape[:-1], 3, 3), q[..., j + 9:j + 12][..., None])[..., 0]
                out.append((w[..., 0] / w[..., 1], w[..., 0], w[..., 1]))
            return out
        a, d = f(s), f(b)
        e = d[0][0] - d[1][0]
        return {"n": len(keys), "share_first": float(a[0][0]), "share_second": float(a[1][0]), "difference": float(a[0][0] - a[1][0]), "low": float(np.quantile(e, 0.025)), "high": float(np.quantile(e, 0.975)), "slopes_first": [float(a[0][1]), float(a[0][2])], "slopes_second": [float(a[1][1]), float(a[1][2])]}
    J, one = shares("late", 0), shares("late", 1)
    miss5 = np.array([abs(x[0]) for x in rows["late", 5, 0].values()])
    res = {"judged": J, "spot_one_second_later": one, "spot_two_seconds_later": shares("late", 2), "earlier_weeks": shares("early", 0), "other_looks": {s: shares("late", 0, (s, 65)) for s in (10, 20, 40)}, "mean_spread_cents": {s: float(np.mean(v)) for s, v in info.items()},
           "missing_cents_at_5s": float(np.mean(miss5) * J["slopes_first"][0]), "fee_cents": 1.75}
    good = J["difference"] >= 0.15 and J["low"] > 0 and one["difference"] > 0
    v = "inconclusive" if J["n"] < 9000 else "supported" if good else "not_supported" if J["high"] < 0.15 else "inconclusive"
    return _out(res, J["n"], v, f"share of a spot move that reaches the mid only in the next ten seconds: {J['share_first']:.2f} five seconds after the open, {J['share_second']:.2f} a minute later, difference {J['difference']:+.2f} ({J['low']:+.2f} to {J['high']:+.2f}); spot read a second later {one['difference']:+.2f}; "
                f"about {res['missing_cents_at_5s']:.2f}c is missing at five seconds beside a 1.75c fee. Reference venue only")


def bid_marks(win: dict, seed: int = SEED) -> tuple:
    """({coin: [(start, mark in cents, 1 if the ask reached the bid within 40 s)]}, dropped for a frozen book)"""
    r, out, frozen = np.random.default_rng(seed), {}, 0
    for (c, t) in sorted(win):
        _, s, Q = win[c, t]
        side = int(r.integers(2))
        q = Q[:, :2] if side else Q[:, 2:]
        i = next((i for i in np.flatnonzero((s >= 5) & (s <= 15)) if 0 < q[i, 0] < q[i, 1] < 1000), None)
        if i is None or q[i, 1] - q[i, 0] > 30:
            continue
        bid, live = q[i, 0], int(np.searchsorted(s, s[i] + 1))
        if live >= len(s) or s[live] != s[i] + 1 or not (q[live, 1] <= 0 or q[live, 1] > bid):
            continue
        e = int(np.searchsorted(s, s[live] + 60))
        if e >= len(s) or s[e] > s[live] + 62 or (q[e] <= 0).all():
            continue
        same = np.r_[False, (Q[live + 1:e + 1] == Q[live:e]).all(1), False]
        if np.diff(np.flatnonzero(~same)).max() > 10:
            frozen += 1
            continue
        rest = (s >= s[live]) & (s < s[live] + 40)
        hit = bool(((q[rest, 1] > 0) & (q[rest, 1] <= bid)).any())
        a = q[e, 1] if q[e, 1] > 0 else 1000
        out.setdefault(c, []).append((t, (max(q[e, 0], 0) + a) / 20 - bid / 10, int(hit), (q[i, 1] - q[i, 0]) / 10))
    return out, frozen


def correction(rows, seed: int) -> dict:
    """K in cents: mean mark of strict fills less mean mark of every bid; draws by day."""
    R = np.array(rows, float)
    s, b = day_draws(R[:, 0] // 86400, np.column_stack([R[:, 1] * R[:, 2], R[:, 2], R[:, 1], np.ones(len(R)), R[:, 3]]), seed)
    f = lambda q: q[..., 0] / q[..., 1] - q[..., 2] / q[..., 3]
    g = lambda q: f(q) / (q[..., 4] / q[..., 3])
    return {"n": len(R), "fills": int(s[1]), "K": float(f(s)), "per_spread": float(g(s)), "draws": f(b), "ratio_draws": g(b), "every_bid": float(s[2] / s[3]), "spread": float(s[4] / s[3])}


def b61_correction_carries(archive):
    if miss := _need(archive, [F.BOOKS]):
        return _out({"missing": miss}, 0, "inconclusive", "not archived (rule 9)")
    B, frozen = bid_marks(F.load(archive))
    E = {c: correction([r for r in v if r[0] < LATE0], 10 + i) for i, (c, v) in enumerate(sorted(B.items()))}
    N = {c: correction([r for r in v if r[0] >= LATE0], 30 + i) for i, (c, v) in enumerate(sorted(B.items()))}
    def err(a, b, k="K", d="draws"):
        x = b[d] - a[d]
        return {"error": b[k] - a[k], "low90": float(np.quantile(x, 0.05)), "high90": float(np.quantile(x, 0.95)), "low95": float(np.quantile(x, 0.025)), "high95": float(np.quantile(x, 0.975))}
    same, cross = {c: err(E[c], N[c]) for c in B}, {c: err(E["btc"], N[c]) for c in ("eth", "sol", "xrp")}
    r, agree = np.random.default_rng(99), {}
    for c in JUDGED:
        for part, keep in (("early", lambda t: t < LATE0), ("late", lambda t: t >= LATE0)):
            rows = [x for x in B[c] if keep(x[0])]
            h = r.random(len(rows)) < 0.5
            a, b = (correction([x for x, q in zip(rows, h) if q == z], 50) for z in (True, False))
            agree[f"{c} {part}"] = abs(a["K"] - b["K"]) / float(np.hypot(a["draws"].std(), b["draws"].std()))
    placebo = sum(max(agree[f"{c} early"], agree[f"{c} late"]) <= 2 for c in JUDGED)
    s = sum(same[c]["low90"] > -0.75 and same[c]["high90"] < 0.75 for c in JUDGED)
    x = sum(abs(v["error"]) > 0.5 and (v["low95"] > 0 or v["high95"] < 0) for v in cross.values())
    clean = lambda q: {k: v for k, v in q.items() if "draws" not in k}
    n = sum(E[c]["n"] + N[c]["n"] for c in JUDGED)
    res = {"early": {c: clean(v) for c, v in E.items()}, "late": {c: clean(v) for c, v in N.items()}, "same_coin": same, "from_bitcoin": cross, "same_coin_inside": s, "from_bitcoin_outside": x, "halves_in_standard_errors": agree, "placebo_coins": placebo, "frozen": frozen,
           "per_spread": {"same_coin": {c: err(E[c], N[c], "per_spread", "ratio_draws") for c in JUDGED}, "from_bitcoin": {c: err(E["btc"], N[c], "per_spread", "ratio_draws") for c in cross}}}
    v = "inconclusive" if n < 12000 or placebo < 3 else "supported" if s >= 3 and x >= 2 else "not_supported"
    return _out(res, n, v, "what strict fills cost against every bid, cents, before and after 2026-05-04: " + ", ".join(f"{c} {E[c]['K']:+.2f} and {N[c]['K']:+.2f}" for c in JUDGED) + f"; {s} of 4 coins repeat within 0.75c, bitcoin's number misses {x} of 3 others by over 0.5c; the halves check holds in {placebo} of 4. Reference venue only")


HARNESSES = {"b61_strike_is_one_price": b61_strike_is_one_price, "b61_quotes_catch_up": b61_quotes_catch_up, "b61_correction_carries": b61_correction_carries}
THEORY_MAP = dict(zip(("T-1184", "T-1185", "T-1223"), HARNESSES))
BUNDLES = {"b61_strike_is_one_price": N84, "b61_quotes_catch_up": N85, "b61_correction_carries": [F.BOOKS]}
