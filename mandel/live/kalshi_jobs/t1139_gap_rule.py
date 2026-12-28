"""T-1139 job: does the live bot's 20-cent-gap rule beat Kalshi's own price on ten months nobody has read for it?

    job(reader, out_dir)     GET only, through the signed read-only reader; stops on Refused. No order, no key handling.

Needs ps035_job.py and ps039_job.py beside it, and the list of markets PS-039 left in out_dir/raw/ps039/pages.jsonl.
Markets: KXBTC15M, KXETH15M, KXSOL15M, windows opening 2026-01-01 to 2026-10-27. One candle read a market
(/historical/markets/{ticker}/candlesticks, the minutes that end 2 to 6 minutes in), about 80,000 in all at two a second:
some eleven hours over nine or ten runs of RUN_CALLS. Windows where every coin is in a run are not read: no row can use them.
Prices stay on the box in out_dir/raw/t1139 for T-1140 and T-1142. The summary carries counts only until every price is read.

The rule, frozen from the bot at pointless-repo 5ccc745: at the close of minutes 2, 3, 4 all three books must be two-sided and
3c wide or less; the first look where a coin's mid is 20c or more from the mean of the other two and the ask of the side it
leans to is 10c to 90c is the signal. Coins whose last three windows went one way, or are not all known, are left out.
Judged: 100 if that side wins, else 0, less its mid, cents, three coins pooled; t is the smaller of window and day clustering.
Twin: the same coin, minute and month, no run, gap under 10c, either side, mid within 2c of the signal's.
"""
import json
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import ps035_job as P
import ps039_job as L

COINS = tuple(L.SERIES)
T0, STEP = L.T0, 900
T1 = int(datetime(2026, 10, 28, tzinfo=timezone.utc).timestamp())      # exclusive: later windows were searched already
LOOKS, WIDE, GAP, ASK, TWIN_GAP, NEAR = (2, 3, 4), 0.03, 0.20, (0.10, 0.90), 0.10, 0.02
RUN_CALLS, MAX_CALLS, MAX_LOST, MIN_N = 9_500, 95_000, 60, 3500
E = 1e-9


class Reads:
    def __init__(self, reader, st):
        self.r, self.st, self.run = reader, st, 0

    def get(self, path, params=None):
        if self.run >= RUN_CALLS or self.st["k"] >= MAX_CALLS:
            raise P.Budget()
        self.run += 1
        self.st["k"] += 1
        return self.r.get(path, params or {})


def in_run(W, c, t):
    """True after three same-way windows, False without, None when one of the three is not known."""
    last = [W.get((c, t - STEP * k)) for k in (1, 2, 3)]
    return None if None in last else len({x[1] for x in last}) == 1


def candles(c, tick, t):
    """{minute: [yes bid, yes ask, highest yes bid, lowest yes ask]} for the candles that end 2 to 6 minutes in."""
    j = c.get(f"/historical/markets/{tick}/candlesticks", dict(start_ts=t + 120, end_ts=t + 360, period_interval=1))
    out = {}
    for k in j.get("candlesticks") or []:
        m, r = divmod(k["end_period_ts"] - t, 60)
        if r == 0 and 2 <= m <= 6:
            b, a = k.get("yes_bid"), k.get("yes_ask")
            out[m] = [P.px(b), P.px(a), P.px(b, "high"), P.px(a, "low")]
    return out


def once(c, tick, t):
    """candles(), or None for a market the venue does not have: written as missing and never asked for again."""
    try:
        return candles(c, tick, t)
    except Exception as e:
        if type(e).__name__ == "HttpError" and str(e).startswith("404"):
            return None
        raise


def mid(q, m):
    q = (q or {}).get(m)
    if not q or q[0] is None or q[1] is None or not 0 < q[0] < q[1] < 1 or q[1] - q[0] > WIDE + E:
        return None
    return (q[0] + q[1]) / 2


def rest(q, m, yes, bid, touch):
    """Did the ask of this side come down to the bid (touch) or below it in the two minutes after the look?"""
    for k in (m + 1, m + 2):
        x = q.get(k)
        low = x and (x[3] if yes else None if x[2] is None else 1 - x[2])
        if low is not None and x and low <= bid + (E if touch else -E):
            return True
    return False


def rows(W, Q):
    """(signals, pool of twins): one signal a coin and window; the pool holds both sides of every quiet look."""
    S, T = [], defaultdict(list)
    for t in range(T0, T1, STEP):
        q = {c: Q.get((c, t)) for c in COINS}
        if None in q.values():
            continue
        free = {c for c in COINS if in_run(W, c, t) is False and (c, t) in W}
        done = set()
        for m in LOOKS:
            v = {c: mid(q[c], m) for c in COINS}
            if None in v.values():
                continue
            for c in free:
                gap = v[c] - sum(v[x] for x in COINS if x != c) / 2
                up = W[(c, t)][1]
                if abs(gap) < TWIN_GAP - E:
                    b = T[(c, m, L.day(t).strftime("%Y-%m"))]
                    b.append((v[c], up - v[c]))
                    b.append((1 - v[c], v[c] - up))
                if c in done or abs(gap) + E < GAP:
                    continue
                yes = gap > 0
                bid, ask = (q[c][m][0], q[c][m][1]) if yes else (1 - q[c][m][1], 1 - q[c][m][0])
                if not ASK[0] - E <= ask <= ASK[1] + E:
                    continue
                done.add(c)
                win = int(up == int(yes))
                p = v[c] if yes else 1 - v[c]
                S.append(dict(c=c, t=t, m=m, p=p, win=win, over=win - p, ask=ask, net=win - ask - P.fee(ask), mk=win - bid,
                              touch=rest(q[c], m, yes, bid, True), thru=rest(q[c], m, yes, bid, False)))
    return S, T


def twins(S, T):
    """Adds each signal's result less the mean result of its same-price twins; None without one."""
    B = {}
    for k, v in T.items():
        v.sort()
        s = [0.0]
        for _, x in v:
            s.append(s[-1] + x)
        B[k] = ([a for a, _ in v], s)
    for r in S:
        a, s = B.get((r["c"], r["m"], L.day(r["t"]).strftime("%Y-%m")), ([], [0.0]))
        i, j = bisect_left(a, r["p"] - NEAR - E), bisect_right(a, r["p"] + NEAR + E)
        r["twin"] = r["over"] - (s[j] - s[i]) / (j - i) if j > i else None


def two(v):
    """[(x in dollars, window start)] -> cents with both clusterings; t is the smaller of the two."""
    if not v:
        return dict(n=0)
    w, d = P.cmean(v), P.cmean([(x, t // 86400) for x, t in v])
    t = [x["t"] for x in (w, d) if x["t"] is not None]
    return dict(n=w["n"], windows=w["days"], days=d["days"], mean_c=w["mean_c"], se_window=w["se_c"], se_day=d["se_c"], t=min(t, key=abs) if t else None)


def score(W, Q):
    S, T = rows(W, Q)
    twins(S, T)
    half = (T0 + T1) // 2
    f = lambda k, x: two([(r[k], r["t"]) for r in x if r[k] is not None])
    a, h1, h2 = f("over", S), f("over", [r for r in S if r["t"] < half]), f("over", [r for r in S if r["t"] >= half])
    tw = f("twin", S)
    out = dict(judged=a, first_half=h1, second_half=h2, less_same_price_twins=tw, without_a_twin=sum(r["twin"] is None for r in S),
               won=round(sum(r["win"] for r in S) / len(S), 4) if S else None, mid=round(sum(r["p"] for r in S) / len(S), 4) if S else None,
               buy_at_the_ask_after_fee=f("net", S), bid_every_order=f("mk", S), bid_filled_on_touch=f("mk", [r for r in S if r["touch"]]), bid_filled_through=f("mk", [r for r in S if r["thru"]]),
               by_coin={c: f("over", [r for r in S if r["c"] == c]) for c in COINS}, by_minute={m: f("over", [r for r in S if r["m"] == m]) for m in LOOKS},
               by_quarter={k: f("over", [r for r in S if (L.day(r["t"]).month - 1) // 3 + 1 == k]) for k in (1, 2, 3, 4)})
    if a["n"] < MIN_N:
        out["VERDICT"] = "TOO FEW"
    else:
        t, m = a["t"] or 0, a["mean_c"]
        if m >= 1.5 and t >= 2.0 and h1.get("mean_c", -9) > 0 and h2.get("mean_c", -9) > 0:
            out["VERDICT"] = "PASS" if tw.get("mean_c", -9) > 0 else "FAVOURITE EFFECT ONLY"
        else:
            out["VERDICT"] = "REFUTED" if m < 0.5 and m + 1.96 * max(a["se_window"], a["se_day"]) < 1.5 else "INCONCLUSIVE"
    return out


def stored(out_dir):
    """W: {(coin, start): (ticker, up)} from PS-039's listing. Q: {(coin, start): {minute: prices}} read so far."""
    raw = Path(out_dir) / "raw"
    W = {(p["c"], t): (tick, up) for p in L.lines(raw / "ps039" / "pages.jsonl") for t, tick, up in p["rows"]}
    return W, {(r["c"], r["t"]): {int(m): v for m, v in r["q"].items()} for r in L.lines(raw / "t1139" / "prices.jsonl")}


def job(reader, out_dir):
    out_dir = Path(out_dir)
    raw = out_dir / "raw" / "t1139"
    raw.mkdir(parents=True, exist_ok=True)
    (out_dir / "summary").mkdir(parents=True, exist_ok=True)
    sf, cf = raw / "state.json", raw / "prices.jsonl"
    st = json.loads(sf.read_text()) if sf.exists() else dict(k=0, failed={}, lost={})
    c, status, lost, want = Reads(reader, st), "complete", 0, []
    W, Q = stored(out_dir)
    here = Counter(x for x, t in W if T0 <= t < T1)
    if min((here[x] for x in COINS), default=0) < 0.9 * (T1 - T0) / STEP - 800:          # SOL opened nine days later
        status = "stopped: PS-039's list of markets is not all here"
    else:
        want = [(x, t) for t in range(T0, T1, STEP) if all((y, t) in W for y in COINS) and any(in_run(W, y, t) is False for y in COINS) for x in COINS]
        try:
            with cf.open("a") as f:
                for x, t in want:
                    if (x, t) in Q:
                        continue
                    ok, q = L.tried(lambda: once(c, W[(x, t)][0], t), st)
                    if not ok:                                   # left for the next run; one that fails in two runs is written as missing
                        k = f"{x}:{t}"
                        st["lost"][k] = st["lost"].get(k, 0) + 1
                        lost += 1
                        if lost > MAX_LOST:
                            raise P.Budget("too many prices could not be read: " + st["last_error"])
                        if st["lost"][k] < 2:
                            continue
                        q = {}
                    st["gone"] = st.get("gone", 0) + (q is None)
                    Q[(x, t)] = q or {}
                    f.write(json.dumps(dict(c=x, t=t, q=Q[(x, t)])) + "\n")
                    if c.run % 500 == 0:
                        f.flush()
                        sf.write_text(json.dumps(st))
            left = sum(h not in Q for h in want)
            if left:
                status = f"{left} prices could not be read; rerun to read them"
        except P.Budget as e:
            status = str(e) or "stopped at a call bound; rerun to resume"
        except Exception as e:
            if type(e).__name__ not in ("Refused", "ValueError"):
                raise
            status = "stopped: " + (type(e).__name__ + " " + str(e))[:160]
        finally:
            sf.write_text(json.dumps(st))
    out = dict(test="T-1139", status=status, calls_total=st["k"], prices_wanted=len(want), prices_read=sum(h in Q for h in want), without_a_candle=sum(not v for v in Q.values()),
               no_such_market=st.get("gone", 0), failed_reads=st["failed"], last_error=st.get("last_error"))
    if status == "complete":
        out["score"] = score(W, Q)
    (out_dir / "summary" / "t1139.json").write_text(json.dumps(out, indent=1))
    return out
