"""Batch 66, 2027-01-02: T-1241 and T-1242 on one-second Bitcoin prices of 2023 and 2024, and T-1239 on two inflation-linked bond funds.

T-1241: two numbers fitted on 2025 and 2026 (four coins) are written into CURVE below and into the ledger before any 2023 or 2024 price is opened. Everything else
is batch 60's: a window settles on the mean of the 60 values before its end, rebuilt from the same prices. T-1242 moves the whole grid by 3, 7 and 12 minutes.
Readings fixed here: the judged loss ratio takes stated chances of 0.90 to 0.99; T-1242's shifted ratio is the plain mean of the three. No contract price anywhere."""

from __future__ import annotations

import math

import numpy as np

from mandel.data.binance_second_days import bundle, months
from mandel.experiments import batch60_seconds as S
from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch40_own_ideas import clustered
from mandel.experiments.batch59_late_funds import ols
from mandel.experiments.batch6_surf import _out

CURVE = (-0.4993, 0.5076, -0.2669)                       # (m, s, m when s is 0), frozen by ``fit`` on 2025 and 2026, 279148 windows
OLD = [bundle("BTCUSDT", m) for m in months("2023-01", "2024-12")]
LOOKS, SHIFTS, MAIN = (60, 45, 30, 20, 10), (180, 420, 720), (0.90, 0.99)
GX, GW = np.polynomial.hermite_e.hermegauss(41)
GW = GW / GW.sum()


def rows(tp, left: int, off: int = 0, step: int = 900, vol: int = 720) -> dict:
    """Batch 60's lead_rows with the score itself, the settlement error in formula sds, and the grid moved by ``off`` seconds."""
    T = np.arange(5400 + off, len(tp.P) + 1, step)
    ok = (tp.gone(T - step - 61, 60) < 5) & (tp.gone(T - 61, 60) < 5) & np.isfinite(tp.P[T - 2]) & (tp.gone(T - 5000, 4900) < 4900)
    T = T[ok]
    t = T - 1 - left
    strike, settle, now = tp.mean(T - step - 61, 60), tp.mean(T - 61, 60), tp.P[t - 1]
    exp = (tp.mean(T - 61, 60 - left) * (60 - left) + left * now) / 60 if left < 60 else now
    sd = np.sqrt(tp.squares(t - 1, vol) / vol / 5) * np.sqrt(left * (left + 1) * (2 * left + 1) / 6) / 60
    g = (sd > 0) & np.isfinite(exp - strike)
    z = (exp - strike)[g] / sd[g]
    up = settle[g] >= strike[g] - 1e-9 * strike[g]
    return {"T": T[g], "z": np.abs(z), "lost": np.where(z >= 0, ~up, up).astype(float), "err": (settle - exp)[g] / sd[g]}


def curve(z, m: float, s: float) -> np.ndarray:
    """Mean over a normal g of the normal chance at z / exp(m + s g)."""
    return sum(w * S.ndtr(z / math.exp(m + s * g)) for g, w in zip(GX, GW))


def loss(p, lost, cap: float = 0.001) -> np.ndarray:
    p = np.clip(p, cap, 1 - cap)
    return -np.where(lost > 0, np.log(1 - p), np.log(p))


def take(archive, pair, a, b, looks=(30,), shifts=(0,)) -> dict:
    t0, P, G = S.series(archive, pair, a, b)
    tp, out = S.Tape(P, G), {}
    for n in looks:
        for o in shifts:
            r = rows(tp, n, o)
            out[n, o] = {**r, "day": (t0 + r["T"] - 1) // 86400}
    return out


def fit(archive) -> dict:
    """m and s on 2025 and 2026, and the best m with s at 0."""
    from scipy.optimize import minimize
    X = [take(archive, p, "2025-01-01", S.LASTDAY)[30, 0] for p in S.PAIRS]
    z, y = (np.concatenate([x[k] for x in X]) for k in ("z", "lost"))
    two = minimize(lambda q: loss(curve(z, q[0], abs(q[1])), y).mean(), [-0.3, 0.4], method="Nelder-Mead", options={"xatol": 1e-4, "fatol": 1e-9})
    one = minimize(lambda q: loss(S.ndtr(z / math.exp(q[0])), y).mean(), [-0.3], method="Nelder-Mead", options={"xatol": 1e-4, "fatol": 1e-9})
    return {"m": round(float(two.x[0]), 4), "s": round(abs(float(two.x[1])), 4), "m_alone": round(float(one.x[0]), 4), "windows": len(z), "loss": [float(loss(S.ndtr(z), y).mean()), float(one.fun), float(two.fun)]}


def gain(r: dict, c: tuple, cap: float = 0.001, keep=None) -> dict:
    k = np.ones(len(r["z"]), bool) if keep is None else keep
    d = loss(S.ndtr(r["z"][k]), r["lost"][k], cap) - loss(curve(r["z"][k], *c), r["lost"][k], cap)
    a = clustered(d, r["day"][k])
    return {**a, "low95": a["mean"] - 1.96 * abs(a["mean"] / a["t"]) if a["t"] else None}


def b66_frozen_curve(archive):
    if CURVE is None or (miss := _need(archive, OLD)):
        return _out({}, 0, "inconclusive", "the curve is not frozen or the seconds are not archived (rule 9)")
    W = S.walk_check()
    if not (W["0.99-0.998"]["low"] <= 1 <= W["0.99-0.998"]["high"] and abs(W["0.95-0.99"]["ratio"] - 1) < 0.1):
        return _out({"walk": W}, 0, "inconclusive", "stopped at the registered check: a random walk does not give a ratio of 1")
    X = take(archive, "BTCUSDT", "2023-01-01", "2024-12-31", LOOKS)
    c, r = CURVE[:2], X[30, 0]
    lr = lambda q, p, b: S.loss_ratio(q["day"], p, q["lost"], b, 1241)
    p0, p1 = S.ndtr(r["z"]), curve(r["z"], *c)
    g, main, own = gain(r, c), lr(r, p0, MAIN), lr(r, p1, MAIN)
    B = {**S.BANDS, "0.90-0.99": MAIN}
    edges = {"2023h1": (19358, 19539), "2023h2": (19539, 19723), "2024h1": (19723, 19905), "2024h2": (19905, 20089)}
    res = {"walk": W, "curve": CURVE, "gain": g, "hourly_bands": {k: lr(r, p0, b) for k, b in B.items()}, "curve_bands": {k: lr(r, p1, b) for k, b in B.items()},
           "half_years": {k: {"gain": gain(r, c, keep=(r["day"] >= a) & (r["day"] < b)), "ratio": S.loss_ratio(*(q[(r["day"] >= a) & (r["day"] < b)] for q in (r["day"], p0, r["lost"])), MAIN)} for k, (a, b) in edges.items()},
           "other_looks": {n: {"gain": gain(X[n, 0], c), "ratio": lr(X[n, 0], S.ndtr(X[n, 0]["z"]), MAIN)} for n in LOOKS if n != 30}, "one_number": gain(r, (CURVE[2], 0.0)), "caps": {q: gain(r, c, q) for q in (0.01, 0.0001)}}
    a, b = g["low95"] > 0, main["high"] < 1 and main["ratio"] <= 0.85
    bold = own["ratio"] > 1.25
    v = "inconclusive" if main["expected"] < 80 or a != b else "supported" if a else "not_supported"
    return _out({**res, "too_bold_for_bitcoin": bold}, len(r["z"]), v, f"Bitcoin 2023 and 2024, 30 s left, {len(r['z'])} windows: windows stated at 90% to 99% lost {main['losses']:.0f} against {main['expected']:.0f} expected, ratio {main['ratio']:.2f} ({main['low']:.2f} to {main['high']:.2f}); "
                f"the frozen curve lowers log loss by {g['mean']:.5f} (from {g['low95']:.5f}) and its own ratio is {own['ratio']:.2f} ({own['low']:.2f} to {own['high']:.2f})" + ("; too bold for Bitcoin" if bold else "") + ". No price")


def shift_read(R: dict, seed: int = 1242) -> dict:
    """Loss ratio at true marks less the mean ratio at the shifted sets, whole days drawn together."""
    cols, days = [], []
    for j, o in enumerate((0, *SHIFTS)):
        r = R[o]
        p = S.ndtr(r["z"])
        k = (p >= MAIN[0]) & (p <= MAIN[1])
        M = np.zeros((k.sum(), 8))
        M[:, 2 * j], M[:, 2 * j + 1] = r["lost"][k], 1 - p[k]
        cols.append(M)
        days.append(r["day"][k])
    s, b = S.day_draws(np.concatenate(days), np.concatenate(cols), seed)
    q, qb = s[0::2] / s[1::2], b[:, 0::2] / b[:, 1::2]
    d = qb[:, 0] - qb[:, 1:].mean(1)
    def spread(o):
        e = np.sort(R[o]["err"] ** 2)
        return float(e[: int(0.99 * len(e))].mean())
    return {"n": int(sum(len(x) for x in days)), "true": float(q[0]), "shifted": float(q[1:].mean()), "by_shift": dict(zip(SHIFTS, q[1:].tolist())), "difference": float(q[0] - q[1:].mean()), "low": float(np.quantile(d, 0.025)), "high": float(np.quantile(d, 0.975)),
            "share_of_gap_left": float((1 - q[1:].mean()) / (1 - q[0])) if q[0] != 1 else None, "squared_error_over_variance": {o: spread(o) for o in (0, *SHIFTS)}}


def b66_shifted_marks(archive):
    if miss := _need(archive, OLD + S.N25):
        return _out({"missing": miss[:5]}, 0, "inconclusive", f"not archived: {len(miss)} bundles (rule 9)")
    f = lambda pair, a, b: shift_read({o: r for (_, o), r in take(archive, pair, a, b, shifts=(0, *SHIFTS)).items()})
    J = f("BTCUSDT", "2023-01-01", "2024-12-31")
    late = {p: f(p, "2025-01-01", S.LASTDAY) for p in S.PAIRS}
    ok = J["difference"] <= -0.10 and J["high"] < 0
    timid = J["shifted"] < 0.85
    return _out({"judged": J, "2025_2026": late, "too_timid_at_any_time": timid}, J["n"], "inconclusive" if J["n"] < 6000 else "supported" if ok else "not_supported",
                f"Bitcoin 2023 and 2024, windows stated at 90% to 99% with 30 s left: loss ratio {J['true']:.2f} at quarter hours and {J['shifted']:.2f} at windows moved 3, 7 and 12 minutes, difference {J['difference']:+.2f} ({J['low']:+.2f} to {J['high']:+.2f}); "
                f"2025 and 2026 " + ", ".join(f"{p[:3]} {x['true']:.2f} and {x['shifted']:.2f}" for p, x in late.items()) + ("; the formula is too timid at any time of day" if timid else ""))


# ---- T-1239: the same bonds, a lower fee

FUNDS = ("SCHP", "TIP", "STIP", "VTIP")
NEED_F = [f"daily-{k}-{s}" for s in FUNDS for k in ("history", "events")]


def monthly(archive, sym: str) -> tuple:
    """({month: log return from adjusted closes}, {month: the same rebuilt from closes and dividends}) over whole months."""
    H = sorted((r["observed_at"][:10], r["value"]["close"], r["value"]["adjclose"]) for r in archive.load(f"daily-history-{sym}") if r["value"].get("close") and r["value"].get("adjclose"))
    D: dict = {}
    for r in archive.load(f"daily-events-{sym}"):
        if r["value"]["type"] == "dividend":
            D[r["value"]["ex_date"]] = D.get(r["value"]["ex_date"], 0) + r["value"]["amount"]
    last = [i for i in range(len(H) - 1) if H[i][0][:7] != H[i + 1][0][:7]]
    a, b = {}, {}
    for i, j in zip(last, last[1:]):
        m = H[j][0][:7]
        a[m] = math.log(H[j][2] / H[i][2])
        b[m] = sum(math.log((H[k][1] + D.get(H[k][0], 0)) / H[k - 1][1]) for k in range(i + 1, j + 1))
    return a, b


def gap(archive, x: str, y: str, lo="2013-01", hi="2026-12") -> tuple:
    (a, a2), (b, b2) = monthly(archive, x), monthly(archive, y)
    M = [m for m in sorted(set(a) & set(b)) if lo <= m <= hi]
    d, fixed = [], []
    for m in M:
        v = a[m] - b[m]
        if abs(v) > 0.0030:
            v = a2[m] - b2[m]
            fixed.append((m, a[m] - b[m], v))
        d.append(v)
    return M, np.array(d), fixed


def b66_linker_fee(archive):
    if miss := _need(archive, NEED_F):
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {miss} (rule 9)")
    M, d, fixed = gap(archive, "SCHP", "TIP")
    one = np.ones((len(d), 1))
    y = lambda k: {q: 12 * v if q in ("b", "se") else v for q, v in ols(d[k], one[k], 12).items() if q in ("n", "b", "se", "t")}
    A, late = y(np.ones(len(d), bool)), np.array([m >= "2020" for m in M])
    h = [y(~late), y(late)]
    _, c, cf = gap(archive, "STIP", "VTIP")
    t = np.arange(len(d)) / 12
    res = {"all": A, "halves": h, "corrected_months": fixed, "stip_less_vtip": float(12 * c.mean()), "stip_vtip_corrected": cf, "slope_of_log_ratio_a_year": float(np.polyfit(t, np.cumsum(d), 1)[0]), "from_2023": float(12 * d[[m >= "2023" for m in M]].mean()), "dollars_a_year": {k: float(k * A["b"]) for k in (1000, 10000)}}
    ok = A["b"] >= 0.0005 and 0.5 * math.erfc(A["t"] / math.sqrt(2)) < 0.05 and min(x["b"] for x in h) > 0
    return _out(res, len(d), "inconclusive" if len(d) < 120 else "supported" if ok else "not_supported", f"SCHP less TIP, total return: {1e4 * A['b']:+.1f} bp a year (t {A['t']:.1f}, {len(d)} months), 2013 to 2019 {1e4 * h[0]['b']:+.1f}, 2020 on {1e4 * h[1]['b']:+.1f}; {len(fixed)} months corrected; "
                f"STIP less VTIP {1e4 * res['stip_less_vtip']:+.1f}; {10000 * A['b']:.0f} dollars a year on 10,000")


HARNESSES = {"b66_frozen_curve": b66_frozen_curve, "b66_shifted_marks": b66_shifted_marks, "b66_linker_fee": b66_linker_fee}
THEORY_MAP = {"T-1241": "b66_frozen_curve", "T-1242": "b66_shifted_marks", "T-1239": "b66_linker_fee"}
BUNDLES = {"b66_frozen_curve": OLD, "b66_shifted_marks": OLD + S.N25, "b66_linker_fee": NEED_F}
