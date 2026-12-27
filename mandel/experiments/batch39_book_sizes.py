"""Batch 39, 2026-12-27: size at the best quotes in 5-minute coin books. T-1091 (are bids joined on the thin side worth less?),
T-1092 (does size imbalance call the next price move?) and T-1094 (does the lean after a run grow with the size of the run?).
Written before any size was read.

Readings the registrations left open, fixed here before the read:
 * a missing ask counts as 100c and a missing bid as 0 when a mark or a later price is taken, so windows that ran away stay in;
 * "t of 2.5 after Holm" over three tests: the two-sided p must be a third of that of 2.5 or less, so |t| of 2.87;
 * T-1094's last minute is signed along the run and scaled by the same volatility as the run.
The books are the international venue's, a read-only reference."""

from __future__ import annotations

import math

import numpy as np

from mandel.data.updown5_books import BOOKS, COINS
from mandel.data.updown5_sizes import SIZES
from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch6_surf import _out
from mandel.experiments.batch36_five_minute_books import BIG, LATE, MIN_COINS, NEED, W, WIDE, _say, agreement, directions, leans, load, runs, stat

START, HOLD, REST, SEED = 1775347200, 1777852800, 40, 39      # 2026-04-05 and 2026-05-04, 00:00 UTC
T_HOLM, MIRROR = 2.87, 0.95


def books(archive) -> tuple:
    """{(coin, start): (seconds, quotes[n,4], sizes[n,4])} in the order bid, ask (Up), bid, ask (Down); and the mirror share."""
    px, out, same, both = load(archive), {}, 0, 0
    for r in archive.load(SIZES):
        v = r["value"]
        k = v["coin"], v["t"]
        s, q = px[k][1], px[k][2]
        z = np.array([v["su"], v["sau"], v["sd"], v["sad"]], dtype=np.int64).T.reshape(-1, 4)
        if len(s) != len(v["s"]) or (s != np.array(v["s"], dtype=int)).any():
            raise ValueError(f"{k}: sizes and prices are not the same ticks")
        two = (q > 0).all(axis=1)
        both += int(two.sum())
        same += int((two & (z[:, 0] == z[:, 3]) & (z[:, 2] == z[:, 1])).sum())
        out[k] = (s, q, z)
    return px, out, same / both if both else 0.0


def mark(q, up: int) -> float | None:
    """Mid of one token in cents with a missing side at its worst: no ask is 100c, no bid is 0."""
    b, a = (q[0], q[1]) if up else (q[2], q[3])
    return None if b <= 0 and a <= 0 else (b + (a if a > 0 else 1000)) / 20


def tick(rec, sec: int, late: int = LATE):
    i = int(np.searchsorted(rec[0], sec))
    return i if i < len(rec[0]) and rec[0][i] <= sec + late else None


def imbalance(z, up: int) -> float | None:
    b, a = (z[0], z[1]) if up else (z[2], z[3])
    return float((b - a) / (b + a)) if b + a > 0 else None


def frozen(rec, sec: int) -> bool:
    k = (rec[0] >= sec - 10) & (rec[0] <= sec)
    return bool(k.sum() > 1 and (rec[1][k] == rec[1][k][0]).all() and (rec[2][k] == rec[2][k][0]).all())


def order(rec, up: int) -> dict | None:
    """One bid at the open: the row, or None when no quiet two-sided book shows up from second 6 to 15."""
    s, q, z = rec
    b, a = (0, 1) if up else (2, 3)
    for i in np.flatnonzero((s >= 6) & (s <= 15)):
        if 0 < q[i, b] < q[i, a] and q[i, a] - q[i, b] <= WIDE:
            break
    else:
        return None
    sec, bid = int(s[i]), int(q[i, b])
    j = tick(rec, sec - 1, 0)
    size = None if j is None else imbalance(z[j], up)
    if size is None or frozen(rec, sec):
        return None
    out = {"sec": sec, "price": bid / 10, "I": size, "accepted": False, "value": None, "filled": False, "fill": None}
    live, later = tick(rec, sec + 1), tick(rec, sec + 60)
    if live is None or not (q[live, a] <= 0 or q[live, a] > bid):
        return out
    out["accepted"] = True
    if later is not None and (m := mark(q[later], up)) is not None:
        out["value"] = m - bid / 10
    hit = np.flatnonzero((s > s[live]) & (s <= s[live] + REST) & (q[:, a] > 0) & (q[:, a] <= bid))
    if len(hit):
        out["filled"], e = True, tick(rec, int(s[hit[0]]) + 60)
        if e is not None and (m := mark(q[e], up)) is not None:
            out["fill"] = m - bid / 10
    return out


def gap(low: list, high: list) -> dict:
    """Mean of low less mean of high, rows (window time, value), error clustered by window time over both groups."""
    if len(low) < 2 or len(high) < 2:
        return {"n": len(low) + len(high)}
    t = np.array([r[0] for r in low + high])
    x = np.array([r[1] for r in low + high], dtype=float)
    lo = np.arange(len(x)) < len(low)
    a, b = x[lo].mean(), x[~lo].mean()
    u = np.where(lo, (x - a) / lo.sum(), -(x - b) / (~lo).sum())
    _, k = np.unique(t, return_inverse=True)
    se = float(np.sqrt((np.bincount(k, u) ** 2).sum()))
    return {"n": len(x), "low_c": float(a), "high_c": float(b), "mean_c": float(a - b), "t": float((a - b) / se) if se else 0.0}


def thin_side(rec: dict, run: dict | None = None) -> dict:
    """T-1091. rec: {(coin, start): (seconds, quotes, sizes)}."""
    rng = np.random.default_rng(SEED)
    rows, lost, prior = [], 0, {}
    for c, t in sorted(rec):
        up = int(rng.integers(2))
        if t < START:
            continue
        o = order(rec[c, t], up)
        if o is None:
            lost += 1
            continue
        before = rec.get((c, t - W))
        j = None if before is None else tick(before, o["sec"] - 1, 0)
        rows.append({**o, "c": c, "t": t, "placebo": None if j is None else imbalance(before[2][j], up)})
    use = [r for r in rows if r["accepted"] and r["value"] is not None]
    out = {"orders": len(rows), "no_order": lost, "accepted": sum(r["accepted"] for r in rows), "no_mark": sum(r["accepted"] and r["value"] is None for r in rows)}

    def cut(v, key, fit):
        lim = {c: np.quantile([r[key] for r in fit if r["c"] == c], [1 / 3, 2 / 3]) for c in {r["c"] for r in fit}}
        return [(r, -1 if r[key] <= lim[r["c"]][0] else 1 if r[key] >= lim[r["c"]][1] else 0) for r in v if r["c"] in lim]
    fit, held = [r for r in use if r["t"] < HOLD], [r for r in use if r["t"] >= HOLD]
    lab = cut(held, "I", fit)
    diff = lambda v, f: gap(*[[(r["t"], r[f]) for r, g in v if g == s and r[f] is not None] for s in (-1, 1)])
    out["held_out"], out["fit"] = diff(lab, "value"), diff(cut(fit, "I", fit), "value")
    out["held_out_big3"] = diff([x for x in lab if x[0]["c"] in BIG], "value")
    out["held_out_strict_fills"] = diff(lab, "fill")
    out["placebo"] = diff(cut([r for r in held if r["placebo"] is not None], "placebo", [r for r in fit if r["placebo"] is not None]), "value")
    kept = [(r["t"], (r["fill"] or 0.0) if r["filled"] else 0.0) for r, g in lab if g >= 0]
    out["kept_bids_strict_per_order"] = stat(kept)
    e = np.quantile([r["I"] for r in fit], np.arange(1, 10) / 10)
    ten = [[r for r in held if int(np.searchsorted(e, r["I"], side="right")) == d] for d in range(10)]
    out["tenths"] = [{"n": len(v), "fill_pct": 100 * float(np.mean([r["filled"] for r in v])), "per_fill_c": float(np.mean([r["fill"] for r in v if r["fill"] is not None] or [np.nan])), "per_order_c": float(np.mean([r["value"] for r in v]))} for v in ten if v]
    if run is not None:
        rev = [r for r in (dict(order(rec[k], 1 - run[k][1]) or {}, t=k[1], c=k[0]) for k in sorted(rec) if k[1] >= HOLD and (run[k][0] or 0) >= 3) if r.get("value") is not None]
        out["after_runs"] = diff(cut(rev, "I", fit), "value")
    return out


def b39_thin_side(archive):
    miss = _need(archive, [BOOKS, SIZES])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    px, rec, same = books(archive)
    if same < MIRROR:
        return _out({"mirror_share": same}, 0, "inconclusive", f"the mirror gate failed: sizes of the two tokens agree in {100 * same:.1f}% of two-sided seconds, 95% needed. No result was read")
    f = {"mirror_share": same, **thin_side(rec, runs(px))}
    h, a, b, s = f["held_out"], f["fit"], f["held_out_big3"], f["held_out_strict_fills"]
    n = sum(d["n"] for d in f["tenths"])
    ok = h.get("mean_c", 0) <= -1 and h["t"] <= -T_HOLM and all(x.get("mean_c", 0) < 0 for x in (a, b, s))
    return _out(f, n, "inconclusive" if n < 12000 else "supported" if ok else "not_supported",
                f"bids joined on the thin side less those on the thick side, 60 s later, held-out days: {_say(h)} (thin {h['low_c']:+.2f}c, thick {h['high_c']:+.2f}c); fit days {_say(a)}; BTC, ETH and SOL {_say(b)}; "
                f"strict fills {_say(s)}; placebo {_say(f['placebo'])}. Bids kept by the skip, strict fills, per order: {_say(f['kept_bids_strict_per_order'])}. Sizes mirror in {100 * same:.1f}% of seconds. Reference venue only")


# ---------------------------------------------------------------------------------------------------- T-1092
def auc(x: np.ndarray, y: np.ndarray) -> float:
    """Chance that an up-move look has the larger x than a down-move look, ties counted half."""
    p, n = int(y.sum()), int((~y).sum())
    if not p or not n:
        return float("nan")
    _, inv, cnt = np.unique(x, return_inverse=True, return_counts=True)
    rank = np.cumsum(cnt) - (cnt - 1) / 2
    return float((rank[inv][y].sum() - p * (p + 1) / 2) / (p * n))


def looks(rec: dict) -> tuple:
    rng = np.random.default_rng(SEED + 1)
    rows, still, none = [], 0, 0
    for c, t in sorted(rec):
        sec = int(rng.integers(5, 61))
        if t < START or c not in BIG:
            continue
        s, q, z = rec[c, t]
        i = tick(rec[c, t], sec, 0)
        if i is None or not 0 < q[i, 0] < q[i, 1] or q[i, 1] - q[i, 0] > WIDE or frozen(rec[c, t], sec) or imbalance(z[i], 1) is None:
            none += 1
            continue
        m = [mark(x, 1) for x in q]
        after = next((m[j] - m[i] for j in range(i + 1, len(s)) if s[j] <= sec + 10 and m[j] is not None and m[j] != m[i]), None)
        if after is None:
            still += 1
            continue
        last = next((m[i] - m[j] for j in range(i - 1, -1, -1) if m[j] is not None and m[j] != m[i]), 0.0)
        old = rec.get((c, t - W))
        j = None if old is None else tick(old, sec, 0)
        rows.append({"c": c, "t": t, "I": imbalance(z[i], 1), "up": after > 0, "move": after, "last": last, "mid": m[i], "half_spread": (q[i, 1] - q[i, 0]) / 20, "placebo": None if j is None else imbalance(old[2][j], 1)})
    return rows, still, none


def area(rows: list, key: str = "I", draws: int = 1000) -> dict:
    rows = [r for r in rows if r[key] is not None]
    x, y = np.array([r[key] for r in rows], dtype=float), np.array([r["up"] for r in rows], dtype=bool)
    out = {"n": len(rows), "area": auc(x, y)}
    if draws and rows:
        day = np.array([r["t"] // 86400 for r in rows])
        by = [np.flatnonzero(day == d) for d in np.unique(day)]
        rng = np.random.default_rng(SEED + 2)
        v = [auc(x[k], y[k]) for k in (np.concatenate([by[i] for i in rng.integers(0, len(by), len(by))]) for _ in range(draws))]
        out["low95"], out["high95"] = (float(z) for z in np.nanquantile(v, [0.025, 0.975]))
    return out


def next_move(rec: dict) -> dict:
    rows, still, none = looks(rec)
    held, fit = [r for r in rows if r["t"] >= HOLD], [r for r in rows if r["t"] < HOLD]
    out = {"looks_with_a_move": len(rows), "no_move_in_10_s": still, "no_book": none}
    for c in BIG:
        v = [r for r in held if r["c"] == c]
        out[c] = {**area(v), "fit": area([r for r in fit if r["c"] == c], draws=0)["area"], "last_up": area([r for r in v if r["last"] > 0], draws=0), "last_down": area([r for r in v if r["last"] < 0], draws=0),
                  "last_move": area([dict(r, I=r["last"]) for r in v], draws=0)["area"], "placebo": area(v, "placebo", 0)["area"]}
    if held:
        e = np.quantile([r["I"] for r in held], np.arange(1, 10) / 10)
        k = np.searchsorted(e, [r["I"] for r in held], side="right")
        out["move_by_tenth_c"] = [float(np.mean([r["move"] for r, d in zip(held, k) if d == j] or [np.nan])) for j in range(10)]
        out["half_spread_c"], out["taker_fee_c"] = float(np.mean([r["half_spread"] for r in held])), float(np.mean([0.0695 * r["mid"] * (100 - r["mid"]) / 100 for r in held]))
    out["n"] = len(held)
    return out


def b39_next_move(archive):
    miss = _need(archive, [BOOKS, SIZES])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    _, rec, same = books(archive)
    if same < MIRROR:
        return _out({"mirror_share": same}, 0, "inconclusive", f"the mirror gate failed: sizes of the two tokens agree in {100 * same:.1f}% of two-sided seconds, 95% needed. No result was read")
    f = {"mirror_share": same, **next_move(rec)}
    ok = all(f[c]["area"] >= 0.55 and f[c]["low95"] > 0.52 and min(f[c]["last_up"]["area"], f[c]["last_down"]["area"]) > 0.52 for c in BIG)
    thin = f["n"] < 9000 or min(f[c]["n"] for c in BIG) < 3000
    each = "; ".join(f"{c.upper()} {f[c]['area']:.3f} ({f[c]['low95']:.3f} to {f[c]['high95']:.3f}, n {f[c]['n']}; after an up move {f[c]['last_up']['area']:.3f}, after a down move {f[c]['last_down']['area']:.3f}; placebo {f[c]['placebo']:.3f})" for c in BIG)
    return _out(f, f["n"], "inconclusive" if thin else "supported" if ok else "not_supported",
                f"area under the curve of size imbalance for the next price move, held-out days: {each}. Mean move {f['move_by_tenth_c'][0]:+.2f}c in the lowest tenth and {f['move_by_tenth_c'][-1]:+.2f}c in the highest, "
                f"beside half a spread of {f['half_spread_c']:.2f}c and a taker fee of {f['taker_fee_c']:.2f}c. Sizes mirror in {100 * same:.1f}% of seconds. Reference venue only")


# ---------------------------------------------------------------------------------------------------- T-1094
def closes(archive) -> dict:
    """{coin: {time: price of the minute that closed then}}"""
    out: dict = {}
    for c in MIN_COINS:
        for m in ("03", "04", "05"):
            for r in archive.load(f"coinbase-1m-{c}-USD-2026-{m}"):
                if r["value"].get("close"):
                    out.setdefault(c.lower(), {})[int(r["value"]["t"]) + 60] = float(r["value"]["close"])
    return out


def run_size(p: dict, t: int, n: int) -> tuple | None:
    """(move over the run in units of its expected size, last minute along the run in the same volatility). None when a price is missing."""
    a = t - n * W
    back = [p.get(a - i * W) for i in range(289)]
    if None in back or not (p.get(t) and p.get(t - 60)):
        return None
    vol = math.sqrt(float(np.mean(np.diff(np.log(back)) ** 2)))
    move = math.log(p[t] / p[a])
    return (abs(move) / (vol * math.sqrt(n)), math.copysign(1, move) * math.log(p[t] / p[t - 60]) / vol) if vol > 0 and move else None


def size_effect(rows: list, price: dict) -> dict:
    use, lost = [], 0
    for r in rows:
        if r["c"] not in price:
            continue
        z = run_size(price[r["c"]], r["t"], r["n"])
        lost += z is None
        if z:
            use.append({**r, "size": z[0], "last": z[1], "len": min(r["n"], 5)})
    cells: dict = {}
    for r in use:
        cells.setdefault((r["c"], r["len"]), []).append(r)
    for v in cells.values():
        lim = np.quantile([r["size"] for r in v], [1 / 3, 2 / 3])
        for r in v:
            r["third"] = int(r["size"] > lim[0]) + int(r["size"] > lim[1])

    def fit(v):
        if len(v) < 50:
            return {"n": len(v)}
        coins, lens = sorted({r["c"] for r in v}), sorted({r["len"] for r in v})
        X = np.array([[1.0, r["third"] == 2, r["third"] == 1, r["last"], *(r["c"] == c for c in coins[1:]), *(r["len"] == k for k in lens[1:])] for r in v], dtype=float)
        y = np.array([r["mid"] for r in v])
        inv = np.linalg.pinv(X.T @ X)
        beta = inv @ X.T @ y
        _, k = np.unique([r["t"] for r in v], return_inverse=True)
        g = np.zeros((k.max() + 1, X.shape[1]))
        np.add.at(g, k, X * (y - X @ beta)[:, None])
        se = math.sqrt((inv @ (g.T @ g) @ inv)[1, 1])
        return {"n": len(v), "mean_c": float(beta[1]), "t": float(beta[1] / se), "last_minute_c_per_vol": float(beta[3])}
    half = (min(r["t"] for r in use) + max(r["t"] for r in use)) / 2 if use else 0
    third = lambda k: [r for r in use if r["third"] == k]
    return {"judged": fit(use), "halves": [fit([r for r in use if r["t"] < half]), fit([r for r in use if r["t"] >= half])], "no_candles": lost,
            "raw": gap([(r["t"], r["mid"]) for r in third(2)], [(r["t"], r["mid"]) for r in third(0)]),
            "settled_less_mid_by_third": [stat([(r["t"], r["won"] - r["mid"]) for r in third(k) if r["won"] is not None]) for k in (0, 1, 2)], "mid_by_third_c": [float(np.mean([r["mid"] for r in third(k)])) if third(k) else None for k in (0, 1, 2)]}


def b39_run_size(archive):
    miss = _need(archive, NEED)
    if miss:
        return _out({"missing": miss[:5]}, 0, "inconclusive", f"not archived: {len(miss)} bundles (rule 9)")
    win = load(archive)
    ts = [t for _, t in win]
    drop, _, _ = agreement(win, directions(archive, min(ts), max(ts) + W))
    f = size_effect(leans(win, runs(win), drop)["rows"], closes(archive))
    j, h = f["judged"], f["halves"]
    ok = j.get("mean_c", 0) >= 0.5 and j["t"] >= 2.5 and all(x.get("mean_c", 0) > 0 for x in h)
    s = f["settled_less_mid_by_third"]
    return _out(f, j["n"], "inconclusive" if j["n"] < 9000 else "supported" if ok else "not_supported",
                f"the reversal side opens {_say(j)} dearer after the third of runs with the largest moves than after the smallest, coin, run length and last minute held fixed; halves {h[0]['mean_c']:+.2f}c and {h[1]['mean_c']:+.2f}c; raw {_say(f['raw'])}. "
                f"Result less the opening mid by third, smallest first: {', '.join(_say(x) for x in s)}. Reference venue only")


HARNESSES = {"b39_thin_side": b39_thin_side, "b39_next_move": b39_next_move, "b39_run_size": b39_run_size}
THEORY_MAP = {"T-1091": "b39_thin_side", "T-1092": "b39_next_move", "T-1094": "b39_run_size"}
BUNDLES = {"b39_thin_side": [BOOKS, SIZES], "b39_next_move": [BOOKS, SIZES], "b39_run_size": NEED}
