"""
Batch 20, 2026-12-22: T-979, is the Polymarket US one-second index candle already the settlement value?

The registered statistic is the exact-match share, per coin, of four readings of a 15-minute Up/Down window's
settlement value from the keyless one-second index history (/v1/asset-prices/history): the candle stamped T-1, the
candle stamped T, the mean of the 60 candles stamped T-60..T-1 (the documented recipe) and the mean of the 60
stamped T-59..T, each at the market's priceDecimals, against assetPriceTerms.settlementPrice. T is the window end.
No market price and no outcome is read.

The sample is fixed by SEED before any request. Every window start from 2026-10-20T00:00Z to 2026-12-21T23:45Z,
less the 30 a coin the verifier read, is ranked by the sha256 of "SEED|coin|start". The sample of a coin is its
first 500 settled windows in that order. A drawn window with no market or no settlement value is passed over; the
walk stops at the first drawn window that was never fetched, so a fetch error cannot choose the sample.

Everything below the constants is pure arithmetic on rows; the harness at the bottom only loads the bundle.
"""

from __future__ import annotations

import hashlib
import math
from collections import Counter
from datetime import datetime, timezone
from fractions import Fraction

from mandel.experiments.batch6_surf import _out
from mandel.experiments.batch16_discovery import _need

BUNDLE = "pmus-15m-settlement-candles-2026-12-22"
BUCKET = "ASSET_PRICE_BUCKET_1S"   # the one-second bucket of /v1/asset-prices/history, the only one this lane fetched
SEED = 97920261222                 # frozen 2026-12-22 before the first request of this lane; never change it
COINS = ("btc", "eth", "sol", "xrp")
PREFIX = {"btc": "cpc-btc", "eth": "cpceth-eth", "sol": "cpcsol-sol", "xrp": "cpcxrp-xrp"}
WINDOW_S = 900
FIRST_START = 1792454400           # 2026-10-20T00:00:00Z
LAST_START = 1797896700            # 2026-12-21T23:45:00Z, which settles at 2026-12-22T00:00:00Z
VERIFIER_DAYS = ((2026, 10, 20), (2026, 11, 17), (2026, 12, 21))
VERIFIER_HOURS = (2, 8, 14, 17, 20)
N_COIN = 500                       # windows drawn a coin, and the registered minimum a coin
CANDLE_READINGS = ("candle_t_minus_1", "candle_t")
MEAN_READINGS = ("mean_t_minus_60_to_t_minus_1", "mean_t_minus_59_to_t")
READINGS = CANDLE_READINGS + MEAN_READINGS
MISMATCH_LIST_CAP = 200

CHOICES = [
    "The pass line names only the candle T-1 share, but the claim also says the documented recipe matches in under 10%. "
    "Supported needs both, for each coin, and the recipe bar is applied to both mean readings (T-60..T-1 and T-59..T).",
    "The rounding rule is not registered (the venue documents half up for its futures and index markets and nothing for "
    "crypto). A candle reading is a match only if it rounds to the settlement under both half up and half to even; a mean "
    "reading is a match if it does under either. The readings on which the two rules disagree are counted as ties.",
    "The settlement value is taken as published and is not rounded. A window whose priceDecimals is missing is a "
    "mismatch for every reading.",
    "A missing candle at T-1 or at T is a mismatch, not an exclusion. A mean reading with fewer than 60 candles in its "
    "range uses the candles that are there.",
    "No window is excluded for its tickCount; a gap-filled candle (tickCount 0) is read as published.",
    "min_n 500 is read per coin, as the pass line says: a coin under 500 windows makes the verdict inconclusive.",
    "A window is named by its start. The range is starts 2026-10-20T00:00Z to 2026-12-21T23:45Z. The verifier's two "
    "windows an hour are the ones starting at hh:00 and hh:15, as its script read them.",
    "The draw is independent per coin: ascending sha256 of seed, coin and start. A drawn window with no market "
    "(HTTP 404) or no settlement value is passed over and the next in draw order takes its place; the sample of a coin "
    "stops at the first drawn window that was never fetched.",
    "Every candle T-1 mismatch is listed with its tickCount, up to 200 (the bar allows 2 a coin); past that the count "
    "is given and the bundle holds the rows.",
    "Every candle is the one-second bucket (ASSET_PRICE_BUCKET_1S); no other bucket was fetched and the result says "
    "nothing about a coarser one.",
    "The window end T is the market's own windowEnd when the row carries one, else start plus 900 s; the count of "
    "windows where the two differ is reported per coin.",
    "Descriptive figures that gate nothing: the mean absolute miss of each mean reading in bp, the tickCount "
    "distribution at T-1, the tie counts and the counts of passed-over windows.",
    "Fetcher policy, fixed before the first request: a 401, 403 or 429 ends the fetch for good; a timeout or 5xx "
    "leaves the window unfetched for a resume, and the sample stops there.",
]
NOT_DONE = ("The 100 Kalshi expiration_value rows (registered as optional, if budget allows) were not fetched: this lane "
            "read only gateway.polymarket.us. Marking child tests void is the coordinator's ledger row.")


# ---------------------------------------------------------------------------------------------- the draw

def slug(coin: str, start: int) -> str:
    """Market slug of the 15-minute window of `coin` that starts at `start` (unix seconds, UTC)."""
    return f"{PREFIX[coin]}-updown-15m-" + datetime.fromtimestamp(int(start), timezone.utc).strftime("%Y-%m-%d-%H%Mz")


def verifier_windows() -> set:
    """Starts of the 30 windows a coin the adversarial verifier read before registration."""
    out = set()
    for day in VERIFIER_DAYS:
        for hour in VERIFIER_HOURS:
            t0 = int(datetime(*day, hour, tzinfo=timezone.utc).timestamp())
            out.update((t0, t0 + WINDOW_S))
    return out


def universe() -> list:
    skip = verifier_windows()
    return [t for t in range(FIRST_START, LAST_START + 1, WINDOW_S) if t not in skip]


def draw_order(coin: str, seed: int = SEED) -> list:
    """Window starts of one coin in draw order: ascending sha256 of 'seed|coin|start'."""
    return sorted(universe(), key=lambda t: hashlib.sha256(f"{seed}|{coin}|{t}".encode()).hexdigest())


# ---------------------------------------------------------------------------------------------- exact arithmetic

def _num(x):
    """A venue decimal string as an exact fraction; None when it is not a number."""
    if x is None or isinstance(x, bool):
        return None
    try:
        return Fraction(str(x).strip())
    except (ValueError, ZeroDivisionError):
        return None


def _decimals(x):
    """priceDecimals as an int from 0 to 12, else None."""
    if isinstance(x, bool) or x is None:
        return None
    try:
        d = int(str(x).strip())
    except ValueError:
        return None
    return d if 0 <= d <= 12 else None


def round_both(x: Fraction, decimals: int) -> tuple:
    """x at `decimals` places under the two usual tie rules, (half up, half to even). They differ only on an exact tie."""
    scale = 10 ** decimals
    s = x * scale
    lo = math.floor(s)
    twice = 2 * (s - lo)
    if twice < 1:
        up = even = lo
    elif twice > 1:
        up = even = lo + 1
    else:
        up, even = lo + 1, lo + (lo % 2)
    return Fraction(up, scale), Fraction(even, scale)


def matches(value, settle, decimals, lenient: bool) -> tuple:
    """(match, tie). Strict: the value rounds to the settlement under both tie rules. Lenient: under either."""
    if value is None or settle is None or decimals is None:
        return False, False
    up, even = round_both(value, decimals)
    hit = (up == settle or even == settle) if lenient else (up == settle and even == settle)
    return hit, up != even


def closes(candles) -> dict:
    """{stamp: (close as an exact fraction, tickCount, close as published)}. A candle is a venue object or a list whose
    first item is the stamp and whose last two are close and tickCount. One with no numeric close is left out."""
    out = {}
    for c in candles or []:
        if isinstance(c, dict):
            ts, close, tick = c.get("timestamp"), c.get("close"), c.get("tickCount")
        elif len(c) >= 3:
            ts, close, tick = c[0], c[-2], c[-1]
        else:
            continue
        v = _num(close)
        try:
            ts = int(ts)
        except (TypeError, ValueError):
            continue
        if v is not None:
            out[ts] = (v, tick, close)
    return out


def readings(candles, end: int) -> dict:
    """The four registered readings of the settlement value of a window that ends at `end`. Candles stamped after
    `end` are never read; the candle T-1 reading never reads the candle stamped `end`."""
    cl = {t: v for t, v in closes(candles).items() if t <= end}

    def mean(a, b):
        v = [cl[t][0] for t in range(a, b + 1) if t in cl]
        return (sum(v, Fraction(0)) / len(v) if v else None), len(v)

    recipe, n_recipe = mean(end - 60, end - 1)
    shifted, n_shifted = mean(end - 59, end)
    return {"candle_t_minus_1": cl[end - 1][0] if end - 1 in cl else None, "candle_t": cl[end][0] if end in cl else None,
            "mean_t_minus_60_to_t_minus_1": recipe, "mean_t_minus_59_to_t": shifted,
            "candles_in_recipe": n_recipe, "candles_in_shifted": n_shifted,
            "tick_t_minus_1": cl[end - 1][1] if end - 1 in cl else None, "tick_t": cl[end][1] if end in cl else None,
            "close_t_minus_1": cl[end - 1][2] if end - 1 in cl else None, "close_t": cl[end][2] if end in cl else None}


def is_settled(row: dict) -> bool:
    v = _num(row.get("settlement"))
    return v is not None and v > 0


def window_end(row: dict) -> int:
    """The market's own window end where the row carries one, else start + 900 s."""
    return int(row["end"]) if row.get("end") is not None else int(row["start"]) + WINDOW_S


def score_window(row: dict) -> dict:
    """One settled window: which readings equal the published settlement value at the market's decimals."""
    settle, d = _num(row.get("settlement")), _decimals(row.get("decimals"))
    r = readings(row.get("candles"), window_end(row))
    out = {"no_decimals": d is None, "candles_in_recipe": r["candles_in_recipe"], "candles_in_shifted": r["candles_in_shifted"],
           "tick_t_minus_1": r["tick_t_minus_1"], "tick_t": r["tick_t"], "close_t_minus_1": r["close_t_minus_1"], "close_t": r["close_t"]}
    for k in READINGS:
        out[k], out["tie_" + k] = matches(r[k], settle, d, lenient=k in MEAN_READINGS)
    out["t_minus_1_one_tie_rule"] = None                 # a strict mismatch that one tie rule alone would call a match
    if not out["candle_t_minus_1"] and out["tie_candle_t_minus_1"]:
        up, even = round_both(r["candle_t_minus_1"], d)
        out["t_minus_1_one_tie_rule"] = "half up" if up == settle else ("half to even" if even == settle else None)
    for k in MEAN_READINGS:
        out["miss_bp_" + k] = float(abs(r[k] - settle) / settle * 10_000) if r[k] is not None and settle else None
    return out


# ---------------------------------------------------------------------------------------------- the sample

def select(rows, n_coin: int = N_COIN, seed: int = SEED) -> tuple:
    """Per coin, the first `n_coin` settled windows in draw order. The walk stops at the first drawn window with no
    stored row, so rows fetched past a gap are not used. Returns ({coin: rows}, {coin: counts})."""
    by = {c: {} for c in COINS}
    info = {c: Counter() for c in COINS}
    for r in rows:
        c = r.get("asset")
        if c not in by:
            continue
        try:
            t = int(r.get("start"))
        except (TypeError, ValueError):
            info[c]["rows_without_start"] += 1
            continue
        if t in by[c]:
            info[c]["duplicate_rows"] += 1
            continue
        by[c][t] = r
    used = {}
    for c in COINS:
        order = draw_order(c, seed)
        in_draw = set(order)
        info[c]["rows_off_draw"] += sum(1 for t in by[c] if t not in in_draw)
        take, walked = [], 0
        for t in order:
            r = by[c].get(t)
            if r is None or len(take) >= n_coin:
                break
            walked += 1
            if is_settled(r):
                take.append(r)
            else:
                status = str(r.get("status") or "no_settlement")
                info[c]["passed_over_" + ("unreadable_settlement" if status == "settled" else status)] += 1
        info[c]["walked"] = walked
        info[c]["rows_past_the_walk"] = sum(1 for t in by[c] if t in in_draw) - walked
        used[c] = take
    return used, {c: dict(v) for c, v in info.items()}


def settlement_family(rows, n_coin: int = N_COIN, seed: int = SEED) -> dict:
    """Match counts and shares of the four readings per coin, and every candle T-1 mismatch with its tickCount."""
    used, info = select(rows, n_coin, seed)
    per, mism, total_mism = {}, [], 0
    for c in COINS:
        cell = {"n": len(used[c]), "no_decimals": 0, "short_recipe_range": 0, "short_shifted_range": 0,
                "t_minus_1_mismatch_on_a_tie_one_rule_matches": 0, "end_not_start_plus_900": 0}
        cell.update({k: {"match": 0, "ties": 0} for k in READINGS})
        ticks, miss = Counter(), {k: [] for k in MEAN_READINGS}
        for r in used[c]:
            s = score_window(r)
            for k in READINGS:
                cell[k]["match"] += int(s[k])
                cell[k]["ties"] += int(s["tie_" + k])
            for k in MEAN_READINGS:
                if s["miss_bp_" + k] is not None:
                    miss[k].append(s["miss_bp_" + k])
            cell["no_decimals"] += int(s["no_decimals"])
            cell["short_recipe_range"] += int(s["candles_in_recipe"] < 60)
            cell["short_shifted_range"] += int(s["candles_in_shifted"] < 60)
            cell["t_minus_1_mismatch_on_a_tie_one_rule_matches"] += int(s["t_minus_1_one_tie_rule"] is not None)
            cell["end_not_start_plus_900"] += int(window_end(r) != int(r["start"]) + WINDOW_S)
            ticks[str(s["tick_t_minus_1"])] += 1
            if not s["candle_t_minus_1"]:
                total_mism += 1
                if len(mism) < MISMATCH_LIST_CAP:
                    mism.append({"slug": r.get("slug") or slug(c, r["start"]), "coin": c, "end": window_end(r),
                                 "settlement": r.get("settlement"), "decimals": r.get("decimals"),
                                 "candle_t_minus_1": s["close_t_minus_1"], "tickCount_t_minus_1": s["tick_t_minus_1"],
                                 "candle_t": s["close_t"], "tickCount_t": s["tick_t"], "matches_under_one_tie_rule": s["t_minus_1_one_tie_rule"],
                                 "other_readings_that_match": [k for k in READINGS[1:] if s[k]]})
        for k in READINGS:
            cell[k]["share"] = cell[k]["match"] / cell["n"] if cell["n"] else None
        for k in MEAN_READINGS:
            cell[k]["mean_abs_miss_bp"] = sum(miss[k]) / len(miss[k]) if miss[k] else None
        cell["tickCount_at_t_minus_1"] = dict(ticks)
        per[c] = cell
    return {"per_coin": per, "mismatches": mism, "mismatches_total": total_mism, "sample": info,
            "draw": {"seed": seed, "per_coin": n_coin, "universe_per_coin": len(universe()), "verifier_windows_left_out_per_coin": len(verifier_windows()),
                     "first_start": FIRST_START, "last_start": LAST_START, "order": "ascending sha256 of 'seed|coin|start'"},
            "bucket": BUCKET, "choices": CHOICES, "not_done": NOT_DONE}


def verdict(fam: dict, n_coin: int = N_COIN) -> tuple:
    """(verdict, reason). Supported: candle T-1 matches in at least 99.5% of at least `n_coin` windows for each coin, and
    each mean reading matches in under 10% for each coin. Shares are compared as whole numbers, so 497 of 500 fails."""
    per = fam["per_coin"]
    n = sum(per[c]["n"] for c in COINS)
    short = [c for c in COINS if per[c]["n"] < n_coin]

    def counts(k):
        return ", ".join(f"{c.upper()} {per[c][k]['match']} of {per[c]['n']}" for c in COINS)

    total, listed = fam["mismatches_total"], len(fam["mismatches"])
    passed = Counter()
    for c in COINS:
        for k, v in fam["sample"].get(c, {}).items():
            if k.startswith("passed_over_"):
                passed[k[len("passed_over_"):].replace("_", " ")] += v
    tick60 = sum(per[c]["tickCount_at_t_minus_1"].get("60", 0) for c in COINS)
    ties = sum(per[c].get("t_minus_1_mismatch_on_a_tie_one_rule_matches", 0) for c in COINS)
    body = (f"Every candle is the one-second bucket ({BUCKET}) of the index history. The candle stamped T-1 equals the settlement value in {counts('candle_t_minus_1')} windows; the candle stamped T in "
            f"{counts('candle_t')}; the mean of the 60 candles before T (the documented recipe) in {counts('mean_t_minus_60_to_t_minus_1')}; "
            f"the mean of T-59 to T in {counts('mean_t_minus_59_to_t')}. "
            + ("There is no candle T-1 mismatch to list. " if total == 0 else
               f"All {total} candle T-1 mismatches are listed with their tickCount. " if total == listed else
               f"{total} candle T-1 mismatches; the first {listed} are listed with their tickCount and the bundle holds the rest. ")
            + (f"Mismatches that are exact ties one tie rule alone would call a match: {ties}. " if ties else "")
            + f"The candle at T-1 carries tickCount 60 in {tick60} of {n} windows. "
            + ("Passed over in draw order: " + ", ".join(f"{v} windows with {k}" for k, v in sorted(passed.items())) + "."
               if passed else "No drawn window was passed over."))
    tail = " Not done: the optional 100 Kalshi expiration_value rows; child tests are listed in the lane report, not marked void here."
    if short:
        have = ", ".join(f"{c.upper()} {per[c]['n']}" for c in COINS)
        return "inconclusive", (f"{n} settled windows in draw order ({have}), under the registered {n_coin} a coin for {', '.join(x.upper() for x in short)}. "
                                + body + tail)
    t1_fail = [c for c in COINS if 1000 * per[c]["candle_t_minus_1"]["match"] < 995 * per[c]["n"]]
    recipe_fail = [c for c in COINS if any(10 * per[c][k]["match"] >= per[c]["n"] for k in MEAN_READINGS)]
    head = f"{n} settled windows, {n_coin} a coin, drawn by a frozen seed from 2026-10-20 to 2026-12-21 with the verifier's 30 a coin left out. "
    if not t1_fail and not recipe_fail:
        return "supported", head + body + " Both bars are met for every coin: at least 99.5% for the candle at T-1, under 10% for each mean." + tail
    why = []
    if t1_fail:
        why.append(f"the candle T-1 share is under 99.5% for {', '.join(x.upper() for x in t1_fail)}")
    if recipe_fail:
        why.append(f"a mean reading matches in 10% or more for {', '.join(x.upper() for x in recipe_fail)}")
    return "not_supported", head + body + " The bar is not met: " + " and ".join(why) + "." + tail


# ---------------------------------------------------------------------------------------------- the harness

def b20_pmus_index_candle_settlement(archive):
    """T-979: the one-second index candle stamped T-1 against the published settlement value, four coins."""
    miss = _need(archive, [BUNDLE])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {BUNDLE} (rule 9)")
    try:
        rows = [r["value"] if "value" in r and "asset" not in r else r for r in archive.load(BUNDLE)]
    except FileNotFoundError:
        return _out({"missing": [BUNDLE]}, 0, "inconclusive", f"not archived on this machine: {BUNDLE} is a local-only bundle (rule 9)")
    fam = settlement_family(rows)
    v, reason = verdict(fam)
    return _out(fam, sum(c["n"] for c in fam["per_coin"].values()), v, reason)


HARNESSES = {"b20_pmus_index_candle_settlement": b20_pmus_index_candle_settlement}
THEORY_MAP = {"T-979": "b20_pmus_index_candle_settlement"}
BUNDLES = {"b20_pmus_index_candle_settlement": [BUNDLE]}
