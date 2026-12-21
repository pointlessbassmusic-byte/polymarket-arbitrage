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


# ------------------------------------------------------------------------------------- T-913: BNDX month-end two sessions
COST_913 = 0.0004          # 2 bp a side


def b17_bndx_month_end(archive):
    """T-913: BNDX over the month's last session plus the next, against other non-overlapping two-session windows."""
    miss = _need(archive, ["daily-history-BNDX"])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    bars = _bars_full(archive, "BNDX")
    ds = [d for d in sorted(bars) if "2013-06-01" <= d <= "2026-11-30"]
    a = {d: bars[d][4] for d in ds}
    last_idx = [i for i in range(1, len(ds) - 1) if ds[i][:7] != ds[i + 1][:7]]
    used = set()
    ev = []                                              # (day T, two-session, T alone, T+1 alone)
    for i in last_idx:
        ev.append((ds[i], math.log(a[ds[i + 1]] / a[ds[i - 1]]), math.log(a[ds[i]] / a[ds[i - 1]]), math.log(a[ds[i + 1]] / a[ds[i]])))
        used.update((i, i + 1))
    other = []
    i = 1
    while i + 1 < len(ds):
        if i in used or i + 1 in used:
            i += 1
            continue
        other.append((ds[i], math.log(a[ds[i + 1]] / a[ds[i - 1]])))
        i += 2
    rows = sorted([(d, r, 1.0) for d, r, _, _ in ev] + [(d, r, 0.0) for d, r in other])
    days = [x[0] for x in rows]
    y = np.array([x[1] for x in rows]); X = np.array([[x[2]] for x in rows])
    prim = _reg(y, X, boot=True, block=10)

    def half(lo, hi):
        m = np.array([lo <= d <= hi for d in days])
        return _reg(y[m], X[m])["coef_bp"]
    halves = [half("2013-06-01", "2019-12-31"), half("2020-01-01", "2026-11-30")]
    n = len(ev)
    net = prim["coef_bp"] - COST_913 * 1e4
    stat = {"n": n, "other_windows": len(other), "difference_bp": prim["coef_bp"], "net_bp": net, "t": prim["t"], "boot_p": prim["boot_p"],
            "halves_bp": halves, "T_alone_bp": float(np.mean([e[2] for e in ev]) * 1e4), "T_plus_1_alone_bp": float(np.mean([e[3] for e in ev]) * 1e4),
            "other_one_session_bp": float(np.mean([r for _, r in other]) * 1e4 / 2)}
    if n < 150:
        return _out(stat, n, "inconclusive", f"{n} month ends < min_n 150")
    ok = net >= 2.0 and prim["boot_p"] < 0.05 and min(halves) > 0
    return _out(stat, n, "supported" if ok else "not_supported",
                f"{n} month ends 2013-06..2026-11: BNDX two sessions minus other two-session windows {prim['coef_bp']:+.2f} bp, {net:+.2f} net of 2 bp a "
                f"side (bar >= 2; bootstrap p {prim['boot_p']:.3f}); halves {halves[0]:+.2f} / {halves[1]:+.2f}; T alone "
                f"{stat['T_alone_bp']:+.2f}, T+1 alone {stat['T_plus_1_alone_bp']:+.2f} bp (report-only test, outside the lane's Holm family)")


# --------------------------------------------------------------------------- T-895: same-metal trusts, overnight dispersion
FEE_895 = {"GLD": 0.0040, "IAU": 0.0025, "SGOL": 0.0017, "GLDM": 0.0010, "BAR": 0.001749, "AAAU": 0.0018, "SLV": 0.0050, "SIVR": 0.0030}
TRUSTS_895 = (("IAU", "GLD"), ("SGOL", "GLD"), ("GLDM", "GLD"), ("BAR", "GLD"), ("AAAU", "GLD"), ("SIVR", "SLV"))


def _night(bars: dict, sym: str) -> dict:
    ds = sorted(bars)
    out = {}
    for i in range(61, len(ds)):                        # the first 60 sessions of the trust's life are dropped
        d0, d = ds[i - 1], ds[i]
        gap = (dt.date.fromisoformat(d) - dt.date.fromisoformat(d0)).days
        out[d] = math.log(bars[d][0] / bars[d0][3]) + FEE_895[sym] / 365 * gap
    return out


def b17_metal_wrapper_dispersion(archive):
    """T-895: every same-metal trust's overnight return matches its reference trust's within 1 bp on identical nights."""
    need = sorted({s for pr in TRUSTS_895 for s in pr})
    miss = _need(archive, [f"daily-history-{s}" for s in need])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    night = {s: _night(_bars_full(archive, s), s) for s in need}
    per, ps = {}, []
    for tr, ref in TRUSTS_895:
        days = sorted(d for d in night[tr] if d in night[ref] and d <= "2026-12-18")
        x = np.array([night[tr][d] - night[ref][d] for d in days])
        r = np.array([night[ref][d] for d in days])
        lo, hi = _boot_lower(x, block=10, q=0.025), _boot_lower(x, block=10, q=0.975)
        t = _nw_t(x)
        p = math.erfc(abs(t) / math.sqrt(2)) if np.isfinite(t) else 1.0
        per[tr] = {"ref": ref, "n": len(x), "first": days[0], "paired_mean_bp": float(x.mean() * 1e4), "ci95_bp": [lo * 1e4, hi * 1e4],
                   "nw_t": t, "p_two_sided": p, "ref_night_bp": float(r.mean() * 1e4),
                   "share_of_ref_reproduced": float((r.mean() + x.mean()) / r.mean()) if r.mean() else None,
                   "inside_1bp": bool(lo * 1e4 > -1.0 and hi * 1e4 < 1.0)}
        ps.append((p, tr))
    m = len(ps)
    for rank, (p, tr) in enumerate(sorted(ps)):
        per[tr]["holm_reject_5pct"] = bool(p < 0.05 / (m - rank))
    n = min(v["n"] for v in per.values())
    flagged = [tr for tr, v in per.items() if v["holm_reject_5pct"] and abs(v["paired_mean_bp"]) > 1.0]
    stat = {"n": n, "per_trust": per, "wrapper_flow_flagged": flagged,
            "not_performed": "the hourly-bar print-noise check: no hourly bars for these trusts are archived"}
    if n < 1700:
        return _out(stat, n, "inconclusive", f"shortest trust has {n} nights < min_n 1700")
    ok = all(v["inside_1bp"] for v in per.values())
    txt = "; ".join(f"{tr} {v['paired_mean_bp']:+.2f} bp [{v['ci95_bp'][0]:+.2f}, {v['ci95_bp'][1]:+.2f}]" for tr, v in per.items())
    return _out(stat, n, "supported" if ok else "not_supported",
                f"paired overnight gap to the reference trust on identical nights: {txt}. "
                + ("All intervals inside +-1 bp: the night drift is the metal's, common to every wrapper" if ok
                   else f"not all inside +-1 bp; wrapper flow flagged for {', '.join(flagged) or 'none (wide intervals only)'}"))


HARNESSES.update({"b17_bndx_month_end": b17_bndx_month_end, "b17_metal_wrapper_dispersion": b17_metal_wrapper_dispersion})
THEORY_MAP.update({"T-913": "b17_bndx_month_end", "T-895": "b17_metal_wrapper_dispersion"})


# ------------------------------------------------------------------- T-960, T-961, T-962: macro-release intraday windows
COST_MACRO = 0.0002        # 2 bp a round trip
FUNDS_MACRO = ("SPY", "TLT", "GLD")
LO_MACRO, HI_MACRO = "2016-01-01", "2026-11-30"


def _macro_marks(archive) -> dict:
    out = {}
    for r in archive.load("alpaca-macro-window-marks"):
        v = r.get("value") or {}
        out[(v["day"], v["symbol"])] = v
    return out


def _macro_days(archive, bundle: str, field: str, sess: set) -> list:
    out = set()
    for r in archive.load(bundle):
        v = r.get("value") or {}
        if v.get("future") or v.get("scheduled") is False:
            continue
        d = str(v.get(field) or "")[:10]
        if LO_MACRO <= d <= HI_MACRO and d in sess:
            out.add(d)
    return sorted(out)


def _px(marks: dict, day: str, sym: str, hhmm: str, field: str = "o"):
    v = marks.get((day, sym))
    if not v or str(v.get("last_bar") or "") < "15:59" or _early_close(day):     # an early close or a broken day is dropped
        return None
    m = (v.get("marks") or {}).get(hhmm)
    return float(m[field]) if m and m.get(field) else None


def _early_close(day: str) -> bool:
    """NYSE 13:00 closes: 24 December, the Friday after Thanksgiving, and 3 July (when they are sessions at all).
    SIP minute bars go on printing after 13:00 on those days, so the bars cannot say it."""
    d = dt.date.fromisoformat(day)
    if (d.month, d.day) in ((12, 24), (7, 3)):
        return True
    if d.month == 11 and d.weekday() == 4:
        thursdays = [x for x in range(1, 31) if dt.date(d.year, 11, x).weekday() == 3]
        return d.day == thursdays[3] + 1
    return False


def _sgn(x: float) -> float:
    return 1.0 if x > 0 else (-1.0 if x < 0 else 0.0)


def macro_cells(archive) -> dict:
    """The family's 12 cells: per cell the list of (day, net return). One function so the three harnesses share it."""
    marks = _macro_marks(archive)
    sess = sorted({d for d, s in marks if s == "SPY"} | {(r.get("value") or {}).get("day") or r["observed_at"][:10] for r in archive.load("daily-history-SPY")})
    sset = set(sess)
    cpi = _macro_days(archive, "macro-release-cpi", "day", sset)
    nfp = [d for d in _macro_days(archive, "macro-release-employment-situation", "day", sset) if d not in set(cpi)]
    fomc = _macro_days(archive, "fomc-meetings", "decision_day", sset)
    cells, dropped = {}, {}
    for name, days in (("cpi", cpi), ("nfp", nfp)):
        for f in FUNDS_MACRO:
            rows = []
            for d in days:
                prev = sess[sess.index(d) - 1]
                p0, p1, p2 = _px(marks, prev, f, "15:59", "c"), _px(marks, d, f, "09:35"), _px(marks, d, f, "15:59")
                if not (p0 and p1 and p2):
                    dropped[f"{name}-follow:{f}"] = dropped.get(f"{name}-follow:{f}", 0) + 1
                    continue
                rows.append((d, _sgn(p1 / p0 - 1) * (p2 / p1 - 1) - COST_MACRO))
            cells[f"{name}-follow:{f}"] = rows
    for f in FUNDS_MACRO:
        fade, nxt = [], []
        for d in fomc:
            a, b, c = _px(marks, d, f, "14:00"), _px(marks, d, f, "14:30"), _px(marks, d, f, "15:59")
            if not (a and b and c):
                dropped[f"fomc-fade:{f}"] = dropped.get(f"fomc-fade:{f}", 0) + 1
            else:
                fade.append((d, -_sgn(b / a - 1) * (c / b - 1) - COST_MACRO))
            i = sess.index(d)
            n1 = _px(marks, sess[i + 1], f, "15:59") if i + 1 < len(sess) else None
            if not (a and c and n1):
                dropped[f"fomc-next:{f}"] = dropped.get(f"fomc-next:{f}", 0) + 1
            else:
                nxt.append((d, _sgn(c / a - 1) * (n1 / c - 1) - COST_MACRO))
        cells[f"fomc-fade:{f}"], cells[f"fomc-next:{f}"] = fade, nxt
    return {"cells": cells, "dropped": dropped}


def macro_family(archive) -> dict:
    fam = macro_cells(archive)
    out = {}
    for k, rows in fam["cells"].items():
        x = np.array([r for _, r in rows])
        n = len(x)
        if n < 3:
            out[k] = {"n": n}
            continue
        t = float(x.mean() / (x.std(ddof=1) / math.sqrt(n))) if x.std() > 0 else float("nan")
        h = n // 2
        out[k] = {"n": n, "net_bp": float(x.mean() * 1e4), "t": t, "p_one": 0.5 * math.erfc(t / math.sqrt(2)) if np.isfinite(t) else 1.0,
                  "halves_bp": [float(x[:h].mean() * 1e4), float(x[h:].mean() * 1e4)], "hit": float((x > -COST_MACRO).mean()),
                  "worst_bp": float(x.min() * 1e4)}
    ranked = sorted((v["p_one"], k) for k, v in out.items() if "p_one" in v)
    m, running = len(ranked), 0.0
    for i, (p, k) in enumerate(ranked):
        running = max(running, min(1.0, p * (m - i)))
        out[k]["holm_p"] = running
        out[k]["passes"] = bool(out[k]["net_bp"] > 0 and running < 0.05 and min(out[k]["halves_bp"]) > 0)
    return {"cells": out, "dropped": fam["dropped"], "family_size": m}


def _macro_verdict(archive, prefixes: tuple, min_n: int, label: str):
    miss = _need(archive, ["alpaca-macro-window-marks", "macro-release-cpi", "macro-release-employment-situation", "fomc-meetings", "daily-history-SPY"])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    fam = macro_family(archive)
    mine = {k: v for k, v in fam["cells"].items() if k.startswith(prefixes)}
    n = min(v["n"] for v in mine.values())
    stat = {"n": n, "cells": mine, "family_size": fam["family_size"], "dropped": {k: v for k, v in fam["dropped"].items() if k.startswith(prefixes)}}
    if n < min_n:
        return _out(stat, n, "inconclusive", f"smallest cell has {n} events < min_n {min_n}")
    passed = [k for k, v in mine.items() if v.get("passes")]
    txt = "; ".join(f"{k} {v['net_bp']:+.1f} bp (t {v['t']:.2f}, Holm p {v['holm_p']:.2f})" for k, v in mine.items())
    return _out(stat, n, "supported" if passed else "not_supported",
                f"{label}, net of 2 bp, family of {fam['family_size']} cells: {txt}. " + (f"Passing: {', '.join(passed)}" if passed else "No cell passes"))


def b17_macro_gap_follow(archive):
    """T-960: follow the prior-close to 09:35 move through the close on CPI and payrolls days."""
    return _macro_verdict(archive, ("cpi-follow", "nfp-follow"), 100, "CPI and payrolls days 2016-2026, follow the close to 09:35 move to 15:59")


def b17_fomc_fade(archive):
    """T-961: fade the 14:00 to 14:30 move through the close on FOMC days."""
    return _macro_verdict(archive, ("fomc-fade",), 70, "FOMC days 2016-2026, fade 14:00-14:30 over 14:30-15:59")


def b17_fomc_next_day(archive):
    """T-962: follow the FOMC afternoon move through the next session's close."""
    return _macro_verdict(archive, ("fomc-next",), 70, "FOMC days 2016-2026, follow 14:00-15:59 to the next session's 15:59")


HARNESSES.update({"b17_macro_gap_follow": b17_macro_gap_follow, "b17_fomc_fade": b17_fomc_fade, "b17_fomc_next_day": b17_fomc_next_day})
THEORY_MAP.update({"T-960": "b17_macro_gap_follow", "T-961": "b17_fomc_fade", "T-962": "b17_fomc_next_day"})


# ------------------------------------------------------------------------------- T-964: 15-minute Up/Down direction at the open
COINS_964 = ("BTC-USD", "ETH-USD", "SOL-USD", "XRP-USD", "DOGE-USD")
MONTHS_964 = ("2026-06", "2026-07", "2026-08", "2026-09", "2026-10", "2026-11", "2026-12")
LO_964, HI_964 = 1780272000, 1797811200          # 2026-06-01T00:00Z .. 2026-12-21T00:00Z (exclusive): windows through 2026-12-20
FEATS_964 = ("r1", "r2", "r3", "r4", "btc1", "xmean1", "m3", "vol4", "hsin", "hcos")


def _minute_closes(archive, coin: str) -> tuple[dict, dict]:
    op, cl = {}, {}
    for ym in MONTHS_964:
        for r in archive.load(f"coinbase-1m-{coin}-{ym}"):
            v = r.get("value") or {}
            t = int(v.get("t") or 0)
            if LO_964 - 7200 <= t < HI_964 and v.get("open") and v.get("close"):
                op[t], cl[t] = float(v["open"]), float(v["close"])
    return op, cl


def updown15_panel(minute: dict) -> list:
    """minute: {coin: (opens, closes)} keyed by minute start. One row per coin and window whose own bars and the bars its
    features need all exist. Features use only minutes that closed before the window's open."""
    rets = {}
    for coin, (op, cl) in minute.items():
        w = {}
        for t in range(LO_964 - 3600, HI_964, 900):
            if t in op and (t + 840) in cl:
                w[t] = math.log(cl[t + 840] / op[t])
        rets[coin] = w
    rows = []
    for t in range(LO_964, HI_964, 900):
        prev1 = {c: rets[c].get(t - 900) for c in minute}
        have = [x for x in prev1.values() if x is not None]
        if len(have) < len(minute):
            continue
        xmean = float(np.mean(have))
        for coin, (op, cl) in minute.items():
            y = rets[coin].get(t)
            lag = [rets[coin].get(t - 900 * k) for k in (1, 2, 3, 4)]
            if y is None or y == 0 or any(x is None for x in lag) or (t - 60) not in cl or (t - 180) not in op:
                continue
            vol = float(np.sqrt(np.mean(np.square(lag)))) or 1e-6
            hr = (t % 86400) / 3600.0
            rows.append({"t": t, "coin": coin, "y": 1 if y > 0 else 0, "raw1": lag[0], "rawbtc": prev1["BTC-USD"],
                         "rawm3": math.log(cl[t - 60] / op[t - 180]),
                         "r1": lag[0] / vol, "r2": lag[1] / vol, "r3": lag[2] / vol, "r4": lag[3] / vol, "btc1": prev1["BTC-USD"] / vol,
                         "xmean1": xmean / vol, "m3": math.log(cl[t - 60] / op[t - 180]) / vol, "vol4": math.log(vol),
                         "hsin": math.sin(2 * math.pi * hr / 24), "hcos": math.cos(2 * math.pi * hr / 24)})
    return rows


def _acc_by_time(rows: list, pred: list) -> dict:
    """Accuracy as the mean over window times of the share of coins called right; rows with no call (None) are skipped."""
    by = {}
    for r, p in zip(rows, pred):
        if p is None:
            continue
        by.setdefault(r["t"], []).append(1.0 if p == r["y"] else 0.0)
    ts = sorted(by)
    x = np.array([np.mean(by[t]) for t in ts])
    n = len(x)
    if n < 30:
        return {"n_times": n, "n_calls": int(sum(len(v) for v in by.values()))}
    t = float((x.mean() - 0.5) / (x.std(ddof=1) / math.sqrt(n)))
    h = n // 2
    return {"n_times": n, "n_calls": int(sum(len(v) for v in by.values())), "accuracy": float(x.mean()), "t": t,
            "p_one": 0.5 * math.erfc(t / math.sqrt(2)), "halves": [float(x[:h].mean()), float(x[h:].mean())]}


def updown15_family(rows: list) -> dict:
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.linear_model import LogisticRegression
    days = sorted({r["t"] // 86400 for r in rows})
    cut = days[int(len(days) * 0.6)] * 86400
    fit, hold = [r for r in rows if r["t"] < cut], [r for r in rows if r["t"] >= cut]
    Xf, yf = np.array([[r[k] for k in FEATS_964] for r in fit]), np.array([r["y"] for r in fit])
    Xh = np.array([[r[k] for k in FEATS_964] for r in hold])
    mu, sd = Xf.mean(axis=0), Xf.std(axis=0) + 1e-12
    lr = LogisticRegression(max_iter=1000).fit((Xf - mu) / sd, yf)
    pf, ph = lr.predict_proba((Xf - mu) / sd)[:, 1], lr.predict_proba((Xh - mu) / sd)[:, 1]
    gb = HistGradientBoostingClassifier(max_iter=200, random_state=0).fit(Xf, yf)
    pg = gb.predict_proba(Xh)[:, 1]
    conf_cut = float(np.quantile(np.abs(pf - 0.5), 0.8))                    # from the fit sample only

    def sgn(x):
        return None if x == 0 else (1 if x > 0 else 0)
    cells = {"1 momentum": _acc_by_time(hold, [sgn(r["raw1"]) for r in hold]),
             "2 last three minutes": _acc_by_time(hold, [sgn(r["rawm3"]) for r in hold]),
             "3 BTC lead (other coins)": _acc_by_time(hold, [None if r["coin"] == "BTC-USD" else sgn(r["rawbtc"]) for r in hold]),
             "4 logistic": _acc_by_time(hold, [1 if p > 0.5 else 0 for p in ph]),
             "5 boosted trees": _acc_by_time(hold, [1 if p > 0.5 else 0 for p in pg]),
             "6 logistic, most confident fifth": _acc_by_time(hold, [(1 if p > 0.5 else 0) if abs(p - 0.5) >= conf_cut else None for p in ph])}
    ranked = sorted((v["p_one"], k) for k, v in cells.items() if "p_one" in v)
    m, run = len(ranked), 0.0
    for i, (p, k) in enumerate(ranked):
        run = max(run, min(1.0, p * (m - i)))
        cells[k]["holm_p"] = run
        cells[k]["passes"] = bool(cells[k]["accuracy"] >= 0.52 and run < 0.05 and min(cells[k]["halves"]) >= 0.51)
    return {"cells": cells, "fit_rows": len(fit), "hold_rows": len(hold), "base_rate_up_hold": float(np.mean([r["y"] for r in hold])),
            "fit_accuracy_logistic": float(np.mean((pf > 0.5) == (yf == 1))),
            "logistic_coef": {k: float(c) for k, c in zip(FEATS_964, lr.coef_[0])},
            "hold_starts": dt.datetime.fromtimestamp(cut, dt.timezone.utc).date().isoformat()}


def b17_updown15_direction(archive):
    """T-964: can the next 15-minute window's direction be called >= 52% right at its open, out of sample."""
    need = [f"coinbase-1m-{c}-{m}" for c in COINS_964 for m in MONTHS_964]
    miss = _need(archive, need)
    if miss:
        return _out({"missing": miss[:5], "n_missing": len(miss)}, 0, "inconclusive", f"not archived: {len(miss)} one-minute bundles (rule 9)")
    rows = updown15_panel({c: _minute_closes(archive, c) for c in COINS_964})
    fam = updown15_family(rows)
    n = fam["hold_rows"]
    if n < 5000:
        return _out(fam, n, "inconclusive", f"{n} hold-out coin-windows < min_n 5000")
    passed = [k for k, v in fam["cells"].items() if v.get("passes")]
    txt = "; ".join(f"{k} {v['accuracy'] * 100:.2f}% (t {v['t']:.1f})" for k, v in fam["cells"].items() if "accuracy" in v)
    return _out(fam, n, "supported" if passed else "not_supported",
                f"hold-out from {fam['hold_starts']}, {n} coin-windows on minute closes (a proxy for the 60-second settlement average): {txt}. "
                + (f"Passing the 52% bar: {', '.join(passed)}" if passed else "No predictor reaches 52% with both halves at 51%"))


HARNESSES.update({"b17_updown15_direction": b17_updown15_direction})
THEORY_MAP.update({"T-964": "b17_updown15_direction"})


# ------------------------------------------------------------------------ T-965: ten-window up/down patterns, scored on unread months
FIT_965 = (("2026-06", "2026-07", "2026-08", "2026-09", "2026-10", "2026-11", "2026-12"), 1780272000, 1797811200)
SCORE_965 = (("2026-01", "2026-02", "2026-03", "2026-04", "2026-05"), 1767225600, 1780272000)       # 2026-01-01 .. 2026-06-01 UTC
K_965 = 10


def _signs(archive, coin: str, months: tuple, lo: int, hi: int) -> dict:
    """{window start: +1 / -1 / 0} for windows in [lo - K windows, hi)."""
    op, cl = {}, {}
    for ym in months:
        for r in archive.load(f"coinbase-1m-{coin}-{ym}"):
            v = r.get("value") or {}
            t = int(v.get("t") or 0)
            if v.get("open") and v.get("close"):
                op[t], cl[t] = float(v["open"]), float(v["close"])
    out = {}
    for t in range(lo, hi, 900):
        if t in op and (t + 840) in cl:
            out[t] = 1 if cl[t + 840] > op[t] else (-1 if cl[t + 840] < op[t] else 0)
    return out


def pattern_rows(signs: dict) -> list:
    """signs: {coin: {t: sign}}. One row per coin and window whose own sign is non-zero and whose last K windows exist
    for every coin. All features come from windows that ended before this one opened."""
    coins = list(signs)
    times = sorted(set.intersection(*(set(s) for s in signs.values())))
    tset = set(times)
    rows = []
    for t in times:
        lags = [t - 900 * k for k in range(1, K_965 + 1)]
        if any(x not in tset for x in lags):
            continue
        hist = {c: [signs[c][x] for x in lags] for c in coins}                # most recent first
        breadth = [sum(1 for c in coins if hist[c][k] > 0) for k in range(K_965)]
        for c in coins:
            y = signs[c][t]
            if y == 0:
                continue
            h = hist[c]
            streak = 0
            for s in h:
                if s == h[0] and s != 0:
                    streak += 1
                else:
                    break
            rows.append({"t": t, "coin": c, "y": 1 if y > 0 else 0, "h": h, "hbtc": hist["BTC-USD"], "breadth": breadth,
                         "ups10": sum(1 for s in h if s > 0), "streak": streak * (h[0] or 0), "b1": breadth[0], "b10": sum(breadth),
                         "btc10": sum(1 for s in hist["BTC-USD"] if s > 0),
                         "all_same": breadth[0] in (0, len(coins)) and all(hist[x][0] != 0 for x in coins)})
    return rows


def pattern_family(fit: list, score: list) -> dict:
    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.linear_model import LogisticRegression

    def counts(rs):
        return np.array([[r["ups10"], r["streak"], r["b1"], r["b10"], r["btc10"]] for r in rs], dtype=float)

    def raw(rs):
        return np.array([r["h"] + r["hbtc"] + r["breadth"] for r in rs], dtype=float)
    yf = np.array([r["y"] for r in fit])
    mu, sd = counts(fit).mean(axis=0), counts(fit).std(axis=0) + 1e-12
    lr = LogisticRegression(max_iter=1000).fit((counts(fit) - mu) / sd, yf)
    pl = lr.predict_proba((counts(score) - mu) / sd)[:, 1]
    gb = HistGradientBoostingClassifier(max_iter=200, random_state=0).fit(raw(fit), yf)
    pgf, pg = gb.predict_proba(raw(fit))[:, 1], gb.predict_proba(raw(score))[:, 1]
    cut = float(np.quantile(np.abs(pgf - 0.5), 0.8))
    cells = {"1 logistic on pattern counts": _acc_by_time(score, [1 if p > 0.5 else 0 for p in pl]),
             "2 boosted trees on the raw last-10 signs": _acc_by_time(score, [1 if p > 0.5 else 0 for p in pg]),
             "3 fade a streak of three or more": _acc_by_time(score, [(0 if r["streak"] > 0 else 1) if abs(r["streak"]) >= 3 else None for r in score]),
             "4 fade when all five coins agreed": _acc_by_time(score, [(0 if r["b1"] > 0 else 1) if r["all_same"] else None for r in score]),
             "5 boosted trees, most confident fifth": _acc_by_time(score, [(1 if p > 0.5 else 0) if abs(p - 0.5) >= cut else None for p in pg])}
    ranked = sorted((v["p_one"], k) for k, v in cells.items() if "p_one" in v)
    m, run = len(ranked), 0.0
    for i, (p, k) in enumerate(ranked):
        run = max(run, min(1.0, p * (m - i)))
        cells[k]["holm_p"] = run
        cells[k]["passes"] = bool(cells[k]["accuracy"] >= 0.52 and run < 0.05 and min(cells[k]["halves"]) >= 0.51)
    by_ups = {}
    for r in score:                                                          # descriptive: up rate by ups in the coin's last 10
        a = by_ups.setdefault(r["ups10"], [0, 0]); a[0] += r["y"]; a[1] += 1
    return {"cells": cells, "fit_rows": len(fit), "score_rows": len(score),
            "logistic_coef": {k: float(c) for k, c in zip(("ups10", "streak", "b1", "b10", "btc10"), lr.coef_[0])},
            "up_rate_by_ups_in_last_10": {str(k): [round(v[0] / v[1], 4), v[1]] for k, v in sorted(by_ups.items())}}


def b17_updown15_patterns(archive):
    """T-965: last-ten-window patterns, own coin and across coins, scored once on months never read."""
    need = [f"coinbase-1m-{c}-{m}" for c in COINS_964 for m in FIT_965[0] + SCORE_965[0]]
    miss = _need(archive, need)
    if miss:
        return _out({"missing": miss[:5], "n_missing": len(miss)}, 0, "inconclusive", f"not archived: {len(miss)} one-minute bundles (rule 9)")
    fit = pattern_rows({c: _signs(archive, c, FIT_965[0], FIT_965[1], FIT_965[2]) for c in COINS_964})
    score = pattern_rows({c: _signs(archive, c, SCORE_965[0], SCORE_965[1], SCORE_965[2]) for c in COINS_964})
    fam = pattern_family(fit, score)
    n = fam["score_rows"]
    if n < 5000:
        return _out(fam, n, "inconclusive", f"{n} scored coin-windows < min_n 5000")
    passed = [k for k, v in fam["cells"].items() if v.get("passes")]
    txt = "; ".join(f"{k} {v['accuracy'] * 100:.2f}% (t {v['t']:.1f}, n {v['n_calls']})" for k, v in fam["cells"].items() if "accuracy" in v)
    return _out(fam, n, "supported" if passed else "not_supported",
                f"fit 2026-06..12, scored once on unread 2026-01..05 ({n} coin-windows, minute closes as a proxy for the settlement average): {txt}. "
                + (f"Passing the 52% bar: {', '.join(passed)}" if passed else "No predictor reaches 52% with both halves at 51%"))


HARNESSES.update({"b17_updown15_patterns": b17_updown15_patterns})
THEORY_MAP.update({"T-965": "b17_updown15_patterns"})


# ------------------------------------------------------------------------ T-966: multi-horizon moves and levels over the ten-window patterns
HORIZONS_966 = (1, 3, 5, 15, 30, 45, 60, 180, 360, 720, 1440)                # minutes, the user's list
LEVELS_966 = tuple(h for h in HORIZONS_966 if h >= 15)


def _minute_closes(archive, coin: str, months: tuple, base: int, n: int):
    """Forward-filled minute closes on a fixed grid: index i is the minute that opens at base + 60 i."""
    px = np.full(n, np.nan)
    op = np.full(n, np.nan)
    for ym in months:
        for r in archive.load(f"coinbase-1m-{coin}-{ym}"):
            v = r.get("value") or {}
            i = (int(v.get("t") or 0) - base) // 60
            if 0 <= i < n and v.get("close"):
                px[i], op[i] = float(v["close"]), float(v.get("open") or v["close"])
    for i in range(1, n):                                                    # a minute with no trade keeps the last close
        if px[i] != px[i]:
            px[i] = px[i - 1]
    return px, op


def overlay_features(px: dict, base: int, t: int, coin: str):
    """Horizon returns scaled by the coin's realised volatility, range positions, and BTC's returns. Every input is a
    minute that closed before t. Returns None when the 24 hours of history are not all present."""
    i = (t - base) // 60 - 1                                                 # last minute closed before the window opens
    if i - 1440 - 96 * 15 < 0:
        return None
    out = []
    for j, c in enumerate((coin, "BTC-USD")):
        p = px[c]
        if not (p[i] == p[i] and p[i - 1440] == p[i - 1440]):
            return None
        w = np.log(p[i - 96 * 15 + 15:i + 1:15] / p[i - 96 * 15:i - 14:15])  # last 96 quarter-hour returns
        vol = float(np.sqrt(np.mean(w * w))) or 1e-9
        out += [float(math.log(p[i] / p[i - h]) / vol) for h in HORIZONS_966]
        if j == 0:
            for h in LEVELS_966:
                seg = p[i - h:i + 1]
                lo, hi = float(seg.min()), float(seg.max())
                out.append(0.5 if hi <= lo else (float(p[i]) - lo) / (hi - lo))
    return out


def overlay_rows(archive, months: tuple, lo: int, hi: int) -> list:
    """pattern_rows plus overlay features; one extra day of minutes before `lo` is read when archived."""
    base, n = lo - 2 * 86400, (hi - lo) // 60 + 2 * 1440
    px = {c: _minute_closes(archive, c, months, base, n)[0] for c in COINS_964}
    rows = pattern_rows({c: _signs(archive, c, months, lo, hi) for c in COINS_964})
    out = []
    for r in rows:
        f = overlay_features(px, base, r["t"], r["coin"])
        if f is not None and all(x == x for x in f):
            out.append(dict(r, x=f + [r["ups10"], r["streak"], r["b1"], r["b10"], r["btc10"]]))
    return out


def overlay_family(fit: list, score: list, prior_cells: dict) -> dict:
    """Cells 6-9, Holm across them and the five T-965 cells together; plus the descriptive tables."""
    from itertools import combinations

    from sklearn.ensemble import HistGradientBoostingClassifier
    from sklearn.linear_model import LogisticRegression
    Xf, Xs = np.array([r["x"] for r in fit]), np.array([r["x"] for r in score])
    yf = np.array([r["y"] for r in fit])
    mu, sd = Xf.mean(axis=0), Xf.std(axis=0) + 1e-12
    lr = LogisticRegression(max_iter=2000).fit(np.clip((Xf - mu) / sd, -8, 8), yf)
    pl = lr.predict_proba(np.clip((Xs - mu) / sd, -8, 8))[:, 1]
    gb = HistGradientBoostingClassifier(max_iter=200, random_state=0).fit(Xf, yf)
    pgf, pg = gb.predict_proba(Xf)[:, 1], gb.predict_proba(Xs)[:, 1]
    c5, c20 = float(np.quantile(np.abs(pgf - 0.5), 0.8)), float(np.quantile(np.abs(pgf - 0.5), 0.95))
    call = [1 if p > 0.5 else 0 for p in pg]
    cells = {"6 logistic on moves, levels and patterns": _acc_by_time(score, [1 if p > 0.5 else 0 for p in pl]),
             "7 boosted trees on moves, levels and patterns": _acc_by_time(score, call),
             "8 boosted trees, most confident fifth": _acc_by_time(score, [c if abs(p - 0.5) >= c5 else None for c, p in zip(call, pg)]),
             "9 boosted trees, most confident twentieth": _acc_by_time(score, [c if abs(p - 0.5) >= c20 else None for c, p in zip(call, pg)])}
    family = dict({f"T-965 {k}": dict(v) for k, v in prior_cells.items()}, **cells)
    ranked = sorted((v["p_one"], k) for k, v in family.items() if "p_one" in v)
    m, run = len(ranked), 0.0
    for i, (p, k) in enumerate(ranked):
        run = max(run, min(1.0, p * (m - i)))
        family[k]["holm_p_nine"] = run
        if k in cells:
            cells[k]["holm_p"] = run
            cells[k]["passes"] = bool(cells[k]["accuracy"] >= 0.52 and run < 0.05 and min(cells[k]["halves"]) >= 0.51)
    # ---- descriptive tables, not judged
    conf = np.abs(pg - 0.5)
    edges = np.quantile(np.abs(pgf - 0.5), np.linspace(0.1, 0.9, 9))
    dec = np.searchsorted(edges, conf)
    ok = np.array([1.0 if c == r["y"] else 0.0 for c, r in zip(call, score)])
    deciles = [[int(d + 1), round(float(ok[dec == d].mean()), 4), int((dec == d).sum())] for d in range(10) if (dec == d).any()]
    by_t = {}
    for k, r in enumerate(score):
        by_t.setdefault(r["t"], {})[r["coin"]] = (r["y"], r["h"][0], ok[k])
    same, lead = {}, {}
    for a, c in combinations(COINS_964, 2):
        both = [(v[a], v[c]) for v in by_t.values() if a in v and c in v]
        same[f"{a[:-4]}/{c[:-4]}"] = [round(float(np.mean([x[0] == y[0] for x, y in both])), 4), len(both)]
    for a in COINS_964:
        for c in COINS_964:
            if a != c:
                z = [(v[a][1], v[c][0]) for v in by_t.values() if a in v and c in v and v[a][1] != 0]
                lead[f"{a[:-4]} last -> {c[:-4]} next"] = round(float(np.mean([(s > 0) == (y == 1) for s, y in z])), 4)
    single = {c: float(np.mean([v[c][2] for v in by_t.values() if c in v])) for c in COINS_964}
    combos = {}
    for k in (2, 3):
        for grp in combinations(COINS_964, k):
            z = [all(v[c][2] for c in grp) for v in by_t.values() if all(c in v for c in grp)]
            if z:
                combos["+".join(c[:-4] for c in grp)] = [round(float(np.mean(z)), 4), round(float(np.prod([single[c] for c in grp])), 4)]
    names = [f"{c}_r{h}" for c in ("own", "btc") for h in HORIZONS_966]
    names = names[:11] + [f"own_level{h}" for h in LEVELS_966] + names[11:] + ["ups10", "streak", "b1", "b10", "btc10"]
    coef = sorted(zip(names, (float(x) for x in lr.coef_[0])), key=lambda z: -abs(z[1]))
    return {"cells": cells, "family_of_nine": {k: {"accuracy": v.get("accuracy"), "t": v.get("t"), "holm_p_nine": v.get("holm_p_nine")} for k, v in family.items()},
            "fit_rows": len(fit), "score_rows": len(score), "accuracy_by_confidence_decile": deciles,
            "same_direction_share": same, "cross_lead_accuracy": lead, "single_coin_accuracy": {k[:-4]: round(v, 4) for k, v in single.items()},
            "combo_all_right_vs_independent": combos, "logistic_coef_top": [[k, round(v, 4)] for k, v in coef[:12]]}


def b17_updown15_overlay(archive):
    """T-966: the user's eleven horizons of moves and levels over the ten-window patterns, scored once on unread months."""
    need = [f"coinbase-1m-{c}-{m}" for c in COINS_964 for m in FIT_965[0] + SCORE_965[0]]
    miss = _need(archive, need)
    if miss:
        return _out({"missing": miss[:5], "n_missing": len(miss)}, 0, "inconclusive", f"not archived: {len(miss)} one-minute bundles (rule 9)")
    prior = pattern_family(pattern_rows({c: _signs(archive, c, FIT_965[0], FIT_965[1], FIT_965[2]) for c in COINS_964}),
                           pattern_rows({c: _signs(archive, c, SCORE_965[0], SCORE_965[1], SCORE_965[2]) for c in COINS_964}))["cells"]
    fit = overlay_rows(archive, ("2026-05",) + FIT_965[0], FIT_965[1], FIT_965[2])
    score = overlay_rows(archive, SCORE_965[0], SCORE_965[1] + 86400, SCORE_965[2])
    fam = overlay_family(fit, score, prior)
    n = fam["score_rows"]
    if n < 5000:
        return _out(fam, n, "inconclusive", f"{n} scored coin-windows < min_n 5000")
    passed = [k for k, v in fam["cells"].items() if v.get("passes")]
    txt = "; ".join(f"{k} {v['accuracy'] * 100:.2f}% (t {v['t']:.1f}, n {v['n_calls']})" for k, v in fam["cells"].items() if "accuracy" in v)
    return _out(fam, n, "supported" if passed else "not_supported",
                f"fit 2026-06..12, scored once on unread 2026-01-02..05-31 ({n} coin-windows): {txt}. "
                + (f"Passing the 52% bar: {', '.join(passed)}" if passed else "No predictor reaches 52% with both halves at 51%"))


HARNESSES.update({"b17_updown15_overlay": b17_updown15_overlay})
THEORY_MAP.update({"T-966": "b17_updown15_overlay"})


# ------------------------------------------------------------------------ T-969: comebacks inside the window
BASE_969, END_969 = 1767225600, 1797811200                                   # 2026-01-01 .. 2026-12-21 UTC
FIT_969, SCORE_969 = (1767398400, 1782864000), (1782864000, 1797724800)      # 01-03..06-30 and 07-01..12-20
CHECKS_969 = (3, 5, 8, 10, 12)
ALL_MONTHS_969 = tuple(f"2026-{i:02d}" for i in range(1, 13))


def comeback_states(px: dict, op: dict, base: int, lo: int, hi: int) -> dict:
    """Per coin x window x checkpoint arrays. Everything at a checkpoint uses minutes closed by then; `won_up` is the
    only field that looks at the window's end."""
    import pandas as pd
    coins = list(px)
    i0 = (np.arange(lo, hi, 900) - base) // 60
    W, M, C = len(i0), len(CHECKS_969), len(coins)
    d = np.full((C, W, M), np.nan); z = d.copy(); last = d.copy(); lvl = d.copy()
    y = np.zeros((C, W)); streak = np.zeros((C, W))
    for c, coin in enumerate(coins):
        p = px[coin]
        o = np.where(op[coin][i0] == op[coin][i0], op[coin][i0], p[i0 - 1])
        fin = p[i0 + 14]
        y[c] = np.sign(fin - o)
        prev = np.log(p[i0 - 1] / p[i0 - 16])                                # the window that ended as this one opens
        sq = pd.Series(prev ** 2).rolling(96, min_periods=96).mean().to_numpy()
        sig = np.sqrt(sq / 15.0)
        ps = pd.Series(np.sign(prev))
        run = ps.groupby((ps != ps.shift()).cumsum()).cumcount().to_numpy() + 1
        streak[c] = run * np.sign(prev)
        s = pd.Series(p)
        mn, mx = s.rolling(361, min_periods=361).min().to_numpy(), s.rolling(361, min_periods=361).max().to_numpy()
        for k, m in enumerate(CHECKS_969):
            j = i0 + m - 1
            d[c, :, k] = np.log(p[j] / o)
            z[c, :, k] = d[c, :, k] / (sig * math.sqrt(15 - m))
            last[c, :, k] = np.log(p[j] / p[j - 1]) / sig
            lvl[c, :, k] = np.where(mx[j] > mn[j], (p[j] - mn[j]) / np.where(mx[j] > mn[j], mx[j] - mn[j], 1.0), 0.5)
    sd = np.sign(d)
    ups, dns = (sd > 0).sum(axis=0), (sd < 0).sum(axis=0)
    div = np.where(sd > 0, dns, ups) - 0                                     # other coins on the trailing side's direction
    return {"t": np.arange(lo, hi, 900), "d": d, "z": z, "y": y, "streak": streak, "last": last, "lvl": lvl, "div": div, "coins": coins}


def _flat(st: dict, a: dict) -> dict:
    """Kept states as flat arrays, oriented to the trailing side. `a` maps checkpoint index to the fitted slope."""
    C, W, M = st["d"].shape
    sd = np.sign(st["d"])
    az = np.stack([a[k] * np.abs(st["z"][:, :, k]) for k in range(M)], axis=2)
    fair = 1.0 / (1.0 + np.exp(az))                                          # trailing side's fair chance
    ok = (sd != 0) & (st["y"][:, :, None] != 0) & np.isfinite(st["z"]) & np.isfinite(st["lvl"]) & (fair >= 0.05) & (fair <= 0.35)
    ci, wi, ki = np.nonzero(ok)
    lead = sd[ci, wi, ki]
    stk = st["streak"][ci, wi]
    return {"t": st["t"][wi], "c": ci, "w": wi, "k": ki, "fair": fair[ci, wi, ki], "won": (st["y"][ci, wi] == -lead).astype(float),
            "div": st["div"][ci, wi, ki].astype(float), "streak_rev": ((np.abs(stk) >= 3) & (np.sign(stk) == lead)).astype(float),
            "last": -lead * st["last"][ci, wi, ki], "lvl": np.where(lead > 0, st["lvl"][ci, wi, ki], 1 - st["lvl"][ci, wi, ki]),
            "m": np.array(CHECKS_969, dtype=float)[ki], "az": az[ci, wi, ki]}


def _resid_by_time(f: dict, mask) -> dict:
    """Mean of (won - fair) with one observation per window time."""
    import pandas as pd
    if mask.sum() < 30:
        return {"n": int(mask.sum())}
    g = pd.DataFrame({"t": f["t"][mask], "r": (f["won"] - f["fair"])[mask]}).groupby("t")["r"].mean()
    x = g.to_numpy(); n = len(x); h = n // 2
    t = float(x.mean() / (x.std(ddof=1) / math.sqrt(n)))
    return {"n": int(mask.sum()), "n_times": n, "mean": float(x.mean()), "t": t, "p_one": 0.5 * math.erfc(t / math.sqrt(2)),
            "halves": [float(x[:h].mean()), float(x[h:].mean())], "win_rate": float(f["won"][mask].mean()), "fair": float(f["fair"][mask].mean())}


def comeback_family(fit_st: dict, sc_st: dict) -> dict:
    from sklearn.linear_model import LogisticRegression
    a = {}
    for k in range(len(CHECKS_969)):
        zz, yy = fit_st["z"][:, :, k].ravel(), fit_st["y"][:, :, None].repeat(1, axis=2)[:, :, 0].ravel()
        ok = np.isfinite(zz) & (yy != 0)
        a[k] = float(LogisticRegression(fit_intercept=False, C=1e6, max_iter=500).fit(zz[ok].reshape(-1, 1), (yy[ok] > 0).astype(int)).coef_[0][0])
    ff, fs = _flat(fit_st, a), _flat(sc_st, a)

    def X(f):
        return np.column_stack([-f["az"], f["div"], f["streak_rev"], np.clip(f["last"], -6, 6), f["lvl"], f["m"]])
    lr = LogisticRegression(max_iter=2000).fit(X(ff), ff["won"].astype(int))
    upf, ups = lr.predict_proba(X(ff))[:, 1] - ff["fair"], lr.predict_proba(X(fs))[:, 1] - fs["fair"]
    cut = float(np.quantile(upf, 0.8))
    masks = {"1 divergence: 3+ of the other 4 coins on the trailing side": fs["div"] >= 3,
             "2 streak: trailing side is the reversal of a 3+ streak": fs["streak_rev"] > 0,
             "3 fitted: top fifth of fitted uplift": ups >= cut}
    cells = {k: _resid_by_time(fs, m) for k, m in masks.items()}
    ranked = sorted((v["p_one"], k) for k, v in cells.items() if "p_one" in v)
    run = 0.0
    for i, (p, k) in enumerate(ranked):
        run = max(run, min(1.0, p * (len(ranked) - i)))
        cells[k]["holm_p"] = run
        cells[k]["passes"] = bool(cells[k]["mean"] >= 0.03 and run < 0.05 and min(cells[k]["halves"]) > 0)
    # ---- descriptive
    calib = []
    for lo_, hi_ in ((0.05, 0.10), (0.10, 0.20), (0.20, 0.30), (0.30, 0.35)):
        mk = (fs["fair"] >= lo_) & (fs["fair"] < hi_ + (1e-9 if hi_ == 0.35 else 0))
        calib.append([f"{lo_:.2f}-{hi_:.2f}", round(float(fs["fair"][mk].mean()), 4), round(float(fs["won"][mk].mean()), 4), int(mk.sum())])
    # swings: a kept state whose trailing side stands at a fair chance of 0.80 or more at a later checkpoint
    M = len(CHECKS_969)
    sd = np.sign(sc_st["d"])
    later_fair = np.zeros(len(fs["t"]))
    for k2 in range(M):
        zt = -np.sign(sc_st["d"][fs["c"], fs["w"], fs["k"]]) * sc_st["z"][fs["c"], fs["w"], k2]      # z toward the trailing side
        f2 = 1.0 / (1.0 + np.exp(-a[k2] * zt))
        later_fair = np.where((k2 > fs["k"]) & np.isfinite(f2), np.maximum(later_fair, f2), later_fair)
    sw = later_fair >= 0.80
    first = np.ones(len(fs["t"]), dtype=bool)                                # first kept state per coin-window
    key = fs["c"] * 10 ** 7 + fs["w"]
    _, idx = np.unique(key, return_index=True)
    first[:] = False; first[idx] = True
    pol = {"flip at every first such state": first, "flip only on divergence": first & (fs["div"] >= 3), "flip only on streak reversal": first & (fs["streak_rev"] > 0),
           "flip only in the fitted top fifth": first & (ups >= cut)}
    policies = {k: {"n": int(m.sum()), "gain_per_contract_vs_holding_cents": round(200 * float((fs["won"] - fs["fair"])[m].mean()), 3)} for k, m in pol.items() if m.sum()}
    n_win = int((np.isfinite(sc_st["z"][:, :, 0]) & (sc_st["y"] != 0)).sum())
    return {"cells": cells, "slopes": {str(CHECKS_969[k]): round(v, 4) for k, v in a.items()}, "fit_states": int(len(ff["t"])), "score_states": int(len(fs["t"])),
            "calibration_fair_vs_won": calib,
            "coin_windows_scored": n_win, "coin_windows_with_a_side_at_35pct_or_less": int(first.sum()),
            "swing_to_80pct_share_of_states": round(float(sw.mean()), 4), "swing_then_won": round(float(fs["won"][sw].mean()), 4) if sw.any() else None,
            "won_without_swing": round(float(fs["won"][~sw].mean()), 4),
            "policies_at_fair_prices": policies,
            "coef": {k: round(float(v), 4) for k, v in zip(("fair_log_odds", "div", "streak_rev", "last_minute", "range_level", "minute"), lr.coef_[0])}}


def b17_updown15_comebacks(archive):
    """T-969: does the trailing side come back more often than distance and time say, in states named in advance?"""
    need = [f"coinbase-1m-{c}-{m}" for c in COINS_964 for m in ALL_MONTHS_969]
    miss = _need(archive, need)
    if miss:
        return _out({"missing": miss[:5], "n_missing": len(miss)}, 0, "inconclusive", f"not archived: {len(miss)} one-minute bundles (rule 9)")
    n = (END_969 - BASE_969) // 60
    px, op = {}, {}
    for c in COINS_964:
        px[c], op[c] = _minute_closes(archive, c, ALL_MONTHS_969, BASE_969, n)
    fam = comeback_family(comeback_states(px, op, BASE_969, *FIT_969), comeback_states(px, op, BASE_969, *SCORE_969))
    ns = fam["score_states"]
    if ns < 3000:
        return _out(fam, ns, "inconclusive", f"{ns} scored states < min_n 3000")
    passed = [k for k, v in fam["cells"].items() if v.get("passes")]
    txt = "; ".join(f"{k}: won {v['win_rate'] * 100:.1f}% vs fair {v['fair'] * 100:.1f}% ({v['mean'] * 100:+.2f} pt, t {v['t']:.1f}, n {v['n']})" for k, v in fam["cells"].items() if "mean" in v)
    return _out(fam, ns, "supported" if passed else "not_supported",
                f"fit 2026-01-03..06-30, scored once on 2026-07-01..12-20 ({ns} states with a side at 5-35%, fair prices, no spread or fee): {txt}. "
                + (f"Passing: {', '.join(passed)}" if passed else "No named state lifts the trailing side by 3 points"))


HARNESSES.update({"b17_updown15_comebacks": b17_updown15_comebacks})
THEORY_MAP.update({"T-969": "b17_updown15_comebacks"})
