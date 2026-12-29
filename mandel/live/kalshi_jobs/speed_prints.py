"""T-976, T-977 and T-982, step 2: do Kalshi's trades keep up in the last minute and the first seconds of a 15-minute coin market?

    job(reader, out_dir)     GET only, through the signed read-only reader; stops on Refused. No order, no key handling.

Needs ps035_job.py, ps039_job.py, t1139_gap_rule.py and speed_fair.json (our chance of Up at each second, made by speed_fair.py) beside it.
KXBTC15M and KXETH15M at every quarter hour from 2026-11-20 to 2026-12-27: the public trades of the last 60 s of the window that closes and of
the first 100 s of the one that opens. Some 16,000 to 30,000 calls, RUN_CALLS a run, resumable. The summary carries counts until all are read.
Kept of each second, block trades left out: the first and the last trade of either taker side. "Trade" below means a kept one.

A trade at p is met with what was known LAG seconds before the second it falls in; LAG 2 is judged, 0 and 5 are shown. Fee 0.07 p (1 - p).
T-976  first trade with 50 to 5 s left where a side's chance beats its price (0.05 to 0.95) by the fee and 3c. Bought at the next trade 2 s or
       more later, one cent dearer if that taker was on the other side, held to the end.
T-982  the same 2 to 30 s after the open with 2c, marked 60 s after the fill at the mean of the last trade of either taker side.
T-977  slope of the change in price on the change in our chance over a jump: last trade in the 3 s before it, first trade 2 to 4 s after it.
"""
import base64
import json
import math
import random
import zlib
from collections import Counter, defaultdict
from pathlib import Path

import ps035_job as P
import ps039_job as L
import t1139_gap_rule as G

SERIES = {"btc": "KXBTC15M", "eth": "KXETH15M"}
STEP, LAGS, WAIT, TICK, AFTER, PAGES = 900, (0, 2, 5), 2.0, 0.01, 60, 12
RUN_CALLS, MAX_CALLS, MAX_LOST = 9_500, 60_000, 60
SEED = 97620261229
E = 1e-9


class Reads(G.Reads):
    def get(self, path, params=None):
        if self.run >= RUN_CALLS or self.st["k"] >= MAX_CALLS:
            raise P.Budget()
        self.run += 1
        self.st["k"] += 1
        return self.r.get(path, params or {})


class Fair:
    def __init__(self, f):
        j = json.loads(Path(f).read_text())
        self.t0, self.t1, self.left, self.since = j["t0"], j["t1"], j["left"], j["since"]
        un = lambda s: zlib.decompress(base64.b64decode(s))
        self.c = {k: (un(v["last"]), un(v["first"]), v["jumps"]) for k, v in j["coins"].items()}
        self.nl, self.ns = self.left[0] - self.left[1] + 1, self.since[1] - self.since[0] + 1

    def last(self, c, b, n):
        """Chance of Up of the window closing at b, as known n whole seconds before it."""
        if not self.left[1] <= n <= self.left[0]:
            return None
        x = self.c[c][0][(b - self.t0) // STEP * self.nl + self.left[0] - n]
        return (x - 1) / 249 if x else None

    def first(self, c, b, k):
        if not self.since[0] <= k <= self.since[1]:
            return None
        x = self.c[c][1][(b - self.t0) // STEP * self.ns + k]
        return (x - 1) / 249 if x else None

    def jump(self, c, b):
        return self.c[c][2][(b - self.t0) // STEP]


def fee(p):
    return 0.07 * p * (1 - p)


def listing(c, st, f, coin, F, save):
    p = st["list"].setdefault(coin, dict(cur="", n=0, done=False))
    while not p["done"]:
        q = dict(series_ticker=SERIES[coin], limit=1000, min_close_ts=F.t0, max_close_ts=F.t1 + STEP, **({"cursor": p["cur"]} if p["cur"] else {}))
        ok, j = L.tried(lambda: c.get("/markets", q), st)
        if not ok:
            raise P.Budget("a listing page failed three times: " + st["last_error"])
        ms = j.get("markets") or []
        rows = [[int(round(P.ts(m["close_time"]))) - STEP, m["ticker"], int(m["result"] == "yes")] for m in ms if m.get("result") in ("yes", "no")]
        f.write(json.dumps(dict(c=coin, rows=rows)) + "\n")
        f.flush()
        p["n"] += 1
        p["cur"] = j.get("cursor") or ""
        p["done"] = not p["cur"] or not ms
        save()


def thin(v):
    """The first and the last trade of either taker side in each second, in order. v: [(t, yes price, taker is yes)]"""
    v = sorted(v, key=lambda x: x[0])
    keep = {}
    for i, (t, _, y) in enumerate(v):
        k = (math.floor(t), y)
        keep[k] = (keep[k][0] if k in keep else i, i)
    return [v[i] for i in sorted({i for a in keep.values() for i in a})]


def prints(c, tick, lo, hi):
    """Kept trades with lo <= time < hi, or None when they do not fit in PAGES pages."""
    out, cur = [], ""
    for _ in range(PAGES):
        j = c.get("/markets/trades", dict(ticker=tick, min_ts=lo, max_ts=hi, limit=1000, **({"cursor": cur} if cur else {})))
        ts = j.get("trades") or []
        for p in ts:
            if p.get("is_block_trade"):
                continue
            y, side, t = p.get("yes_price_dollars"), p.get("taker_outcome_side") or p.get("taker_side"), P.ts(p["created_time"])
            if y in (None, "") or side not in ("yes", "no"):
                raise ValueError("a trade without a dollar price or a taker side")
            if lo <= t < hi:
                out.append((round(t, 3), float(y), int(side == "yes")))
        cur = j.get("cursor")
        if not cur or not ts:
            return thin(out)
    return None


def cost(y, taker, yes):
    """Price paid for a side when the trade at yes price y is ours, one tick dearer when its taker was on the other side."""
    return (y if yes else 1 - y) + (0 if bool(taker) == yes else TICK)


def entry(v, chance, a, b, need):
    """First signal in [a, b) and its fill: (yes side?, cost, fill time, signal trade) or None; 'none' when nothing traded after it."""
    for i, (t, y, _) in enumerate(v):
        if not a <= t < b:
            continue
        f = chance(math.floor(t))
        if f is None:
            continue
        for yes, p, q in ((True, y, f), (False, 1 - y, 1 - f)):
            if 0.05 - E <= p <= 0.95 + E and q - p - fee(p) >= need - E:
                for t2, y2, k2 in v[i + 1:]:
                    if t2 >= t + WAIT:
                        c = cost(y2, k2, yes)
                        return (yes, c, t2) if c < 1 else "none"
                return "none"
    return None


def last_minute(v, F, c, b, up, lag):
    e = entry(v, lambda s: F.last(c, b, b - s + lag), b - 50, b - 5, 0.03)
    if e is None or e == "none":
        return e
    yes, p, _ = e
    return dict(c=c, t=b, x=float(up == yes) - p - fee(p), p=p)


def opening(v, F, c, b, up, lag):
    e = entry(v, lambda s: F.first(c, b, s - b - lag), b + 2, b + 30, 0.02)
    if e is None or e == "none":
        return e
    yes, p, t = e
    m = [[y for s, y, k in v if t < s <= t + AFTER and k == side] for side in (1, 0)]
    if not m[0] or not m[1]:
        return "none"
    y = (m[0][-1] + m[1][-1]) / 2
    return dict(c=c, t=b, x=(y if yes else 1 - y) - p - fee(p), held=float(up == yes) - p - fee(p), p=p)


def jump(v, F, c, b):
    n = F.jump(c, b)
    if not n:
        return None
    s, n = (1 if n > 0 else -1), abs(n)
    end = b - n
    a = [x for x in v if end - 8 <= x[0] < end - 5]
    z = [x for x in v if end + 2 <= x[0] < end + 4]
    if not a or not z:
        return "none"
    a, z = a[-1], z[0]
    f0, f1 = F.last(c, b, b - math.floor(a[0])), F.last(c, b, b - math.floor(z[0]))
    if None in (f0, f1) or not (0.1 <= a[1] <= 0.9 and 0.1 <= z[1] <= 0.9):
        return "none"
    return dict(c=c, t=b, x=s * (f1 - f0), y=s * (z[1] - a[1]))


def means(S, k="x"):
    """One value a close time, then cents with window and day clustering."""
    g = defaultdict(list)
    for r in S:
        g[r["t"]].append(r[k])
    return dict(G.two([(sum(v) / len(v), t) for t, v in g.items()]), entries=len(S))


def slope(R):
    """Least squares with a constant of y on x, standard error clustered by close time."""
    n = len(R)
    if n < 3:
        return dict(n=n)
    mx, my = sum(r["x"] for r in R) / n, sum(r["y"] for r in R) / n
    sx = sum((r["x"] - mx) ** 2 for r in R)
    if sx <= 0:
        return dict(n=n)
    b = sum((r["x"] - mx) * (r["y"] - my) for r in R) / sx
    g = defaultdict(float)
    for r in R:
        g[r["t"]] += (r["x"] - mx) * (r["y"] - my - b * (r["x"] - mx))
    se = math.sqrt(sum(e * e for e in g.values()) * len(g) / max(len(g) - 1, 1)) / sx
    return dict(n=n, slope=round(b, 4), se=round(se, 4), lo=round(b - 1.96 * se, 4), hi=round(b + 1.96 * se, 4))


def judged(S, min_n, F):
    mid = (F.t0 + F.t1) // 2
    out = dict(all=means(S), by_coin={c: means([r for r in S if r["c"] == c]) for c in SERIES},
               first_half=means([r for r in S if r["t"] < mid]), second_half=means([r for r in S if r["t"] >= mid]), mean_price=round(sum(r["p"] for r in S) / len(S), 4) if S else None)
    a = out["all"]
    good = lambda *v: all(x.get("mean_c", -9) > 0 for x in v)
    out["bar_met"] = None if a["entries"] < min_n else bool((a["t"] or 0) >= 2.5 and good(a, out["first_half"], out["second_half"]))
    return out


def score(W, Q, F):
    rng = random.Random(SEED)
    A, O, cnt = {k: [] for k in LAGS}, {k: [] for k in LAGS}, Counter()
    J, R1, R2, brier = [], [], [], [0.0, 0.0, 0]
    for (c, b, part), v in sorted(Q.items()):
        w = W.get((c, b - STEP if part == "last" else b))
        if w is None or not v:
            cnt[f"{part}: no trades or no result"] += 1
            continue
        up = bool(w[1])
        for lag in LAGS:
            e = (last_minute if part == "last" else opening)(v, F, c, b, up, lag)
            if e == "none":
                cnt[f"{part}: signal without a fill or a mark, lag {lag}"] += 1
            elif e:
                (A if part == "last" else O)[lag].append(e)
        a, z = (b - 50, b - 5) if part == "last" else (b + 2, b + 30)
        known = (lambda s: F.last(c, b, b - s + 2)) if part == "last" else (lambda s: F.first(c, b, s - b - 2))
        x = [(t, y) for t, y, _ in v if a <= t < z and 0.05 <= y <= 0.95 and known(math.floor(t)) is not None]
        if x:
            t, y = rng.choice(x)
            f = known(math.floor(t))
            if part == "last":
                R1.append(dict(t=b, x=f - y, y=up - y))
                brier[0] += (f - up) ** 2
                brier[1] += (y - up) ** 2
                brier[2] += 1
            else:
                m = [[q for s, q, k in v if t < s <= t + AFTER and k == side] for side in (1, 0)]
                if m[0] and m[1]:
                    R2.append(dict(t=b, x=f - y, y=(m[0][-1] + m[1][-1]) / 2 - y))
        if part == "last":
            j = jump(v, F, c, b)
            if j == "none":
                cnt["jump without trades at both times"] += 1
            elif j:
                J.append(j)
    t976, t982 = judged(A[2], 600, F), judged(O[2], 500, F)
    s1, s2 = slope(R1), slope(R2)
    t976.update(slope_of_result_on_gap=s1, brier=dict(ours=round(brier[0] / brier[2], 5), price=round(brier[1] / brier[2], 5), n=brier[2]) if brier[2] else None,
                other_lags={k: means(A[k]) for k in LAGS if k != 2})
    t982.update(slope_of_next_minute_on_gap=s2, held_to_the_end=means(O[2], "held"), other_lags={k: means(O[k]) for k in LAGS if k != 2})
    t976["VERDICT"] = "INCONCLUSIVE: too few" if t976["bar_met"] is None else "SUPPORTED" if t976["bar_met"] and s1.get("lo", -1) > 0 else "NOT SUPPORTED"
    t982["VERDICT"] = "INCONCLUSIVE: too few" if t982["bar_met"] is None else "SUPPORTED" if t982["bar_met"] and all(v.get("mean_c", -9) > 0 for v in t982["by_coin"].values()) else "NOT SUPPORTED"
    s3 = slope(J)
    by = {c: slope([r for r in J if r["c"] == c]) for c in SERIES}
    t977 = dict(s3, by_coin=by)
    t977["VERDICT"] = "INCONCLUSIVE: too few" if s3["n"] < 250 else "SUPPORTED" if s3["lo"] > 1 and all(v.get("slope", 0) > 1 for v in by.values()) else "NOT SUPPORTED"
    return dict(t976_last_minute=t976, t982_first_seconds=t982, t977_jumps=t977, counts=dict(cnt))


def job(reader, out_dir):
    out_dir = Path(out_dir)
    raw = out_dir / "raw" / "speed"
    raw.mkdir(parents=True, exist_ok=True)
    (out_dir / "summary").mkdir(parents=True, exist_ok=True)
    F = Fair(Path(__file__).with_name("speed_fair.json"))
    sf, pf, qf = raw / "state.json", raw / "pages.jsonl", raw / "prints.jsonl"
    st = json.loads(sf.read_text()) if sf.exists() else dict(k=0, failed={}, lost={}, list={}, too_many=0)
    save = lambda: sf.write_text(json.dumps(st))
    c, status, lost, W, want = Reads(reader, st), "complete", 0, {}, []
    done = {(r["c"], r["b"], r["part"]) for r in L.lines(qf)}
    try:
        with pf.open("a") as f:
            for coin in SERIES:
                listing(c, st, f, coin, F, save)
        for p in L.lines(pf):
            for t, tick, up in p["rows"]:
                W[(p["c"], t)] = (tick, up)
        for b in range(F.t0, F.t1, STEP):
            for coin in SERIES:
                for part, t in (("last", b - STEP), ("first", b)):
                    if (coin, t) in W:
                        want.append((coin, b, part, W[(coin, t)][0]))
        with qf.open("a") as f:
            for coin, b, part, tick in want:
                if (coin, b, part) in done:
                    continue
                lo, hi = (b - 60, b) if part == "last" else (b, b + 100)
                ok, v = L.tried(lambda: prints(c, tick, lo, hi), st)
                if not ok:                           # left for the next run; one that fails in two runs is written as missing
                    k = f"{coin}:{b}:{part}"
                    st["lost"][k] = st["lost"].get(k, 0) + 1
                    if st["lost"][k] < 2:
                        lost += 1
                        if lost > MAX_LOST:
                            raise P.Budget("too many trade reads failed: " + st["last_error"])
                        continue
                elif v is None:
                    st["too_many"] += 1
                f.write(json.dumps(dict(c=coin, b=b, part=part, v=v or [])) + "\n")
                f.flush()
                done.add((coin, b, part))
        if lost:
            status = f"{lost} trade reads failed; rerun to read them"
    except P.Budget as e:
        status = str(e) or "stopped at a call bound; rerun to resume"
    except Exception as e:
        if type(e).__name__ not in ("Refused", "ValueError"):
            raise
        status = "stopped: " + (type(e).__name__ + " " + str(e))[:160]
    finally:
        save()
    out = dict(test="T-976 T-977 T-982", status=status, calls_total=st["k"], wanted=len(want), read=len(done), more_than_fits=st["too_many"], failed_reads=st["failed"], last_error=st.get("last_error"))
    if status == "complete":
        out.update(score(W, {(r["c"], r["b"], r["part"]): r["v"] for r in L.lines(qf)}, F))
    (out_dir / "summary" / "speed.json").write_text(json.dumps(out, indent=1))
    return out
