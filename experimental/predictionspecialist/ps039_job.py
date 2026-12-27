"""PS-039 job (the read for Mandel's T-1130) for the box's signed read-only Kalshi reader (mandel/live/kalshi_read.py).

    job(reader, out_dir)      uses only reader.get(path, params), GET under /trade-api/v2; stops on Refused.

Question: after three or more 15-minute windows in a row that settled the same way, is the other side worth more than
Kalshi's own price one minute in, when the run was a big move? KXBTC15M, KXETH15M, KXSOL15M. Research only: public market
data in, files out. No order, no account endpoint, no key handling.

Needs two approved files beside it: ps035_job.py (call bounds, parsing, fee, clustering) and ps039_sizes.json (which
third of size a run is in, worked out from Coinbase minutes by ps039_sizes.py because the reader reaches no Coinbase host;
thirds only, cuts frozen by T-1054). Runs, their length and the result come from Kalshi's settled results alone.
Routes, all signed already: /historical/cutoff, /historical/markets, /markets, /historical/markets/{ticker}/candlesticks,
/markets/candlesticks.
Calls: about 120 listing pages; one candle read for each big or small run before the venue's cutoff (about 14,000); a batch
read for each 11 closes after it (about 550). The middle third is priced after the cutoff only, where it costs nothing: it
is reported and never judged. Bounds, RUN_CALLS a run and MAX_CALLS in all, are ps035_job's; resumable, two or three runs.
Raw files stay on the box in out_dir/raw/ps039. The summary carries counts only until every price is read.
"""
import json
import math
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import ps035_job as P

SERIES = {"btc": "KXBTC15M", "eth": "KXETH15M", "sol": "KXSOL15M"}
SIZES = Path(__file__).parent / "ps039_sizes.json"
T0 = int(datetime(2026, 1, 1, tzinfo=timezone.utc).timestamp())        # window starts from here
T1 = int(datetime(2026, 12, 27, tzinfo=timezone.utc).timestamp())      # to here, exclusive
STEP, LONGEST, MIN_N, MAX_LOST = 900, 12, 6000, 20
NAMES = ("small", "middle", "big")
day = lambda t: datetime.fromtimestamp(t, timezone.utc)


def load_sizes(f=None):
    j = json.loads((f or SIZES).read_text())
    if j["t0"] != T0 or j["step"] != STEP or j["cuts"] != [0.8217, 1.4425] or j["lens"] != [3, LONGEST]:
        raise ValueError("ps039_sizes.json is not the registered one")
    return j["codes"]


def third(codes, coin, t, n):
    i = (t - T0) // STEP
    if not (3 <= n <= LONGEST and 0 <= i < len(codes[coin]) // 5):
        return None
    d = (int(codes[coin][5 * i:5 * i + 5], 16) >> (2 * (n - 3))) & 3
    return None if d == 3 else d


def tried(fn, st):
    """(True, fn()), or (False, None) after ps035_job.TRIES. A refusal, a bound and a ValueError are never tried again."""
    for go in range(P.TRIES):
        try:
            return True, fn()
        except Exception as e:
            k = type(e).__name__
            if k in ("Refused", "Budget", "ValueError"):
                raise
            st["failed"][k] = st["failed"].get(k, 0) + 1
            st["last_error"] = (k + ": " + str(e))[:200]
            P.nap(10)
    return False, None


def lines(f):
    if f.exists():
        with f.open() as h:
            for x in h:
                yield json.loads(x)


def pages(c, st, f, coin, src, save):
    """Every page of one listing: [window start, ticker, 1 if it settled Up]. A restart goes on from the saved cursor."""
    p = st["list"].setdefault(f"{coin}:{src}", dict(cur="", n=0, done=False))
    while not p["done"]:
        q = dict(series_ticker=SERIES[coin], limit=1000)
        if src == "live":
            q.update(min_close_ts=T0, max_close_ts=T1 + 1)
        if p["cur"]:
            q["cursor"] = p["cur"]
        ok, j = tried(lambda: c.get("/markets" if src == "live" else "/historical/markets", q), st)
        if not ok:
            raise P.Budget("a listing page failed three times: " + st["last_error"])
        ms, rows = j.get("markets") or [], []
        for m in ms:
            t = int(round(P.ts(m["close_time"]))) - STEP
            if T0 <= t < T1 and t % STEP == 0 and m["ticker"].startswith(SERIES[coin] + "-") and m.get("result") in ("yes", "no"):
                rows.append([t, m["ticker"], int(m["result"] == "yes")])
        f.write(json.dumps(dict(c=coin, rows=rows)) + "\n")
        f.flush()
        p["n"] += 1
        p["cur"] = j.get("cursor") or ""
        p["done"] = not p["cur"] or not ms
        save()


def runs(W, codes):
    """W: {(coin, start): (ticker, up)} -> the windows after a run of three or more, with the run's length, side and third."""
    S = {}
    for (coin, t), (tick, up) in W.items():
        n, d = 0, None
        while n <= LONGEST:
            w = W.get((coin, t - STEP * (n + 1)))
            if w is None or d is not None and w[1] != d:
                break
            n, d = n + 1, w[1]
        if n >= 3:
            S[(coin, t)] = dict(c=coin, t=t, tick=tick, up=up, n=n, d=d, z=third(codes, coin, t, n))
    return S


def quote(ks, t):
    """[yes bid, yes ask] at the close of the candle that ends 60 s in, or None."""
    for k in ks or []:
        if k["end_period_ts"] == t + 60:
            return [P.px(k.get("yes_bid")), P.px(k.get("yes_ask"))]
    return None


def one(c, r):
    j = c.get(f"/historical/markets/{r['tick']}/candlesticks", dict(start_ts=r["t"] + 60, end_ts=r["t"] + 120, period_interval=1))
    return quote(j.get("candlesticks"), r["t"])


def batch(c, rs):
    j = c.get("/markets/candlesticks", dict(market_tickers=",".join(r["tick"] for r in rs), start_ts=rs[0]["t"] + 60, end_ts=rs[-1]["t"] + 60, period_interval=1))
    got = {m.get("market_ticker"): m.get("candlesticks") for m in j.get("markets") or []}
    return [quote(got.get(r["tick"]), r["t"]) for r in rs]


def price(r, q):
    """(mid, bid, ask) of the reversal side, or None: two-sided, spread 5c or less."""
    if not q or q[0] is None or q[1] is None or not 0 < q[0] < q[1] < 1 or q[1] - q[0] > P.WIDE + 1e-9:
        return None
    b, a = (1 - q[1], 1 - q[0]) if r["d"] else q
    return (a + b) / 2, b, a


def mean(v):
    """[(x in dollars, window start)] -> cents, clustered by window start as T-1130 registers it."""
    d = P.cmean(v)
    return {"windows" if k == "days" else k: x for k, x in d.items()}


def less(a, b):
    """Mean of a less mean of b, in cents, clustered by window start over both together."""
    if not a or not b:
        return dict(n=0)
    g, m = defaultdict(float), []
    for v, s in ((a, 1), (b, -1)):
        k = sum(x for x, _ in v) / len(v)
        m.append(k)
        for x, d in v:
            g[d] += s * (x - k) / len(v)
    se = math.sqrt(sum(e * e for e in g.values()) * len(g) / max(len(g) - 1, 1))
    return dict(n=len(a) + len(b), windows=len(g), mean_c=round(100 * (m[0] - m[1]), 3), se_c=round(100 * se, 3), t=round((m[0] - m[1]) / se, 2) if se else None)


def score(S, Q, cut):
    R = []
    for h, r in S.items():
        e = price(r, Q.get(h)) if r["z"] is not None else None
        if e:
            win = int(r["up"] != r["d"])
            R.append(dict(r, mid=e[0], over=win - e[0], win=win, net=win - e[2] - P.fee(e[2]), mk=win - e[1], ask=e[2]))
    half = (min((r["t"] for r in R), default=T0) + T1) // 2
    ps023 = int(datetime(2026, 10, 28, tzinfo=timezone.utc).timestamp())

    def show(x):
        if not x:
            return dict(n=0)
        d = mean([(r["over"], r["t"]) for r in x])
        d.update(reversed=round(sum(r["win"] for r in x) / len(x), 4), mid=round(sum(r["mid"] for r in x) / len(x), 4), ask=round(sum(r["ask"] for r in x) / len(x), 4),
                 buy_at_the_ask_after_fee=mean([(r["net"], r["t"]) for r in x]), rest_if_every_bid_filled=mean([(r["mk"], r["t"]) for r in x]))
        return d

    pick = lambda z, f=lambda r: True: [r for r in R if r["z"] == z and f(r)]
    v = lambda x: [(r["over"], r["t"]) for r in x]
    judged = pick(0) + pick(2)
    out = dict(big=show(pick(2)), small=show(pick(0)), big_less_small=less(v(pick(2)), v(pick(0))), middle_after_the_cutoff_only=show([r for r in pick(1) if r["t"] >= cut]),
               halves_split_at=day(half).strftime("%Y-%m-%d"), big_first_half=show(pick(2, lambda r: r["t"] < half)), big_second_half=show(pick(2, lambda r: r["t"] >= half)),
               **{f"big_{c}": show(pick(2, lambda r: r["c"] == c)) for c in SERIES},
               **{f"{NAMES[z]}_{a}": show(pick(z, f)) for z in (0, 2) for a, f in (("before_ps023", lambda r: r["t"] < ps023), ("from_ps023", lambda r: r["t"] >= ps023),
                  ("run_3", lambda r: r["n"] == 3), ("run_4", lambda r: r["n"] == 4), ("run_5_or_more", lambda r: r["n"] >= 5))},
               dropped=dict(Counter(f"{NAMES[r['z']]}: " + ("no candle ending 60 s in" if Q.get(h) is None else "one-sided or wider than 5c") for h, r in S.items()
                                    if r["z"] in (0, 2) and price(r, Q.get(h)) is None)), runs_of_unknown_size=sum(r["z"] is None for r in S.values()),
               runs_judged=len(judged), big_and_small_runs=sum(r["z"] in (0, 2) for r in S.values()),
               reversal_rate_all_runs_by_third={NAMES[z]: round(sum(r["up"] != r["d"] for r in S.values() if r["z"] == z) / max(sum(r["z"] == z for r in S.values()), 1), 4) for z in range(3)})
    b, d = out["big"], out["big_less_small"]
    if len(judged) < MIN_N:
        out["VERDICT"] = "TOO FEW"
    else:
        ok = b.get("mean_c", -9) >= 1.5 and (b.get("t") or 0) >= 2.5 and d.get("mean_c", -9) > 0 and (d.get("t") or 0) >= 1.65 \
            and all(out[k].get("mean_c", -9) > 0 for k in ("big_first_half", "big_second_half", *(f"big_{c}" for c in SERIES)))
        out["VERDICT"] = "PASS" if ok else "NOT SUPPORTED"
    return out


def job(reader, out_dir):
    out_dir = Path(out_dir)
    raw = out_dir / "raw" / "ps039"
    raw.mkdir(parents=True, exist_ok=True)
    (out_dir / "summary").mkdir(parents=True, exist_ok=True)
    codes = load_sizes()
    sf, pf, cf = raw / "state.json", raw / "pages.jsonl", raw / "prices.jsonl"
    st = json.loads(sf.read_text()) if sf.exists() else dict(k=0, failed={}, list={}, lost={}, cut=None)
    save = lambda: sf.write_text(json.dumps(st))
    c, status, S, lost = P.Reads(reader, st), "complete", {}, 0
    Q = {(r["c"], r["t"]): r["q"] for r in lines(cf)}
    try:
        now = P.ts(c.get("/historical/cutoff")["market_settled_ts"])
        st["cut"] = st["cut"] or now                 # the middle third is chosen by the first run's cutoff, prices are asked for by today's
        with pf.open("a") as f:
            for coin in SERIES:
                for src in ("live", "history"):
                    pages(c, st, f, coin, src, save)
        W = {(p["c"], t): (tick, up) for p in lines(pf) for t, tick, up in p["rows"]}
        S = runs(W, codes)
        want = sorted((r for h, r in S.items() if h not in Q and r["z"] is not None and (r["z"] != 1 or r["t"] >= st["cut"])), key=lambda r: (r["t"], r["c"]))
        with cf.open("a") as f:
            i = 0
            while i < len(want):
                rs = [want[i]]
                if want[i]["t"] >= now:
                    while i + len(rs) < len(want) and want[i + len(rs)]["t"] - rs[0]["t"] <= 10 * STEP:
                        rs.append(want[i + len(rs)])
                i += len(rs)
                ok, qs = tried(lambda: batch(c, rs), st) if rs[0]["t"] >= now else tried(lambda: [one(c, rs[0])], st)
                for r, q in zip(rs, qs or [None] * len(rs)):
                    good = ok
                    if ok and q is None:             # the other route, once: a market near the cutoff can be on either side
                        good, q = tried((lambda: one(c, r)) if r["t"] >= now else (lambda: batch(c, [r])[0]), st)
                    if not good:                     # left for the next run; one that fails in two runs is written as missing
                        k = f"{r['c']}:{r['t']}"
                        st["lost"][k] = st["lost"].get(k, 0) + 1
                        lost += st["lost"][k] < 2
                    if good or st["lost"][k] >= 2:
                        Q[(r["c"], r["t"])] = q
                        f.write(json.dumps(dict(c=r["c"], t=r["t"], q=q)) + "\n")
                f.flush()
                if lost > MAX_LOST:
                    raise P.Budget("too many prices could not be read: " + st["last_error"])
        if lost:
            status = f"{lost} prices could not be read; rerun to read them"
    except P.Budget as e:
        status = str(e) or "stopped at a call bound; rerun to resume"
    except Exception as e:
        if type(e).__name__ not in ("Refused", "ValueError"):
            raise
        status = "stopped: " + (type(e).__name__ + " " + str(e))[:160]
    finally:
        save()
    n = Counter(NAMES[r["z"]] if r["z"] is not None else "unknown" for r in S.values())
    first = {k: min((t for x, t in S if x == k), default=None) for k in SERIES}
    out = dict(test="PS-039 / T-1130", status=status, calls_total=st["k"], pages={k: v["n"] for k, v in st["list"].items()},
               cutoff=st["cut"] and day(st["cut"]).strftime("%Y-%m-%d"), first_run={k: v and day(v).strftime("%Y-%m-%d") for k, v in first.items()},
               runs_of_3_or_more=len(S), by_third=dict(n), prices_read=len(Q), prices_missing=sum(q is None for q in Q.values()), prices_lost_in_two_runs=sum(v >= 2 for v in st["lost"].values()), failed_reads=st["failed"], last_error=st.get("last_error"))
    if status == "complete":
        out["score"] = score(S, Q, st["cut"])
    (out_dir / "summary" / "ps039.json").write_text(json.dumps(out, indent=1))
    return out
