"""Batch 32, 2026-12-25: T-1052 (does the streak reversal hold on hourly windows?) and T-1053 (does the first five minutes
after a 15-minute run carry more of it?). Direction only, on Coinbase minutes, with T-1042's boundary value and tie rule."""

from __future__ import annotations

from datetime import datetime, timezone

from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch30_updown5 import COINS, boundary_values, share, streak_calls
from mandel.experiments.batch6_surf import _out

BTC, EARLY = "BTC-USD", [f"{y}-{m:02d}" for y in range(2022, 2026) for m in range(1, 13)]
LATE = [f"2026-{m:02d}" for m in range(1, 13)]
LO, Y24, Y26, HI = 1640995200, 1704067200, 1767225600, 1797811200     # 2022, 2024, 2026-01-01 and 2026-12-21, UTC
NEED = [f"coinbase-1m-{BTC}-{m}" for m in EARLY] + [f"coinbase-1m-{c}-{m}" for c in COINS for m in LATE]


def _minutes(archive, coin: str, months: list) -> dict:
    """{start: (o, h, l, c)} of the minutes any boundary here needs: those that end on a five-minute mark."""
    out = {}
    for ym in months:
        for r in archive.load(f"coinbase-1m-{coin}-{ym}"):
            v = r["value"]
            if (v["t"] + 60) % 300 == 0 and min(v["open"], v["high"], v["low"], v["close"]) > 0:
                out[int(v["t"])] = tuple(float(v[k]) for k in ("open", "high", "low", "close"))
    return out


def _samples(archive) -> list:
    """[(coin, minutes, first second, last second)]: BTC over all years, the others in 2026."""
    return [(c, _minutes(archive, c, EARLY + LATE if c == BTC else LATE), LO if c == BTC else Y26, HI) for c in COINS]


def nested(b5: dict, b15: dict, lo: int, hi: int) -> list:
    """[(B, {name: 1 if that window went against the run}, whether a 5-minute run of three agrees)] for every B that ends
    a run of three or more 15-minute windows. Names: first, second, third (five minutes each) and full (fifteen)."""
    up = lambda v, a, b: None if v.get(a) is None or v.get(b) is None else v[b] >= v[a]
    out, prev, run = [], None, 0
    for t in range(lo, hi, 900):
        if run >= 3:
            w = {"first": up(b5, t, t + 300), "second": up(b5, t + 300, t + 600), "third": up(b5, t + 600, t + 900), "full": up(b15, t, t + 900)}
            agree = all(up(b5, t - 300 * (k + 1), t - 300 * k) == prev for k in range(3))
            out.append((t, {k: int(x != prev) for k, x in w.items() if x is not None}, agree))
        d = up(b15, t, t + 900)
        run = 0 if d is None else run + 1 if d == prev else 1
        prev = d
    return out


def b32_updown60(archive):
    miss = _need(archive, NEED)
    if miss:
        return _out({"missing": miss[:5], "n_missing": len(miss)}, 0, "inconclusive", f"not archived: {len(miss)} one-minute bundles (rule 9)")
    S = _samples(archive)
    res, calls60 = {}, []
    for step in (600, 1800, 3600, 7200):
        c = [(t, k, y, coin) for coin, m, lo, hi in S for t, k, y in streak_calls(boundary_values(m, step, "avg4", lo, hi), step, lo, hi)]
        res[f"{step // 60}m"] = {"run3plus": share([(t, y) for t, k, y, _ in c if k >= 3]), "run1or2": share([(t, y) for t, k, y, _ in c if k <= 2])}
        calls60 = c if step == 3600 else calls60
    pick = lambda f: share([(t, y) for t, k, y, coin in calls60 if k >= 3 and f(t, coin)])
    a = res["60m"]["run3plus"]
    h1, h2 = pick(lambda t, _: t < Y24), pick(lambda t, _: t >= Y24)
    res.update(y2022_23=h1, y2024_26=h2, by_coin={c: pick(lambda t, x, c=c: x == c) for c in COINS},
               by_year={y: pick(lambda t, _, y=y: datetime.fromtimestamp(t, timezone.utc).year == y) for y in range(2022, 2027)}, expected=0.52)
    ok = a["share"] >= 0.52 and a["t"] >= 3 and min(h1["share"], h2["share"]) >= 0.51
    pc = lambda x: f"{100 * x['share']:.2f}%"
    return _out(res, a["n_times"], "inconclusive" if a["n_times"] < 8000 else "supported" if ok else "not_supported",
                f"Hourly windows, {a['n_times']} window times after a run of three or more: the next one reversed {pc(a)} of the time (t {a['t']:.1f}), {pc(h1)} in 2022-23 and {pc(h2)} in 2024-26, about 52.0% expected; "
                f"10 minutes {pc(res['10m']['run3plus'])}, 30 {pc(res['30m']['run3plus'])}, 120 {pc(res['120m']['run3plus'])}. Direction only: no venue price or fill is in this")


def b32_updown_nested(archive):
    miss = _need(archive, NEED)
    if miss:
        return _out({"missing": miss[:5], "n_missing": len(miss)}, 0, "inconclusive", f"not archived: {len(miss)} one-minute bundles (rule 9)")
    rows = {"avg4": [], "close": []}
    for coin, m, lo, hi in _samples(archive):
        for how in rows:
            v = boundary_values(m, 300, how, lo, hi)
            rows[how] += [(t, coin, w, g) for t, w, g in nested(v, v, lo, hi)]
    pick = lambda how, k, f=lambda t, c, g: True: share([(t, w[k]) for t, c, w, g in rows[how] if k in w and f(t, c, g)])
    res = {how: {k: pick(how, k) for k in ("first", "second", "third", "full")} for how in rows}
    a = res["avg4"]["first"]
    old, new = pick("avg4", "first", lambda t, c, g: t < Y26), pick("avg4", "first", lambda t, c, g: t >= Y26)
    res.update(btc_2022_25=old, five_2026=new, five_minute_run_agrees=pick("avg4", "first", lambda t, c, g: g), five_minute_run_does_not=pick("avg4", "first", lambda t, c, g: not g), expected_if_even=0.52)
    ok = a["share"] >= 0.525 and a["t"] >= 3 and min(old["share"], new["share"]) >= 0.515
    pc = lambda x: f"{100 * x['share']:.2f}%"
    z = res["avg4"]
    return _out(res, a["n_times"], "inconclusive" if a["n_times"] < 15000 else "supported" if ok else "not_supported",
                f"{a['n_times']} quarter hours after a run of three or more 15-minute windows: the first five minutes went against the run {pc(a)} of the time (t {a['t']:.1f}; 52.0% if the effect were spread evenly), the second {pc(z['second'])}, the third {pc(z['third'])}, all fifteen {pc(z['full'])}; "
                f"BTC 2022-25 {pc(old)}, five coins 2026 {pc(new)}; {pc(res['five_minute_run_agrees'])} when a five-minute run of three agrees, {pc(res['five_minute_run_does_not'])} when not; on closes {pc(res['close']['first'])}. Direction only")


HARNESSES = {"b32_updown60": b32_updown60, "b32_updown_nested": b32_updown_nested}
THEORY_MAP = {"T-1052": "b32_updown60", "T-1053": "b32_updown_nested"}
BUNDLES = {"b32_updown60": NEED, "b32_updown_nested": NEED}
