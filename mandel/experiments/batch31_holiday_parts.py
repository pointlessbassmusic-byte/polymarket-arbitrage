"""
Batch 31, 2026-12-25: three registered parts of the holiday effect, all on stored daily data.
T-1022 day leg against night leg of IWM's pre-holiday sessions; T-1023 the same effect in French's value-weighted size
sort, 1991 on; T-1026 how much of VIX's rise over a holiday is the calendar. Written and tested before any of them ran.
Verdicts: a failed sign is not_supported; a right-signed result that only misses significance is inconclusive.
"""

from __future__ import annotations

from datetime import date

import numpy as np

from mandel.experiments import batch4_ohlc as OHLC
from mandel.experiments import batch6c_cal as CAL
from mandel.experiments.batch6_surf import _out
from mandel.experiments.batch6c_cal import MAX_SEEDS, N_SEEDS, SEED, mean_ci, pre_holiday_sessions, studentized_p_escalated
from mandel.experiments.batch7_cal import holm, night_day, open_quality
from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch29_holiday_net import coefficient, design

IWM_B, HOURLY_B, SIZE_B = "daily-history-IWM", "hourly-IWM", "french-size-daily"
VIX_B, VIX3_B, SPX_B = "cboe-VIX-history", "cboe-VIX3M-history", "daily-history--GSPC"
BLOCK, B_VIX = 10, 0.5 * np.log(21 / 20)
NONE = lambda n: np.empty((n, 0))


def _p(series):
    return studentized_p_escalated(series, BLOCK, None, SEED, N_SEEDS, MAX_SEEDS)[0]


# ---------------------------------------------------------------- T-1022
def legs(ds, day, night) -> dict:
    """Excess over the non-event mean, in bp, of both legs on pre-holiday sessions, and of the day leg nearby."""
    pre = pre_holiday_sessions(ds[0], ds[-1])
    h = np.array([d in pre for d in ds])
    at = {"pre": h, "next": np.roll(h, 1), "minus2": np.roll(h, -1), "minus3": np.roll(h, -2)}
    at["next"][0] = at["minus2"][-1] = at["minus3"][-2:] = False
    n = len(ds)
    d, ds_ = coefficient(day, h, NONE(n))
    g, gs = coefficient(night, h, NONE(n))
    near = {k: coefficient(day + night, m, NONE(n)) for k, m in at.items() if k != "pre"}
    return {"n": int(h.sum()), "day": d, "night": g, "day_s": ds_, "night_s": gs, "near": near}


def b31_preholiday_legs(archive):
    miss = _need(archive, [IWM_B])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    b = OHLC._bars(archive, "IWM")
    x = night_day(b, "2000-01-01", "2026-12-31")
    ds, day, night = [str(d) for d in x["ds"]], x["day"], x["night"]
    a = legs(ds, day, night)
    p = _p(a["day_s"])
    diff = a["day_s"] - a["night_s"]
    p2 = {"night": _p(a["night_s"]), **{k: _p(s) for k, (_, s) in a["near"].items()}}
    adj = dict(zip(p2, holm(list(p2.values()))))
    cut = np.array(ds) < "2013-07-01"
    half = [legs([d for d, c in zip(ds, m) if c], day[m], night[m]) for m in (cut, ~cut)]
    lo, hi = (1e4 * v for v in mean_ci(a["day_s"], BLOCK))
    q = open_quality(b, [r["value"] for r in archive.load(HOURLY_B)]) if CAL._has(archive, HOURLY_B) else None
    res = {"n": a["n"], "day_bp": 1e4 * a["day"], "ci_bp": [lo, hi], "p_day": p, "night_bp": 1e4 * a["night"], "day_minus_night_bp": 1e4 * float(diff.mean()), "p_diff": _p(diff),
           "halves_day_bp": [1e4 * z["day"] for z in half], "halves_night_bp": [1e4 * z["night"] for z in half], "net_day_bp": 1e4 * a["day"] - 2,
           "near_bp": {k: 1e4 * v for k, (v, _) in a["near"].items()}, "holm_p": adj, "open_check": q}
    signs = a["day"] > 0 and all(z["day"] > 0 for z in half) and diff.mean() > 0
    v = "inconclusive" if a["n"] < 230 else "not_supported" if not signs else "supported" if p < 0.05 else "inconclusive"
    return _out(res, a["n"], v, f"{a['n']} pre-holiday IWM sessions: open-to-close excess {res['day_bp']:+.1f} bp (95% {lo:+.1f} to {hi:+.1f}, p {p:.3f}), halves {res['halves_day_bp'][0]:+.1f} and {res['halves_day_bp'][1]:+.1f}; "
                f"the night before {res['night_bp']:+.1f} bp; day minus night {res['day_minus_night_bp']:+.1f}; net of 2 bp {res['net_day_bp']:+.1f}. Close to close: session after {res['near_bp']['next']:+.1f}, two before {res['near_bp']['minus2']:+.1f}, "
                f"three before {res['near_bp']['minus3']:+.1f} (Holm p {adj['next']:.2f}, {adj['minus2']:.2f}, {adj['minus3']:.2f}). T-349's own events, so a description and no new evidence")


# ---------------------------------------------------------------- T-1023
def size_read(ds, r, pval=True) -> dict:
    h, w, other, ny = design(ds)
    c, s = coefficient(r, h, np.column_stack([ny, other]))
    out = {"n": int(h.sum()), "bp": 1e4 * c, "with_new_year_bp": 1e4 * coefficient(r, h, other)[0]}
    if pval:
        out.update(ci_bp=[1e4 * v for v in mean_ci(s, BLOCK)], p=_p(s))
    return out


def b31_size_gradient(archive):
    miss = _need(archive, [SIZE_B])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    rows = [r["value"] for r in archive.load(SIZE_B) if r["value"]["day"] >= "1991-01-01"]
    ds = [v["day"] for v in rows]
    r = np.array([v["Lo 30"] - v["Hi 30"] for v in rows]) / 100
    a = size_read(ds, r)
    cut = np.array(ds) <= "2008-12-31"
    half = [size_read([d for d, c in zip(ds, m) if c], r[m], False)["bp"] for m in (cut, ~cut)]
    names = ["Lo 10"] + [f"Dec {k}" for k in range(2, 10)] + ["Hi 10"]
    dec = [size_read(ds, np.array([v[k] for v in rows]) / 100, False)["bp"] for k in names]
    res = {**a, "halves_bp": half, "deciles_bp": dec, "slope_bp_per_decile": float(np.polyfit(range(1, 11), dec, 1)[0]), "first": ds[0], "last": ds[-1]}
    lo, hi = a["ci_bp"]
    signs = all(x > 0 for x in half) and a["bp"] > 0
    v = "inconclusive" if a["n"] < 300 else "supported" if signs and a["bp"] >= 5 and a["p"] < 0.05 else "inconclusive" if signs and lo <= 0 and hi >= 5 else "not_supported"
    return _out(res, a["n"], v, f"{a['n']} pre-holiday sessions {ds[0]} to {ds[-1]}: small minus large stocks {a['bp']:+.1f} bp more than on other sessions (95% {lo:+.1f} to {hi:+.1f}, p {a['p']:.4f}), New Year held apart and month window and weekday fixed; "
                f"halves {half[0]:+.1f} and {half[1]:+.1f}; {a['with_new_year_bp']:+.1f} with New Year in; smallest tenth {dec[0]:+.1f}, largest {dec[-1]:+.1f}. Not tradeable portfolios and no cost charged")


# ---------------------------------------------------------------- T-1026
def closure_residuals(ds, vix, spx, pre, window=60) -> list:
    """(event day, log VIX change over the closure less the fit on ordinary same-weekday intervals within ``window``)."""
    lv, ls = np.diff(np.log(vix)), np.diff(np.log(spx))
    dd = [date.fromisoformat(d) for d in ds]
    wd = np.array([d.weekday() for d in dd])
    gap = np.array([(b - a).days for a, b in zip(dd, dd[1:])])
    h = np.array([d in pre for d in ds])
    near = h[:-1] | h[1:] | np.concatenate([[False], h[:-2]])
    ordinary = ~near & (gap == np.where(wd[:-1] == 4, 3, 1))
    out = []
    for i in np.flatnonzero(h[:-1]):
        lo, hi = max(0, i - window), min(len(lv), i + window + 1)
        j = np.array([k for k in range(lo, hi) if ordinary[k] and wd[k] == wd[i]])
        if len(j) < 10 or gap[i] <= (3 if wd[i] == 4 else 1):
            continue
        b, a = np.polyfit(ls[j], lv[j], 1)
        out.append((ds[i], float(lv[i] - a - b * ls[i]), int(gap[i])))
    return out


def month_boot(ev, n=20000, seed=SEED):
    by = {}
    for d, x, _ in ev:
        by.setdefault(d[:7], []).append(x)
    s, c = np.array([sum(v) for v in by.values()]), np.array([len(v) for v in by.values()])
    ix = np.random.default_rng(seed).integers(0, len(s), (n, len(s)))
    return s[ix].sum(1) / c[ix].sum(1)


def b31_vix_holiday_clock(archive):
    miss = _need(archive, [VIX_B, SPX_B])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    v = {r["value"]["day"]: r["value"]["close"] for r in archive.load(VIX_B)}
    sd, sc = CAL._daily(archive, SPX_B, "close")[:2]
    s = dict(zip(sd, sc))
    ds = sorted(set(v) & set(s))
    pre = pre_holiday_sessions(ds[0], ds[-1])
    ev = closure_residuals(ds, np.array([v[d] for d in ds]), np.array([s[d] for d in ds]), pre)
    x = np.array([e[1] for e in ev])
    m = month_boot(ev)
    D, lo, hi = float(x.mean()), *(float(q) for q in np.quantile(m, [0.025, 0.975]))
    p = float((1 + (m <= 0).sum()) / (1 + len(m)))
    half = [float(x[[(e[0] < "2009") == k for e in ev]].mean()) for k in (True, False)]
    long4 = [e[1] for e in ev if e[2] >= 4 and date.fromisoformat(e[0]).weekday() != 4 or e[2] >= 5]
    v3 = {r["value"]["day"]: r["value"]["close"] for r in archive.load(VIX3_B)} if CAL._has(archive, VIX3_B) else {}
    g = [(v[d] / v3[d], v[d] * np.exp(B_VIX) / (v3[d] * np.exp(0.5 * np.log(63 / 62)))) for d in pre if d in v and d in v3]
    res = {"n": len(ev), "D": D, "ci": [lo, hi], "p": p, "benchmark": float(B_VIX), "ratio": D / float(B_VIX), "halves": half, "median": float(np.median(x)), "long_break": {"n": len(long4), "mean": float(np.mean(long4)) if long4 else None},
           "gate_closes": len(g), "gate_flips": int(sum((a > 1) != (b > 1) for a, b in g))}
    ok = D >= 0.5 * B_VIX and p < 0.01 and min(half) > 0
    vd = "inconclusive" if len(ev) < 300 else "supported" if ok else "inconclusive" if min(half) > 0 and lo < 0.5 * B_VIX <= hi else "not_supported"
    return _out(res, len(ev), vd, f"{len(ev)} scheduled closures 1990 to 2026: VIX rose {100 * D:+.2f}% more than on ordinary same-weekday intervals after the S&P 500's move (95% {100 * lo:+.2f} to {100 * hi:+.2f}, p {p:.4f}), {D / B_VIX:.2f} of the {100 * B_VIX:.2f}% one missing session implies; "
                f"halves {100 * half[0]:+.2f}% and {100 * half[1]:+.2f}%; a VIX over VIX3M gate read on pre-holiday closes flips on {res['gate_flips']} of {len(g)} once corrected. A data correction, never a trade")


HARNESSES = {"b31_preholiday_legs": b31_preholiday_legs, "b31_size_gradient": b31_size_gradient, "b31_vix_holiday_clock": b31_vix_holiday_clock}
THEORY_MAP = {"T-1022": "b31_preholiday_legs", "T-1023": "b31_size_gradient", "T-1026": "b31_vix_holiday_clock"}
BUNDLES = {"b31_preholiday_legs": [IWM_B, HOURLY_B], "b31_size_gradient": [SIZE_B], "b31_vix_holiday_clock": [VIX_B, VIX3_B, SPX_B]}
