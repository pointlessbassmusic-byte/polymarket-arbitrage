"""
Batch 20, 2026-12-22: T-864, European technology minus utilities around the US FOMC decision day.

A mechanism diagnostic beside T-858 (the US XLK minus XLU leg), never a trade, so no costs. Xetra's closing auction ends
at 17:35 Frankfurt time, hours before the FOMC statement, so the close-to-close return of EXV3.DE minus EXH9.DE on the
US decision date t is earned before the statement and the return on the next Xetra session t+1 holds the response to it.
The registered claim is an excess on day t and none on day t+1; the reverse is recorded as 'statement response'.

Statistic, as registered: the event-minus-other mean of the pair's daily log difference on day t and, separately, on
day t+1, with Welch's t and a block bootstrap, ECB decision days dummied, 2008-01..2026-11, halves split at 2016-12-31
reported, min_n 120 decision days. Three tests are run for each of the two days:
  plain     Welch's two-sample test, event sessions against every other session in the window;
  dummied   one regression on a day-t flag, a day-t+1 flag and an ECB decision-day flag with HC2 errors (for a single
            flag HC2 is exactly Welch's standard error), so 'other' is a session that is none of the three;
  bootstrap the studentized circular block bootstrap (blocks of 10 sessions) of the dummied coefficient.
Pass: on day t all three say the difference is above zero at one-sided 5%, and on day t+1 none of them does.

Timing was checked, not assumed. Yahoo stamps a daily bar at the session's start; the session date is the Europe/Berlin
calendar date of that stamp. The statement's release time was read from the minutes of all 150 scheduled meetings
2008-01..2026-10 on federalreserve.gov on 2026-12-22 ('the statement below to be released at ...'): 14:15 New York
time to 2013-01-30, 14:00 from 2013-03-20, and 12:30 at eight meetings in 2011 and 2012. One of those, 2011-11-02, fell
in the week when Europe had left summer time and the US had not, so the statement came out at 17:30 Frankfurt time,
five minutes before the closing auction ended: that close is not a pre-statement close.

The vendor's adjustment was checked too. Yahoo's adjusted close carries the funds' distributions from 2013-01-15 only
(from then on its dividends match the issuer's tables date for date). The issuer lists 16 earlier ex-dates in the window,
22 payments across the two funds; none is a day t or day t+1 session, which the harness counts on every run. Those 16
sessions stay in the sample as registered, with returns that miss the payment.
"""

from __future__ import annotations

import bisect
import datetime as dt
import math
from zoneinfo import ZoneInfo

import numpy as np

from mandel.experiments.batch6_surf import _out
from mandel.experiments.batch16_discovery import _need

TECH, UTIL = "EXV3.DE", "EXH9.DE"
BUNDLES_864 = (f"daily-history-{TECH}", f"daily-history-{UTIL}", "fomc-meetings", "ecb-decision-days")
LO, HI, SPLIT = "2008-01-01", "2026-11-30", "2016-12-31"
MIN_N, ALPHA = 120, 0.05
BLOCK, DRAWS, SEED = 10, 10_000, 0
BERLIN, NEW_YORK = ZoneInfo("Europe/Berlin"), ZoneInfo("America/New_York")
XETRA_AUCTION_END = (17, 35)                 # the closing auction's call starts at 17:30, the price is set at about 17:35
# Scheduled statements released at 12:30 New York time (the press-conference meetings of 2011 and 2012), from the minutes.
STATEMENTS_1230 = frozenset({"2011-04-27", "2011-06-22", "2011-11-02", "2012-01-25", "2012-04-25", "2012-06-20",
                             "2012-09-13", "2012-12-12"})
LAST_1415 = "2013-01-30"                     # 14:15 up to this meeting, 14:00 from 2013-03-20 on
# Ex-dates of the distributions Yahoo's adjusted close does not carry, from the issuer's own tables (the two funds' product
# pages on ishares.com, read 2026-12-22). From 2013-01-15 on Yahoo's dividends match the issuer's date for date and amount
# for amount; before that it has none. Reported only: the returns are Yahoo's, as registered.
UNADJUSTED_EX_DATES = {
    TECH: ("2008-07-15", "2009-07-15", "2010-07-15", "2011-05-27", "2012-04-16", "2012-10-15"),
    UTIL: ("2008-04-15", "2008-07-15", "2008-10-15", "2009-01-15", "2009-07-15", "2009-10-15", "2010-04-15", "2010-07-15",
           "2010-10-15", "2011-03-24", "2011-05-27", "2011-10-17", "2012-01-16", "2012-04-16", "2012-07-16", "2012-10-15"),
}

CHOICES = [
    "Which p: the registration names Welch's t and a block bootstrap and asks for ECB days dummied. Day t must clear one-sided "
    "5% on all three tests (plain Welch, the dummied regression, the bootstrap); day t+1 counts as significantly positive if any "
    "one of them says so.",
    "Tail: Welch's p is read from Student's t with Welch-Satterthwaite degrees of freedom for day t and from the normal tail for "
    "day t+1, in each case the less favourable of the two.",
    "Significantly positive on day t+1 means one-sided 5%, not two-sided.",
    "Dummied design: one regression with day-t, day-t+1 and ECB flags and HC2 errors, so both differences are measured against "
    "the same sessions. ECB days are every date on which the ECB's own list of monetary policy decisions shows a press release.",
    "Block bootstrap: studentized, circular, blocks of 10 sessions, 10,000 draws, seed 0 (the registration gives no block "
    "length; 10 is what T-341 and T-862 registered).",
    "A decision day with no Xetra session for both funds drops the whole meeting: no day t, no day t+1, and the next session "
    "leaves the sample because its return spans the statement.",
    "A decision day whose statement was not released after Xetra's closing auction (2011-11-02 only) is not a pre-statement "
    "close. The bar must be met both with that meeting dropped and with it kept as registered.",
    "Returns use sessions on which both funds have an adjusted close, each leg over the same two sessions; a session one fund "
    "lacks is not a session. Rows without an adjusted close are not patched from the raw close.",
    "XLK and XLU are not read and no US-side exclusion is applied: the registered data are the two Xetra funds and the meeting "
    "list, and the controls say the European series stands alone.",
    "n is the number of decision days used on day t in the smaller of the two samples.",
    "Day t+1 is the next session on which both funds have a close, also when a Xetra holiday lies between it and day t.",
    "Sessions on which Yahoo shows no volume are kept: the registered data are the adjusted closes, and Yahoo's 2008 bars carry "
    "no volume at all. A price carried forward on day t would move that day's return into day t+1, against the registered pattern.",
]


# ------------------------------------------------------------------------------------------------- timing --

def session_day(t) -> str:
    """Xetra session date of a Yahoo daily bar: the Europe/Berlin calendar date of its stamp (the bar's start). The UTC date
    would be a day early for a stamp at local midnight and would score the next session as the one before."""
    if isinstance(t, str):
        return dt.datetime.fromisoformat(t.replace("Z", "+00:00")).astimezone(BERLIN).date().isoformat()
    return dt.datetime.fromtimestamp(float(t), tz=BERLIN).date().isoformat()


def statement_time(day: str) -> tuple:
    """Release time (hour, minute, New York clock) of the statement of the scheduled meeting that ended on `day`."""
    if day in STATEMENTS_1230:
        return 12, 30
    return (14, 15) if day <= LAST_1415 else (14, 0)


def close_precedes_statement(day: str, release: tuple | None = None) -> bool:
    """True when Xetra's closing auction on `day` is over before the FOMC statement is released."""
    y, m, d = (int(x) for x in day.split("-"))
    hh, mm = release if release is not None else statement_time(day)
    close = dt.datetime(y, m, d, *XETRA_AUCTION_END, tzinfo=BERLIN)
    return close < dt.datetime(y, m, d, hh, mm, tzinfo=NEW_YORK)


# ------------------------------------------------------------------------------------------------ returns --

def adj_closes(rows) -> dict:
    """{session day: adjusted close} from daily-history rows. A row without a positive adjusted close is left out."""
    out = {}
    for r in rows:
        v = r.get("value") or {}
        a = v.get("adjclose")
        t = v.get("t") if v.get("t") is not None else r.get("observed_at")
        if t is None or a is None or not float(a) > 0:
            continue
        out[session_day(t)] = float(a)
    return out


def data_notes(rows, lo: str = LO, hi: str = HI) -> dict:
    """What the vendor's rows can and cannot carry, read from the rows themselves: the first session on which the ratio of
    adjusted to raw close moves (the first distribution the adjustment knows) and the sessions with no volume."""
    bars = {}
    for r in rows:
        v = r.get("value") or {}
        t = v.get("t") if v.get("t") is not None else r.get("observed_at")
        if t is not None and v.get("adjclose") and v.get("close"):
            bars[session_day(t)] = (float(v["adjclose"]) / float(v["close"]), v.get("volume"))
    days = sorted(bars)
    first = next((days[i] for i in range(1, len(days)) if abs(bars[days[i]][0] / bars[days[i - 1]][0] - 1.0) > 1e-4), None)
    inside = [d for d in days if lo <= d <= hi]
    return {"sessions": len(inside), "sessions_without_volume": sum(1 for d in inside if not bars[d][1]),
            "first_distribution_in_adjusted_close": first}


def pair_log_diff(tech: dict, util: dict, lo: str = LO, hi: str = HI) -> tuple:
    """(days, previous-close days, y): on each session both funds have, y = log(T_i / T_i-1) - log(U_i / U_i-1), both legs over
    the same two sessions. The first common session has no return; only sessions inside [lo, hi] are returned."""
    common = sorted(set(tech) & set(util))
    days, prev, y = [], [], []
    for i in range(1, len(common)):
        d, p = common[i], common[i - 1]
        if lo <= d <= hi:
            days.append(d)
            prev.append(p)
            y.append(math.log(tech[d] / tech[p]) - math.log(util[d] / util[p]))
    return days, prev, np.array(y, dtype=float)


def event_design(days: list, prev: list, fomc_days, ecb_days, guard: bool = True, lo: str = LO, hi: str = HI) -> dict:
    """Flags for the sessions in `days`. Day t is a scheduled decision date that is a session; day t+1 is the next session.
    A meeting is dropped whole when its decision date is not a session, or (with `guard`) when the statement did not come
    after the closing auction; the sessions whose returns then hold the statement leave the sample."""
    n = len(days)
    pos = {d: i for i, d in enumerate(days)}
    d_t, d_t1, keep = np.zeros(n, bool), np.zeros(n, bool), np.ones(n, bool)
    used, no_session, no_prior, at_close, outside, no_next = [], [], [], [], [], []
    for d in sorted(set(fomc_days)):
        if not lo <= d <= hi:
            continue
        i = pos.get(d)
        if i is None:
            j = bisect.bisect_right(days, d)                       # the first session after the decision date
            if j >= n or (j == 0 and prev[0] > d):                 # after the pair's last session, or before its first close
                outside.append(d)
                continue
            (no_prior if prev[j] == d else no_session).append(d)   # the pair's very first close has no return before it
            keep[j] = False                                        # that session's return holds the statement
            continue
        if guard and not close_precedes_statement(d):
            at_close.append(d)
            keep[i] = False
            if i + 1 < n:
                keep[i + 1] = False
            continue
        d_t[i] = True
        used.append(d)
        if i + 1 < n:
            d_t1[i + 1] = True
        else:
            no_next.append(d)
    ecb = np.array([d in ecb_days for d in days], dtype=bool)
    return {"days": [d for d, k in zip(days, keep) if k], "keep": keep, "d_t": d_t[keep], "d_t1": d_t1[keep], "ecb": ecb[keep],
            "used": used, "no_session": no_session, "no_prior_close": no_prior, "statement_at_close": at_close,
            "outside_history": outside, "no_next_session": no_next}


# ---------------------------------------------------------------------------------------------- statistics --

def _betacf(a: float, b: float, x: float) -> float:
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 100_000):
        m2 = 2 * m
        for aa in (m * (b - m) * x / ((qam + m2) * (a + m2)), -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))):
            d = 1.0 + aa * d
            d = 1.0 / (d if abs(d) > tiny else tiny)
            c = 1.0 + aa / c
            c = c if abs(c) > tiny else tiny
            h *= d * c
        if abs(d * c - 1.0) < 1e-15:
            break
    return h


def betainc(a: float, b: float, x: float) -> float:
    """Regularized incomplete beta I_x(a, b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    lbt = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x)
    if x < (a + 1.0) / (a + b + 2.0):
        return math.exp(lbt) * _betacf(a, b, x) / a
    return 1.0 - math.exp(lbt) * _betacf(b, a, 1.0 - x) / b


def t_sf(t: float, df: float) -> float:
    """P(T >= t) for Student's t with `df` degrees of freedom."""
    if not (math.isfinite(t) and math.isfinite(df) and df > 0):
        return float("nan")
    half = 0.5 * betainc(df / 2.0, 0.5, df / (df + t * t))
    return half if t >= 0 else 1.0 - half


def norm_sf(t: float) -> float:
    return 0.5 * math.erfc(t / math.sqrt(2.0)) if math.isfinite(t) else float("nan")


def welch(a: np.ndarray, b: np.ndarray) -> dict:
    """Welch's test of mean(a) > mean(b): difference in bp, t, Welch-Satterthwaite df and one-sided p on both tails."""
    na, nb = len(a), len(b)
    if na < 2 or nb < 2:
        return {"n_event": na, "n_other": nb, "diff_bp": float("nan"), "t": float("nan"), "df": float("nan"),
                "p_t": float("nan"), "p_normal": float("nan")}
    va, vb = float(a.var(ddof=1)) / na, float(b.var(ddof=1)) / nb
    diff = float(a.mean() - b.mean())
    se = math.sqrt(va + vb)
    t = diff / se if se > 0 else float("nan")
    den = va ** 2 / (na - 1) + vb ** 2 / (nb - 1)
    df = (va + vb) ** 2 / den if den > 0 else float("nan")
    return {"n_event": na, "n_other": nb, "diff_bp": diff * 1e4, "se_bp": se * 1e4, "t": t, "df": df,
            "p_t": t_sf(t, df), "p_normal": norm_sf(t)}


def ols_hc2(y: np.ndarray, X: np.ndarray) -> tuple:
    """OLS of y on an intercept and the columns of X: (coefficients, HC2 standard errors). With one 0/1 column the slope's
    HC2 error is exactly Welch's sqrt(s1^2/n1 + s0^2/n0)."""
    Z = np.column_stack([np.ones(len(y)), X])
    inv = np.linalg.pinv(Z.T @ Z)
    b = inv @ (Z.T @ y)
    e = y - Z @ b
    h = np.einsum("ij,jk,ik->i", Z, inv, Z)
    w = e ** 2 / np.clip(1.0 - h, 1e-12, None)
    v = inv @ ((Z * w[:, None]).T @ Z) @ inv
    return b, np.sqrt(np.clip(np.diag(v), 0.0, None))


def block_boot_p(y: np.ndarray, X: np.ndarray, block: int = BLOCK, draws: int = DRAWS, seed: int = SEED) -> list:
    """One-sided p of each column's coefficient being above zero, by the studentized circular block bootstrap of the flagged
    daily series: sessions are redrawn in runs of `block` together with their flags, and each draw's (b* - b) / se* is set
    against the sample's b / se."""
    n, k = len(y), X.shape[1]
    if n < 2 * block:
        return [float("nan")] * k
    b, se = ols_hc2(y, X)
    t_obs = np.array([b[j + 1] / se[j + 1] if se[j + 1] > 0 else np.nan for j in range(k)])
    rng = np.random.default_rng(seed)
    nb, step = math.ceil(n / block), np.arange(block)
    ge, valid = np.zeros(k), np.zeros(k)
    for _ in range(draws):
        idx = ((rng.integers(0, n, nb)[:, None] + step[None, :]) % n).ravel()[:n]
        xb = X[idx]
        bb, ss = ols_hc2(y[idx], xb)
        for j in range(k):
            if xb[:, j].sum() >= 3 and ss[j + 1] > 0:
                valid[j] += 1
                ge[j] += (bb[j + 1] - b[j + 1]) / ss[j + 1] >= t_obs[j]
    return [float((ge[j] + 1) / (valid[j] + 1)) if np.isfinite(t_obs[j]) and valid[j] > 0 else float("nan") for j in range(k)]


def analyse(y: np.ndarray, d_t: np.ndarray, d_t1: np.ndarray, ecb: np.ndarray, draws: int = DRAWS, seed: int = SEED) -> dict:
    """The three tests for day t and for day t+1 on one set of sessions. `draws` 0 skips the bootstrap (the halves)."""
    X = np.column_stack([d_t, d_t1, ecb]).astype(float)
    base = ~(d_t | d_t1 | ecb)
    b, se = ols_hc2(y, X)
    boot = block_boot_p(y, X, draws=draws, seed=seed) if draws else [None, None, None]
    out = {"sessions": int(len(y)), "other_sessions": int(base.sum()), "other_mean_bp": float(y[base].mean() * 1e4) if base.any() else None,
           "ecb_days": int(ecb.sum()), "ecb_coef_bp": float(b[3] * 1e4), "day_t1_on_ecb_days": int((d_t1 & ecb).sum()),
           "day_t_on_ecb_days": int((d_t & ecb).sum())}
    for j, (name, flag) in enumerate((("day_t", d_t), ("day_t1", d_t1))):
        t = float(b[j + 1] / se[j + 1]) if se[j + 1] > 0 else float("nan")
        df = welch(y[flag], y[base])["df"]
        out[name] = {"n": int(flag.sum()), "event_mean_bp": float(y[flag].mean() * 1e4) if flag.any() else None,
                     "plain": welch(y[flag], y[~flag]),
                     "dummied": {"diff_bp": float(b[j + 1] * 1e4), "se_bp": float(se[j + 1] * 1e4), "t": t, "df": df,
                                 "p_t": t_sf(t, df), "p_normal": norm_sf(t)},
                     "boot_p": boot[j]}
    return out


def _ps(leg: dict, tail: str) -> list:
    return [leg["plain"][tail], leg["dummied"][tail]] + ([leg["boot_p"]] if leg.get("boot_p") is not None else [])


def all_positive(leg: dict, alpha: float = ALPHA) -> bool:
    """Every test puts the difference above zero at one-sided `alpha` (Student tail): what day t needs."""
    ps = _ps(leg, "p_t")
    return leg["plain"]["diff_bp"] > 0 and leg["dummied"]["diff_bp"] > 0 and all(p is not None and p == p and p < alpha for p in ps)


def any_positive(leg: dict, alpha: float = ALPHA) -> bool:
    """Some test puts the difference above zero at one-sided `alpha` (normal tail): what day t+1 must not show."""
    hit = [leg["plain"]["diff_bp"] > 0 and leg["plain"]["p_normal"] < alpha, leg["dummied"]["diff_bp"] > 0 and leg["dummied"]["p_normal"] < alpha]
    if leg.get("boot_p") is not None:
        hit.append(leg["dummied"]["diff_bp"] > 0 and leg["boot_p"] < alpha)
    return any(hit)


def decide(samples: dict, min_n: int = MIN_N, alpha: float = ALPHA) -> tuple:
    """(verdict, n, pattern). Every sample must pass; n is the smallest day-t count."""
    n = min(s["full"]["day_t"]["n"] for s in samples.values())
    if n < min_n:
        return "inconclusive", n, "too few decision days"
    front = [all_positive(s["full"]["day_t"], alpha) for s in samples.values()]
    front_any = [any_positive(s["full"]["day_t"], alpha) for s in samples.values()]
    back = [all_positive(s["full"]["day_t1"], alpha) for s in samples.values()]
    back_any = [any_positive(s["full"]["day_t1"], alpha) for s in samples.values()]
    if all(front) and not any(back_any):
        return "supported", n, "pre-statement"
    if all(back) and not any(front_any):
        return "not_supported", n, "statement response"
    if any(front_any) and any(back_any):
        return "not_supported", n, "both days show an excess on some test"
    if any(front_any):
        return "not_supported", n, "a day-t excess that not every test confirms"
    if any(back_any):
        return "not_supported", n, "a day-t+1 excess that not every test confirms"
    return "not_supported", n, "no excess on either day"


def europe_fomc_family(tech_rows, util_rows, fomc_days, ecb_days, draws: int = DRAWS, seed: int = SEED) -> dict:
    """Everything T-864 reports, from rows: both samples (pre-statement closes only; every scheduled day as registered),
    each with the full window and the two halves."""
    tech_rows, util_rows = list(tech_rows), list(util_rows)
    tech, util = adj_closes(tech_rows), adj_closes(util_rows)
    days, prev, y = pair_log_diff(tech, util)
    have = set(days)
    unadjusted = {d for ds in UNADJUSTED_EX_DATES.values() for d in ds}
    gaps = [(dt.date.fromisoformat(d) - dt.date.fromisoformat(p)).days for d, p in zip(days, prev)]
    out = {"pair": f"{TECH} minus {UTIL}", "window": [LO, HI], "sessions_with_a_return": len(days),
           "first_session": days[0] if days else None, "last_session": days[-1] if days else None,
           "sessions_only_one_fund_has": {TECH: sum(1 for d in tech if LO <= d <= HI and d not in util),
                                          UTIL: sum(1 for d in util if LO <= d <= HI and d not in tech)},
           "longest_gap_between_closes_days": max(gaps) if gaps else None,
           "yahoo": {TECH: data_notes(tech_rows), UTIL: data_notes(util_rows)},
           "unadjusted_ex_dates": {"distinct": len(unadjusted), "sessions_in_sample": len(unadjusted & have)},
           "ecb_days_in_window": sum(1 for d in ecb_days if LO <= d <= HI),
           "ecb_days_without_a_session": sorted(d for d in ecb_days if LO <= d <= HI and d not in have), "samples": {}}
    for name, guard in (("pre_statement_closes", True), ("all_scheduled_days", False)):
        ev = event_design(days, prev, fomc_days, ecb_days, guard=guard)
        yk = y[ev["keep"]]
        early = np.array([d <= SPLIT for d in ev["days"]], dtype=bool)
        t1_days = {d for d, f in zip(ev["days"], ev["d_t1"]) if f}
        cell = {"meetings_used": len(ev["used"]), "first_meeting": ev["used"][0] if ev["used"] else None,
                "last_meeting": ev["used"][-1] if ev["used"] else None, "dropped_no_xetra_session": ev["no_session"],
                "dropped_no_prior_close": ev["no_prior_close"], "dropped_statement_at_close": ev["statement_at_close"],
                "outside_pair_history": ev["outside_history"], "no_next_session": ev["no_next_session"],
                "sessions_removed": int((~ev["keep"]).sum()),
                "unadjusted_ex_dates_on_day_t": sorted(unadjusted & set(ev["used"])),
                "unadjusted_ex_dates_on_day_t1": sorted(unadjusted & t1_days),
                "full": analyse(yk, ev["d_t"], ev["d_t1"], ev["ecb"], draws=draws, seed=seed), "halves": {}}
        for label, m in ((f"to {SPLIT}", early), (f"after {SPLIT}", ~early)):
            if m.sum() > 10 and ev["d_t"][m].sum() > 1 and ev["d_t1"][m].sum() > 1:
                cell["halves"][label] = analyse(yk[m], ev["d_t"][m], ev["d_t1"][m], ev["ecb"][m], draws=0)
        out["samples"][name] = cell
    return out


def _fmt(leg: dict) -> str:
    b = "" if leg.get("boot_p") is None else f", block bootstrap p {leg['boot_p']:.3f}"
    return (f"{leg['dummied']['diff_bp']:+.1f} bp with ECB days dummied (t {leg['dummied']['t']:.2f}, one-sided p {leg['dummied']['p_t']:.3f}), "
            f"{leg['plain']['diff_bp']:+.1f} bp plain Welch (t {leg['plain']['t']:.2f}, p {leg['plain']['p_t']:.3f}){b}")


def b20_europe_tech_utils_fomc(archive):
    """T-864: EXV3.DE minus EXH9.DE earns more on the US decision day (a Xetra close before the statement) and not on t+1."""
    miss = _need(archive, BUNDLES_864)
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    fomc = {str(v["decision_day"])[:10] for v in (r.get("value") or {} for r in archive.load("fomc-meetings"))
            if v.get("decision_day") and v.get("scheduled") is not False and not v.get("future")}
    ecb = {str(v["decision_day"])[:10] for v in (r.get("value") or {} for r in archive.load("ecb-decision-days")) if v.get("decision_day")}
    fam = europe_fomc_family(list(archive.load(BUNDLES_864[0])), list(archive.load(BUNDLES_864[1])), fomc, ecb)
    fam["choices"] = CHOICES
    fam["not_done"] = ("no costs and no trade (a diagnostic); XLK and XLU not read; no beta adjustment and no placebo days (none registered); "
                       "no weekday control (none registered; most decision days are Wednesdays and the baseline is every weekday); "
                       "unscheduled meetings are not events and their sessions stay in the baseline; no check of the funds' closes against another vendor; the 2008 to 2012 "
                       "distributions that the adjusted close does not carry were not added back")
    verdict, n, pattern = decide(fam["samples"])
    fam["pattern"] = pattern
    main, lit = fam["samples"]["pre_statement_closes"], fam["samples"]["all_scheduled_days"]
    if verdict == "inconclusive":
        return _out(fam, n, verdict, f"{n} decision days with a pre-statement Xetra close of both funds, fewer than min_n {MIN_N}. No verdict")
    f, h = main["full"], main["halves"]
    half = "; ".join(f"{k}: day t {v['day_t']['dummied']['diff_bp']:+.1f} bp (t {v['day_t']['dummied']['t']:.2f}, n {v['day_t']['n']}), "
                     f"day t+1 {v['day_t1']['dummied']['diff_bp']:+.1f} bp (t {v['day_t1']['dummied']['t']:.2f})" for k, v in h.items())
    tail = {"pre-statement": "Day t clears one-sided 5% on every test and day t+1 on none: the excess is earned before the statement",
            "statement response": "Recorded as 'statement response': day t+1 clears one-sided 5% on every test and day t on none"}.get(
        pattern, f"The registered pattern is not there: {pattern}")
    firsts = sorted(v["first_distribution_in_adjusted_close"] for v in fam["yahoo"].values() if v["first_distribution_in_adjusted_close"])
    hit = sorted(set(lit["unadjusted_ex_dates_on_day_t"]) | set(lit["unadjusted_ex_dates_on_day_t1"]))
    adj = (f"Yahoo's adjusted close carries no distribution before {firsts[0]}, so earlier returns are price returns; the issuer lists "
           f"{fam['unadjusted_ex_dates']['distinct']} ex-dates before then and {len(hit)} of them fall on a day t or day t+1 session. "
           if firsts and firsts[0] > LO else "")
    reason = (f"{TECH} minus {UTIL}, adjusted close to close, {main['meetings_used']} scheduled FOMC decision days {main['first_meeting']} to "
              f"{main['last_meeting']} against {f['other_sessions']} Xetra sessions that are neither day t, day t+1 nor one of {f['ecb_days']} "
              f"ECB decision days ({len(main['dropped_no_xetra_session'])} meetings dropped because the funds had no Xetra session that day, "
              f"{len(main['dropped_statement_at_close'])} because the statement came out during the closing auction). "
              f"Day t: {_fmt(f['day_t'])}. Day t+1 (n {f['day_t1']['n']}, {f['day_t1_on_ecb_days']} of them ECB days): {_fmt(f['day_t1'])}. "
              f"Halves: {half}. With the dropped auction-time meeting kept, day t is {lit['full']['day_t']['dummied']['diff_bp']:+.1f} bp "
              f"(t {lit['full']['day_t']['dummied']['t']:.2f}) and day t+1 {lit['full']['day_t1']['dummied']['diff_bp']:+.1f} bp "
              f"(t {lit['full']['day_t1']['dummied']['t']:.2f}). {tail}. Bar: day t above zero at one-sided p < 0.05 and day t+1 not "
              f"significantly positive, min_n {MIN_N}. {adj}No costs: a diagnostic beside T-858, not a trade. Not done: {fam['not_done']}")
    return _out(fam, n, verdict, reason)


HARNESSES = {"b20_europe_tech_utils_fomc": b20_europe_tech_utils_fomc}
THEORY_MAP = {"T-864": "b20_europe_tech_utils_fomc"}
BUNDLES = {"b20_europe_tech_utils_fomc": list(BUNDLES_864)}
