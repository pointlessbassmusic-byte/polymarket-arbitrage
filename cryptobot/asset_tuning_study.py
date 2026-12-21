"""`asset-tuned-entries-exits`: are entry and exit points chosen per asset
(or per asset class) better than one rule shared by every asset, out of
sample?

Written 2026-12-21 before any of its data was fetched.

The operator's question: look for the best entry and exit points for
each asset and each asset class, not one general rule. A search that
picks each asset's best rule on its own history always looks good in
sample; the question is whether the pick keeps working the next year.
So every choice here is made walk-forward: each January from 2019 the
rules are chosen on all earlier months only and then traded for that
year, at four levels:

  POOLED  one rule for every asset (best training Sharpe of the summed P&L)
  CLASS   one rule per asset class
  ASSET   one rule per asset, from that asset's history alone
  BLEND   one rule per asset, by the average of the asset's and its
          class's training Sharpe (per-asset, shrunk toward the class)

Rules: one feature band (8 causal features x 3 bands, the asset's own
expanding terciles, so no look-ahead) x long/short x 12 exits (hold 3,
10 or 20 days; target/stop of 1/0.5, 1/1, 2/1 times the 20-day sigma x
sqrt(hold), or time only) = 576 per asset. One position per asset per
rule, P&L booked by entry month, net of the class's round trip.
Training ends a month before each test year, so no training trade can
exit inside the year it is tested on.

    python -m cryptobot.asset_tuning_study fetch --scratch <dir>
    python -m cryptobot.asset_tuning_study run --scratch <dir>
"""
from __future__ import annotations

import argparse
import bisect
import datetime as dt
import json
import math
import random
import statistics
import sys
import time
from array import array
from pathlib import Path
from typing import Optional

from . import stats as S

UTC = dt.timezone.utc

CLASSES = {
    "crypto_majors": ("BTC", "ETH", "SOL", "XRP"),
    "memecoins": ("DOGE", "SHIB", "PEPE"),
    "us_index": ("SPY", "QQQ", "IWM", "DIA"),
    "sectors": ("XLF", "XLE", "XLK", "XLV", "XLI", "XLU"),
    "metals_bonds": ("GLD", "SLV", "TLT"),
    "mega_stocks": ("AAPL", "MSFT", "NVDA", "AMZN", "META", "GOOGL", "TSLA"),
    "crypto_proxies": ("COIN", "MSTR", "MARA"),
}
COINBASE = set(CLASSES["crypto_majors"]) | set(CLASSES["memecoins"])
# round trip per trade: Kalshi perps for crypto (BTC-class about 10 bp, memecoins 18 bp),
# liquid US stocks and ETFs about 5 bp, the smaller crypto proxies 10 bp
COST = {"crypto_majors": 0.0010, "memecoins": 0.0018, "us_index": 0.0005, "sectors": 0.0005,
        "metals_bonds": 0.0005, "mega_stocks": 0.0005, "crypto_proxies": 0.0010}
CLASS_OF = {a: c for c, assets in CLASSES.items() for a in assets}

START, END = "2016-01-01", "2026-12-18"
Y0 = 2016
N_MONTHS = (2026 - Y0) * 12 + 12
FIRST_TEST, LAST_TEST = 2019, 2026

FEATURES = ("ret_1", "ret_5", "ret_20", "ret_60", "vol_20", "range_20", "volume_ratio", "weekday")
HOLDS = (3, 10, 20)
BARRIERS = ((1.0, 0.5), (1.0, 1.0), (2.0, 1.0), (None, None))
GEOMETRIES = tuple((h, t, s) for h in HOLDS for t, s in BARRIERS)
SIDES = ("long", "short")
N_RULES = len(FEATURES) * 3 * len(GEOMETRIES) * len(SIDES)
MIN_PRIOR = 250            # expanding terciles need this many earlier values
MIN_TRAIN_TRADES = 15      # per asset (a group needs this times its active assets)
MIN_HISTORY_MONTHS = 24    # an asset trades in a test year only with two years behind it
EMBARGO_MONTHS = 1         # training ends a month before the test year (holds are at most 20 days)
LEVELS = ("POOLED", "CLASS", "ASSET", "BLEND")
PSR_BAR = 0.995            # 32 out-of-sample series
BOOT_DRAWS, BOOT_BLOCK, BOOT_SEED = 2000, 3, 20261221


# ------------------------------------------------------------------ data

def fetch(scratch: Path, pace: float = 0.35) -> dict[str, int]:
    """Yahoo adjusted daily closes for stocks and ETFs, Coinbase daily
    candles for crypto, START to END, one JSON file per asset."""
    import httpx
    out_dir = scratch / "asset_tuning"
    out_dir.mkdir(parents=True, exist_ok=True)
    got = {}
    with httpx.Client(timeout=30, headers={"User-Agent": "Mozilla/5.0"}) as c:
        for a in CLASS_OF:
            rows = _coinbase(c, a, pace) if a in COINBASE else _yahoo(c, a)
            (out_dir / f"{a}.json").write_text(json.dumps(rows))
            got[a] = len(rows)
            print(f"  {a}: {len(rows)} days" + (f" from {rows[0][0]}" if rows else ""), file=sys.stderr, flush=True)
            time.sleep(pace)
    return got


def _yahoo(c, sym: str) -> list:
    p1 = int(dt.datetime.fromisoformat(START).replace(tzinfo=UTC).timestamp())
    p2 = int((dt.datetime.fromisoformat(END) + dt.timedelta(days=1)).replace(tzinfo=UTC).timestamp())
    r = c.get(f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}",
              params={"period1": p1, "period2": p2, "interval": "1d", "events": "div,split"})
    r.raise_for_status()
    res = r.json()["chart"]["result"][0]
    adj = res["indicators"]["adjclose"][0]["adjclose"]
    vol = res["indicators"]["quote"][0]["volume"]
    rows = {}
    for t, a, v in zip(res["timestamp"], adj, vol):
        if a:
            rows[dt.datetime.fromtimestamp(t, UTC).date().isoformat()] = (float(a), float(v or 0.0))
    return [[d, cl, v] for d, (cl, v) in sorted(rows.items())]


def _coinbase(c, sym: str, pace: float) -> list:
    rows = {}
    t, end = dt.date.fromisoformat(START), dt.date.fromisoformat(END)
    while t <= end:
        t2 = min(t + dt.timedelta(days=299), end)
        r = c.get(f"https://api.exchange.coinbase.com/products/{sym}-USD/candles",
                  params={"granularity": 86400, "start": f"{t}T00:00:00Z", "end": f"{t2}T00:00:00Z"})
        if r.status_code == 404:
            return []
        r.raise_for_status()
        for ts, _lo, _hi, _op, close, volume in r.json():
            rows[dt.datetime.fromtimestamp(ts, UTC).date().isoformat()] = (float(close), float(volume))
        t = t2 + dt.timedelta(days=1)
        time.sleep(pace)
    return [[d, cl, v] for d, (cl, v) in sorted(rows.items())]


FROZEN_RUN = 10   # consecutive unchanged closes = a halted or delisted stretch


def drop_frozen(rows: list) -> list:
    """Amendment 2026-12-21, written after the fetch and before any result:
    Coinbase kept printing XRP's last price through its 2021-01-20 to
    2023-07-12 delisting (903 unchanged days). A series starts after the
    last run of FROZEN_RUN or more unchanged closes; only XRP has one."""
    cut, run = 0, 0
    for i in range(1, len(rows)):
        run = run + 1 if rows[i][1] == rows[i - 1][1] else 0
        if run >= FROZEN_RUN:
            cut = i + 1
    return rows[cut:]


def load(scratch: Path) -> dict[str, list[tuple[dt.date, float, float]]]:
    out = {}
    for a in CLASS_OF:
        p = scratch / "asset_tuning" / f"{a}.json"
        if p.exists():
            rows = [(dt.date.fromisoformat(d), float(cl), float(v)) for d, cl, v in json.loads(p.read_text())
                    if START <= d <= END and cl > 0]
            rows = drop_frozen(rows)
            if rows:
                out[a] = rows
    return out


# -------------------------------------------------------------- features

def features(series) -> dict[str, list[Optional[float]]]:
    """Causal: each value uses only that day's close and earlier."""
    dates = [d for d, _, _ in series]
    c = [x for _, x, _ in series]
    v = [x for _, _, x in series]
    n = len(c)
    f: dict[str, list] = {}
    for w in (1, 5, 20, 60):
        f[f"ret_{w}"] = [None] * min(w, n) + [math.log(c[i] / c[i - w]) for i in range(w, n)]
    r1 = f["ret_1"]
    vol, rng, vr = [None] * n, [None] * n, [None] * n
    for i in range(n):
        if i >= 20:
            win = r1[i - 19:i + 1]
            vol[i] = statistics.pstdev(win)
        if i >= 19:
            cw = c[i - 19:i + 1]
            hi, lo = max(cw), min(cw)
            rng[i] = (c[i] - lo) / (hi - lo) if hi > lo else 0.5
            vw = v[i - 19:i + 1]
            m = sum(vw) / 20
            vr[i] = v[i] / m if m > 0 else None
    f["vol_20"], f["range_20"], f["volume_ratio"] = vol, rng, vr
    f["weekday"] = [float(d.weekday()) for d in dates]
    return f


def expanding_bands(values: list[Optional[float]], min_prior: int = MIN_PRIOR) -> list[int]:
    """Band 0/1/2 by where a value falls among the asset's EARLIER values
    (fraction strictly below: < 1/3, < 2/3, else); -1 until min_prior."""
    prior: list[float] = []
    out = []
    for x in values:
        if x is None:
            out.append(-1)
            continue
        if len(prior) >= min_prior:
            frac = bisect.bisect_left(prior, x) / len(prior)
            out.append(0 if frac < 1 / 3 else 1 if frac < 2 / 3 else 2)
        else:
            out.append(-1)
        bisect.insort(prior, x)
    return out


def outcomes(closes: list[float], sig: list[Optional[float]], hold: int, tm, sm) -> tuple[array, array, array]:
    """Per entry day: long and short return entered at that close, and the
    exit day; barriers at tm / sm x sigma x sqrt(hold), checked close to
    close; NaN where sigma is unknown or the hold runs past the data."""
    n = len(closes)
    nan = float("nan")
    lr, sr, ex = array("d", [nan] * n), array("d", [nan] * n), array("l", [0] * n)
    for i in range(n):
        if sig[i] is None or i + hold > n - 1:
            continue
        e = closes[i]
        last = i + hold
        if tm is None:
            lr[i], sr[i], ex[i] = closes[last] / e - 1.0, 1.0 - closes[last] / e, last
            continue
        scale = sig[i] * math.sqrt(hold)
        up, dn = e * (1 + tm * scale), e * (1 - sm * scale)
        dn_s, up_s = e * (1 - tm * scale), e * (1 + sm * scale)
        lx = sx = None
        for j in range(i + 1, last + 1):
            cj = closes[j]
            if lx is None and (cj >= up or cj <= dn):
                lx = j
            if sx is None and (cj <= dn_s or cj >= up_s):
                sx = j
            if lx is not None and sx is not None:
                break
        lx = last if lx is None else lx
        sx = last if sx is None else sx
        lr[i], sr[i] = closes[lx] / e - 1.0, 1.0 - closes[sx] / e
        ex[i] = max(lx, sx)
    return lr, sr, ex


def rule_index(fi: int, band: int, gi: int, si: int) -> int:
    return ((fi * 3 + band) * len(GEOMETRIES) + gi) * len(SIDES) + si


def rule_name(r: int) -> str:
    si = r % len(SIDES)
    gi = (r // len(SIDES)) % len(GEOMETRIES)
    band = (r // (len(SIDES) * len(GEOMETRIES))) % 3
    fi = r // (len(SIDES) * len(GEOMETRIES) * 3)
    h, t, s = GEOMETRIES[gi]
    exit_ = f"hold {h}d, time only" if t is None else f"hold {h}d, target {t:g} / stop {s:g} sigma"
    return f"{SIDES[si]} when {FEATURES[fi]} is {('low', 'mid', 'high')[band]}; {exit_}"


def month_index(d: dt.date) -> int:
    return (d.year - Y0) * 12 + d.month - 1


def asset_rule_months(series, cost: float) -> tuple[list[array], list[array], int]:
    """For every rule: P&L and trade count by entry month (one position at
    a time), and the first month the asset can signal."""
    f = features(series)
    closes = [x for _, x, _ in series]
    months = [month_index(d) for d, _, _ in series]
    bands = {name: expanding_bands(f[name]) for name in FEATURES}
    outs = [outcomes(closes, f["vol_20"], h, t, s) for h, t, s in GEOMETRIES]
    pnl = [array("d", [0.0] * N_MONTHS) for _ in range(N_RULES)]
    cnt = [array("l", [0] * N_MONTHS) for _ in range(N_RULES)]
    first = None
    for fi, name in enumerate(FEATURES):
        b = bands[name]
        for band in range(3):
            fired = [i for i, x in enumerate(b) if x == band]
            if fired and (first is None or months[fired[0]] < first):
                first = months[fired[0]]
            for gi, (lr, sr, ex) in enumerate(outs):
                for si, rets in enumerate((lr, sr)):
                    r = rule_index(fi, band, gi, si)
                    p, k = pnl[r], cnt[r]
                    busy = -1
                    for i in fired:
                        if i <= busy:
                            continue
                        x = rets[i]
                        if x != x:          # NaN: no sigma yet, or the hold runs past the data
                            continue
                        m = months[i]
                        p[m] += x - cost
                        k[m] += 1
                        busy = ex[i]
    return pnl, cnt, (first if first is not None else N_MONTHS)


# ------------------------------------------------------------- selection

def msharpe(xs) -> float:
    if len(xs) < 6:
        return float("-inf")
    sd = statistics.pstdev(xs)
    return statistics.fmean(xs) / sd * math.sqrt(12) if sd > 0 else float("-inf")


def best_rule(pnl: list, cnt: list, lo: int, hi: int, min_trades: int) -> tuple[Optional[int], float]:
    best, best_sr = None, float("-inf")
    for r in range(N_RULES):
        if sum(cnt[r][lo:hi]) < min_trades:
            continue
        s = msharpe(pnl[r][lo:hi])
        if s > best_sr:
            best, best_sr = r, s
    return best, best_sr


def _sum_rules(parts: list[tuple[list, list]]) -> tuple[list, list]:
    pnl = [array("d", [0.0] * N_MONTHS) for _ in range(N_RULES)]
    cnt = [array("l", [0] * N_MONTHS) for _ in range(N_RULES)]
    for p, k in parts:
        for r in range(N_RULES):
            pr, kr, a, b = pnl[r], cnt[r], p[r], k[r]
            for m in range(N_MONTHS):
                if b[m]:
                    pr[m] += a[m]
                    kr[m] += b[m]
    return pnl, cnt


def first_month_of_data(series) -> int:
    return month_index(series[0][0])


def monthly_closes_returns(series) -> dict[int, float]:
    last: dict[int, float] = {}
    for d, c, _ in series:
        last[month_index(d)] = c
    ms = sorted(last)
    return {m: last[m] / last[p] - 1.0 for p, m in zip(ms, ms[1:]) if m == p + 1}


def run(data: dict, progress: bool = False) -> dict:
    t0 = time.time()
    per = {}
    for a, s in data.items():
        per[a] = asset_rule_months(s, COST[CLASS_OF[a]])
        if progress:
            print(f"  {a}: {len(s)} days, rules built ({time.time() - t0:.0f}s)", file=sys.stderr, flush=True)
    groups = {c: [a for a in assets if a in data] for c, assets in CLASSES.items()}
    groups = {c: v for c, v in groups.items() if v}
    gsum = {c: _sum_rules([per[a][:2] for a in v]) for c, v in groups.items()}
    gsum["all"] = _sum_rules([gsum[c] for c in groups])
    gfirst = {c: min(per[a][2] for a in v) for c, v in groups.items()}
    gfirst["all"] = min(gfirst.values())
    hist0 = {a: first_month_of_data(s) for a, s in data.items()}

    test_months = list(range(month_index(dt.date(FIRST_TEST, 1, 1)), month_index(dt.date(LAST_TEST, 12, 1)) + 1))
    series = {lvl: {g: [0.0] * len(test_months) for g in list(groups) + ["all"]} for lvl in LEVELS}
    trades = {lvl: {g: 0 for g in list(groups) + ["all"]} for lvl in LEVELS}
    asset_oos = {lvl: {a: [0.0, 0] for a in data} for lvl in LEVELS}
    bh = {g: [0.0] * len(test_months) for g in list(groups) + ["all"]}
    bh_ret = {a: monthly_closes_returns(s) for a, s in data.items()}
    picks: dict[int, dict] = {}
    for year in range(FIRST_TEST, LAST_TEST + 1):
        y0 = month_index(dt.date(year, 1, 1))
        eligible = [a for a in data if y0 - hist0[a] >= MIN_HISTORY_MONTHS and per[a][2] < y0]
        if not eligible:
            continue
        hi = y0 - EMBARGO_MONTHS        # no training trade can exit inside the test year
        act = lambda g: sum(1 for a in (groups.get(g) if g != "all" else data) if per[a][2] < hi)
        pooled, _ = best_rule(*gsum["all"], gfirst["all"], hi, MIN_TRAIN_TRADES * max(1, act("all")))
        cls = {c: best_rule(*gsum[c], gfirst[c], hi, MIN_TRAIN_TRADES * max(1, act(c)))[0] for c in groups}
        cls_sr = {c: [msharpe(gsum[c][0][r][gfirst[c]:hi]) for r in range(N_RULES)] for c in groups}
        chosen = {"POOLED": {}, "CLASS": {}, "ASSET": {}, "BLEND": {}}
        for a in eligible:
            c = CLASS_OF[a]
            p, k, f0 = per[a]
            chosen["POOLED"][a] = pooled
            chosen["CLASS"][a] = cls.get(c)
            chosen["ASSET"][a] = best_rule(p, k, f0, hi, MIN_TRAIN_TRADES)[0]
            best, best_score = None, float("-inf")
            for r in range(N_RULES):
                if sum(k[r][f0:hi]) < MIN_TRAIN_TRADES:
                    continue
                score = 0.5 * msharpe(p[r][f0:hi]) + 0.5 * cls_sr[c][r]
                if score > best_score:
                    best, best_score = r, score
            chosen["BLEND"][a] = best
        picks[year] = {"POOLED": pooled, "CLASS": cls, "ASSET": dict(chosen["ASSET"]), "BLEND": dict(chosen["BLEND"])}
        for ti, m in enumerate(test_months):
            if m < y0 or m >= y0 + 12:
                continue
            for a in eligible:
                c = CLASS_OF[a]
                ret = bh_ret[a].get(m)
                if ret is not None:
                    bh[c][ti] += ret
                    bh["all"][ti] += ret
                for lvl in LEVELS:
                    r = chosen[lvl][a]
                    if r is None:
                        continue
                    x, n = per[a][0][r][m], per[a][1][r][m]
                    if n:
                        series[lvl][c][ti] += x
                        series[lvl]["all"][ti] += x
                        trades[lvl][c] += n
                        trades[lvl]["all"] += n
                        asset_oos[lvl][a][0] += x
                        asset_oos[lvl][a][1] += n
    years = sorted({test_months[i] // 12 + Y0 for i in range(len(test_months))})
    out = {"assets": sorted(data), "groups": groups, "test": [test_months[0], test_months[-1]], "levels": {}, "bh": {},
           "picks": picks, "asset_oos": asset_oos, "elapsed_s": time.time() - t0}
    for g in list(groups) + ["all"]:
        out["bh"][g] = {"sharpe": msharpe(bh[g]), "total": sum(bh[g])}
    for lvl in LEVELS:
        out["levels"][lvl] = {}
        for g in list(groups) + ["all"]:
            xs = series[lvl][g]
            by_year = {y: sum(x for i, x in enumerate(xs) if test_months[i] // 12 + Y0 == y) for y in years}
            active = [y for y in years if any(x for i, x in enumerate(xs) if test_months[i] // 12 + Y0 == y)]
            out["levels"][lvl][g] = {"total": sum(xs), "trades": trades[lvl][g],
                                     "per_trade": sum(xs) / trades[lvl][g] if trades[lvl][g] else 0.0,
                                     "sharpe": msharpe(xs), "psr": S.psr(xs) if len(xs) > 2 else 0.0,
                                     "years_pos": sum(1 for y in active if by_year[y] > 0), "years": len(active),
                                     "series": xs}
    out["boot"] = {f"{a}>{b}": boot_p(series[a]["all"], series[b]["all"])
                   for a, b in (("ASSET", "POOLED"), ("BLEND", "POOLED"), ("CLASS", "POOLED"), ("ASSET", "CLASS"))}
    out["verdict"] = verdict(out)
    return out


def boot_p(a: list[float], b: list[float], draws: int = BOOT_DRAWS, block: int = BOOT_BLOCK, seed: int = BOOT_SEED) -> float:
    """Paired moving-block bootstrap of months: share of draws in which
    series a has the higher monthly Sharpe."""
    n = len(a)
    if n < 2 * block:
        return 0.0
    rng = random.Random(seed)
    wins = 0
    for _ in range(draws):
        idx = []
        while len(idx) < n:
            s = rng.randrange(0, n - block + 1)
            idx.extend(range(s, s + block))
        idx = idx[:n]
        if msharpe([a[i] for i in idx]) > msharpe([b[i] for i in idx]):
            wins += 1
    return wins / draws


def verdict(res: dict) -> tuple[str, str, list]:
    """Written before any data was fetched:
    tuning helps if ASSET or BLEND beats POOLED with bootstrap P >= 0.95;
    a (level, group) series is a CANDIDATE for paper if its net is > 0,
    monthly PSR >= 0.995, Sharpe above the group's buy-and-hold over the
    same months, and >= 2/3 of its active test years positive; KILLED if
    every level's all-asset net is negative; otherwise inconclusive."""
    helps = res["boot"]["ASSET>POOLED"] >= 0.95 or res["boot"]["BLEND>POOLED"] >= 0.95
    cands = []
    for lvl, gs in res["levels"].items():
        for g, s in gs.items():
            if (s["total"] > 0 and s["psr"] >= PSR_BAR and s["sharpe"] > res["bh"][g]["sharpe"]
                    and s["years"] and s["years_pos"] >= math.ceil(2 * s["years"] / 3)):
                cands.append((lvl, g))
    tuning = "per-asset tuning beats one shared rule" if helps else "per-asset tuning does not beat one shared rule"
    if all(res["levels"][lvl]["all"]["total"] < 0 for lvl in LEVELS):
        return "killed", tuning + "; every level loses out of sample", cands
    if cands:
        return "candidate", tuning + f"; candidates {cands}", cands
    return "inconclusive", tuning + "; no series clears the candidate bar", cands


def render(res: dict) -> str:
    m0, m1 = res["test"]
    o = [f"asset-tuned entries and exits: {len(res['assets'])} assets in {len(res['groups'])} classes, "
         f"out of sample {Y0 + m0 // 12}-{m0 % 12 + 1:02d} to {Y0 + m1 // 12}-{m1 % 12 + 1:02d} (refit each January)"]
    o.append(f"  {'':16s}" + "".join(f"{lvl:>30s}" for lvl in LEVELS) + f"{'buy & hold':>14s}")
    for g in list(res["groups"]) + ["all"]:
        cells = []
        for lvl in LEVELS:
            s = res["levels"][lvl][g]
            cells.append(f"{s['per_trade'] * 1e4:+6.0f}bp x{s['trades']:5d} SR {s['sharpe']:+5.2f} {s['years_pos']}/{s['years']}y")
        o.append(f"  {g:16s}" + "".join(f"{c:>30s}" for c in cells) + f"{'SR ' + format(res['bh'][g]['sharpe'], '+.2f'):>14s}")
    o.append("  (net per trade, trades, monthly Sharpe, positive test years)")
    o.append("  all assets, PSR: " + ", ".join(f"{lvl} {res['levels'][lvl]['all']['psr']:.2f}" for lvl in LEVELS))
    o.append("  bootstrap P(higher Sharpe): " + ", ".join(f"{k} {v:.2f}" for k, v in res["boot"].items()))
    last = max(res["picks"]) if res["picks"] else None
    if last:
        pk = res["picks"][last]
        o.append(f"  picks for {last} (chosen on all earlier months):")
        o.append(f"    POOLED: {rule_name(pk['POOLED']) if pk['POOLED'] is not None else '-'}")
        for c, r in pk["CLASS"].items():
            o.append(f"    CLASS {c}: {rule_name(r) if r is not None else '-'}")
        o.append("    per asset (ASSET pick; its own out-of-sample record 2019 on: net per trade x trades):")
        for a in res["assets"]:
            r = pk["ASSET"].get(a)
            tot, n = res["asset_oos"]["ASSET"][a]
            rec = f"{tot / n * 1e4:+.0f}bp x{n}" if n else "no trades"
            o.append(f"      {a:6s} {rule_name(r) if r is not None else '-':64s} {rec}")
    v, why, _ = res["verdict"]
    o.append(f"verdict: {v} ({why})")
    return "\n".join(o)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("fetch", "run"))
    ap.add_argument("--scratch", type=Path, default=Path("."))
    a = ap.parse_args(argv)
    if a.cmd == "fetch":
        got = fetch(a.scratch)
        print(f"fetched {sum(1 for v in got.values() if v)} of {len(got)} assets")
        return 0
    data = load(a.scratch)
    if not data:
        print("no data: run fetch first")
        return 1
    print(render(run(data, progress=True)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
