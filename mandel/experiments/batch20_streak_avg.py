"""
Batch 20, 2026-12-22: T-983, the streak reversal re-measured on a 60-second settlement average.

T-965 found that after three or more same-direction 15-minute windows the next window reverses more often than not, on
Coinbase minute CLOSES. The venues settle on the mean of the index over the last 60 seconds before each boundary, and
an average at the boundary is shared by two neighbouring windows in a way that leans towards continuation. The claim:
scored on a 60-second average, the reversal rate after a streak is at least 0.2 points lower than on closes.

Registered order of work, kept here:
  1. the arithmetic benchmark, stated first (what overlap alone does to a random walk);
  2. the stop rule: the Coinbase stand-in for the average, (open + high + low + close) / 4 of the minute that ends at
     the boundary, must give the same window direction as the venue's published index candle stamped T-1 in at least
     98% of BTC windows from 2026-09-01 to 2026-12-21, or the test stops and no difference is computed;
  3. the minimum detectable difference, before the result;
  4. the paired difference, averaged over coins within a window time, with a block bootstrap by day.
The settled-value rate (the venue's own index, BTC) is reported alone and judges nothing.

All arithmetic is in pure functions that take rows. Prices are compared as whole numbers (price x 1e8), so a tie is a
tie and never a rounding accident.
"""

from __future__ import annotations

import datetime as dt
import math

import numpy as np

from mandel.experiments.batch6_surf import _out
from mandel.experiments.batch16_discovery import _need

CB_BUNDLE = "coinbase-boundary-minutes-2023-2026"
INDEX_BUNDLE = "pmus-index-boundary-seconds-btc-2026-12-22"
COINS = ("BTC-USD", "ETH-USD", "SOL-USD", "XRP-USD", "DOGE-USD")
STEP = 900
GRID0 = 1672531200                       # 2023-01-01T00:00:00Z, boundary 0
GRID_END = 1797897600                    # 2026-12-22T00:00:00Z, the last boundary
VAL_LO, VAL_HI = 1788220800, GRID_END    # validation: windows that start in [2026-09-01T00:00Z, 2026-12-22T00:00Z)
VAL_MONTHS = ("2026-09", "2026-10", "2026-11", "2026-12")
MIN_N = 20_000
BAR_POINTS = -0.2
AGREE_BAR = 0.98
SCALE = 1e8                              # prices become whole numbers of 1e-8
UNSCORED = 9                             # direction code of a window with a missing boundary
MDD_Z = 1.959964 + 0.841621              # two-sided 5%, 80% power

CHOICES = [
    "sample: minutes that open from 2023-01-01 00:00 to 2026-12-21 23:59 UTC, the whole days before the registration day",
    "a window's direction is the value at its end boundary against the value at its start boundary, in both scorings; the boundary "
    "value is taken from the candle stamped 60 s before the boundary (candles are stamped by their start)",
    "a boundary minute with no trade has no candle and is not filled forward: every window that needs it is unscored in both "
    "scorings, and an unscored window breaks a streak (rows with zero volume are filled rows, not traded minutes, and are dropped)",
    "a tie (end value equal to start value) is neither up nor down: it breaks a streak and a tied window has no outcome, as in T-965",
    "a streak window is one whose three preceding windows of the same coin all moved the same way under that scoring",
    "each rate is the mean over window times of the share of streak coins that reversed, on that scoring's own window times; "
    "the difference is the average-scored rate minus the close-scored rate",
    "the upper 95% bound is read as the 97.5th percentile of 10,000 day-block bootstrap draws (the stricter reading)",
    "n for the 20,000 bar is the smaller of the two scorings' counts of streak window times",
    "same sign in four of five coins is read as: the per-coin difference is below zero in at least four coins",
    "stop rule: a BTC window counts when the venue publishes an index candle stamped T-1 at both of its boundaries, whatever the "
    "candle's tick count (windows that touch a candle with fewer than 60 ticks are counted and reported); a window the stand-in "
    "cannot score, or where one side is a tie and the other is not, counts as a disagreement",
    "when the stop rule fires the verdict is inconclusive, the difference is not computed and n is the number of BTC windows checked",
    "the stop rule compares against the candle stamped T-1 over the whole span, as registered, although a few of the earliest "
    "sampled events carry a strike equal to the candle stamped T",
    "minimum detectable difference = 2.80 standard errors (two-sided 5%, 80% power), standard error from the same bootstrap",
    "the settled-value rate uses the venue's own tie rule (an unchanged window settles Up)",
]


# ============================================================================================== 1. benchmark ==

def overlap_benchmark(window_s: int = STEP, mean_s: int = 60) -> dict:
    """What overlap alone does. A random walk with one step a second; each boundary value is the mean of the ``mean_s``
    one-second prices before the boundary; a window return is the difference of two neighbouring boundary values.
    Returns the correlation of neighbouring window returns and the extra chance, in points, that the next window moves
    the same way (for two normal returns with correlation r that chance is 1/2 + asin(r)/pi)."""
    m = int(mean_s)
    tail = sum(k * k for k in range(1, m)) / m ** 2                 # the ramp of weights inside one averaging minute
    shared = sum(k * (m - k) for k in range(1, m)) / m ** 2         # steps that two neighbouring windows both weigh
    rho = shared / ((window_s - m + 1) + 2 * tail)
    return {"neighbour_correlation": rho, "continuation_points": 100 * math.asin(rho) / math.pi}


def standin_benchmark(window_s: int = STEP, mean_s: int = 60) -> dict:
    """The same arithmetic for the stand-in itself. On a continuous random walk (o + h + l + c) / 4 of a minute is the
    minute's open plus half its move plus half of e, where e = (high + low) / 2 minus the midpoint of open and close is
    uncorrelated with the move and has variance (3/4 - ln 2) of the minute's variance (the mid-range of a Brownian
    minute has variance 1 - ln 2). The stand-in sits closer to that midpoint than a true mean does (which carries 1/12
    in place of (3/4 - ln 2) / 4), so the shared minute counts for more: it leans further towards continuation."""
    m, e = float(mean_s), 0.75 - math.log(2.0)
    rho = (m / 4) * (1 - e) / ((window_s - m / 2) + e * m / 2)
    return {"neighbour_correlation": rho, "continuation_points": 100 * math.asin(rho) / math.pi}


def standin_ceiling(windows: int = 400_000, seed: int = 983, window_s: int = STEP, mean_s: int = 60) -> dict:
    """How often the stand-in can agree with a true mean at best. Made-up data: a one-second random walk, the SAME
    walk for both, so no venue, no basis and no missing minute. For each boundary the 60 one-second prices before it
    give the true mean and (first + highest + lowest + last) / 4; the share of windows with the same direction is
    returned. Reported beside the stop rule, never judged."""
    rng = np.random.default_rng(seed)
    mean_v, std_v, level = [], [], 0.0
    for i in range(0, windows + 1, 100_000):
        n = min(100_000, windows + 1 - i)
        pts = np.concatenate([np.zeros((n, 1)), np.cumsum(rng.standard_normal((n, mean_s - 1)), axis=1)], axis=1)
        gap = rng.standard_normal(n) * math.sqrt(window_s - mean_s + 1)      # last second of one minute to the first of the next
        start = level + np.concatenate([[0.0], np.cumsum(pts[:-1, -1] + gap[:-1])])
        level = float(start[-1] + pts[-1, -1] + gap[-1])
        mean_v.append(start + pts.mean(axis=1))
        std_v.append(start + (pts[:, 0] + pts.max(axis=1) + pts.min(axis=1) + pts[:, -1]) / 4)
    a, b = np.sign(np.diff(np.concatenate(mean_v))), np.sign(np.diff(np.concatenate(std_v)))
    share = float(np.mean(a == b))
    return {"windows": int(len(a)), "seed": seed, "share": share, "standard_error": math.sqrt(share * (1 - share) / len(a))}


# ============================================================================================ 2. boundary grid ==

def read_candles(rows, coins=COINS, grid0: int = GRID0, grid_end: int = GRID_END) -> dict:
    """One pass over the candle bundle -> {"grid", "dropped", "coverage_rows", "first_bar"}.

    grid[coin] = {"ok", "close", "avg4"} on the boundary grid; index k is the boundary grid0 + 900 k. A candle stamped
    t (its START) ends at t + 60 and is used only when t + 60 is a boundary: the minute that starts AT a boundary
    belongs to the next window and is never read. ``close`` and ``avg4`` (open + high + low + close, four times the
    stand-in mean) are whole numbers of 1e-8; ``ok`` is False where no usable candle ends at the boundary."""
    n = (grid_end - grid0) // STEP + 1
    grid = {c: {"ok": np.zeros(n, bool), "close": np.zeros(n, np.int64), "avg4": np.zeros(n, np.int64)} for c in coins}
    drop = {"not_boundary_minute": 0, "zero_volume": 0, "malformed": 0, "outside_sample": 0, "other_coin": 0}
    cov_rows, first = [], {}
    for r in rows:
        kind = r.get("kind", "bar1m")
        if kind == "coverage":
            cov_rows.append(r)
            continue
        if kind != "bar1m":
            continue
        v = r.get("value") or {}
        coin = r.get("key") or v.get("symbol")
        g = grid.get(coin)
        if g is None:
            drop["other_coin"] += 1
            continue
        try:
            t = int(v["t"])
            o, h, lo, c, vol = float(v["open"]), float(v["high"]), float(v["low"]), float(v["close"]), float(v.get("volume", 1.0))
        except (KeyError, TypeError, ValueError):
            drop["malformed"] += 1
            continue
        if not all(math.isfinite(x) for x in (o, h, lo, c, vol)) or min(o, h, lo, c) <= 0 or lo > min(o, c) + 1e-12 or h < max(o, c) - 1e-12:
            drop["malformed"] += 1
            continue
        if vol <= 0:
            drop["zero_volume"] += 1
            continue
        if (t + 60 - grid0) % STEP:
            drop["not_boundary_minute"] += 1
            continue
        k = (t + 60 - grid0) // STEP
        if not 0 <= k < n:
            drop["outside_sample"] += 1
            continue
        q = [int(round(x * SCALE)) for x in (o, h, lo, c)]
        g["ok"][k], g["close"][k], g["avg4"][k] = True, q[3], sum(q)
        if coin not in first or t < first[coin]:
            first[coin] = t
    return {"grid": grid, "dropped": drop, "coverage_rows": cov_rows,
            "first_bar": {c: dt.datetime.fromtimestamp(t, dt.timezone.utc).strftime("%Y-%m-%dT%H:%MZ") for c, t in first.items()}}


def boundary_grid(rows, coins=COINS, grid0: int = GRID0, grid_end: int = GRID_END) -> dict:
    return read_candles(rows, coins, grid0, grid_end)["grid"]


def directions(value: np.ndarray, ok: np.ndarray) -> np.ndarray:
    """Window k runs from boundary k to boundary k + 1: +1 up, -1 down, 0 a tie, UNSCORED when either boundary is missing."""
    d = np.sign(value[1:] - value[:-1]).astype(np.int8)
    d[~(ok[1:] & ok[:-1])] = UNSCORED
    return d


def streak_windows(d: np.ndarray, length: int = 3) -> tuple[np.ndarray, np.ndarray]:
    """(is a streak window, reversed) for each window k. Window k is a streak window when windows k-1 .. k-length all
    moved the same non-zero way and window k itself moved. Whether k COUNTS as a streak is decided by windows that ended
    at or before its start; window k adds only its own outcome."""
    n = len(d)
    streak, rev = np.zeros(n, bool), np.zeros(n, bool)
    if n <= length:
        return streak, rev
    last = d[length - 1:n - 1]                                       # d[k-1] for k = length .. n-1
    cond = np.abs(last) == 1
    for j in range(2, length + 1):
        cond &= d[length - j:n - j] == last                          # d[k-j]
    now = d[length:]
    streak[length:] = cond & (np.abs(now) == 1)
    rev[length:] = streak[length:] & (now == -last)
    return streak, rev


# ======================================================================================== 3. the stop rule (BTC) ==

def index_values(index_rows, lo: int = VAL_LO, hi: int = VAL_HI, ticks: dict | None = None) -> dict:
    """{boundary T: index value in whole cents} from the candle stamped T-1, for every boundary where the venue published
    one (at least one tick). A candle with fewer than 60 ticks is still the venue's value there and is kept: leaving it
    out could only help the stand-in. ``ticks``, when given, is filled with {T: tick count}."""
    out = {}
    for r in index_rows:
        if r.get("kind", "candle") != "candle" or r.get("close") in (None, ""):
            continue
        t = int(r["boundary"])
        n = int(r.get("tick_count") or 0)
        if int(r.get("stamp", t - 1)) != t - 1 or n < 1 or not lo <= t <= hi:
            continue
        out[t] = int(round(float(r["close"]) * 100))
        if ticks is not None:
            ticks[t] = n
    return out


def standin_agreement(grid_btc: dict, index_rows, lo: int = VAL_LO, hi: int = VAL_HI, grid0: int = GRID0) -> dict:
    """BTC windows that start in [lo, hi): direction on the index candle stamped T-1 against direction on the stand-in.
    Counted over every window the index scores; a window the stand-in cannot score is a disagreement."""
    ticks = {}
    iv = index_values(index_rows, lo, hi, ticks)
    ok, a4 = grid_btc["ok"], grid_btc["avg4"]
    n = scored = agree = ties_index = ties_standin = thin = 0
    for t in range(lo, hi, STEP):
        if t not in iv or t + STEP not in iv:
            continue
        n += 1
        thin += ticks[t] < 60 or ticks[t + STEP] < 60
        di = (iv[t + STEP] > iv[t]) - (iv[t + STEP] < iv[t])
        ties_index += di == 0
        k = (t - grid0) // STEP
        if not (0 <= k and k + 1 < len(ok) and ok[k] and ok[k + 1]):
            continue
        scored += 1
        ds = int(a4[k + 1] > a4[k]) - int(a4[k + 1] < a4[k])
        ties_standin += ds == 0
        agree += ds == di
    asked = len({int(r["boundary"]) for r in index_rows if r.get("kind", "candle") == "candle"})
    return {"index_boundaries_stored": asked, "index_boundaries_with_a_candle": len(iv),
            "index_boundaries_with_60_ticks": sum(1 for x in ticks.values() if x == 60), "index_windows": n,
            "index_windows_touching_a_candle_under_60_ticks": int(thin),
            "standin_scored": scored, "standin_unscored": n - scored, "agree": int(agree),
            "share": agree / n if n else None, "share_where_both_scored": agree / scored if scored else None,
            "index_ties": int(ties_index), "standin_ties": int(ties_standin), "bar": AGREE_BAR}


def stamp_check(index_rows) -> dict:
    """The sampled settled events against the candles: the strike stamped on the window that starts at T must be the
    candle stamped T-1 and its settlement the candle stamped T+899. This is what says the stamp is the second before."""
    cand = {int(r["boundary"]): r for r in index_rows if r.get("kind", "candle") == "candle" and r.get("close") not in (None, "")}
    out = {"events": 0, "strike_is_candle_T_minus_1": 0, "settlement_is_candle_T_plus_899": 0, "strike_checked": 0, "settlement_checked": 0,
           "strike_is_candle_T": 0, "strike_is_candle_T_minus_2": 0}
    for r in index_rows:
        if r.get("kind") != "event":
            continue
        out["events"] += 1
        t = int(r["window_start"])
        for field, b, key, n_key in (("strike", t, "strike_is_candle_T_minus_1", "strike_checked"),
                                     ("settle", t + STEP, "settlement_is_candle_T_plus_899", "settlement_checked")):
            if r.get(field) in (None, "") or b not in cand:
                continue
            out[n_key] += 1
            want = round(float(r[field]) * 100)
            out[key] += round(float(cand[b]["close"]) * 100) == want
            if field == "strike":
                for other, k2 in (("next_close", "strike_is_candle_T"), ("prev_close", "strike_is_candle_T_minus_2")):
                    if cand[b].get(other) not in (None, ""):
                        out[k2] += round(float(cand[b][other]) * 100) == want
    return out


def settled_rate(index_rows, lo: int = VAL_LO, hi: int = VAL_HI) -> dict:
    """The reversal rate after three or more same-direction windows on the venue's settled values alone (BTC). The
    venue's rule: a window whose end value is at or above its start value settles Up."""
    iv = index_values(index_rows, lo, hi)
    ts = list(range(lo, hi, STEP))
    d = np.full(len(ts), UNSCORED, np.int8)
    ties = 0
    for i, t in enumerate(ts):
        if t in iv and t + STEP in iv:
            d[i] = 1 if iv[t + STEP] >= iv[t] else -1
            ties += iv[t + STEP] == iv[t]
    streak, rev = streak_windows(d)
    n, k = int(streak.sum()), int(rev.sum())
    p = k / n if n else None
    return {"asset": "btc", "windows_scored": int((d != UNSCORED).sum()), "ties_settled_up": int(ties), "streak_windows": n, "reversals": k,
            "reversal_rate": p, "standard_error_points": 100 * math.sqrt(p * (1 - p) / n) if n else None}


# ===================================================================================== 4. the paired difference ==

def reversal_difference(grid: dict, coins=COINS, draws: int = 10_000, seed: int = 0, grid0: int = GRID0) -> dict:
    """Reversal rate after a streak under each scoring, their difference (average minus close) and its day-block
    bootstrap. Rates are means over window times of the share of streak coins that reversed."""
    coins = [c for c in coins if c in grid]
    nwin = len(grid[coins[0]]["ok"]) - 1
    per_coin, cnt, rv, both_scored, differ = {}, {}, {}, 0, 0
    for s in ("average", "close"):
        cnt[s], rv[s] = np.zeros(nwin, np.int32), np.zeros(nwin, np.int32)
    for c in coins:
        g = grid[c]
        d = {"average": directions(g["avg4"], g["ok"]), "close": directions(g["close"], g["ok"])}
        scored = d["average"] != UNSCORED
        both_scored += int(scored.sum())
        differ += int((d["average"][scored] != d["close"][scored]).sum())
        cell = {"boundary_minutes": int(g["ok"].sum()), "windows_scored": int(scored.sum())}
        for s in ("average", "close"):
            st, r = streak_windows(d[s])
            cnt[s] += st
            rv[s] += r
            cell[s] = {"streak_windows": int(st.sum()), "reversal_rate": float(r.sum() / st.sum()) if st.any() else None,
                       "ties": int((d[s] == 0).sum())}
        a, b = cell["average"]["reversal_rate"], cell["close"]["reversal_rate"]
        cell["difference_points"] = 100 * (a - b) if a is not None and b is not None else None
        per_coin[c] = cell
    day = (grid0 + STEP * np.arange(nwin)) // 86_400
    day -= day.min()
    nd = int(day.max()) + 1
    sums, times = {}, {}
    for s in ("average", "close"):
        has = cnt[s] > 0
        rate = np.where(has, rv[s] / np.maximum(cnt[s], 1), 0.0)
        sums[s] = np.bincount(day, weights=rate, minlength=nd)
        times[s] = np.bincount(day, weights=has.astype(float), minlength=nd)
    live = (times["average"] + times["close"]) > 0                    # days with at least one streak window time
    sa, ta, sc, tc = sums["average"][live], times["average"][live], sums["close"][live], times["close"][live]
    n_avg, n_close = int(ta.sum()), int(tc.sum())
    out = {"days": int(live.sum()), "streak_window_times": {"average": n_avg, "close": n_close,
                                                            "both": int(((cnt["average"] > 0) & (cnt["close"] > 0)).sum())},
           "scorings_disagree_share": differ / both_scored if both_scored else None, "coin_windows_scored": both_scored,
           "draws": draws, "seed": seed}
    if n_avg == 0 or n_close == 0:
        out.update(minimum_detectable_difference_points=None, rate_average=None, rate_close=None, difference_points=None,
                   ci95_points=[None, None], standard_error_points=None, per_coin=per_coin, coins_below_zero=0)
        return out
    rng = np.random.default_rng(seed)
    boot = []
    m = int(live.sum())
    for i in range(0, draws, 1000):
        w = rng.multinomial(m, np.full(m, 1.0 / m), size=min(1000, draws - i)).astype(float)
        da, dc = w @ ta, w @ tc
        good = (da > 0) & (dc > 0)
        boot.append(100 * ((w @ sa)[good] / da[good] - (w @ sc)[good] / dc[good]))
    boot = np.concatenate(boot)
    se = float(np.std(boot, ddof=1)) if len(boot) > 1 else None
    out["minimum_detectable_difference_points"] = MDD_Z * se if se is not None else None       # before the result, as registered
    out["standard_error_points"] = se
    out["rate_average"], out["rate_close"] = float(sa.sum() / n_avg), float(sc.sum() / n_close)
    out["difference_points"] = 100 * (out["rate_average"] - out["rate_close"])
    out["ci95_points"] = [float(np.quantile(boot, 0.025)), float(np.quantile(boot, 0.975))] if len(boot) else [None, None]
    out["per_coin"] = per_coin
    out["coins_below_zero"] = sum(1 for c in per_coin.values() if c["difference_points"] is not None and c["difference_points"] < 0)
    out["coins_with_a_difference"] = sum(1 for c in per_coin.values() if c["difference_points"] is not None)
    return out


def verdict(agreement_share, n: int, difference_points, upper_points, coins_below_zero: int) -> tuple[str, str]:
    """The registered bars, in order: the stop rule, the count, then the difference, its upper bound and the coins."""
    if agreement_share is None or agreement_share < AGREE_BAR:
        return "inconclusive", "stopped"
    if n < MIN_N:
        return "inconclusive", "min_n"
    if difference_points is None or upper_points is None:
        return "inconclusive", "no_estimate"
    if difference_points <= BAR_POINTS + 1e-12 and upper_points < 0 and coins_below_zero >= 4:
        return "supported", "pass"
    return "not_supported", "bar_not_met"


# ============================================================================================= coverage of data ==

def expected_months(grid0: int = GRID0, grid_end: int = GRID_END) -> list[str]:
    a, b = dt.datetime.fromtimestamp(grid0, dt.timezone.utc), dt.datetime.fromtimestamp(grid_end - 60, dt.timezone.utc)
    return [f"{y:04d}-{m:02d}" for y in range(a.year, b.year + 1) for m in range(1, 13) if (a.year, a.month) <= (y, m) <= (b.year, b.month)]


def coverage(rows, coins=COINS) -> dict:
    """What the candle bundle says it holds: coin-months never fetched (a reason to stop) and, for each coin, the months
    that were fetched and came back empty (no market) with the true span of its candles."""
    cov = {(r.get("key"), (r.get("value") or {}).get("month")): r["value"] for r in rows if r.get("kind") == "coverage"}
    months = expected_months()
    missing = [f"{c} {ym}" for c in coins for ym in months if (c, ym) not in cov]
    short = [f"{c} {months[-1]}" for c in coins if (c, months[-1]) in cov and int(cov[(c, months[-1])].get("end_s") or 0) < GRID_END]
    spans = {}
    for c in coins:
        got = [ym for ym in months if (c, ym) in cov]
        empty = [ym for ym in got if not cov[(c, ym)].get("boundary_kept")]
        kept = sum(int(cov[(c, ym)].get("boundary_kept") or 0) for ym in got)
        exp = sum(int(cov[(c, ym)].get("boundary_expected") or 0) for ym in got)
        spans[c] = {"months_fetched": len(got), "months_with_no_candle": len(empty), "first_month_with_candles": next((ym for ym in got if ym not in empty), None),
                    "boundary_minutes_kept": kept, "boundary_minutes_in_span": exp}
    return {"coin_months_expected": len(coins) * len(months), "coin_months_missing": missing + short, "spans": spans}


# ==================================================================================================== the test ==

def streak_average_test(cb_rows, index_rows, draws: int = 10_000, seed: int = 0, ceiling_windows: int = 400_000):
    """T-983 from rows, in the registered order: benchmark, stop rule, minimum detectable difference, result.
    Returns (statistic, n, verdict, reason)."""
    index_rows = list(index_rows)
    read = read_candles(cb_rows)
    grid = read["grid"]
    bench, sbench = overlap_benchmark(), standin_benchmark()
    stat = {"choices": CHOICES,
            "arithmetic_benchmark": {"neighbour_correlation": bench["neighbour_correlation"], "continuation_points": bench["continuation_points"],
                                     "note": "one-second random walk, mean of the 60 prices before each boundary, 900 s windows; overlap alone"},
            "arithmetic_benchmark_of_the_standin": dict(sbench, note="continuous random walk, (open + high + low + close) / 4 of the minute "
                                                        "before each boundary; the stand-in leans further than a true mean"),
            "declared_reread": "the 2026 Coinbase months were read before on closes by T-964, T-965 and T-966"}
    head = (f"Arithmetic benchmark, stated first: on a random walk the shared boundary minute alone gives a neighbour correlation of "
            f"{bench['neighbour_correlation']:+.4f} and {bench['continuation_points']:+.2f} points of continuation for a true 60-second mean; "
            f"for the stand-in itself the same arithmetic gives {sbench['neighbour_correlation']:+.4f} and "
            f"{sbench['continuation_points']:+.2f} points, {sbench['neighbour_correlation'] / bench['neighbour_correlation']:.2f} times as much. ")
    cov = coverage(read["coverage_rows"])
    missing = cov["coin_months_missing"]
    for c in COINS:
        cov["spans"][c]["first_candle"] = read["first_bar"].get(c)
    stat["coverage"] = dict(cov, coin_months_missing=missing[:12], n_coin_months_missing=len(missing))
    stat["rows_dropped"] = read["dropped"]

    # ---- first, the stop rule: it needs the index candles and the BTC minutes of 2026-09 .. 2026-12, nothing else
    expected = (VAL_HI - VAL_LO) // STEP + 1
    stored = len({int(r["boundary"]) for r in index_rows if r.get("kind", "candle") == "candle"})
    btc_gap = [m for m in missing if m in {f"BTC-USD {ym}" for ym in VAL_MONTHS}]
    if stored < expected or btc_gap:
        what = (f"the index bundle holds {stored} of {expected} BTC boundaries of 2026-09-01 to 2026-12-21" if stored < expected else
                f"the BTC candles of {', '.join(x.split()[1] for x in btc_gap)} are not fetched")
        return _out(stat, 0, "inconclusive", head + f"Not run: {what}, so the stop rule cannot be read. Nothing was computed.")
    agree = standin_agreement(grid["BTC-USD"], index_rows)
    stat["stop_rule"] = agree
    stat["stop_rule_ceiling"] = ceil = standin_ceiling(ceiling_windows)
    stat["stamp_check"] = stamp_check(index_rows)
    stat["settled_value_rate"] = settled = settled_rate(index_rows)
    settled_txt = ("Settled-value rate alone (BTC index candle stamped T-1, the venue's tie rule): "
                   + (f"{100 * settled['reversal_rate']:.2f}% reversals on {settled['streak_windows']} streak windows "
                      f"(standard error {settled['standard_error_points']:.2f} points)." if settled["streak_windows"] else "no streak window."))
    if not agree["index_windows"]:
        return _out(stat, 0, "inconclusive", head + "Not run: no BTC window has an index candle at both of its boundaries.")
    share = agree["share"]
    chk, total = stat["stamp_check"], (VAL_HI - VAL_LO) // STEP
    stop_txt = (f"Stop rule: the Coinbase stand-in, (open + high + low + close) / 4 of the minute ending at the boundary, gives the same "
                f"window direction as the Polymarket US index candle stamped T-1 (public history, one-second bucket) in {agree['agree']} of "
                f"{agree['index_windows']} BTC windows from 2026-09-01 to 2026-12-21 ({100 * share:.2f}%; bar 98%). "
                f"{agree['standin_unscored']} windows the stand-in could not score count as disagreements; {total - agree['index_windows']} "
                f"of {total} windows have no index candle at one of their boundaries and are not counted. The stamp was checked on settled "
                f"events drawn at random: the venue's strike for the window that starts at T equals the candle stamped T-1 in "
                f"{chk['strike_is_candle_T_minus_1']} of {chk['strike_checked']}, and its settlement equals the candle stamped one second "
                f"before the window's end in {chk['settlement_is_candle_T_plus_899']} of {chk['settlement_checked']}. The strike equals the "
                f"candle stamped T in {chk['strike_is_candle_T']} of the same events and the candle stamped T-2 in "
                f"{chk['strike_is_candle_T_minus_2']}; the candle stamped T-1 is used over the whole span, as registered. For scale, on a made-up "
                f"one-second random walk the same stand-in agrees with the true mean of the SAME prices in {100 * ceil['share']:.2f}% of "
                f"{ceil['windows']} windows. ")
    if share < AGREE_BAR:
        v, _ = verdict(share, 0, None, None, 0)
        return _out(stat, agree["index_windows"], v, head + stop_txt + "The stand-in is below the bar, so the test stops as registered: the "
                    "difference between the two scorings was not computed, and n is the number of BTC windows checked. " + settled_txt
                    + " The 2026 Coinbase months are a declared re-read of the sample that T-964, T-965 and T-966 read on closes.")

    # ---- the stand-in holds: the difference needs every coin-month of 2023-01 .. 2026-12
    if missing:
        return _out(stat, 0, "inconclusive",
                    head + stop_txt + f"The stand-in holds, but the difference was not run: the candle bundle holds "
                    f"{cov['coin_months_expected'] - len(missing)} of {cov['coin_months_expected']} coin-months of 2023-01 to 2026-12 "
                    f"({len(missing)} not fetched yet). Nothing was computed on the part that is stored. " + settled_txt)
    res = reversal_difference(grid, draws=draws, seed=seed)
    stat["minimum_detectable_difference_points"] = res["minimum_detectable_difference_points"]     # printed before the result
    stat["result"] = res
    n = min(res["streak_window_times"]["average"], res["streak_window_times"]["close"])
    mdd = res["minimum_detectable_difference_points"]
    mdd_txt = (f"Minimum detectable difference, before the result: {mdd:.3f} points (2.80 standard errors, two-sided 5%, 80% power; "
               f"day-block bootstrap, {res['days']} days). " if mdd is not None else "Minimum detectable difference: not computable. ")
    upper = res["ci95_points"][1]
    v, why = verdict(share, n, res["difference_points"], upper, res["coins_below_zero"])
    if why == "no_estimate":
        return _out(stat, n, v, head + stop_txt + mdd_txt + "No streak window under one of the scorings. " + settled_txt)
    coins_txt = ", ".join(f"{c.split('-')[0]} {x['difference_points']:+.2f}" for c, x in res["per_coin"].items() if x["difference_points"] is not None)
    res_txt = (f"Result: after three or more same-direction windows the next window reverses {100 * res['rate_average']:.2f}% of the time on "
               f"the average ({res['streak_window_times']['average']} streak window times) and {100 * res['rate_close']:.2f}% on closes "
               f"({res['streak_window_times']['close']}), a difference of {res['difference_points']:+.3f} points (95% "
               f"{res['ci95_points'][0]:+.3f} to {upper:+.3f}). By coin, in points: {coins_txt}; {res['coins_below_zero']} of "
               f"{res['coins_with_a_difference']} below zero. The two scorings give a different direction in "
               f"{100 * res['scorings_disagree_share']:.1f}% of {res['coin_windows_scored']} scored coin-windows. ")
    tail = {"pass": "The difference is at or below -0.2 points, its upper bound is below zero and at least four coins agree. ",
            "min_n": f"Only {n} streak window times, under the 20,000 registered. ",
            "bar_not_met": "The registered bar (-0.2 points or lower, upper bound below zero, four of five coins) is not met. "}[why]
    not_done = (f"Not done: no venue price or fee is used, minutes with no trade are left out and not filled (XRP-USD has no candle before "
                f"{cov['spans']['XRP-USD'].get('first_candle')}), and the stand-in was checked on BTC only. The 2026 months are a declared "
                f"re-read of T-965's sample.")
    return _out(stat, n, v, head + stop_txt + mdd_txt + res_txt + tail + settled_txt + " " + not_done)


def b20_updown15_streak_reversal_average(archive):
    """T-983: the reversal rate after a streak, scored on a 60-second average against minute closes."""
    need = [CB_BUNDLE, INDEX_BUNDLE]
    miss = _need(archive, need)
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    try:
        return streak_average_test(archive.load(CB_BUNDLE), list(archive.load(INDEX_BUNDLE)))
    except FileNotFoundError:
        return _out({"missing": need, "note": "indexed, but the local-only file is not on this machine"}, 0, "inconclusive",
                    f"not archived on this machine: {', '.join(need)} (rule 9)")


HARNESSES = {"b20_updown15_streak_reversal_average": b20_updown15_streak_reversal_average}
THEORY_MAP = {"T-983": "b20_updown15_streak_reversal_average"}
BUNDLES = {"b20_updown15_streak_reversal_average": [CB_BUNDLE, INDEX_BUNDLE]}
