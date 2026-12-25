"""CS-019 and CS-020 (registered in ../LEDGER.md): second reading of the raw rows CS-012 left on the box.

    job(reader, out_dir)     at most 250 GET calls (about 110 expected), all on /markets, to read the settled result of
                             each combo; stops at the first Refused and still writes the summary.

Reads out_dir/raw/{trades,combos,legs,milestones}.jsonl. Results are cached in out_dir/raw/cs020_results.jsonl.
Writes out_dir/summary/cs019.json: public market data in aggregate only, nothing about any account. Standard library only.
"""
import ast, collections, datetime as dt, json, math, os, random, statistics
from statistics import NormalDist

MAX_CALLS, BATCH, MAX_LAG_S = 250, 40, 120
COIN = {"KXBTC15M": "btc", "KXETH15M": "eth", "KXSOL15M": "sol", "KXXRP15M": "xrp"}
CORR = {("btc", "eth"): .884, ("btc", "sol"): .826, ("btc", "xrp"): .756, ("eth", "sol"): .847, ("eth", "xrp"): .781, ("sol", "xrp"): .809}
DRAWS = 20000
ND = NormalDist()


def fee(p): return 0.07 * p * (1 - p)


def _ts(s):
    s = s.replace("Z", "+00:00")
    if "." in s:
        head, tail = s.split(".", 1); s = f"{head}.{(tail[:-6] + '000000')[:6]}{tail[-6:]}"
    return dt.datetime.fromisoformat(s).timestamp()


def _f(m, k):
    try: return float(m.get(k + "_dollars", m.get(k)))
    except (TypeError, ValueError): return None


def _legs(m):
    v = m.get("mve_selected_legs") or []
    if isinstance(v, str):
        try: v = json.loads(v)
        except ValueError:
            try: v = ast.literal_eval(v)
            except (ValueError, SyntaxError): v = []
    return [l for l in v if isinstance(l, dict) and l.get("market_ticker")]


def _lines(raw, n):
    p = os.path.join(raw, n)
    if not os.path.exists(p): return
    with open(p) as f:
        for l in f:
            try: yield json.loads(l)
            except ValueError: continue


_Z = {}
def fair(coins, sides, mids):
    """P(every selected side wins); mids are the prices of the selected sides."""
    n = len(coins); sg = [1 if s else -1 for s in sides]
    if n not in _Z:
        rng = random.Random(19); _Z[n] = [[rng.gauss(0, 1) for _ in range(n)] for _ in range(DRAWS)]
    L = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(i + 1):
            c = 1.0 if i == j else CORR[tuple(sorted((coins[i], coins[j])))] * sg[i] * sg[j]
            s = c - sum(L[i][k] * L[j][k] for k in range(j)); L[i][j] = math.sqrt(max(s, 1e-9)) if i == j else s / L[j][j]
    th = [ND.inv_cdf(min(max(m, .001), .999)) for m in mids]; hit = 0
    # last coordinate integrated exactly, the others drawn: far less noise than counting hits
    for z in _Z[n]:
        ok = True
        for i in range(n - 1):
            if sum(L[i][k] * z[k] for k in range(i + 1)) > th[i]: ok = False; break
        if ok: hit += ND.cdf((th[-1] - sum(L[-1][k] * z[k] for k in range(n - 1))) / L[-1][-1])
    return hit / DRAWS


def _boot(v, draws=1000):
    rng = random.Random(12); m = sorted(statistics.median(rng.choices(v, k=len(v))) for _ in range(draws))
    return [round(m[int(draws * .025)], 4), round(m[int(draws * .975) - 1], 4)]


def _med(v):
    if not v: return {"n": 0}
    return {"n": len(v), "median": round(statistics.median(v), 4), "quartiles": [round(x, 4) for x in statistics.quantiles(v, n=4)] if len(v) > 3 else None,
            "boot95": _boot(v) if len(v) >= 20 else None}


def _real(rs):
    if not rs: return {"n": 0}
    P = sum(r["p"] for r in rs); C = sum(r["p"] + fee(r["p"]) for r in rs); Y = sum(r["y"] for r in rs)
    return {"n": len(rs), "won": Y, "mean_price": round(P / len(rs), 4), "win_rate": round(Y / len(rs), 4),
            "buyer_return_after_fee": round(Y / C - 1, 4), "seller_margin_before_fee": round((P - Y) / P, 4)}


def job(reader, out_dir):
    out_dir = str(out_dir); raw = os.path.join(out_dir, "raw"); stopped, calls = None, 0
    starts = {}
    for m in _lines(raw, "milestones.jsonl"):
        try: s = _ts(m["start_date"])
        except (KeyError, ValueError, AttributeError): continue
        for k, v in m.items():
            if "event_ticker" in k:
                for e in (v if isinstance(v, list) else [v]):
                    if isinstance(e, str): starts[e] = min(s, starts.get(e, s))
    combos = {m["ticker"]: m for m in _lines(raw, "combos.jsonl")}
    first = {}
    for t in _lines(raw, "trades.jsonl"):
        if (t.get("taker_outcome_side") or t.get("taker_side")) != "yes": continue
        o = first.get(t["ticker"])
        if o is None or t.get("created_time", "") < o.get("created_time", ""): first[t["ticker"]] = t
    # results: cached, then read in batches
    res = {r["t"]: r["r"] for r in _lines(raw, "cs020_results.jsonl")}
    need = sorted(k for k in first if res.get(k) not in ("yes", "no"))
    with open(os.path.join(raw, "cs020_results.jsonl"), "a") as f:
        for i in range(0, len(need), BATCH):
            if calls >= MAX_CALLS: stopped = "call cap"; break
            calls += 1
            try: d = reader.get("/markets", {"tickers": ",".join(need[i:i + BATCH]), "limit": 1000})
            except Exception as e:                       # noqa: BLE001
                stopped = f"{type(e).__name__}: {str(e)[:120]}"
                if type(e).__name__ == "Refused": break
                continue
            for m in d.get("markets", []):
                res[m["ticker"]] = m.get("result") or m.get("status"); f.write(json.dumps({"t": m["ticker"], "r": res[m["ticker"]]}) + "\n")
    # leg quotes wanted for crypto combos only
    crypto = {}
    for tk, m in combos.items():
        L = _legs(m); ser = [l["market_ticker"].split("-")[0] for l in L]
        if tk in first and 2 <= len(L) <= 4 and all(s in COIN for s in ser) and len(set(ser)) == len(ser) and not (m.get("allowed_leg_misses") or 0) \
           and len({l["market_ticker"].split("-")[1] for l in L}) == 1: crypto[tk] = L
    want = {l["market_ticker"] for L in crypto.values() for l in L}; legq = collections.defaultdict(list)
    for q in _lines(raw, "legs.jsonl"):
        if q["ticker"] in want: legq[q["ticker"]].append((q["_read_ts"], _f(q, "yes_bid"), _f(q, "yes_ask"), q.get("status")))
    q19, drop = [], collections.Counter()
    for tk, L in crypto.items():
        pt, p = _ts(first[tk]["created_time"]), _f(first[tk], "yes_price"); mids, sides, why = [], [], None
        for l in L:
            c = [x for x in legq[l["market_ticker"]] if pt - 5 <= x[0] <= pt + MAX_LAG_S]
            if not c: why = "no leg quote in time"; break
            _, b, a, st = min(c)
            if st not in ("active", "open") or b is None or a is None or b <= 0 or a >= 1 or a < b: why = "leg inactive or one-sided"; break
            yes = str(l.get("side", "yes")).lower() == "yes"; sides.append(yes); mids.append((a + b) / 2 if yes else 1 - (a + b) / 2)
        if why or not p: drop[why or "no price"] += 1; continue
        f0 = fair([COIN[l["market_ticker"].split("-")[0]] for l in L], sides, mids)
        if f0 < .02: drop["fair value under 2 cents"] += 1; continue
        q19.append({"Q": p / f0, "Qfee": (p + fee(p)) / f0, "Rprod": p / math.prod(mids), "n": len(L), "same": len(set(sides)) == 1, "p": p, "fair": f0})
    Q = _med([r["Q"] for r in q19]); v19 = "inconclusive (fewer than 60)"
    if Q["n"] >= 60:
        lo, hi = Q["boot95"]; mf = statistics.median(r["Qfee"] for r in q19)
        v19 = "seller's side" if Q["median"] >= 1.07 and lo > 1 else "buyer's side" if Q["median"] <= .93 and hi < 1 and mf < 1 else "not supported"
    # CS-020
    rows, un = [], collections.Counter()
    for tk, t in first.items():
        y = res.get(tk); p = _f(t, "yes_price"); m = combos.get(tk)
        if y not in ("yes", "no"): un[str(y)] += 1; continue
        if not p or not 0 < p < 1: un["price"] += 1; continue
        g, n = "legs unknown", 0
        if m:
            L = _legs(m); n = len(L); pt = _ts(t["created_time"]); st = [starts.get(l.get("event_ticker") or "") for l in L]
            keys = [(l.get("event_ticker") or "").split("-", 1)[-1] for l in L]
            g = "allows misses" if (m.get("allowed_leg_misses") or 0) else "crypto same window" if tk in crypto else "no start found" if None in st else \
                "in play" if any(s <= pt for s in st) else "unrelated games" if len(set(keys)) == len(keys) else "same game"
        rows.append({"p": p, "y": int(y == "yes"), "g": g, "n": n, "third": t.get("_poll", 0) * 3 // 60})
    core = [r for r in rows if .05 <= r["p"] <= .95]; G = _real(core); th = [_real([r for r in core if r["third"] == k]) for k in range(3)]
    gs = [x.get("buyer_return_after_fee") for x in th]; ok = G["n"] and None not in gs and abs(G["buyer_return_after_fee"]) >= .10 and (all(x > 0 for x in gs) or all(x < 0 for x in gs))
    out = {"test": "CS-019, CS-020", "calls": calls, "stopped": stopped,
           "cs019": {"verdict": v19, "crypto_combos_found": len(crypto), "dropped": dict(drop), "Q_price_over_fair": Q, "Q_with_fee": _med([r["Qfee"] for r in q19]),
                     "price_over_leg_product": _med([r["Rprod"] for r in q19]), "same_side": _med([r["Q"] for r in q19 if r["same"]]), "mixed_side": _med([r["Q"] for r in q19 if not r["same"]]),
                     "by_legs": {str(k): _med([r["Q"] for r in q19 if r["n"] == k]) for k in (2, 3, 4)},
                     "rows_price_fair_legs_same": [[round(r["p"], 4), round(r["fair"], 4), r["n"], int(r["same"])] for r in q19[:800]]},
           "cs020": {"reading": "worth a second evening" if ok else "nothing", "not_used": dict(un), "core_005_095": G, "core_by_third": th,
                     "by_price": {f"{a}-{b}": _real([r for r in rows if a <= r["p"] < b]) for a, b in ((0, .01), (.01, .05), (.05, .2), (.2, .5), (.5, 1))},
                     "core_by_group": {g: _real([r for r in core if r["g"] == g]) for g in sorted({r["g"] for r in core})},
                     "core_by_legs": {k: _real([r for r in core if a <= r["n"] <= b]) for k, a, b in (("2", 2, 2), ("3-4", 3, 4), ("5+", 5, 99))}}}
    os.makedirs(os.path.join(out_dir, "summary"), exist_ok=True)
    with open(os.path.join(out_dir, "summary", "cs019.json"), "w") as f: f.write(json.dumps(out))
    return out
