"""
Batch 27, 2026-12-23: three pre-registered tests of the 2026-12-23 discovery sweep, run as written.

  * T-986  Weak-close days at 15:50: is the night better after heavy selling in SPY's last hour (14:50 to 15:49)?
  * T-988  The weak-close trade read and entered at 15:30: is it better when volume to 15:30 is above 1.2 times normal?
  * T-865  Technology less utilities on the last day of scheduled FOMC meetings, 1980 to 1993.

T-986 and T-988 use years the weak-close family has read before, so a pass earns a forward shadow and nothing more.
"""

from __future__ import annotations

import datetime as dt
import math
from statistics import NormalDist

import numpy as np

from mandel.experiments.batch6_surf import _out
from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch18_weakclose import FUNDS, IBS_IN, IBS_OUT, MAX_HOLD, _by_date, _welch
from mandel.experiments.batch18_weakclose import load_fund as load_18
from mandel.experiments.batch20_letf_dose import clustered_slope
from mandel.validation.backtest_eval import deflated_sharpe_ratio

TEN, ONE = "alpaca-10m-sessions-spy-qqq-iwm-2026-12-22", "alpaca-1m-sessions-spy-2026-12-22"
FRENCH, FED = "french-tech-utilities-daily-1979-1994", "fomc-scheduled-meetings-1980-1993"
DAILY = [f"daily-history-{s}" for s in FUNDS]
FAMILY = 1211                       # daytrader's weak-close trial count at its program 31
AS_OF = "2026-12-21T15:00:00+00:00"   # the daily files were stored that morning: their 2026-12-21 bar is a partial session and is dropped
CDF = NormalDist().cdf


def intraday(rows: list, daily: dict) -> dict:
    """{fund: {day: 39 bars [open, high, low, close, volume]}}: full sessions whose last price agrees with the daily close."""
    out = {s: {} for s in FUNDS}
    pos = {s: {d: i for i, d in enumerate(daily[s]["day"])} for s in FUNDS}
    for r in rows:
        v = r["value"]
        i = pos[v["sym"]].get(v["day"])
        if i is not None and len(v["bars"]) == 39 and abs(v["bars"][-1][3] / daily[v["sym"]]["close"][i] - 1) < 0.01:
            out[v["sym"]][v["day"]] = v["bars"]
    return out


def read_at(bars: list, k: int) -> tuple:
    """(price, range position) at the open of ten-minute bar k, from the bars before it and that open."""
    p = bars[k][0]
    hi, lo = max([p] + [b[1] for b in bars[:k]]), min([p] + [b[2] for b in bars[:k]])
    return p, (p - lo) / (hi - lo) if hi > lo else 0.5


def _third_friday(day: str) -> bool:
    d = dt.date.fromisoformat(day)
    return d.weekday() == 4 and 15 <= d.day <= 21


def _russell_day(day: str) -> bool:
    """Russell reconstitution: the fourth Friday of June (the last one before the 28th to 30th in most years) and, from 2026, the second Friday of November."""
    d = dt.date.fromisoformat(day)
    return d.weekday() == 4 and ((d.month == 6 and d.day >= 22) or (d.year >= 2026 and d.month == 11 and 8 <= d.day <= 14))


# ---------------------------------------------------------------------------------------------------- T-988
def trades_1530(b: dict, bars: dict, sym: str, k: int = 36) -> list:
    """The base rule read and entered at the open of the 15:30 bar. Volume is that of the bars before 15:30 over its mean in the 20 full sessions before."""
    full = [d for d in b["day"] if d in bars]
    vol = {d: sum(x[4] for x in bars[d][:k]) for d in full}
    rank, out, i, n = {d: j for j, d in enumerate(full)}, [], 1, len(b["day"])
    while i < n - 1:
        d = b["day"][i]
        p, ibs = read_at(bars[d], k) if d in bars else (0, 1)
        if ibs >= IBS_IN:
            i += 1
            continue
        j = i + 1
        while j < n and b["ibs"][j] <= IBS_OUT and j - i < MAX_HOLD:
            j += 1
        if j >= n:
            break
        gross = b["adj"][j] / (p * b["adj"][i] / b["close"][i]) - 1
        if rank[d] >= 20 and not _third_friday(d) and not _russell_day(d):
            prev = [vol[x] for x in full[rank[d] - 20:rank[d]]]
            day_ret = p * b["adj"][i] / b["close"][i] / b["adj"][i - 1] - 1
            out.append({"sym": sym, "day": d, "gross": float(gross), "ratio": vol[d] / float(np.mean(prev)), "abs_ret": abs(float(day_ret)), "vol20": float(b["vol20"][i - 1])})
        i = j
    return out


def _slope(rows: list, y: str, x: str, controls: list, cost: float) -> dict:
    Z = np.column_stack([np.ones(len(rows))] + [[r[c] for r in rows] for c in controls] + [[float(r["sym"] == s) for r in rows] for s in FUNDS[1:]])
    r = clustered_slope([1e4 * (r[y] - cost / 1e4) for r in rows], [float(r[x]) for r in rows], Z, [r["day"] for r in rows])
    return {k: r[k] for k in ("n", "n_dates", "slope", "se", "t")}


def volume_family(rows: list) -> dict:
    rows = [dict(r, high=r["ratio"] > 1.2) for r in rows if r["day"] >= "2016-01-01"]
    s = lambda v: _slope(v, "gross", "high", ["abs_ret", "vol20"], 2.0)
    hi = _by_date([(r["day"], r["gross"] - 4e-4) for r in rows if r["high"]])[1]
    lo = _by_date([(r["day"], r["gross"] - 4e-4) for r in rows if not r["high"]])[1]
    out = {"entries": len(rows), "high_entries": sum(r["high"] for r in rows), "slope": s(rows), "2016_2020": s([r for r in rows if r["day"] < "2021"]), "2021_2026": s([r for r in rows if r["day"] >= "2021"]),
           "high_net_4bp": {"dates": len(hi), "mean_bp": float(1e4 * hi.mean()), "t": float(hi.mean() / hi.std(ddof=1) * math.sqrt(len(hi)))},
           "other_net_4bp": {"dates": len(lo), "mean_bp": float(1e4 * lo.mean())}, "raw_gap": _welch(hi, lo)}
    out["dsr_high"] = float(deflated_sharpe_ratio(hi, FAMILY + 1))
    out["passed"] = bool(out["slope"]["slope"] > 0 and out["slope"]["t"] >= 2 and out["2016_2020"]["slope"] > 0 and out["2021_2026"]["slope"] > 0 and out["high_net_4bp"]["mean_bp"] > 0 and out["high_net_4bp"]["t"] >= 2)
    return out


def b27_weak_close_volume(archive):
    miss = _need(archive, [TEN, *DAILY])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    daily = {s: load_18(archive, s, AS_OF) for s in FUNDS}
    bars = intraday(archive.load(TEN), daily)
    f = volume_family([t for s in FUNDS for t in trades_1530(daily[s], bars[s], s)])
    a, h = f["slope"], f["high_net_4bp"]
    return _out(f, f["entries"], "inconclusive" if f["entries"] < 600 else "supported" if f["passed"] else "not_supported",
                f"{f['entries']} entries at 15:30 on {a['n_dates']} dates since 2016, {f['high_entries']} with volume above 1.2 times normal. High volume adds {a['slope']:+.1f} bp a trade with the controls (t {a['t']:.2f}; 2016-2020 {f['2016_2020']['slope']:+.1f}, "
                f"2021-2026 {f['2021_2026']['slope']:+.1f}). At 4 bp, high volume nets {h['mean_bp']:+.1f} bp a date (t {h['t']:.2f}), the rest {f['other_net_4bp']['mean_bp']:+.1f}. Smallest detectable gap about {2.5 * a['se']:.0f} bp, so a miss does not rule out 10 bp. "
                f"DSR of the high group {f['dsr_high']:.2f}. Early closes, third Fridays and Russell days left out")


# ---------------------------------------------------------------------------------------------------- T-986
def signed_share(rows: list, start: int, stop: int) -> dict:
    """{day: signed volume share} of SPY minutes start..stop-1 from 09:30. Each minute's volume is signed by its return over the minute sd of the 20 sessions before."""
    rows = sorted((r["value"] for r in rows), key=lambda v: v["day"])
    rets = []
    for v in rows:
        c = np.array([m[1] for m in v["bars"]], dtype=float)
        rets.append(np.concatenate([[math.log(c[0] / v["bars"][0][0])], np.diff(np.log(c))]))
    out = {}
    for i in range(20, len(rows)):
        sd = float(np.concatenate(rets[i - 20:i]).std(ddof=1))
        vol = np.array([m[2] for m in rows[i]["bars"][start:stop]], dtype=float)
        sign = np.array([2 * CDF(x / sd) - 1 for x in rets[i][start:stop]])
        if vol.sum() > 0:
            out[rows[i]["day"]] = float((vol * sign).sum() / vol.sum())
    return out


def lowest_third(share: dict) -> dict:
    """{day: True when the share is in the lowest third of the 252 sessions before it}."""
    days = sorted(share)
    v = np.array([share[d] for d in days])
    return {days[i]: bool(v[i] <= np.quantile(v[i - 252:i], 1 / 3)) for i in range(252, len(days))}


def night_rows(b: dict, bars: dict, sym: str, k: int = 38) -> list:
    out = []
    for i in range(1, len(b["day"]) - 1):
        d = b["day"][i]
        if d not in bars:
            continue
        p, ibs = read_at(bars[d], k)
        if ibs < IBS_IN:
            f = b["adj"][i] / b["close"][i]
            out.append({"sym": sym, "day": d, "gross": float(b["adj_open"][i + 1] / (p * f) - 1), "ibs": ibs, "hour_ret": p / bars[d][k - 6][0] - 1, "day_ret": float(p * f / b["adj"][i - 1] - 1)})
    return out


def signed_family(nights: list, share: dict, cost: float = 2.0) -> dict:
    low = lowest_third(share)
    rows = [dict(r, share=share[r["day"]], low=low[r["day"]]) for r in nights if r["day"] in low and r["day"] >= "2016-01-01"]

    def gap(v):
        a, b = (_by_date([(r["day"], r["gross"] - cost / 1e4) for r in v if r["low"] is z])[1] for z in (True, False))
        w = _welch(a, b)
        return {**w, "diff_bp": 1e4 * w["diff"], "low_bp": float(1e4 * a.mean()), "rest_bp": float(1e4 * b.mean())} if "diff" in w else w
    slope = _slope(rows, "gross", "share", ["hour_ret", "day_ret", "ibs"], cost)
    out = {"entries": len(rows), "dates": len({r["day"] for r in rows}), "gap": gap(rows), "gap_2021_2026": gap([r for r in rows if r["day"] >= "2021"]), "slope": slope}
    g, late = out["gap"], out["gap_2021_2026"]
    out["passed"] = bool(g.get("diff_bp", -1) >= 10 and g["t"] >= 2 and late.get("diff_bp", -1) > 0 and slope["t"] is not None and slope["t"] <= -1.65)
    return out


def b27_weak_close_signed_volume(archive):
    miss = _need(archive, [TEN, ONE, *DAILY])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    daily = {s: load_18(archive, s, AS_OF) for s in FUNDS}
    bars = intraday(archive.load(TEN), daily)
    nights = [r for s in FUNDS for r in night_rows(daily[s], bars[s], s)]
    spy = [r for r in archive.load(ONE)]
    f = signed_family(nights, signed_share(spy, 320, 380))
    f["placebo_13_15"] = {k: v for k, v in signed_family(nights, signed_share(spy, 225, 285)).items() if k != "passed"}
    g, late, s, p = f["gap"], f["gap_2021_2026"], f["slope"], f["placebo_13_15"]["gap"]
    return _out(f, f["entries"], "inconclusive" if f["entries"] < 600 else "supported" if f["passed"] else "not_supported",
                f"{f['entries']} weak-close entries at 15:50 on {f['dates']} dates. After heavy last-hour selling the night nets {g['low_bp']:+.1f} bp against {g['rest_bp']:+.1f} otherwise, a gap of {g['diff_bp']:+.1f} bp (t {g['t']:.2f}); "
                f"2021-2026 {late['diff_bp']:+.1f} bp (t {late['t']:.2f}). Slope on signed volume with controls t {s['t']:.2f} (needs -1.65). Placebo hour 13:15: {p['diff_bp']:+.1f} bp (t {p['t']:.2f}). "
                f"The entry is the open of the 15:50 bar, not the ask; the first year only sets the tercile. VIX split not run")


# ---------------------------------------------------------------------------------------------------- T-865
def event_gap(ret: dict, events: set) -> dict:
    a, b = np.array([v for d, v in ret.items() if d in events]), np.array([v for d, v in ret.items() if d not in events])
    w = _welch(a, b)
    return {"events": len(a), "event_bp": float(1e4 * a.mean()), "other_bp": float(1e4 * b.mean()), "diff_bp": 1e4 * w["diff"], "t": w["t"], "p_one": 1 - CDF(w["t"])}


def block_p(ret: dict, events: set, draws: int = 5000, block: int = 10, seed: int = 865) -> float:
    """One-sided p of the gap: the dated returns are resampled in circular blocks, centred, against the fixed event positions."""
    days = sorted(ret)
    v = np.array([ret[d] for d in days])
    e = np.array([d in events for d in days])
    real, rng, n, hits = v[e].mean() - v[~e].mean(), np.random.default_rng(seed), len(v), 0
    for _ in range(draws):
        i = (rng.integers(0, n, n // block + 1)[:, None] + np.arange(block)).ravel()[:n] % n
        hits += v[i][e].mean() - v[i][~e].mean() >= real
    return (hits + 1) / (draws + 1)


def b27_tech_utilities_fomc_1980(archive):
    miss = _need(archive, [FRENCH, FED])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    ev = {r["value"]["day"] for r in archive.load(FED)}
    v = [r["value"] for r in archive.load(FRENCH) if "1980-01-01" <= r["value"]["day"] <= "1993-12-31"]
    ret, ten = {x["day"]: (x["BusEq"] - x["Utils12"]) / 100 for x in v}, {x["day"]: (x["HiTec"] - x["Utils10"]) / 100 for x in v}
    off = sorted(ev - set(ret))
    r = {"all": event_gap(ret, ev), "block_p": block_p(ret, ev), "1980_1986": event_gap({d: x for d, x in ret.items() if d < "1987"}, ev), "1987_1993": event_gap({d: x for d, x in ret.items() if d >= "1987"}, ev),
         "without_october_1987": event_gap({d: x for d, x in ret.items() if d[:7] != "1987-10"}, ev), "ten_industries": event_gap(ten, ev), "events_without_a_session": off}
    a, x = r["all"], r["without_october_1987"]
    ok = a["diff_bp"] > 0 and max(a["p_one"], r["block_p"]) < 0.05 and r["1980_1986"]["diff_bp"] > 0 and r["1987_1993"]["diff_bp"] > 0 and x["diff_bp"] > 0 and x["p_one"] < 0.05
    return _out(r, a["events"], "inconclusive" if a["events"] < 100 else "supported" if ok else "not_supported",
                f"{a['events']} scheduled meetings 1980-1993: technology less utilities {a['event_bp']:+.1f} bp on the last day against {a['other_bp']:+.1f} on other days, gap {a['diff_bp']:+.1f} bp (t {a['t']:.2f}, one-sided p {a['p_one']:.3f}, block bootstrap {r['block_p']:.3f}); "
                f"1980-1986 {r['1980_1986']['diff_bp']:+.1f}, 1987-1993 {r['1987_1993']['diff_bp']:+.1f}, without October 1987 {x['diff_bp']:+.1f} (p {x['p_one']:.3f}); ten-industry file {r['ten_industries']['diff_bp']:+.1f}. "
                "No statement was published on the day in these years, so a fail is uninformative for the statement era and does not refute T-858")


HARNESSES = {"b27_weak_close_volume": b27_weak_close_volume, "b27_weak_close_signed_volume": b27_weak_close_signed_volume, "b27_tech_utilities_fomc_1980": b27_tech_utilities_fomc_1980}
THEORY_MAP = {"T-988": "b27_weak_close_volume", "T-986": "b27_weak_close_signed_volume", "T-865": "b27_tech_utilities_fomc_1980"}
BUNDLES = {"b27_weak_close_volume": [TEN, *DAILY], "b27_weak_close_signed_volume": [TEN, ONE, *DAILY], "b27_tech_utilities_fomc_1980": [FRENCH, FED]}
