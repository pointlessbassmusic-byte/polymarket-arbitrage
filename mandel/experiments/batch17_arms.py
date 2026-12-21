"""
Batch 17, 2026-12-21: two pre-registered tests run as written, both on trades the paper box could carry.
=====================================================================================================

  * T-761  IBIT overnight. Official close -> next official open on IBIT, 2024-01-18..2026-04-07 (the first five
           sessions dropped), 1 bp a side. (1) mean net overnight > 0 with HAC t >= 2.0 and both halves positive;
           (2) per-hour difference d = mean(r_night / h_night) - mean(r_session / 6.5) > 0 with a block-bootstrap 95%
           lower bound > 0; (3) the same d on Coinbase BTC-USD at 16:00 ET -> 09:30 ET against 09:30 -> 16:00,
           2021-10-18..2024-01-10, > 0. All three required. 2018-01..2021-10-17 on Coinbase and IBIT after
           2026-04-08 are reported, not required.
  * T-907  TIP month-end. Last NYSE session's TIP log return (adjusted closes) minus the mean of other sessions,
           2003-12..2026-11. Pass: difference >= 3 bp after 1 bp a side, one-sided studentized block-bootstrap
           p < 0.05 (21-session blocks), both halves > 0. It is a TIPS-index flow only if the residual
           r_TIP - b * r_IEF (b from the 252 sessions ending T-1) also exceeds its other-session mean with
           one-sided p < 0.10; otherwise the pass is T-574's nominal premium carried into TIP. The dose slope on the
           month's TIPS supply is reported only.
"""

from __future__ import annotations

import datetime as dt
import math
from zoneinfo import ZoneInfo

import numpy as np

from mandel.experiments.batch6_surf import _out
from mandel.experiments.batch16_discovery import _bars_full, _need, _nw_t, _reg

ET = ZoneInfo("America/New_York")


def _hours_between(d0: str, d1: str) -> float:
    """Hours from 16:00 ET on d0 to 09:30 ET on d1 (DST-aware)."""
    a = dt.datetime.fromisoformat(d0 + "T16:00:00").replace(tzinfo=ET)
    b = dt.datetime.fromisoformat(d1 + "T09:30:00").replace(tzinfo=ET)
    return (b.astimezone(dt.timezone.utc) - a.astimezone(dt.timezone.utc)).total_seconds() / 3600


def _boot_lower(x: np.ndarray, block: int = 10, draws: int = 4000, seed: int = 0, q: float = 0.025) -> float:
    n = len(x)
    rng = np.random.default_rng(seed)
    nb = math.ceil(n / block)
    idx = (rng.integers(0, n, size=(draws, nb))[:, :, None] + np.arange(block)[None, None, :]) % n
    return float(np.quantile(x[idx.reshape(draws, -1)[:, :n]].mean(axis=1), q))


def _per_hour(nights: list) -> dict:
    """nights: (day, r_night, hours_night, r_session). d = mean(r_night/h) - mean(r_session/6.5), paired per session."""
    x = np.array([rn / h - rs / 6.5 for _, rn, h, rs in nights])
    wk = np.array([rn / h - rs / 6.5 for _, rn, h, rs in nights if h < 24])
    we = np.array([rn / h - rs / 6.5 for _, rn, h, rs in nights if h >= 24])
    return {"n": len(x), "d_bp_per_hour": float(x.mean() * 1e4) if len(x) else None,
            "lower95_bp_per_hour": _boot_lower(x) * 1e4 if len(x) > 50 else None,
            "night_bp_per_hour": float(np.mean([rn / h for _, rn, h, _ in nights]) * 1e4) if nights else None,
            "session_bp_per_hour": float(np.mean([rs / 6.5 for *_, rs in nights]) * 1e4) if nights else None,
            "weekday_nights": {"n": len(wk), "d_bp_per_hour": float(wk.mean() * 1e4) if len(wk) else None},
            "weekend_holiday_nights": {"n": len(we), "d_bp_per_hour": float(we.mean() * 1e4) if len(we) else None}}


def _ibit_nights(bars: dict, lo: str, hi: str) -> list:
    ds = sorted(bars)
    out = []
    for i in range(1, len(ds)):
        d0, d = ds[i - 1], ds[i]
        if not (lo <= d0 and d <= hi):
            continue
        o, _, _, c, _ = bars[d]
        out.append((d, math.log(o / bars[d0][3]), _hours_between(d0, d), math.log(c / o)))
    return out


def _coinbase_nights(archive, lo: str, hi: str) -> list:
    marks: dict = {}
    for r in archive.load("coinbase-session-marks-BTC-USD"):
        v = r.get("value") or {}
        if v.get("price"):
            marks.setdefault(v["day"], {})[v["mark"]] = float(v["price"])
    ds = sorted(d for d in marks if "open" in marks[d] and "close" in marks[d])
    out = []
    for i in range(1, len(ds)):
        d0, d = ds[i - 1], ds[i]
        if not (lo <= d0 and d <= hi):
            continue
        out.append((d, math.log(marks[d]["open"] / marks[d0]["close"]), _hours_between(d0, d),
                    math.log(marks[d]["close"] / marks[d]["open"])))
    return out


COST_761 = 0.0002          # 1 bp a side


def b17_ibit_overnight(archive):
    """T-761: IBIT's overnight leg earns more per hour than its session leg, and is positive after costs."""
    miss = _need(archive, ["daily-history-IBIT", "coinbase-session-marks-BTC-USD"])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    bars = _bars_full(archive, "IBIT")
    first = sorted(bars)[5]                                             # the first five sessions are excluded
    main = _ibit_nights(bars, first, "2026-04-07")
    post = _ibit_nights(bars, "2026-04-08", "2099-12-31")
    net = np.array([rn for _, rn, _, _ in main]) - COST_761
    n = len(net)
    h = n // 2
    stat = {"n": n, "first_night": main[0][0] if main else None, "last_night": main[-1][0] if main else None,
            "net_overnight_bp": float(net.mean() * 1e4) if n else None, "hac_t": _nw_t(net) if n > 30 else None,
            "halves_net_bp": [float(net[:h].mean() * 1e4), float(net[h:].mean() * 1e4)] if n > 1 else None,
            "session_bp": float(np.mean([rs for *_, rs in main]) * 1e4) if n else None,
            "per_hour": _per_hour(main),
            "coinbase_2021_2024": _per_hour(_coinbase_nights(archive, "2021-10-18", "2024-01-10")),
            "report_only": {"coinbase_2018_2021": _per_hour(_coinbase_nights(archive, "2018-01-02", "2021-10-17")),
                            "ibit_post_nght": {"n": len(post),
                                               "net_overnight_bp": float((np.mean([x[1] for x in post]) - COST_761) * 1e4) if post else None,
                                               "per_hour": _per_hour(post)}}}
    if n < 500:
        return _out(stat, n, "inconclusive", f"{n} IBIT nights < min_n 500")
    ph, cb = stat["per_hour"], stat["coinbase_2021_2024"]
    c1 = net.mean() > 0 and stat["hac_t"] >= 2.0 and min(stat["halves_net_bp"]) > 0
    c2 = ph["d_bp_per_hour"] > 0 and (ph["lower95_bp_per_hour"] or -1) > 0
    c3 = bool(cb["n"]) and cb["d_bp_per_hour"] > 0
    reason = (f"{n} IBIT nights to 2026-04-07: net overnight {net.mean() * 1e4:+.2f} bp (HAC t {stat['hac_t']:.2f}, bar >= 2.0; halves "
              f"{stat['halves_net_bp'][0]:+.2f} / {stat['halves_net_bp'][1]:+.2f}); per hour night minus session "
              f"{ph['d_bp_per_hour']:+.3f} bp (lower 95% {ph['lower95_bp_per_hour']:+.3f}); Coinbase 2021-10..2024-01 "
              f"{cb['d_bp_per_hour']:+.3f} bp per hour on {cb['n']} nights")
    return _out(stat, n, "supported" if (c1 and c2 and c3) else "not_supported", reason)


# ------------------------------------------------------------------------------------------------ T-907: TIP month-end
COST_907 = 0.0002          # 1 bp a side


def _adj_log(bars: dict) -> dict:
    ds = sorted(bars)
    return {ds[i]: math.log(bars[ds[i]][4] / bars[ds[i - 1]][4]) for i in range(1, len(ds))}


def _tips_dose(archive, month_ends: list) -> dict:
    """D_m per month end: sum of offering_amt x original term in years over TIPS issued in (previous month end, this one]."""
    issues = []
    for r in archive.load("treasury-auctions"):
        v = r.get("value") or {}
        if v.get("inflation_index_security") != "Yes" or not v.get("issue_date") or not v.get("offering_amt"):
            continue
        term = str(v.get("original_security_term") or v.get("security_term") or "")
        try:
            years = float(term.split("-")[0]) if "Year" in term else 0.0
        except ValueError:
            years = 0.0
        issues.append((v["issue_date"][:10], float(v["offering_amt"]) * years))
    out = {}
    for i in range(1, len(month_ends)):
        lo, hi = month_ends[i - 1], month_ends[i]
        out[hi] = sum(a for d, a in issues if lo < d <= hi)
    return out


def b17_tip_month_end(archive):
    """T-907: TIP's last-session return exceeds other sessions', net of costs, and whether it is TIPS-specific."""
    miss = _need(archive, ["daily-history-TIP", "daily-history-IEF", "treasury-auctions"])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    tip, ief = _adj_log(_bars_full(archive, "TIP")), _adj_log(_bars_full(archive, "IEF"))
    days = [d for d in sorted(tip) if "2003-12-01" <= d <= "2026-11-30"]
    last = {days[i] for i in range(len(days) - 1) if days[i][:7] != days[i + 1][:7]}
    if days and days[-1] >= "2026-11-30":
        last.add(days[-1])
    y = np.array([tip[d] for d in days])
    X = np.array([[d in last] for d in days], dtype=float)
    prim = _reg(y, X, boot=True, block=21)

    def half(lo, hi):
        m = np.array([lo <= d <= hi for d in days])
        return _reg(y[m], X[m])["coef_bp"]
    halves = [half("2003-12-01", "2014-12-31"), half("2015-01-01", "2026-11-30")]
    # residual: r_TIP - b * r_IEF, b from the 252 sessions ending T-1
    both = [d for d in days if d in ief]
    rt, ri = np.array([tip[d] for d in both]), np.array([ief[d] for d in both])
    res, rdays = [], []
    for i in range(252, len(both)):
        a, b = ri[i - 252:i], rt[i - 252:i]
        beta = float(np.cov(a, b)[0, 1] / a.var(ddof=1)) if a.var() > 0 else 0.0
        res.append(rt[i] - beta * ri[i]); rdays.append(both[i])
    res = np.array(res)
    Xr = np.array([[d in last] for d in rdays], dtype=float)
    resid = _reg(res, Xr, boot=True, block=21)
    ends = sorted(last)
    dose = _tips_dose(archive, ends)
    le = [d for d in rdays if d in last and d in dose]
    slope = None
    if len(le) > 30:
        dz = np.array([dose[d] for d in le]); dz = (dz - dz.mean()) / (dz.std() or 1.0)
        rr = np.array([res[rdays.index(d)] for d in le])
        slope = _reg(rr, dz[:, None])
        slope = {"n": slope["n"], "coef_bp_per_sd": slope["coef_bp"], "t": slope["t"]}
    splits = {name: half(lo, hi) for name, lo, hi in (("before 2021-01-14", "2003-12-01", "2021-01-13"), ("2021-01-14 on", "2021-01-14", "2026-11-30"),
                                                       ("2023-02-01 on", "2023-02-01", "2026-11-30"))}
    n = int(X.sum())
    net = prim["coef_bp"] - COST_907 * 1e4
    stat = {"n": n, "sessions": len(days), "difference_bp": prim["coef_bp"], "net_bp": net, "t": prim["t"], "boot_p": prim["boot_p"],
            "halves_bp": halves, "residual": {"difference_bp": resid["coef_bp"], "t": resid["t"], "boot_p": resid["boot_p"], "n": resid["n_event"]},
            "dose_slope": slope, "splits_bp": splits,
            "last_session_mean_bp": float(y[X[:, 0] == 1].mean() * 1e4), "other_session_mean_bp": float(y[X[:, 0] == 0].mean() * 1e4)}
    if n < 275:
        return _out(stat, n, "inconclusive", f"{n} month ends < min_n 275")
    ok = net >= 3.0 and prim["boot_p"] < 0.05 and min(halves) > 0
    flow = resid["coef_bp"] > 0 and resid["boot_p"] < 0.10
    reason = (f"{n} month ends 2003-12..2026-11: TIP last session minus other sessions {prim['coef_bp']:+.2f} bp, {net:+.2f} net of 1 bp a side "
              f"(bar >= 3; bootstrap p {prim['boot_p']:.3f}, bar < 0.05); halves {halves[0]:+.2f} / {halves[1]:+.2f}; residual over IEF "
              f"{resid['coef_bp']:+.2f} bp (p {resid['boot_p']:.3f}): "
              + (("a TIPS-specific flow" if flow else "T-574's nominal premium carried into TIP, no independent weight") if ok else "primary not met"))
    return _out(stat, n, "supported" if ok else "not_supported", reason)


HARNESSES = {"b17_ibit_overnight": b17_ibit_overnight, "b17_tip_month_end": b17_tip_month_end}
THEORY_MAP = {"T-761": "b17_ibit_overnight", "T-907": "b17_tip_month_end"}
