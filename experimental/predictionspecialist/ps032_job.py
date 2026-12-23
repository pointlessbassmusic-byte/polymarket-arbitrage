"""PS-032 job for the box's signed read-only Kalshi reader (contract: mandel/live/kalshi_read.py).

    job(reader, out_dir)      calls only reader.get(path, params) on /series/{race}, /markets and /markets/candlesticks; stops on Refused.

What it does: prices Kalshi's Coin Race (KXCRYPTOLEAD15M: which of BTC, ETH, SOL, XRP, HYPE has the highest return over
the 15 minutes) from Kalshi's own five Up/Down markets, and tests whether the race's quotes are far enough from that
price to pay the ask and the fee. Research only: public market data in, files out. No order, no account, no key.

Fair price at minute m, from things known at minute m only:
  * each coin's Up/Down mid gives z = N^-1(mid); its expected window return is z * s * sqrt(rem), where s is the
    coin's window-return deviation over the previous 96 windows and rem = (14.333 - m) / 14.667 is the share of the
    variance still to come (both ends of the window are 60-second averages);
  * the coins move together through one common factor, fitted on the previous 672 windows (at least 300);
  * the chance that a coin finishes first is a two-dimensional sum over the factor and that coin's own move.
Window returns come from the Up/Down markets' own floor_strike and expiration_value.

Call bound: MAX_CALLS = 1,700 (about 15 minutes at two a second); expected about 1,310.
Resumable: every response is cached under out_dir/raw/ps032 (stays on the box). Summary: out_dir/summary/ps032.json.
"""
import json
import math
from collections import defaultdict, deque
from datetime import datetime, timezone
from pathlib import Path
from statistics import NormalDist

from ps023_job import Budget, kfee, px, stat, ts

T0 = int(datetime(2026, 11, 1, tzinfo=timezone.utc).timestamp())
T1 = int(datetime(2026, 12, 23, tzinfo=timezone.utc).timestamp())
COINS = ("BTC", "ETH", "SOL", "XRP", "HYPE")
RACE = "KXCRYPTOLEAD15M"
MAX_CALLS = 1700
MINUTES = (1, 3, 5, 8, 11)
EDGES = (0.02, 0.05, 0.10)
MIN_FIT, MIN_HOLD_N, MIN_HOLD_W = 100, 150, 100
ND = NormalDist()


class Cache:
    def __init__(self, reader, raw):
        self.r, self.raw, self.calls = reader, raw, 0
        raw.mkdir(parents=True, exist_ok=True)

    def get(self, name, path, params):
        f = self.raw / (name + ".json")
        if f.exists():
            return json.loads(f.read_text())
        if self.calls >= MAX_CALLS:
            raise Budget("call bound reached")
        self.calls += 1
        j = self.r.get(path, params)
        f.write_text(json.dumps(j))
        return j


def num(x):
    try:
        return float(str(x).replace(",", "").replace("$", ""))
    except (TypeError, ValueError):
        return None


def coin_of(m):
    """The coin of a race contract: the last part of its ticker, else its label. None when neither names one coin."""
    tail = m["ticker"].rsplit("-", 1)[-1].upper()
    hit = [c for c in COINS if tail.startswith(c)]
    if len(hit) == 1:
        return hit[0]
    lab = f" {m.get('yes_sub_title') or ''} {m.get('subtitle') or ''} ".upper()
    names = dict(BTC="BITCOIN", ETH="ETHEREUM", SOL="SOLANA", XRP="RIPPLE", HYPE="HYPERLIQUID")
    hit = [c for c in COINS if f" {c} " in lab or names[c] in lab]
    return hit[0] if len(hit) == 1 else None


def listing(c, series):
    out, cur, page = [], None, 0
    while True:
        j = c.get(f"list_{series}_{page}", "/markets", dict(series_ticker=series, min_close_ts=T0, max_close_ts=T1 - 1, limit=1000, **({"cursor": cur} if cur else {})))
        out += j.get("markets") or []
        cur, page = j.get("cursor"), page + 1
        if not cur or not j.get("markets"):
            return out


def fetch(c):
    """-> windows {close: dict(ret={coin: window return}, race={coin: ticker}, win={coin: bool}, q={ticker: {minute: (bid, ask)}})}, info"""
    W = defaultdict(lambda: dict(ret={}, race={}, win={}, upd={}, q=defaultdict(dict)))
    info = dict(unnamed_race_contracts=0, race_contracts=0, volume=defaultdict(list), rules=None)
    s = c.get("series_race", f"/series/{RACE}", {}).get("series") or {}
    info["fee"] = {k: s.get(k) for k in ("fee_type", "fee_multiplier")}
    for coin in COINS:
        for m in listing(c, f"KX{coin}15M"):
            cl = ts(m["close_time"])
            a, b = num(m.get("floor_strike")), num(m.get("expiration_value"))
            W[cl]["upd"][coin] = m["ticker"]
            if a and b and a > 0 and b > 0 and m.get("result") in ("yes", "no"):
                W[cl]["ret"][coin] = math.log(b / a)
    for m in listing(c, RACE):
        info["race_contracts"] += 1
        info["rules"] = info["rules"] or (str(m.get("rules_primary") or "")[:500] + " | " + str(m.get("rules_secondary") or "")[:700])
        coin = coin_of(m)
        if coin is None:
            info["unnamed_race_contracts"] += 1
            continue
        w = W[ts(m["close_time"])]
        w["race"][coin] = m["ticker"]
        if m.get("result") in ("yes", "no"):
            w["win"][coin] = m["result"] == "yes"
        v = num(m.get("volume_fp") if m.get("volume_fp") is not None else m.get("volume"))
        if v is not None:
            info["volume"][coin].append(v)
    closes = sorted(x for x, w in W.items() if w["race"])
    where = {t: (x, t) for x in closes for t in list(W[x]["race"].values()) + list(W[x]["upd"].values())}
    i = 0
    while i < len(closes):
        ch = [closes[i]]
        while i + len(ch) < len(closes) and len(ch) < 4 and closes[i + len(ch)] - ch[0] <= 2700:
            ch.append(closes[i + len(ch)])
        i += len(ch)
        tick = [t for x in ch for t in list(W[x]["race"].values()) + list(W[x]["upd"].values())]
        for part in range(0, len(tick), 40):
            j = c.get(f"cand_{ch[0]}_{part}", "/markets/candlesticks", dict(market_tickers=",".join(tick[part:part + 40]), start_ts=ch[0] - 900, end_ts=ch[-1], period_interval=1))
            for x in j.get("markets") or []:
                at = where.get(x.get("market_ticker"))
                if not at:
                    continue
                for k in x.get("candlesticks") or []:
                    mins = round((k["end_period_ts"] - (at[0] - 900)) / 60)
                    if 1 <= mins <= 13:
                        W[at[0]]["q"][at[1]][mins] = (px(k.get("yes_bid")), px(k.get("yes_ask")))
    return dict(W), info


def quote(q, m):
    """The quote standing at the end of minute m: a minute with no candle keeps the quote of the one before it. None
    unless two-sided."""
    for k in range(m, 0, -1):
        if k in q:
            b, a = q[k]
            return (b, a) if b is not None and a is not None and 0 < b < a < 1 else None
    return None


def one_factor(R):
    """Loadings of a one-factor model on a correlation matrix (least squares on the off-diagonal), each in [0, 0.99]."""
    n = len(R)
    L = [0.8] * n
    for _ in range(60):
        for i in range(n):
            d = sum(L[j] ** 2 for j in range(n) if j != i)
            L[i] = min(0.99, max(0.0, sum(R[i][j] * L[j] for j in range(n) if j != i) / d)) if d > 1e-9 else 0.0
    return L


GF = [(-3 + 0.375 * k) for k in range(17)]
GE = [(-3.2 + 0.32 * k) for k in range(21)]


def _w(g):
    v = [math.exp(-x * x / 2) for x in g]
    return [x / sum(v) for x in v]


WF, WE = _w(GF), _w(GE)


def leader(mu, s, L):
    """P(coin i has the highest value) for value_i = mu_i + s_i (L_i f + sqrt(1 - L_i^2) e_i); scaled to add to one."""
    n = len(mu)
    own = [s[i] * math.sqrt(1 - L[i] ** 2) for i in range(n)]
    P = [0.0] * n
    r2 = math.sqrt(2)
    for f, wf in zip(GF, WF):
        c = [mu[i] + s[i] * L[i] * f for i in range(n)]
        for i in range(n):
            acc = 0.0
            for e, we in zip(GE, WE):
                x, p = c[i] + own[i] * e, 1.0
                for j in range(n):
                    if j != i:
                        p *= 0.5 * math.erfc((c[j] - x) / (own[j] * r2))
                        if p < 1e-9:
                            break
                acc += we * p
            P[i] += wf * acc
    t = sum(P)
    return [p / t for p in P]


def trailing(W):
    """{close: (s, L)} from windows that had SETTLED before this window opened (closes up to close - 900)."""
    closes = sorted(W)
    done, out, k = deque(maxlen=672), {}, 0
    for cl in closes:
        while k < len(closes) and closes[k] <= cl - 900:
            r = W[closes[k]]["ret"]
            if len(r) == len(COINS):
                done.append([r[c] for c in COINS])
            k += 1
        if len(done) < 300:
            continue
        last = list(done)[-96:]
        s = [math.sqrt(sum(x[i] ** 2 for x in last) / len(last)) for i in range(len(COINS))]
        if min(s) <= 0:
            continue
        S = [[sum(x[i] * x[j] for x in done) for j in range(len(COINS))] for i in range(len(COINS))]
        out[cl] = (s, one_factor([[S[i][j] / math.sqrt(S[i][i] * S[j][j]) for j in range(len(COINS))] for i in range(len(COINS))]))
    return out


def score(W, info):
    drop = defaultdict(int)
    full = {x: w for x, w in W.items() if len(w["race"]) == len(COINS)}
    out = dict(race_windows=sum(bool(w["race"]) for w in W.values()), five_coin_windows=len(full),
               race_contracts=info["race_contracts"], unnamed_race_contracts=info["unnamed_race_contracts"], rules=info["rules"], fee_on_the_series_record=info["fee"],
               median_contracts_traded={c: sorted(v)[len(v) // 2] for c, v in info["volume"].items() if v},
               winners_per_window=dict(sorted(_count(sum(w["win"].values()) for w in full.values() if len(w["win"]) == 5).items())),
               wins_by_coin={c: sum(w["win"].get(c, False) for w in full.values()) for c in COINS})
    # Does the race pay the coin that Kalshi's own Up/Down values say moved most? If not, the price model has no footing.
    agree = [w["win"].get(max(COINS, key=lambda c: w["ret"][c])) for w in full.values() if len(w["ret"]) == 5 and len(w["win"]) == 5]
    out["result_check"] = dict(windows=len(agree), race_paid_the_top_return=round(sum(map(bool, agree)) / len(agree), 4) if agree else None)
    par = trailing(W)
    rows, brier, lock = [], defaultdict(lambda: [0, 0.0, 0.0]), []
    days = sorted({x // 86400 for x in full if x in par})
    cut = days[len(days) // 2] if days else 0
    for cl in sorted(full):
        w = full[cl]
        if len(w["win"]) != 5 or sum(w["win"].values()) != 1:
            drop["not settled on exactly one coin"] += 1
            continue
        half = "fit" if cl // 86400 < cut else "hold"
        for m in MINUTES:
            race = {c: quote(w["q"].get(w["race"][c], {}), m) for c in COINS}
            if all(race.values()):
                a, b = [race[c][1] for c in COINS], [race[c][0] for c in COINS]
                buy = 1 - sum(a) - sum(map(kfee, a))
                sell = sum(b) - 1 - sum(kfee(1 - x) for x in b)
                lock.append((m, max(buy, sell), sum(a) - sum(b)))
            if cl not in par:
                drop["fewer than 300 settled windows before"] += 1
                continue
            up = {c: quote(w["q"].get(w["upd"].get(c), {}), m) for c in COINS}
            if not all(up.values()):
                drop["an Up/Down market without a two-sided quote"] += 1
                continue
            s, L = par[cl]
            rem = math.sqrt((14.333 - m) / 14.667)
            z = [ND.inv_cdf(min(0.995, max(0.005, sum(up[c]) / 2))) for c in COINS]
            s2 = [x * rem for x in s]
            fair = leader([z[i] * s2[i] for i in range(5)], s2, L)
            for i, c in enumerate(COINS):
                q = race[c]
                if not q:
                    drop["race contract without a two-sided quote"] += 1
                    continue
                y = float(w["win"][c])
                bb = brier[(half, m)]
                bb[0] += 1
                bb[1] += (fair[i] - y) ** 2
                bb[2] += (sum(q) / 2 - y) ** 2
                nxt = quote(w["q"].get(w["race"][c], {}), m + 1)
                for side, ask, val, pay, later in (("yes", q[1], fair[i], y, nxt and nxt[1]), ("no", 1 - q[0], 1 - fair[i], 1 - y, nxt and 1 - nxt[0])):
                    if 0.03 <= ask <= 0.97:
                        rows.append(dict(cl=cl, half=half, m=m, coin=c, side=side, fresh=m in w["q"][w["race"][c]], edge=val - ask - kfee(ask), ret=pay - ask - kfee(ask),
                                         late=(pay - later - kfee(later)) if later and 0 < later < 1 else None))
    out["dropped"] = dict(drop)
    out["brier"] = {f"{h} minute {m}": dict(n=n, model=round(a / n, 4), market_mid=round(b / n, 4)) for (h, m), (n, a, b) in sorted(brier.items())}
    out["buy_or_sell_all_five"] = {f"minute {m}": dict(windows=len(v), locked_over_1c=sum(x[0] > 0.01 for x in v), best_c=round(100 * max(x[0] for x in v), 2),
                                                      median_c=round(100 * sorted(x[0] for x in v)[len(v) // 2], 2), median_sum_of_spreads_c=round(100 * sorted(x[1] for x in v)[len(v) // 2], 2))
                                   for m in MINUTES for v in [[(x[1], x[2]) for x in lock if x[0] == m]] if v}

    def cell(h, m, e, more=lambda r: True):
        return [r for r in rows if r["half"] == h and r["m"] == m and r["edge"] >= e and more(r)]
    fit = {}
    for m in MINUTES:
        for e in EDGES:
            fit[(m, e)] = stat([(r["ret"], r["cl"]) for r in cell("fit", m, e)])
    out["fit"] = {f"minute {m} edge>={e}": v for (m, e), v in fit.items()}
    ok = [k for k, v in fit.items() if v["n"] >= MIN_FIT and v.get("t") and v["mean_c"] > 0 and v["t"] >= 1.5]
    if not out["result_check"]["windows"] or out["result_check"]["race_paid_the_top_return"] < 0.97:
        out["VERDICT"] = "VOID: the race does not pay the coin with the top Up/Down return often enough for this model"
        return out
    if not ok:
        out["VERDICT"] = "NOT SUPPORTED: nothing on the fit half reached n 100, a positive mean and t 1.5; hold-out left unread"
        return out
    m, e = max(ok, key=lambda k: fit[k]["t"])
    H = cell("hold", m, e)
    p = stat([(r["ret"], r["cl"]) for r in H])
    late = stat([(r["late"], r["cl"]) for r in H if r["late"] is not None])
    out["selected"] = dict(minute=m, edge=e, cells_searched=len(fit), cells_that_qualified=len(ok))
    out["HOLD-OUT"] = p
    out["hold-out, price one minute later"] = late
    for lab, f in [(f"hold-out {c}", lambda r, c=c: r["coin"] == c) for c in COINS] + [(f"hold-out buy {x}", lambda r, x=x: r["side"] == x) for x in ("yes", "no")]:
        out[lab] = stat([(r["ret"], r["cl"]) for r in H if f(r)])
    # A quote carried from an earlier minute may not have been there to hit: say how many there were, and score without them.
    new = stat([(r["ret"], r["cl"]) for r in H if r["fresh"]])
    out["hold-out, race candle in that minute"] = new
    out["hold-out, race quote carried"] = stat([(r["ret"], r["cl"]) for r in H if not r["fresh"]])
    out["share_carried"] = round(sum(not r["fresh"] for r in H) / len(H), 4) if H else None
    fee_ok = info["fee"].get("fee_type") == "quadratic" and num(info["fee"].get("fee_multiplier")) == 1
    if p["n"] < MIN_HOLD_N or p.get("close_times", 0) < MIN_HOLD_W:
        out["VERDICT"] = "TOO FEW hold-out orders to judge"
    elif p["mean_c"] > 0 and (p["t"] or 0) >= 2.5 and late.get("mean_c", -1) > 0 and new.get("mean_c", -1) > 0:
        out["VERDICT"] = "MEETS THE BAR" + ("" if fee_ok else " only if the fee is 0.07 x p x (1-p): the series record does not say so") + (" but above 10c an order: treat as a leak until the leak is ruled out" if p["mean_c"] > 10 else "")
    else:
        out["VERDICT"] = "NOT SUPPORTED on the hold-out"
    return out


def _count(xs):
    d = defaultdict(int)
    for x in xs:
        d[x] += 1
    return d


def job(reader, out_dir):
    out_dir = Path(out_dir)
    c = Cache(reader, out_dir / "raw" / "ps032")
    status, rows = "complete", {}
    try:
        rows = score(*fetch(c))
    except Budget:
        status = "stopped at the call bound; rerun to resume from the cache"
    except Exception as e:  # the reader's Refused (401/403/429): stop, keep the cache
        if type(e).__name__ != "Refused":
            raise
        status = "stopped: " + str(e)[:120]
    s = dict(test="PS-032", status=status, calls_this_run=c.calls, rows=rows,
             note="cents per contract bought at the ask and held to settlement, net of the Kalshi 100-lot fee; clusters = close times")
    (out_dir / "summary").mkdir(parents=True, exist_ok=True)
    (out_dir / "summary" / "ps032.json").write_text(json.dumps(s, indent=1))
    return s
