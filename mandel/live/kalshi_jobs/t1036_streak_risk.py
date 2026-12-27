"""T-1036, T-1034 and T-1033 job: how many independent bets the live streak test really makes, whether its bad windows
cluster in time, and what a rising loss floor would do to it.

    job(reader, out_dir)     sends NO request: it reads the responses PS-023, PS-027 and PS-029 left under out_dir/raw.

Needs ps023_job.py and ps024_job.py beside it. Research only: files in, one summary out. No order, no key handling.

A bid: after three or more settled windows one way with no gap, the reversal side of the next window at the minute-1 best
bid (ask 0.05 to 0.95). It counts as filled when the ask of that side trades down to it in minutes 2 or 3 (candle low).
Result of a bid: 1 or 0 less the bid. The maker fee on these series is zero. Clusters and resampled blocks are UTC days.

T-1036  mean pairwise correlation (phi) of settled results over coin pairs that both carry a same-side streak bid, each
        coin centred on its own overall rate, weighted by pair count. Bar: lower 95% bound above 0.35.
T-1034  autocorrelation of the window-mean result, averaged over lags 1 to 4, all bids, centred on the overall mean.
        Bar: 95% interval inside plus or minus 0.05.
T-1033  resampled books of 1,000 filled bets, six contracts each, starting 47 dollars up: a fixed floor 50 below zero,
        that floor raised by half of the peak, and 50 below the peak, at an imposed edge of -1c, 0 and +1c.
The judged coins are the seven that trade live. Cardano, named here until 2026-12-27, has no 15-minute market and no stored window, so the
first run (12-27) stopped before computing anything. Every stored coin is reported too.
"""
import json
import math
import random
from collections import defaultdict
from pathlib import Path

import ps023_job as base
import ps024_job as v

TEN = {**base.SER, "near": "KXNEAR15M", "hype": "KXHYPE15M", "bnb": "KXBNB15M", "zec": "KXZEC15M", "ada": "KXADA15M"}
LIVE = ("btc", "eth", "sol", "near", "zec", "bnb", "hype")
CORE = ("btc", "eth", "sol")
DRAWS, BOOKS, MIX_BOOKS, SEED = 2000, 20000, 5000, 103620261226
PHI_BAR, PHI_N, AC_BAR, AC_N = 0.35, 1500, 0.05, 2500
START, STOP, BETS, SIZE, EDGES = 47.0, 50.0, 1000, 6.0, (-0.01, 0.0, 0.01)
DAY = 86400


def bids(W, coins):
    """Every streak bid of these coins: coin, close, side, bid (None without a usable quote), win, filled."""
    out = []
    for (coin, close), m in sorted(W.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        if coin not in coins:
            continue
        n, last = 0, None
        while n < 3:
            p = W.get((coin, close - 900 * (n + 1)))
            if p is None or (last is not None and p["up"] != last):
                break
            last, n = p["up"], n + 1
        if n < 3:
            continue
        yes = not last
        q = v.side_quote(m["q"].get(1), yes)
        ok = bool(q and 0.05 <= q[1] <= 0.95)
        later = [v.side_quote(m["q"].get(k), yes) for k in (2, 3)] if ok else []
        out.append(dict(coin=coin, close=close, yes=yes, win=float(m["up"] == yes), bid=q[0] if ok else None,
                        filled=any(x and x[2] <= q[0] + 1e-9 for x in later)))
    return out


def interval(by_day, est, rng, draws=DRAWS):
    """est(list of day rows) on every day, and its 95% interval over resampled days with the standard error."""
    days = sorted(by_day)
    rows = [by_day[d] for d in days]
    e, got = est(rows), []
    for _ in range(draws if len(days) > 1 else 0):
        x = est([rows[rng.randrange(len(rows))] for _ in rows])
        if x is not None:
            got.append(x)
    if e is None or len(got) < draws * 0.9 or not got:
        return dict(value=None if e is None else round(e, 4), lo=None, hi=None, se=None, days=len(days))
    got.sort()
    mu = sum(got) / len(got)
    se = math.sqrt(sum((x - mu) ** 2 for x in got) / (len(got) - 1))
    return dict(value=round(e, 4), lo=round(got[int(0.025 * len(got))], 4), hi=round(got[int(0.975 * len(got)) - 1], 4), se=round(se, 4), days=len(days))


# ---- T-1036

def phi(W, B, coins, rng, everywhere=False, span=None):
    """Weighted mean pairwise phi. A day row is {pair: [sum of standardised products, count]}."""
    inside = lambda t: span is None or span[0] <= t < span[1]
    rate = {}
    for c in coins:
        r = [m["up"] for (x, t), m in W.items() if x == c]
        rate[c] = sum(r) / len(r) if r else 0.0
    sd = {c: math.sqrt(p * (1 - p)) for c, p in rate.items()}
    groups = defaultdict(list)
    if everywhere:
        for (c, t), m in W.items():
            if c in coins and inside(t):
                groups[(t, 0)].append((c, m["up"]))
    else:
        for b in B:
            if b["coin"] in coins and inside(b["close"]):
                groups[(b["close"], b["yes"])].append((b["coin"], W[(b["coin"], b["close"])]["up"]))
    by_day, closes = defaultdict(lambda: defaultdict(lambda: [0.0, 0])), set()
    for (t, _), g in groups.items():
        g = sorted(x for x in g if sd[x[0]] > 0)
        if len(g) > 1:
            closes.add(t)
        for i in range(len(g)):
            for j in range(i + 1, len(g)):
                (a, ua), (b, ub) = g[i], g[j]
                r = by_day[(t - 1) // DAY][(a, b)]
                r[0] += (ua - rate[a]) * (ub - rate[b]) / (sd[a] * sd[b])
                r[1] += 1

    def est(rows):                       # weighting each pair's phi by its count is the plain mean of the products
        s = sum(x[0] for r in rows for x in r.values())
        n = sum(x[1] for r in rows for x in r.values())
        return s / n if n else None
    out = interval(by_day, est, rng)
    f = out["value"]
    out.update(windows=len(closes), pair_rows=sum(x[1] for r in by_day.values() for x in r.values()))
    if f is not None:
        out["independent_bets_in_nine"] = round(9 / (1 + 8 * f), 2) if 1 + 8 * f > 0 else None
    return out


# ---- T-1034

def autocorr(B, rng, filled=False, span=None, cross=False, lags=(1, 2, 3, 4)):
    """Average autocorrelation of the window-mean result over the lags. cross: products of different coins only."""
    g = defaultdict(list)
    for b in B:
        if b["bid"] is not None and (b["filled"] or not filled) and (span is None or span[0] <= b["close"] < span[1]):
            g[b["close"]].append((b["coin"], b["win"] - b["bid"]))
    if len(g) < 10:
        return dict(value=None, pairs_lag1=0)
    x = {t: sum(r for _, r in z) / len(z) for t, z in g.items()}
    m = sum(x.values()) / len(x)
    var = sum((y - m) ** 2 for y in x.values()) / len(x)
    by_day, n1 = defaultdict(lambda: [[0.0, 0] for _ in lags]), 0
    for t in x:
        by_day[(t - 1) // DAY]           # a day with no pair still counts as a day
        for i, k in enumerate(lags):
            u = t + 900 * k
            if u not in x:
                continue
            if cross:
                pr = [(a - m) * (b - m) for ca, a in g[t] for cb, b in g[u] if ca != cb]
                if not pr:
                    continue
                y = sum(pr) / len(pr)
            else:
                y = (x[t] - m) * (x[u] - m)
            r = by_day[(t - 1) // DAY][i]
            r[0] += y
            r[1] += 1
            n1 += k == lags[0]

    def est(rows):
        out = []
        for i in range(len(lags)):
            n = sum(r[i][1] for r in rows)
            if not n:
                return None
            out.append(sum(r[i][0] for r in rows) / n / var)
        return sum(out) / len(out)
    out = interval(by_day, est, rng)
    first, last = min(x), max(x)
    out.update(pairs_lag1=n1, windows=len(x), windows_without_a_bid=(last - first) // 900 + 1 - len(x),
               t=round(out["value"] / out["se"], 2) if out.get("se") else None)
    return out


# ---- T-1033

def contracts(b, mix):
    return ((1.0 if b["coin"] in CORE else 0.5) / b["bid"]) if mix else SIZE


def floors(B, rng, books, mix=False):
    """Final result of resampled books under three floors, on the same draws. Dollars, zero = the restart point."""
    F = [b for b in B if b["filled"]]
    if len(F) < 100:
        return dict(filled_bets=len(F))
    mean = sum(contracts(b, mix) * (b["win"] - b["bid"]) for b in F) / sum(contracts(b, mix) for b in F)      # per contract
    days = defaultdict(lambda: defaultdict(lambda: [0.0, 0.0, 0]))
    for b in F:
        r = days[(b["close"] - 1) // DAY][b["close"]]
        n = contracts(b, mix)
        r[0] += n * (b["win"] - b["bid"] - mean)
        r[1] += n
        r[2] += 1
    D = [[tuple(r) for _, r in sorted(d.items())] for _, d in sorted(days.items())]
    out = dict(filled_bets=len(F), days=len(D), books=books)
    names = ("fixed", "half_of_peak", "trail_50")
    draws = []
    for _ in range(books):
        n, seq = 0, []
        while n < BETS:
            for w in D[rng.randrange(len(D))]:
                seq.append(w)
                n += w[2]
                if n >= BETS:
                    break
        draws.append(seq)
    for e in EDGES:
        fin, stopped, placed = {k: [] for k in names}, dict.fromkeys(names, 0), dict.fromkeys(names, 0.0)
        for seq in draws:
            p = peak = START
            live, used = {k: True for k in names}, 0.0
            for s, c, _ in seq:
                p += s + e * c
                used += c
                peak = max(peak, p)
                for k, f in (("fixed", -STOP), ("half_of_peak", -STOP + peak / 2), ("trail_50", peak - STOP)):
                    if live[k] and p <= f:
                        live[k] = False
                        fin[k].append(p)
                        stopped[k] += 1
                        placed[k] += used
                if not (live["fixed"] or live["half_of_peak"] or live["trail_50"]):
                    break
            for k in names:
                if live[k]:
                    fin[k].append(p)
                    placed[k] += used
        out[f"edge_{e * 100:+.0f}c"] = {k: dict(mean_change=round(sum(fin[k]) / books - START, 3), below_restart=round(sum(x < 0 for x in fin[k]) / books, 4),
                                                fifth_percentile=round(sorted(fin[k])[int(0.05 * books)], 2), stopped=round(stopped[k] / books, 4),
                                                contracts=round(placed[k] / books, 1)) for k in names}
        out[f"edge_{e * 100:+.0f}c"]["checks"] = checks(e, fin["fixed"], fin["half_of_peak"])
    out["all_four_hold"] = all(out[f"edge_{e * 100:+.0f}c"]["checks"]["holds"] for e in EDGES)
    return out


def mse(x):
    m = sum(x) / len(x)
    return m, 1.96 * math.sqrt(sum((y - m) ** 2 for y in x) / (len(x) - 1) / len(x))


def checks(e, a, b):
    """The registered statement at this edge, from paired books, with its 95% simulation bounds."""
    if e < 0:                             # b - a >= 0.15 * loss of a, written as one paired number that must be above zero
        m, h = mse([(y - x) + 0.15 * (x - START) for x, y in zip(a, b)])
        return dict(statement="cuts the mean loss by at least 15%", paired=round(m, 3), half=round(h, 3), holds=m - h > 0)
    if e > 0:
        m, h = mse([(x - y) - 0.10 * (x - START) for x, y in zip(a, b)])
        return dict(statement="costs at least 10% of the mean gain", paired=round(m, 3), half=round(h, 3), holds=m - h > 0)
    m, h = mse([y - x for x, y in zip(a, b)])
    q, g = mse([float(y < 0) - float(x < 0) for x, y in zip(a, b)])
    return dict(statement="moves the mean by under 1 dollar and does not lower the chance of ending below the restart", paired=round(m, 3), half=round(h, 3),
                below_restart_change=round(q, 4), below_restart_half=round(g, 4), holds=abs(m) + h < 1 and q - g >= 0)


# ----

def evaluate(W, books=BOOKS, mix_books=MIX_BOOKS):
    rng = random.Random(SEED)
    ts = sorted({t for _, t in W})
    mid = ts[len(ts) // 2]
    halves = dict(first_half=(ts[0], mid), second_half=(mid, ts[-1] + 1))
    B = bids(W, LIVE)
    out = dict(windows=len(W), closes=len(ts), days=len({(t - 1) // DAY for t in ts}), bids=len(B), bids_with_a_quote=sum(b["bid"] is not None for b in B),
               filled=sum(b["filled"] for b in B), windows_by_coin={c: sum(k[0] == c for k in W) for c in TEN})
    p = phi(W, B, LIVE, rng)
    a = dict(judged=p, **{h: phi(W, B, LIVE, rng, span=s) for h, s in halves.items()}, all_windows=phi(W, B, LIVE, rng, everywhere=True),
             btc_eth_sol=phi(W, B, CORE, rng), ten_coins=phi(W, bids(W, TEN), tuple(TEN), rng))
    a["verdict"] = ("too few" if p["windows"] < PHI_N or p["lo"] is None else "supported" if p["lo"] > PHI_BAR else
                    "refuted" if p["hi"] < PHI_BAR else "inconclusive")
    out["T-1036"] = a
    j = autocorr(B, rng)
    a = dict(judged=j, **{h: autocorr(B, rng, span=s) for h, s in halves.items()}, filled_only=autocorr(B, rng, filled=True),
             different_coins_only=autocorr(B, rng, cross=True), lags_5_to_8=autocorr(B, rng, lags=(5, 6, 7, 8)))
    hv = [a[h] for h in halves]
    a["verdict"] = ("too few" if j["pairs_lag1"] < AC_N or j["lo"] is None else "supported" if -AC_BAR < j["lo"] and j["hi"] < AC_BAR else
                    "clusters: the floor test needs this dependence" if j["value"] > AC_BAR and all(h["value"] and h["value"] > 0 and (h["t"] or 0) >= 3 for h in hv)
                    else "inconclusive")
    out["T-1034"] = a
    f = floors(B, rng, books)
    f["live_bet_mix"] = floors(B, rng, mix_books, mix=True)
    f["verdict"] = "too few" if f["filled_bets"] < 2500 else "supported" if f["all_four_hold"] else "not supported"
    out["T-1033"] = f
    return out


def job(reader, out_dir):
    out_dir = Path(out_dir)
    old = base.SER
    base.SER = TEN                        # v.load reads the coin names from this mapping
    try:
        W = v.load([d for d in (out_dir / "raw" / x for x in ("ps023", "ps027", "ps029")) if d.exists()])
    finally:
        base.SER = old
    W = {k: m for k, m in W.items() if base.T0 < k[1] < base.T1 and k[1] % 900 == 0}
    have = {k[0] for k in W}
    ok = all(c in have for c in LIVE) and len(W) >= 40000
    res = evaluate(W) if ok else dict(windows=len(W), coins=sorted(have), verdict="not run: the stored responses are not all here")
    s = dict(test="T-1036 T-1034 T-1033", status="complete" if ok else "stopped", calls_this_run=0, rows=res)
    (out_dir / "summary").mkdir(parents=True, exist_ok=True)
    (out_dir / "summary" / "t1036.json").write_text(json.dumps(s, indent=1))
    print({k: res[k]["verdict"] for k in ("T-1036", "T-1034", "T-1033")} if ok else res["verdict"])
    return s
