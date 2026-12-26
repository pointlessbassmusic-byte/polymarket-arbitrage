"""Batch 35, 2026-12-26: T-1066, does the slow average of past overnight returns forecast the next quarter's premium on
QQQ and IWM? Written before any slope was computed. An allocation signal at most; it funds nothing.

Signal at a quarter's end: S(m) = S(m-1) + (r(m) - S(m-1)) / 121 on monthly overnight log returns (dividends belong to the
night), from zero at the listing month with 48 months of burn-in, as in the paper; the same for intraday returns. The
next quarter's log return less the Treasury bill is regressed on both, standardised; t is Newey-West with four lags.
(First version, amended after step 1 failed on SPY and before any other fund was read: S(48) = mean of the first 48
months, no listing month, plain t. That start is still reported beside the judged one.) Step 1 must find the paper's SPY result (1997Q1-2023Q4, slope < 0,
|t| >= 3), or nothing else is read. The bootstrap redraws months in pairs, so returns are unforecastable while the
signal keeps the persistence its construction gives it. Verdict text: same history, not an independent sample."""

from __future__ import annotations

import math

import numpy as np

from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch6_surf import _out

BILL = "fred-TB3MS"
FUNDS = ("QQQ", "IWM")
NEED = [BILL] + [f"daily-history-{s}" for s in ("SPY",) + FUNDS]
LAM, START, DRAWS, SEED = 1 / 121, 48, 5000, 1066


def months(archive, sym: str) -> tuple:
    """([yyyymm...], overnight, intraday): monthly sums of daily log returns."""
    from datetime import datetime, timezone
    on, day, prev = {}, {}, None                          # the listing month counts from its second session
    for r in archive.load(f"daily-history-{sym}"):
        v = r["value"]
        if not v.get("open") or not v.get("close") or not v.get("adjclose"):
            continue
        d = datetime.fromtimestamp(v["t"], timezone.utc)
        k = d.year * 100 + d.month
        on.setdefault(k, 0.0)
        day.setdefault(k, 0.0)
        if prev:
            div = math.log(v["adjclose"] / v["close"]) - math.log(prev[1] / prev[0])
            on[k] += math.log(v["open"] / prev[0]) + (div if div > 5e-5 else 0.0)
            day[k] += math.log(v["close"] / v["open"])
        prev = (v["close"], v["adjclose"])
    ks = sorted(on)
    return ks, np.array([on[k] for k in ks]), np.array([day[k] for k in ks])


def smooth(x: np.ndarray, start=0.0) -> np.ndarray:
    """S along the last axis; entries before month START are nan. start=None begins at month START with the mean so far."""
    out = np.full(x.shape, np.nan)
    if start is None:
        s = x[..., :START].mean(-1)
        out[..., START - 1] = s
        first = START
    else:
        s, first = np.zeros(x.shape[:-1]) + start, 0
    for i in range(first, x.shape[-1]):
        s = s + LAM * (x[..., i] - s)
        if i >= START - 1:
            out[..., i] = s
    return out


def quarters(ks, last: int) -> np.ndarray:
    """Index of the signal month (a quarter's last month) for every quarter whose three following months are all there."""
    return np.array([i for i, k in enumerate(ks) if i >= START - 1 and k % 100 % 3 == 0 and i + 3 < len(ks) and ks[i + 3] <= last])


def slope(y: np.ndarray, *x, lags: int = 4) -> tuple:
    """(slope, Newey-West t) on the first predictor, per standard deviation of it, with a constant. Works on stacks
    (draws, n). The other predictor is partialled out first, which gives the same slope and the same robust t."""
    y = y - y.mean(-1, keepdims=True)
    Z = [(z - z.mean(-1, keepdims=True)) / z.std(-1, keepdims=True) for z in x]
    a = Z[0]
    if len(Z) > 1:                                        # partial out the second predictor
        b = Z[1]
        g = (b * b).sum(-1, keepdims=True)
        a = a - b * (a * b).sum(-1, keepdims=True) / g
        y = y - b * (y * b).sum(-1, keepdims=True) / g
    aa = (a * a).sum(-1)
    s = (a * y).sum(-1) / aa
    u = a * (y - s[..., None] * a)
    v = (u * u).sum(-1)
    for k in range(1, lags + 1):
        v = v + 2 * (1 - k / (lags + 1)) * (u[..., k:] * u[..., :-k]).sum(-1)
    return s, s * aa / np.sqrt(v)


def study(ks, on, day, rf, last, rng=None, start=0.0) -> dict:
    q = quarters(ks, last)
    tot = on + day - rf
    y = tot[q[:, None] + np.arange(1, 4)].sum(1)
    s, d = smooth(on, start)[q], smooth(day, start)[q]
    b, t = slope(y, s, d)
    out = {"n": len(q), "slope_pct": 100 * float(b), "t": float(t), "first": int(ks[q[0] + 1]), "last": int(ks[q[-1] + 3])}
    out["trend_t"] = float(slope(y, np.arange(len(q), dtype=float), d)[1])
    if rng is not None:
        k = rng.integers(0, len(ks), (DRAWS, len(ks)))
        O, D, T = on[k], day[k], tot[k]
        yb = T[:, q[:, None] + np.arange(1, 4)].sum(2)
        bb, tb = slope(yb, smooth(O, start)[:, q], smooth(D, start)[:, q])
        tr = slope(yb, np.broadcast_to(np.arange(len(q), dtype=float), yb.shape), smooth(D, start)[:, q])[1]
        out.update(p=float((1 + (bb <= b).sum()) / (DRAWS + 1)), p_on_t=float((1 + (tb <= t).sum()) / (DRAWS + 1)), slope_with_no_skill_pct=100 * float(bb.mean()),
                   trend_p=float((1 + (np.abs(tr) >= abs(out["trend_t"])).sum()) / (DRAWS + 1)))
    out["_"] = (q, y, s, d)
    return out


def forecast_errors(ks, y, s, d, q, first: int = 202401) -> dict:
    """Quarters from `first` on: squared error of the regression fitted on earlier quarters against their plain mean."""
    a = b = n = 0
    for i in range(20, len(q)):
        if ks[q[i] + 1] < first:
            continue
        X = np.column_stack([np.ones(i), s[:i], d[:i]])
        c = np.linalg.lstsq(X, y[:i], rcond=None)[0]
        a += (y[i] - c @ (1, s[i], d[i])) ** 2
        b += (y[i] - y[:i].mean()) ** 2
        n += 1
    return {"n": n, "error_ratio": float(a / b) if n else None}


def b35_smoothed_overnight(archive):
    miss = _need(archive, NEED)
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    bill = {int(r["value"]["day"][:4]) * 100 + int(r["value"]["day"][5:7]): r["value"]["value"] for r in archive.load(BILL)}
    rate = lambda ks: np.array([math.log1p(bill[max(m for m in (k, k - 1, k - 2, k - 89) if m in bill)] / 100) / 12 for k in ks])
    ks, on, day = months(archive, "SPY")
    spy = study(ks, on, day, rate(ks), 202312)
    base = {k: v for k, v in spy.items() if k != "_"}
    if not (spy["t"] <= -3):
        return _out({"spy": base}, spy["n"], "inconclusive", f"the construction check failed: SPY 1997-2023 slope {spy['slope_pct']:+.2f}% a quarter per standard deviation, t {spy['t']:.2f} on {spy['n']} quarters "
                    "(the paper reports -5.4 on 108); nothing else was read")
    S = dict(zip(ks, smooth(on)))
    rng, res = np.random.default_rng(SEED), {}
    for f in FUNDS:
        k, o, i = months(archive, f)
        r = study(k, o, i, rate(k), 202609, rng)
        q, y, s, d = r.pop("_")
        m = np.array([S[k[j]] for j in q])
        A = np.column_stack([np.ones(len(q)), m])
        own = s - A @ np.linalg.lstsq(A, s, rcond=None)[0]
        b, t = slope(y, own, d)
        r.update(net_of_spy_signal_t=float(t), from_mean_start_t=study(k, o, i, rate(k), 202609, start=None)["t"], errors_2024_26=forecast_errors(k, y, s, d, q))
        res[f] = r
    n = min(r["n"] for r in res.values())
    ok = all(r["slope_pct"] < 0 and r["p"] < 0.05 for r in res.values())
    trend = [f for f, r in res.items() if abs(r["trend_t"]) >= abs(r["t"])]
    words = "; ".join(f"{f} {r['slope_pct']:+.2f}% a quarter (t {r['t']:.1f}, bootstrap p {r['p']:.3f}, {r['n']} quarters; net of SPY's signal t {r['net_of_spy_signal_t']:.1f}; started at the mean t {r['from_mean_start_t']:.1f}; 2024-26 error ratio {r['errors_2024_26']['error_ratio']:.2f})"
                      for f, r in res.items())
    return _out({"spy": base, **res, "trend_as_good": trend}, n, "inconclusive" if n < 88 else "supported" if ok else "not_supported",
                f"slope per standard deviation of the smoothed overnight return: {words}. SPY check t {spy['t']:.1f}. " + (f"A straight time trend does as well on {', '.join(trend)}: uninformative. " if trend else "")
                + "Same history, not an independent sample")


HARNESSES = {"b35_smoothed_overnight": b35_smoothed_overnight}
THEORY_MAP = {"T-1066": "b35_smoothed_overnight"}
BUNDLES = {"b35_smoothed_overnight": NEED}
