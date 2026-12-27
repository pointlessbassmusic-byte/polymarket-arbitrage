"""Batch 41, 2026-12-27. Two groups of registered tests, written before any of their results was read.

Resting bids in 5-minute coin books (international venue, a read-only reference): T-1095 (cancel when our side goes thin), T-1117 stage 1
(are bids joined in wide books worth less?), T-1119 (is a bid safe once a wide book has narrowed?).
Bond funds around the month end: T-1100, T-1101 (VCIT hedged with IEF and SPY), T-1102 (day leg against night leg), T-1105 (MBB).

Readings the registrations left open, fixed here before the read:
 * T-1095: the trigger is looked for from the second after the bid goes live until the bid fills or 40 s are over, so an order that fills first
   has no cancel time, and it hands that lack on when another order draws it. A cancel after the 40 s changes nothing.
 * T-1117 and T-1119: the side is drawn once a window from a fixed seed; the bid must still be a maker one second later, else it was never placed.
   Bands are 10c of the bid price. A missing ask counts as 100c and a missing bid as 0 in every mark.
 * T-1119: a case needs a two-sided book at second 5; a control must be two-sided and under 5c at every second shown from 5 to the join.
 * Holm over two tests: the better p must be under half its bar, the other under the bar. For a t bar of 2.5 that is 2.73.
 * T-1100: the sessions outside a window are those that follow it, up to the next window, with the beta set at its entry. Returns are not over cash.
 * T-1102: a leg's own mean is taken over all sessions that are not the last of a month, 2003-12 to 2026-11.
 * No calendar of 8:30 releases or bond-market early closes is on disk, so those reported rows are left out and said to be."""

from __future__ import annotations

import numpy as np

from mandel.data.updown5_books import BOOKS
from mandel.data.updown5_sizes import SIZES
from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch36_five_minute_books import _say, load, stat
from mandel.experiments.batch39_book_sizes import HOLD, MIRROR, REST, START, T_HOLM, books, mark, order, tick
from mandel.experiments.batch6_surf import _out

SEED, DRAWS, T_TWO, QUARTER, END = 41, 200, 2.73, 900, 125


# ---------------------------------------------------------------------------------------------------- T-1095
def thin_trigger(rec, up: int, o: dict, share: float = 0.25) -> tuple:
    """(seconds from the live second to the fill or None, to the trigger or None) of an order from batch 39's ``order``."""
    s, q, z = rec
    b, a = (0, 1) if up else (2, 3)
    bid, live = round(o["price"] * 10), int(s[tick(rec, o["sec"] + 1)])
    late = (s > live) & (s <= live + REST)
    hit = s[late & (q[:, a] > 0) & (q[:, a] <= bid)]
    fill = int(hit[0]) - live if len(hit) else None
    both = z[:, b] + z[:, a]
    low = s[late & (q[:, b] == bid) & (both > 0) & (z[:, b] <= share * both)]
    low = low[low < hit[0]] if len(hit) else low
    return fill, int(low[0]) - live if len(low) else None


def cancel_gain(rows: list, delay: int, rng) -> list:
    """rows: c, t, fill, trig, v (cents if filled). One (window, own rule less random cancel, own rule less none) an order."""
    out = []
    for c in sorted({r["c"] for r in rows}):
        k = [r for r in rows if r["c"] == c]
        fill = np.array([np.inf if r["fill"] is None else r["fill"] for r in k])
        stop = np.array([np.inf if r["trig"] is None else r["trig"] + delay for r in k])
        v = np.array([r["v"] for r in k], dtype=float)
        val = lambda st: np.where(np.isfinite(fill) & (fill <= st), v, 0.0)
        own, rand = val(stop), np.mean([val(stop[rng.integers(len(k), size=len(k))]) for _ in range(DRAWS)], axis=0)
        out += [(r["t"], float(x), float(y), float(z)) for r, x, y, z in zip(k, own, rand, val(np.full(len(k), np.inf)))]
    return out


def cancel_test(rec: dict) -> dict:
    side, rows, no_mark = np.random.default_rng(SEED), [], 0
    for c, t in sorted(rec):
        up = int(side.integers(2))
        o = order(rec[c, t], up) if t >= START else None
        if o is None or not o["accepted"]:
            continue
        if o["filled"] and o["fill"] is None:
            no_mark += 1
            continue
        f, g = thin_trigger(rec[c, t], up, o)
        rows.append({"c": c, "t": t, "fill": f, "trig": g, "v": o["fill"] if o["filled"] else 0.0, "value": o["value"]})
    out: dict = {"orders": len(rows), "filled_without_a_mark": no_mark}
    for name, part in (("held_out", [r for r in rows if r["t"] >= HOLD]), ("fit", [r for r in rows if r["t"] < HOLD])):
        d = {"orders": len(part), "triggered_pct": 100 * float(np.mean([r["trig"] is not None for r in part] or [0])), "filled_pct": 100 * float(np.mean([r["fill"] is not None for r in part] or [0]))}
        for delay in (1, 2, 5):
            g = cancel_gain(part, delay, np.random.default_rng(SEED + delay))
            d[f"over_random_{delay}s"], d[f"over_none_{delay}s"] = stat([(t, a - b) for t, a, b, _ in g]), stat([(t, a - n) for t, a, _, n in g])
            if delay == 2:
                d["rule_per_order"], d["none_per_order"] = stat([(t, a) for t, a, _, _ in g]), stat([(t, n) for t, _, _, n in g])
        gone = [r for r in part if r["trig"] is not None and r["fill"] is not None and r["fill"] > r["trig"] + 2]
        d["removed_fills"] = stat([(r["t"], r["v"]) for r in gone])
        d["triggered_if_all_filled"] = stat([(r["t"], r["value"]) for r in part if r["trig"] is not None and r["value"] is not None])
        d["by_coin"] = {c: stat([(t, a - b) for t, a, b, _ in cancel_gain([r for r in part if r["c"] == c], 2, np.random.default_rng(SEED))]) for c in sorted({r["c"] for r in part})}
        out[name] = d
    return out


def b41_thin_cancel(archive):
    miss = _need(archive, [BOOKS, SIZES])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    _, rec, same = books(archive)
    if same < MIRROR:
        return _out({"mirror_share": same}, 0, "inconclusive", f"the mirror gate failed ({100 * same:.1f}%). No result was read")
    f = {"mirror_share": same, **cancel_test(rec)}
    h, a = f["held_out"], f["fit"]
    g, n = h["over_random_2s"], h["orders"]
    ok = g.get("mean_c", 0) >= 0.3 and g["t"] >= T_HOLM and a["over_random_2s"]["mean_c"] > 0 and h["removed_fills"].get("mean_c", 0) < 0
    return _out(f, n, "inconclusive" if n < 12000 else "supported" if ok else "not_supported",
                f"cancelling two seconds after our side goes thin, against the same cancels at random, held-out days: {_say(g)} an order; fit days {_say(a['over_random_2s'])}. "
                f"{h['triggered_pct']:.0f}% of orders trigger; fills removed were worth {_say(h['removed_fills'])}. Rule's own result {_say(h['rule_per_order'])} an order, no cancel {_say(h['none_per_order'])}. "
                f"Delay 1 s {_say(h['over_random_1s'])}, 5 s {_say(h['over_random_5s'])}. Worst-case fills, reference venue only")


# ---------------------------------------------------------------------------------------------------- T-1117, T-1119
def rest(s, q, up: int, at: int) -> dict | None:
    """One contract joined at the best bid shown at second ``at``, live a second later, 40 s, marked 60 s after the fill or at second 125."""
    b, a = (0, 1) if up else (2, 3)
    i = int(np.searchsorted(s, at))
    if i >= len(s) or s[i] != at or not 0 < q[i, b] < q[i, a]:
        return None
    bid = int(q[i, b])
    j = int(np.searchsorted(s, at + 1))
    if j >= len(s) or s[j] > at + 4 or 0 < q[j, a] <= bid:
        return None
    out = {"bid": bid, "width": int(q[i, a] - bid), "filled": False, "v": 0.0}
    hit = np.flatnonzero((s > s[j]) & (s <= s[j] + REST) & (q[:, a] > 0) & (q[:, a] <= bid))
    if len(hit):
        out["filled"], out["v"] = True, None
        e = int(np.searchsorted(s, min(int(s[hit[0]]) + 60, END)))
        if e < len(s) and s[e] <= END + 3 and (m := mark(q[e], up)) is not None:
            out["v"] = m - bid / 10
    return out


def within(rows: list, by, cluster: int) -> dict:
    """rows: t, x (True or False), y, plus the keys of ``by``: difference x less not-x inside the strata, clustered by blocks of time."""
    if not rows:
        return {"n": 0}
    _, g = np.unique([str(by(r)) for r in rows], return_inverse=True)
    x, y, k = np.array([r["x"] for r in rows], float), np.array([r["y"] for r in rows], float), np.bincount(g)
    x -= (np.bincount(g, x) / k)[g]
    y -= (np.bincount(g, y) / k)[g]
    if (x * x).sum() < 1e-9:
        return {"n": len(rows)}
    b = (x * y).sum() / (x * x).sum()
    _, c = np.unique([r["t"] // cluster for r in rows], return_inverse=True)
    se = float(np.sqrt((np.bincount(c, x * (y - b * x)) ** 2).sum()) / (x * x).sum())
    return {"n": len(rows), "n_x": int(sum(bool(r["x"]) for r in rows)), "mean_c": float(b), "t": float(b / se) if se else 0.0}


def width_rows(px: dict) -> list:
    side, rows = np.random.default_rng(SEED), []
    for c, t in sorted(px):
        up = int(side.integers(2))
        if c not in ("eth", "sol", "xrp") or t < START:
            continue
        s, q = px[c, t][1:3]
        at = next((int(k) for k in s[(s >= 5) & (s <= 8)]), None)
        o = None if at is None else rest(s, q, up, at)
        if o and o["v"] is not None:
            rows.append({"c": c, "t": t, "day": t // 86400, "band": o["bid"] // 100, "y": o["v"], "w": o["width"], "filled": o["filled"]})
    return rows


def width_test(px: dict) -> dict:
    rows = width_rows(px)
    key = lambda r: (r["c"], r["day"], r["band"])
    use = [dict(r, x=r["w"] >= 40) for r in rows if r["w"] >= 40 or r["w"] <= 20]
    out = {"orders": len(rows), "wide_less_narrow": within(use, key, QUARTER), "by_coin": {c: within([r for r in use if r["c"] == c], key, QUARTER) for c in ("eth", "sol", "xrp")},
           "held_out": within([r for r in use if r["t"] >= HOLD], key, QUARTER), "by_width": {}}
    rng, mix = np.random.default_rng(SEED + 1), {}
    for i, r in enumerate(use):
        mix.setdefault((r["c"], r["day"]), []).append(i)
    sh = [dict(r) for r in use]
    for v in mix.values():
        for i, j in zip(v, rng.permutation(v)):
            sh[i]["x"] = use[j]["x"]
    out["shuffled"] = within(sh, key, QUARTER)
    for lab, lo, hi in (("1c", 0, 10), ("2-3c", 11, 30), ("4-5c", 31, 50), ("6-10c", 51, 100), ("over 10c", 101, 1000)):
        v = [r for r in rows if lo <= r["w"] <= hi]
        out["by_width"][lab] = {**stat([(r["t"] // QUARTER, r["y"]) for r in v]), "filled_pct": 100 * float(np.mean([r["filled"] for r in v] or [0]))}
    return out


def b41_wide_join(archive):
    miss = _need(archive, [BOOKS])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    f = width_test(load(archive))
    d = f["wide_less_narrow"]
    stop = d.get("mean_c", 0) > 0 and d["t"] > 2.5
    return _out(f, d["n"], "not_supported" if stop else "inconclusive",
                f"stage 1, fills only when the ask comes down to us: bids joined in books 4c or wider less those at 2c or narrower {_say(d)} an order; held-out days {_say(f['held_out'])}; "
                + ", ".join(f"{c} {_say(v)}" for c, v in f["by_coin"].items()) + f"; shuffled widths {_say(f['shuffled'])}. "
                + ("Wide books do better, so the test stops here" if stop else "The judged stage 2, with fills counted from public prints, has not been read"))


def second_five(s, q) -> int | None:
    """Spread at second 5 in tenths of a cent, None without a two-sided book there."""
    i = int(np.searchsorted(s, 5))
    return int(q[i, 1] - q[i, 0]) if i < len(s) and s[i] == 5 and 0 < q[i, 0] < q[i, 1] else None


def narrow_seconds(s, q) -> list:
    """Seconds from 8 to 60 that end three straight seconds at 3c or less."""
    ok = {int(a) for a, b in zip(s, q) if 0 < b[0] < b[1] and b[1] - b[0] <= 30}
    return [k for k in range(8, 61) if {k, k - 1, k - 2} <= ok]


def narrowed_test(px: dict, coins=("sol", "xrp")) -> dict:
    side, W, cases = np.random.default_rng(SEED + 2), {}, []
    wide = {c: 0 for c in coins}
    never = dict(wide)
    for c, t in sorted(px):
        up = int(side.integers(2))
        if c not in coins or t < START:
            continue
        s, q = px[c, t][1:3]
        w = second_five(s, q)
        if w is None:
            continue
        good = narrow_seconds(s, q)
        if w >= 50:
            wide[c] += 1
            never[c] += not good
            if good and (o := rest(s, q, up, good[0])) and o["v"] is not None:
                cases.append((c, t, good[0], o))
        elif w <= 30:
            k = s >= 5
            bad = s[k & ~((q[:, 0] > 0) & (q[:, 1] > q[:, 0]) & (q[:, 1] - q[:, 0] < 50))]
            W[c, t] = (s, q, up, {g for g in good if not len(bad) or g < bad[0]}, {})
    rows, alone = [], 0
    for c, t, at, o in cases:
        v = []
        for u in range(t - 43200, t + 43201, 300):
            m = W.get((c, u))
            if m is None or at not in m[3]:
                continue
            if at not in m[4]:
                m[4][at] = rest(m[0], m[1], m[2], at)
            p = m[4][at]
            if p and p["v"] is not None and p["bid"] // 100 == o["bid"] // 100:
                v.append(p)
        if not v:
            alone += 1
            continue
        rows.append({"c": c, "t": t, "at": at, "d": o["v"] - float(np.mean([p["v"] for p in v])), "own": o["v"], "filled": o["filled"], "their_fill": float(np.mean([p["filled"] for p in v])), "controls": len(v)})
    pick = lambda f, key="d": stat([(r["t"] // QUARTER, r[key]) for r in rows if f(r)])
    return {"cases": len(cases), "no_control": alone, "wide_at_5s": wide, "never_narrowed_pct": {c: 100 * never[c] / max(wide[c], 1) for c in coins}, "difference": pick(lambda r: True),
            "by_coin": {c: pick(lambda r, c=c: r["c"] == c) for c in coins}, "fit": pick(lambda r: r["t"] < HOLD), "held_out": pick(lambda r: r["t"] >= HOLD), "by_day_cluster": stat([(r["t"] // 86400, r["d"]) for r in rows]),
            "own_per_order": pick(lambda r: True, "own"), "filled_pct": 100 * float(np.mean([r["filled"] for r in rows] or [0])), "controls_filled_pct": 100 * float(np.mean([r["their_fill"] for r in rows] or [0])),
            "median_join_second": float(np.median([r["at"] for r in rows] or [0])), "median_controls": float(np.median([r["controls"] for r in rows] or [0]))}


def b41_after_narrow(archive):
    miss = _need(archive, [BOOKS])
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    f = narrowed_test(load(archive))
    d, n = f["difference"], f["difference"]["n"]
    ok = d.get("mean_c", 0) <= -0.5 and d["t"] <= -T_TWO and all(v.get("mean_c", 0) < 0 for v in f["by_coin"].values())
    low = d["mean_c"] - 1.96 * abs(d["mean_c"] / d["t"]) if d.get("t") else None
    f["low95_c"] = low
    return _out(f, n, "inconclusive" if n < 3000 else "supported" if ok else "not_supported",
                f"bids joined after a wide book narrowed less bids in books that were never wide, same coin, second and price band: {_say(d)} an order; " + ", ".join(f"{c} {_say(v)}" for c, v in f["by_coin"].items())
                + f". Filled {f['filled_pct']:.0f}% against {f['controls_filled_pct']:.0f}%. Their own result {_say(f['own_per_order'])}. "
                + ("The 95% interval lies above -0.5c: waiting is safe. " if low is not None and low > -0.5 else "") + "Reference venue only")


# ---------------------------------------------------------------------------------------------------- bonds
def panel(archive, names: tuple) -> dict:
    """Dates that every fund has, with close to close returns on adjusted closes, raw day returns, and the last session of each month on SPY's calendar."""
    P = {}
    for s in dict.fromkeys(names + ("SPY",)):
        P[s] = {r["observed_at"][:10]: r["value"] for r in archive.load(f"daily-history-{s}") if r["value"].get("adjclose") and r["value"].get("open")}
    D = sorted(set.intersection(*(set(P[s]) for s in names)))
    spy = sorted(P["SPY"])
    last = {a for a, b in zip(spy, spy[1:]) if a[:7] != b[:7]}
    return {"D": D, "last": [d in last for d in D], "C": {s: np.r_[np.nan, np.diff(np.log([P[s][d]["adjclose"] for d in D]))] for s in names},
            "DAY": {s: np.array([np.log(P[s][d]["close"] / P[s][d]["open"]) for d in D]) for s in names}, "O": {s: np.array([P[s][d]["open"] for d in D]) for s in names}, "RAW": {s: np.array([P[s][d]["close"] for d in D]) for s in names}}


def betas(y, X, end: int, n: int = 252):
    """Slopes of y on X's columns over the n sessions that end at ``end``; None when a return is missing."""
    k = slice(end - n + 1, end + 1)
    if end - n + 1 < 1 or not np.isfinite(y[k]).all():
        return None
    return np.linalg.lstsq(np.column_stack([np.ones(n), X[k]]), y[k], rcond=None)[0][1:]


def boot(x: np.ndarray, block: int = 3, draws: int = 5000) -> float:
    """One-sided p that the mean is above zero, circular blocks."""
    n, rng = len(x), np.random.default_rng(SEED)
    k = -(-n // block)
    i = (rng.integers(n, size=(draws, k, 1)) + np.arange(block)).reshape(draws, -1)[:, :n] % n
    return float(((x[i].mean(1) - x.mean()) >= x.mean()).mean())


def boot_gap(x: np.ndarray, lab: np.ndarray, block: int = 21, draws: int = 5000) -> float:
    """One-sided p that mean(x where lab is 1) less mean(x where lab is 0) is above zero; other labels ride along. Circular blocks of sessions."""
    n, rng, d = len(x), np.random.default_rng(SEED), x[lab == 1].mean() - x[lab == 0].mean()
    k, c = -(-n // block), 0
    for _ in range(draws):
        i = (rng.integers(n, size=(k, 1)) + np.arange(block)).ravel()[:n] % n
        a, b = x[i], lab[i]
        c += (a[b == 1].mean() - a[b == 0].mean()) - d >= d
    return c / draws


def credit(p: dict, fund: str, lo: str, hi: str, hedge=("IEF", "SPY")) -> dict:
    """T-1100 and T-1101 on one fund: a row a month (month, window, outside mean, first session), and the residual of each session."""
    y, X, D = p["C"][fund], np.column_stack([p["C"][h] for h in hedge]), p["D"]
    ends = [i for i, z in enumerate(p["last"]) if z]
    rows, res, lab, per = [], [], [], {k: [] for k in range(-3, 6)}
    for n, T in enumerate(ends):
        nxt = ends[n + 1] - 4 if n + 1 < len(ends) else len(D) - 1
        if not lo <= D[T][:7] <= hi or T + 5 >= len(D):
            continue
        w, f = betas(y, X, T - 4), betas(y, X, T)
        if w is None or f is None:
            continue
        r = (y - X @ w) * 1e4
        out = r[T + 6:nxt + 1]
        rows.append((D[T][:7], r[T - 3:T + 6].sum(), out.mean() if len(out) else np.nan, r[T], r[T - 3:T + 6].sum() - r[T]))
        g = (y - X @ f) * 1e4                                       # from the first session on, the beta that ends at the month end
        for k in range(1, 6):
            per[k].append(g[T + k])
        for k in range(-3, 1):
            per[k].append(r[T + k])
        for i in range(T + 1, min(nxt + 1, len(D))):
            res.append(g[i])
            lab.append(1 if i == T + 1 else 2 if i <= T + 5 else 0)
    return {"rows": rows, "x": np.array(res), "lab": np.array(lab), "per": {k: float(np.mean(v)) for k, v in per.items() if v}}


def _half(rows, f, cut="2018-12"):
    return [float(np.nanmean([f(r) for r in rows if (r[0] <= cut) == s])) if any((r[0] <= cut) == s for r in rows) else None for s in (True, False)]


def window_test(c: dict) -> dict:
    r = [x for x in c["rows"] if np.isfinite(x[2])]
    a = np.array([x[1] - 9 * x[2] for x in r])
    return {"months": len(r), "a_bp": float(a.mean()), "a_p": boot(a), "a_halves": _half(r, lambda x: x[1] - 9 * x[2]), "b_net_bp": float(np.mean([x[1] for x in r])) - 5, "without_last_session_net_bp": float(np.mean([x[4] for x in r])) - 5}


def first_test(c: dict) -> dict:
    x, lab, n = c["x"], c["lab"], len(c["rows"])
    half = [i for i, r in enumerate(c["rows"]) if r[0] > "2018-12"]
    firsts = np.flatnonzero(lab == 1)
    cut = firsts[half[0]] if half and half[0] < len(firsts) else len(x)
    d = lambda a, b: float(a[b == 1].mean() - a[b == 0].mean()) if (b == 1).any() and (b == 0).any() else None
    return {"months": n, "gap_bp": d(x, lab), "p": boot_gap(x, lab), "halves": [d(x[:cut], lab[:cut]), d(x[cut:], lab[cut:])]}


def credit_family(archive) -> tuple:
    p = panel(archive, ("VCIT", "IEF", "SPY"))
    main = credit(p, "VCIT", "2010-12", "2026-11")
    q = panel(archive, ("LQD", "IEF", "SPY"))
    old = credit(q, "LQD", "2003-08", "2010-11")
    recent = [r for r in main["rows"] if r[0] >= "2025-01" and np.isfinite(r[2])]
    z = np.array([r[1] - 9 * r[2] for r in recent])
    half = 1.645 * float(z.std(ddof=1) / len(z) ** 0.5) if len(z) > 2 else float("nan")
    w, f = window_test(main), first_test(main)
    lq = credit(q, "LQD", "2003-08", "2026-11")
    jan = np.ones(len(main["x"]), bool)
    for i, r in zip(np.flatnonzero(main["lab"] == 1), main["rows"]):
        jan[i] = r[0][5:] != "12"
    rep = {"ief_only_hedge": window_test(credit(p, "VCIT", "2010-12", "2026-11", ("IEF",))), "from_2025": {"months": len(z), "a_bp": float(z.mean()), "low90": float(z.mean()) - half, "high90": float(z.mean()) + half},
           "lqd_2003_2010": window_test(old), "lqd_first_session_from_2003": first_test(lq), "by_session_bp": main["per"], "first_without_january_bp": float(main["x"][jan & (main["lab"] == 1)].mean() - main["x"][main["lab"] == 0].mean()),
           "left_out": "VCSH and VCLT are not on disk; payroll and ISM days have no calendar here"}
    ok = lambda a, b: a < 0.025 or (a < 0.05 and b < 0.025)
    return w, f, rep, ok(w["a_p"], f["p"]), ok(f["p"], w["a_p"])


CREDIT = [f"daily-history-{s}" for s in ("VCIT", "LQD", "IEF", "SPY")]


def b41_credit_window(archive):
    miss = _need(archive, CREDIT)
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    w, f, rep, holm, _ = credit_family(archive)
    ok = holm and w["a_bp"] > 0 and min(w["a_halves"]) > 0 and w["b_net_bp"] >= 5
    r = rep["from_2025"]
    return _out({"window": w, "first_session": f, **rep}, w["months"], "inconclusive" if w["months"] < 180 else "supported" if ok else "not_supported",
                f"VCIT hedged with IEF and SPY, T-4 to T+5 round the month end, {w['months']} months: {w['a_bp']:+.1f} bp over ordinary sessions (p {w['a_p']:.3f}; halves {w['a_halves'][0]:+.1f}, {w['a_halves'][1]:+.1f}); {w['b_net_bp']:+.1f} bp a month net of 5. "
                f"Months from 2025: {r['a_bp']:+.1f} bp ({r['low90']:+.1f} to {r['high90']:+.1f}). LQD 2003 to 2010: {rep['lqd_2003_2010']['a_bp']:+.1f} bp. IEF hedge alone {rep['ief_only_hedge']['a_bp']:+.1f} bp" + (". It replicates in the paper's own sample with a stock hedge; it is not new evidence" if ok else ""))


def b41_credit_first(archive):
    miss = _need(archive, CREDIT)
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    w, f, rep, _, holm = credit_family(archive)
    ok = holm and f["gap_bp"] >= 3 and min(f["halves"]) > 0
    return _out({"first_session": f, "window": w, **rep}, f["months"], "inconclusive" if f["months"] < 180 else "supported" if ok else "not_supported",
                f"VCIT hedged with IEF and SPY on the first session of the month, {f['months']} months: {f['gap_bp']:+.1f} bp over sessions away from the month end (p {f['p']:.3f}; halves {f['halves'][0]:+.1f}, {f['halves'][1]:+.1f}); net of 4 bp {f['gap_bp'] - 4:+.1f}. "
                f"Without January {rep['first_without_january_bp']:+.1f} bp; LQD from 2003 {rep['lqd_first_session_from_2003']['gap_bp']:+.1f} bp")


def legs(p: dict, funds: tuple, lo: str = "2003-12", hi: str = "2026-11", drop_same: bool = False) -> list:
    """(month, day excess less night excess, day excess, night excess, the next night's excess) in bp, equal weight over the funds."""
    D, last = p["D"], np.array(p["last"])
    k = np.array([lo <= d[:7] <= hi for d in D])
    k[0] = False
    out = []
    parts = []
    for s in funds:
        day, night = p["DAY"][s] * 1e4, (p["C"][s] - p["DAY"][s]) * 1e4
        ok = k & ~(np.r_[True, p["O"][s][1:] == p["RAW"][s][:-1]] if drop_same else np.zeros(len(D), bool))
        parts.append((day - day[ok & ~last].mean(), night - night[ok & ~last].mean(), ok))
    for i in np.flatnonzero(k & last):
        v = [(d[i], n[i], n[i + 1] if i + 1 < len(D) else np.nan) for d, n, ok in parts if ok[i]]
        if v:
            d, n, m = np.mean(v, axis=0)
            out.append((D[i][:7], d - n, d, n, m))
    return out


def leg_test(rows: list, cut: str = "2014-12") -> dict:
    x = np.array([r[1] for r in rows])
    return {"months": len(rows), "gap_bp": float(x.mean()), "p": boot(x), "halves": _half(rows, lambda r: r[1], cut), "day_bp": float(np.mean([r[2] for r in rows])), "night_bp": float(np.mean([r[3] for r in rows])), "next_night_bp": float(np.nanmean([r[4] for r in rows]))}


LEGS = [f"daily-history-{s}" for s in ("IEF", "TIP", "TLT", "LQD", "AGG", "SPY")]


def b41_day_leg(archive):
    miss = _need(archive, LEGS)
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    p = panel(archive, ("IEF", "TIP"))
    rows = legs(p, ("IEF", "TIP"))
    m = leg_test(rows)
    mean = lambda f: float(np.mean([r[1] for r in rows if f(r)]))
    rep = {"clean_opens_from_2006": leg_test(legs(p, ("IEF", "TIP"), "2006-01", drop_same=True)), "others": {s: leg_test(legs(panel(archive, (s,)), (s,))) for s in ("TLT", "LQD", "AGG")},
           "before_2021": mean(lambda r: r[0] <= "2020-12"), "from_2021": mean(lambda r: r[0] >= "2021-01"), "quarter_ends_mar_jun_sep": mean(lambda r: r[0][5:] in ("03", "06", "09")), "december": mean(lambda r: r[0][5:] == "12"),
           "other_months": mean(lambda r: r[0][5:] not in ("03", "06", "09", "12")), "left_out": "bond-market early closes and 8:30 releases have no calendar here"}
    ok = m["gap_bp"] >= 4 and m["p"] < 0.05 and min(m["halves"]) > 0
    c = rep["clean_opens_from_2006"]
    return _out({"judged": m, **rep}, m["months"], "inconclusive" if m["months"] < 270 else "supported" if ok else "not_supported",
                f"last session of the month, IEF and TIP, {m['months']} month ends: the day leg beats the night leg by {m['gap_bp']:+.1f} bp (p {m['p']:.3f}; halves {m['halves'][0]:+.1f}, {m['halves'][1]:+.1f}); day {m['day_bp']:+.1f}, night {m['night_bp']:+.1f}, the night after {m['next_night_bp']:+.1f}. "
                f"Clean opens from 2006: {c['gap_bp']:+.1f} bp (p {c['p']:.3f}). " + ", ".join(f"{s} {v['gap_bp']:+.1f}" for s, v in rep["others"].items()) + " bp")


def residuals(p: dict, fund: str, hedge: tuple, n: int = 252) -> np.ndarray:
    y, X = p["C"][fund], np.column_stack([p["C"][h] for h in hedge])
    out = np.full(len(y), np.nan)
    for i in range(n + 1, len(y)):
        b = betas(y, X, i - 1, n)
        if b is not None:
            out[i] = (y[i] - X[i] @ b) * 1e4
    return out


def b41_mbb_last(archive):
    need = [f"daily-history-{s}" for s in ("MBB", "IEF", "SPY")]
    miss = _need(archive, need)
    if miss:
        return _out({"missing": miss}, 0, "inconclusive", f"not archived: {', '.join(miss)} (rule 9)")
    p = panel(archive, ("MBB", "IEF", "SPY"))
    D, last = np.array(p["D"]), np.array(p["last"])

    def read(r, keep=lambda d: True, test=False):
        k = np.isfinite(r) & np.array(["2008-03" <= d[:7] <= "2026-09" and keep(d) for d in D])
        x, lab, d = r[k], last[k].astype(int), D[k]
        g = lambda m: float(x[m & (lab == 1)].mean() - x[m & (lab == 0)].mean())
        return {"months": int(lab.sum()), "gap_bp": g(lab >= 0), "halves": [g(d < "2017-06"), g(d >= "2017-06")], **({"p": boot_gap(x, lab)} if test else {})}
    main = residuals(p, "MBB", ("IEF",))
    m = read(main, test=True)
    rep = {"beta_63": read(residuals(p, "MBB", ("IEF",), 63)), "ief_and_spy": read(residuals(p, "MBB", ("IEF", "SPY"))), "without_quarter_ends": read(main, lambda d: d[5:7] not in ("03", "06", "09", "12")),
           "without_crises": read(main, lambda d: not ("2008-09" <= d[:7] <= "2009-03" or d[:7] == "2020-03"))}
    ok = m["gap_bp"] >= 3 and m["p"] < 0.05 and min(m["halves"]) > 0 and rep["beta_63"]["gap_bp"] > 0
    return _out({"judged": m, **rep}, m["months"], "inconclusive" if m["months"] < 215 else "supported" if ok else "not_supported",
                f"MBB less its IEF beta on the last session of the month, {m['months']} month ends: {m['gap_bp']:+.1f} bp over other sessions (p {m['p']:.3f}; halves {m['halves'][0]:+.1f}, {m['halves'][1]:+.1f}); 63-session beta {rep['beta_63']['gap_bp']:+.1f}, "
                f"IEF and SPY {rep['ief_and_spy']['gap_bp']:+.1f}, without quarter ends {rep['without_quarter_ends']['gap_bp']:+.1f}, without crises {rep['without_crises']['gap_bp']:+.1f} bp. Hedged cost is about 3 bp")


HARNESSES = {"b41_thin_cancel": b41_thin_cancel, "b41_wide_join": b41_wide_join, "b41_after_narrow": b41_after_narrow, "b41_credit_window": b41_credit_window, "b41_credit_first": b41_credit_first, "b41_day_leg": b41_day_leg, "b41_mbb_last": b41_mbb_last}
THEORY_MAP = {"T-1095": "b41_thin_cancel", "T-1117": "b41_wide_join", "T-1119": "b41_after_narrow", "T-1100": "b41_credit_window", "T-1101": "b41_credit_first", "T-1102": "b41_day_leg", "T-1105": "b41_mbb_last"}
BUNDLES = {"b41_thin_cancel": [BOOKS, SIZES], "b41_wide_join": [BOOKS], "b41_after_narrow": [BOOKS], "b41_credit_window": CREDIT, "b41_credit_first": CREDIT, "b41_day_leg": LEGS, "b41_mbb_last": [f"daily-history-{s}" for s in ("MBB", "IEF", "SPY")]}
