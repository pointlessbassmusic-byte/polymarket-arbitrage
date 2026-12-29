"""Batch 50, 2026-12-29: T-1051, is the turn after three same-way windows real, or one exchange's last price bouncing? Written before any share was read.

Runs come from Coinbase closes; the judged result is Binance's price from one minute after the open to the end. Amended before data: Binance BTCUSDT
stands in for Kraken, whose stored bars are no longer on this machine. It is a different exchange, which is what the test needs, and it is priced in a
dollar token whose own moves over four minutes are small. The close at time X is the candle stamped X-60. An equal close or a missing minute breaks a run;
a result with an equal start and end, or a missing minute on either exchange, is dropped and counted. Errors are clustered by UTC day."""

from __future__ import annotations

import numpy as np

from mandel.data.binance_minutes import name
from mandel.experiments.batch16_discovery import _need
from mandel.experiments.batch6_surf import _out

YEARS, RUN = (2023, 2024, 2025), 3
NEED = [name(y) for y in YEARS] + [f"coinbase-1m-BTC-USD-{y}-{m:02d}" for y in YEARS for m in range(1, 13)]
DAY0 = 19358                                                              # 2023-01-01, days since 1970


def load(archive, years=YEARS) -> tuple:
    """(first UTC day, Coinbase closes, Binance closes): element i is the candle stamped DAY0 + i minutes."""
    n = 0
    bn = {}
    for y in years:
        for r in archive.load(name(y)):
            bn[r["value"]["day"]] = r["value"]["close"]
    n = (max(bn) - DAY0 + 1) * 1440
    B, C = np.full(n, np.nan), np.full(n, np.nan)
    for d, v in bn.items():
        B[(d - DAY0) * 1440:(d - DAY0 + 1) * 1440] = [np.nan if x is None else x for x in v]
    for y in years:
        for m in range(1, 13):
            for r in archive.load(f"coinbase-1m-BTC-USD-{y}-{m:02d}"):
                i = int(r["value"]["t"]) // 60 - DAY0 * 1440
                if 0 <= i < n and r["value"].get("close"):
                    C[i] = r["value"]["close"]
    return C, B


def at(p, minute):
    """Price at a minute mark: the close of the candle that began a minute before it."""
    return p[minute - 1]


def share(hit, day) -> dict:
    n = len(hit)
    if n < 2:
        return {"n": n}
    _, k = np.unique(day, return_inverse=True)
    m, g = hit.mean(), k.max() + 1
    u = np.bincount(k, hit - m)
    se = float(np.sqrt((u * u).sum() * g / max(g - 1, 1)) / n)
    return {"n": int(n), "reversed_pct": float(100 * m), "se_pct": 100 * se, "t": float((m - 0.5) / se) if se else 0.0}


def cells(C, B, w: int) -> dict:
    """w: window in minutes. Four results of every window that opens after a run of three or more."""
    b = np.arange((RUN + 1) * w, len(C) - w, w)
    d = np.stack([np.sign(at(C, b - k * w) - at(C, b - (k + 1) * w)) for k in range(RUN)])
    keep = np.isfinite(d).all(0) & (d[0] != 0) & (d == d[0]).all(0)
    b, run = b[keep], d[0][keep]
    P = {"coinbase_from_open": (C, 0), "coinbase_from_1min": (C, 1), "binance_from_open": (B, 0), "binance_from_1min": (B, 1)}
    mv = {k: np.sign(at(p, b + w) - at(p, b + s)) for k, (p, s) in P.items()}
    whole = np.all([np.isfinite(v) for v in mv.values()], axis=0)
    day = b // 1440
    year = 1970 + ((day + DAY0) / 365.2425).astype(int)
    out = {"windows_after_a_run": int(len(b)), "missing_minute": int((~whole).sum())}
    for k, v in mv.items():
        ok = whole & (v != 0)
        hit = (v == -run).astype(float)
        out[k] = {**share(hit[ok], day[ok]), "unchanged": int((whole & (v == 0)).sum()), "by_year": {int(y): share(hit[ok & (year == y)], day[ok & (year == y)]).get("reversed_pct") for y in np.unique(year[ok])}}
    return out


def b50_streak_two_exchanges(archive):
    if miss := _need(archive, NEED):
        return _out({"missing": miss[:5]}, 0, "inconclusive", f"not archived: {len(miss)} bundles (rule 9)")
    C, B = load(archive)
    five, fifteen = cells(C, B, 5), cells(C, B, 15)
    j, a = five["binance_from_1min"], five["coinbase_from_open"]
    r = {"five": five, "fifteen": fifteen, "share_of_the_lean_kept": {k: (v["binance_from_1min"]["reversed_pct"] - 50) / (v["coinbase_from_open"]["reversed_pct"] - 50) for k, v in (("five", five), ("fifteen", fifteen)) if v["coinbase_from_open"]["reversed_pct"] != 50}}
    ok = j["reversed_pct"] >= 51 and j["t"] >= 3 and min(j["by_year"].values()) >= 50.5
    f = lambda c: " / ".join(f"{c[k]['reversed_pct']:.2f}%" for k in ("coinbase_from_open", "coinbase_from_1min", "binance_from_open", "binance_from_1min"))
    return _out(r, j["n"], "inconclusive" if j["n"] < 40_000 else "supported" if ok else "not_supported",
                f"after three or more same-way Coinbase windows, BTC 2023 to 2025, the next 5-minute window measured on Binance from one minute in goes the other way {j['reversed_pct']:.2f}% of the time (t {j['t']:.1f}, n {j['n']}, by year "
                f"{', '.join(f'{v:.2f}' for v in j['by_year'].values())}). Coinbase from the open / from one minute / Binance from the open / from one minute: 5 minutes {f(five)}; 15 minutes {f(fifteen)} (n {fifteen['binance_from_1min']['n']}). The judged cell keeps {100 * r['share_of_the_lean_kept'].get('five', float('nan')):.0f}% of the lean seen on Coinbase from the open. No cost and no order")


HARNESSES = {"b50_streak_two_exchanges": b50_streak_two_exchanges}
THEORY_MAP = {"T-1051": "b50_streak_two_exchanges"}
BUNDLES = {"b50_streak_two_exchanges": NEED}
