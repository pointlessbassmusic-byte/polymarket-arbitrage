"""T-1163, T-1164 and the first stage of T-1041: does Kalshi price the reversal of a run right in its 15-minute currency and Treasury markets?

    job(reader, out_dir)     GET only, through the signed read-only reader; stops on Refused. No order, no key handling.

Needs ps035_job.py, ps039_job.py and t1139_gap_rule.py beside it. Nobody has read the past prices of these eight series: KXAUDUSD15M,
KXUSDCAD15M, KXUSDJPY15M, KXUSDMXN15M (T-1163) and KX2YRRATE15M, KX5YRRATE15M, KX10YRRATE15M, KX30YRRATE15M (T-1164). Windows open from
2026-01-01, or from the day a series starts, to 2026-12-21: the paper bot's own weeks come after and are left out.
Calls: the listings (some 60 pages); before the venue's cutoff one candle read for each window after a run of three or more; after it a batch
read for every window, 40 markets a call. At most RUN_CALLS a run and MAX_CALLS in all, resumable. Raw rows stay in out_dir/raw/t1163.
The summary carries counts only until every price is read.

Signal: three or more windows in a row, all listed and settled, went one way. Side: the reversal. Price: the candle that ends 60 s in, two-sided
and 5c wide or less. Judged for each group, pooled: 100 if that side wins, else 0, less its mid; t is the smaller of window and day clustering.
T-1041, first stage: share of settled yield windows whose settlement value equals the strike, and how many decimals the values carry.
"""
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import ps035_job as P
import ps039_job as L
import t1139_gap_rule as G

FX = {"audusd": "KXAUDUSD15M", "usdcad": "KXUSDCAD15M", "usdjpy": "KXUSDJPY15M", "usdmxn": "KXUSDMXN15M"}
YIELDS = {"2y": "KX2YRRATE15M", "5y": "KX5YRRATE15M", "10y": "KX10YRRATE15M", "30y": "KX30YRRATE15M"}
SERIES = {**FX, **YIELDS}
T0 = int(datetime(2026, 1, 1, tzinfo=timezone.utc).timestamp())
T1 = int(datetime(2026, 12, 22, tzinfo=timezone.utc).timestamp())      # window starts, exclusive
STEP, WIDE, LONGEST, MIN_N, MIN_TIES = 900, 0.05, 12, 1000, 2000
RUN_CALLS, MAX_CALLS, MAX_LOST = 9_500, 45_000, 60
E = 1e-9


class Reads(G.Reads):
    def get(self, path, params=None):
        if self.run >= RUN_CALLS or self.st["k"] >= MAX_CALLS:
            raise P.Budget()
        self.run += 1
        self.st["k"] += 1
        return self.r.get(path, params or {})


def number(s):
    """(value, decimals written) of a settlement value or strike, or None."""
    s = str(s if s is not None else "").replace(",", "").replace("$", "").replace("%", "").strip()
    try:
        return float(s), len(s.split(".")[1]) if "." in s else 0
    except ValueError:
        return None


def pages(c, st, f, name, src, save):
    """Every page of one listing: [start, ticker, 1 if Up, strike, settlement value]. A restart goes on from the saved cursor."""
    p = st["list"].setdefault(f"{name}:{src}", dict(cur="", n=0, done=False))
    while not p["done"]:
        q = dict(series_ticker=SERIES[name], limit=1000)
        if src == "live":
            q.update(min_close_ts=T0, max_close_ts=T1 + STEP)
        if p["cur"]:
            q["cursor"] = p["cur"]
        ok, j = L.tried(lambda: c.get("/markets" if src == "live" else "/historical/markets", q), st)
        if not ok:
            raise P.Budget("a listing page failed three times: " + st["last_error"])
        ms, rows = j.get("markets") or [], []
        for m in ms:
            t = int(round(P.ts(m["close_time"]))) - STEP
            if not (T0 <= t < T1) or m.get("result") not in ("yes", "no") or not m["ticker"].startswith(SERIES[name] + "-"):
                continue
            if t % STEP:
                st["off_grid"] = st.get("off_grid", 0) + 1
                continue
            if name in YIELDS and name not in st["rules"]:
                st["rules"][name] = str(m.get("rules_primary") or "")[:700]
            rows.append([t, m["ticker"], int(m["result"] == "yes"), m.get("floor_strike"), m.get("expiration_value")])
        f.write(json.dumps(dict(c=name, rows=rows)) + "\n")
        f.flush()
        p["n"] += 1
        p["cur"] = j.get("cursor") or ""
        p["done"] = not p["cur"] or not ms
        save()


def run_before(W, c, t):
    """(length, its way) of the same-way run that ends at this window's open; (0, None) when the window before is not known."""
    n, d = 0, None
    while n < LONGEST:
        w = W.get((c, t - STEP * (n + 1)))
        if w is None or (d is not None and w[1] != d):
            break
        n, d = n + 1, w[1]
    return n, d


def cut(ks, t):
    """{minute: [bid, ask, highest bid, lowest ask]} for the candles that end 1, 2 and 3 minutes in."""
    out = {}
    for k in ks or []:
        m, r = divmod(k["end_period_ts"] - t, 60)
        if r == 0 and 1 <= m <= 3:
            b, a = k.get("yes_bid"), k.get("yes_ask")
            out[m] = [P.px(b), P.px(a), P.px(b, "high"), P.px(a, "low")]
    return out


def one(c, tick, t):
    try:
        j = c.get(f"/historical/markets/{tick}/candlesticks", dict(start_ts=t + 60, end_ts=t + 180, period_interval=1))
    except Exception as e:
        if type(e).__name__ == "HttpError" and str(e).startswith("404"):
            return None
        raise
    return cut(j.get("candlesticks"), t)


def batch(c, rs):
    j = c.get("/markets/candlesticks", dict(market_tickers=",".join(r[2] for r in rs), start_ts=rs[0][1] + 60, end_ts=rs[-1][1] + 180, period_interval=1))
    got = {m.get("market_ticker"): m.get("candlesticks") for m in j.get("markets") or []}
    return [cut(got[r[2]], r[1]) if r[2] in got else None for r in rs]


def groups(rs):
    """Batches of at most 40 markets whose opens lie within 150 minutes. rs: [(coin, start, ticker)] sorted by start."""
    out = []
    for r in rs:
        if out and len(out[-1]) < 40 and r[1] - out[-1][0][1] <= 10 * STEP:
            out[-1].append(r)
        else:
            out.append([r])
    return out


def signals(W, Q):
    out, drop = [], Counter()
    for (c, t), w in sorted(W.items(), key=lambda kv: (kv[0][1], kv[0][0])):
        n, d = run_before(W, c, t)
        if not n:
            continue
        if (c, t) not in Q:
            drop["not read (short run before the cutoff)" if n < 3 else "not read"] += 1
            continue
        q = Q[(c, t)].get(1)
        if not q or q[0] is None or q[1] is None or not 0 < q[0] < q[1] < 1 or q[1] - q[0] > WIDE + E:
            drop["no candle at 60 s" if not q else "one-sided or wider than 5c"] += 1
            continue
        yes = not d
        bid, ask = (q[0], q[1]) if yes else (1 - q[1], 1 - q[0])
        win, low = int(w[1] != d), []
        for m in (2, 3):
            x = Q[(c, t)].get(m)
            v = x and (x[3] if yes else None if x[2] is None else 1 - x[2])
            if x and v is not None:
                low.append(v)
        out.append(dict(c=c, t=t, n=n, win=win, mid=(bid + ask) / 2, ask=ask, over=win - (bid + ask) / 2, net=win - ask - P.fee(ask), mk=win - bid,
                        touch=bool(low) and min(low) <= bid + E, thru=bool(low) and min(low) < bid - E))
    return out, dict(drop)


def show(x):
    if not x:
        return dict(n=0)
    f = lambda k, v: G.two([(r[k], r["t"]) for r in v])
    return dict(f("over", x), won=round(sum(r["win"] for r in x) / len(x), 4), mid=round(sum(r["mid"] for r in x) / len(x), 4), ask=round(sum(r["ask"] for r in x) / len(x), 4),
                buy_at_the_ask_after_fee=f("net", x), bid_every_order=f("mk", x), bid_filled_on_touch=f("mk", [r for r in x if r["touch"]]), bid_filled_through=f("mk", [r for r in x if r["thru"]]))


def judge(S, names):
    A = [r for r in S if r["c"] in names]
    J = [r for r in A if r["n"] >= 3]
    ts = sorted(r["t"] for r in J)
    half = ts[len(ts) // 2] if ts else 0
    small = lambda x: {k: v for k, v in show(x).items() if not k.startswith("bid")}
    out = dict(judged=show(J), first_half=small([r for r in J if r["t"] < half]), second_half=small([r for r in J if r["t"] >= half]), split_at=L.day(half).strftime("%Y-%m-%d") if ts else None,
               by_series={c: small([r for r in J if r["c"] == c]) for c in names}, run_3=small([r for r in J if r["n"] == 3]), run_4_or_more=small([r for r in J if r["n"] >= 4]),
               runs_of_one_or_two_after_the_cutoff=small([r for r in A if r["n"] < 3]))
    a = out["judged"]
    if a["n"] < MIN_N:
        out["VERDICT"] = "TOO FEW"
        return out
    up = sum(v.get("mean_c", -9) > 0 for v in out["by_series"].values())
    if a["mean_c"] >= 1.5 and (a["t"] or 0) >= 2.24 and out["first_half"].get("mean_c", -9) > 0 and out["second_half"].get("mean_c", -9) > 0 and up >= 3:
        out["VERDICT"] = "PASS"
    else:
        out["VERDICT"] = "REFUTED" if a["mean_c"] + 1.96 * max(a["se_window"], a["se_day"]) < 1.5 else "INCONCLUSIVE"
    b = a["buy_at_the_ask_after_fee"]
    out["pays_a_buyer_after_the_fee"] = b["mean_c"] > 0 and (b["t"] or 0) >= 2.24
    return out


def ties(X):
    """T-1041 stage one. X: {(tenor, start): (strike, value)} as written by the venue."""
    v, out = [], {}
    for (c, t), (k, s) in X.items():
        a, b = number(k), number(s)
        if a and b:
            v.append((c, t, float(abs(a[0] - b[0]) < 1e-9), b[1]))
    day = P.cmean([(x, t // 86400) for _, t, x, _ in v])
    dec = Counter(d for *_, d in v)
    out = dict(windows=len(X), readable=len(v), decimals_of_the_settlement_value={str(k): n for k, n in sorted(dec.items())}, tie_share_pct=day.get("mean_c"), se_pct=day.get("se_c"), days=day.get("days"),
               by_tenor={c: dict(n=len(w), tie_share_pct=round(100 * sum(w) / len(w), 3)) for c in YIELDS for w in [[x for d, _, x, _ in v if d == c]] if w})
    if len(v) < MIN_TIES:
        out["VERDICT"] = "TOO FEW"
    elif sum(n for k, n in dec.items() if k >= 3) > len(v) / 2 or day["mean_c"] < 5 or day["mean_c"] - 1.96 * day["se_c"] <= 4:
        out["VERDICT"] = "FAIL: ties are too rare or the values are too fine"
    else:
        out["VERDICT"] = "STAGE 1 PASSED: read the rules for the side that wins a tie"
    return out


def job(reader, out_dir):
    out_dir = Path(out_dir)
    raw = out_dir / "raw" / "t1163"
    raw.mkdir(parents=True, exist_ok=True)
    (out_dir / "summary").mkdir(parents=True, exist_ok=True)
    sf, pf, cf = raw / "state.json", raw / "pages.jsonl", raw / "prices.jsonl"
    st = json.loads(sf.read_text()) if sf.exists() else dict(k=0, failed={}, lost={}, list={}, rules={}, cut=None)
    save = lambda: sf.write_text(json.dumps(st))
    c, status, lost, W, X, want = Reads(reader, st), "complete", 0, {}, {}, []
    Q = {(r["c"], r["t"]): {int(m): v for m, v in r["q"].items()} for r in L.lines(cf)}
    try:
        ok, j = L.tried(lambda: c.get("/historical/cutoff"), st)
        if not ok:
            raise P.Budget("the cutoff could not be read")
        now = P.ts(j["market_settled_ts"])
        st["cut"] = st["cut"] or now                     # which short runs are priced is set by the first run's cutoff, the route by today's
        with pf.open("a") as f:
            for name in SERIES:
                for src in ("live", "history"):
                    pages(c, st, f, name, src, save)
        for p in L.lines(pf):
            for t, tick, up, k, s in p["rows"]:
                W[(p["c"], t)] = (tick, up)
                if p["c"] in YIELDS:
                    X[(p["c"], t)] = (k, s)
        want = sorted(((x, t, w[0]) for (x, t), w in W.items() if (n := run_before(W, x, t)[0]) >= 3 or n and t >= st["cut"]), key=lambda r: (r[1], r[0]))
        todo = [r for r in want if (r[0], r[1]) not in Q]
        with cf.open("a") as f:
            for rs in [[r] for r in todo if r[1] < now] + groups([r for r in todo if r[1] >= now]):
                old = rs[0][1] < now
                ok, qs = L.tried(lambda: [one(c, rs[0][2], rs[0][1])] if old else batch(c, rs), st)
                for i, r in enumerate(rs):
                    good, q = ok, qs[i] if ok else None
                    if ok and q is None:                 # the other route, once: a market near the cutoff can be on either side
                        good, q = L.tried((lambda: batch(c, [r])[0]) if old else (lambda: one(c, r[2], r[1])), st)
                    if not good:                         # left for the next run; one that fails in two runs is written as missing
                        k = f"{r[0]}:{r[1]}"
                        st["lost"][k] = st["lost"].get(k, 0) + 1
                        if st["lost"][k] < 2:
                            lost += 1
                            continue
                    Q[(r[0], r[1])] = q or {}
                    f.write(json.dumps(dict(c=r[0], t=r[1], q=q or {})) + "\n")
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
    first = defaultdict(lambda: 9e12)
    for x, t in W:
        first[x] = min(first[x], t)
    out = dict(test="T-1163 T-1164 T-1041", status=status, calls_total=st["k"], cutoff=st["cut"] and L.day(st["cut"]).strftime("%Y-%m-%d"), windows=dict(Counter(x for x, _ in W)),
               first_window={x: L.day(t).strftime("%Y-%m-%d") for x, t in first.items()}, prices_wanted=len(want), prices_read=sum((x, t) in Q for x, t, _ in want),
               without_a_candle=sum(not v for v in Q.values()), off_the_quarter_hour=st.get("off_grid", 0), failed_reads=st["failed"], last_error=st.get("last_error"))
    if status == "complete":
        S, drop = signals(W, Q)
        out.update(dropped=drop, t1163_currencies=judge(S, FX), t1164_yields=judge(S, YIELDS), t1041_ties=ties(X), rules=st["rules"])
    (out_dir / "summary" / "t1163.json").write_text(json.dumps(out, indent=1))
    return out
