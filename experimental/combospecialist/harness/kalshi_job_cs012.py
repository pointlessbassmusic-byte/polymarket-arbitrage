"""CS-012: Kalshi combo prints against the product of their legs' asks. Registered in ../LEDGER.md before any read.

    job(reader, out_dir)        about 60 minutes; at most 900 GET calls in all (60 tape polls, up to 40 milestone
                                pages, the rest are market-object reads in batches); stops at the first Refused
    summarize(out_dir)          no network: rebuilds the summary from the raw rows already on the box

`reader.get(path, params)` is the only thing called on the venue. Raw rows go to out_dir/raw and stay on the box.
One file, out_dir/summary/cs012.json, is meant to leave it: public market data only, nothing about any account,
kept under 200 kB. Standard library only.
"""
import ast, collections, datetime as dt, json, os, random, statistics, time

MAX_CALLS = 900
POLLS, POLL_GAP_S, MAX_LAG_S, MILESTONE_PAGES = 60, 60, 120, 40


def _ts(s):
    s = s.replace("Z", "+00:00")
    if "." in s:                                   # fractional seconds of any length
        head, tail = s.split(".", 1); frac, tz = tail[:-6], tail[-6:]
        s = f"{head}.{(frac + '000000')[:6]}{tz}"
    return dt.datetime.fromisoformat(s).timestamp()


def _f(m, k):
    v = m.get(k + "_dollars", m.get(k))
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def _legs(m):
    v = m.get("mve_selected_legs") or []
    if isinstance(v, str):
        try: v = json.loads(v)
        except ValueError:
            try: v = ast.literal_eval(v)
            except (ValueError, SyntaxError): v = []
    return [l for l in v if isinstance(l, dict) and l.get("market_ticker")]


class _Budget:
    def __init__(self, reader, raw):
        self.reader, self.n, self.log = reader, 0, open(os.path.join(raw, "calls.log"), "a")
    def get(self, path, params=None):
        if self.n >= MAX_CALLS: raise RuntimeError("call cap reached")
        self.n += 1; body = self.reader.get(path, params)
        self.log.write(f"{time.time():.0f} {path}\n"); self.log.flush(); return body


def _markets(b, tickers, sink):
    """Market objects for these tickers, in batches; each stamped with the time it was read. An HTTP error on a
    batch halves the batch; a refusal or the cap propagates and ends the job."""
    size, i, out = 40, 0, {}
    while i < len(tickers):
        try:
            d = b.get("/markets", {"tickers": ",".join(tickers[i:i + size]), "limit": 1000})
        except Exception as e:                       # noqa: BLE001
            if type(e).__name__ in ("Refused", "RuntimeError"): raise
            if size > 5: size //= 2; continue
            i += size; continue
        t = time.time()
        for m in d.get("markets", []):
            m["_read_ts"] = t; out[m["ticker"]] = m; sink.write(json.dumps(m) + "\n")
        sink.flush(); i += size
    return out


def job(reader, out_dir, polls=POLLS, gap=POLL_GAP_S, sleep=time.sleep):
    raw = os.path.join(out_dir, "raw"); os.makedirs(raw, exist_ok=True)
    b = _Budget(reader, raw); stopped = None; t_start = time.time()
    f_tr, f_co, f_le = (open(os.path.join(raw, n), "a") for n in ("trades.jsonl", "combos.jsonl", "legs.jsonl"))
    try:
        cur, pages, since = None, 0, (dt.datetime.utcnow() - dt.timedelta(hours=12)).strftime("%Y-%m-%dT%H:%M:%SZ")
        with open(os.path.join(raw, "milestones.jsonl"), "a") as f_mi:
            while pages < MILESTONE_PAGES:
                p = {"limit": 500, "minimum_start_date": since}
                if cur: p["cursor"] = cur
                try: d = b.get("/milestones", p)
                except Exception as e:               # noqa: BLE001
                    if type(e).__name__ in ("Refused", "RuntimeError"): raise
                    break
                for m in d.get("milestones", []): f_mi.write(json.dumps(m) + "\n")
                cur, pages = d.get("cursor"), pages + 1
                if not cur or not d.get("milestones"): break
        seen_trades, seen_combos = set(), set()
        for i in range(polls):
            t0 = time.time()
            d = b.get("/markets/trades", {"limit": 1000}); new = []
            for t in d.get("trades", []):
                if t.get("trade_id") in seen_trades or not str(t.get("ticker", "")).startswith("KXMVE"): continue
                seen_trades.add(t.get("trade_id")); t["_poll"] = i; f_tr.write(json.dumps(t) + "\n")
                if t["ticker"] not in seen_combos: seen_combos.add(t["ticker"]); new.append(t["ticker"])
            f_tr.flush()
            combos = _markets(b, new, f_co)
            legs = sorted({l["market_ticker"] for m in combos.values() for l in _legs(m)})
            _markets(b, legs, f_le)                  # read afresh every poll: the quote must be close to the print
            if i < polls - 1: sleep(max(0.0, gap - (time.time() - t0)))
    except Exception as e:                           # noqa: BLE001
        stopped = f"{type(e).__name__}: {str(e)[:160]}"
    for f in (f_tr, f_co, f_le): f.close()
    return summarize(out_dir, run={"started": int(t_start), "seconds": int(time.time() - t_start), "calls": b.n, "stopped": stopped})


def _rows(raw):
    def lines(n):
        p = os.path.join(raw, n)
        return [json.loads(l) for l in open(p)] if os.path.exists(p) else []
    starts = {}
    for m in lines("milestones.jsonl"):
        try: s = _ts(m["start_date"])
        except (KeyError, ValueError, AttributeError): continue
        for k, v in m.items():
            if "event_ticker" in k:
                for e in (v if isinstance(v, list) else [v]):
                    if isinstance(e, str): starts[e] = min(s, starts.get(e, s))
    combos = {m["ticker"]: m for m in lines("combos.jsonl")}
    legq = collections.defaultdict(list)
    for m in lines("legs.jsonl"): legq[m["ticker"]].append(m)
    first = {}
    for t in sorted(lines("trades.jsonl"), key=lambda t: t.get("created_time", "")):
        side = t.get("taker_outcome_side") or t.get("taker_side")
        first.setdefault((t["ticker"], side), t)
    rows, drops = [], collections.Counter()
    for (tk, side), t in first.items():
        if side not in ("yes", "no"): drops["print has no taker side"] += 1; continue
        m = combos.get(tk)
        if not m: drops["combo object not read"] += 1; continue
        legs = _legs(m)
        if len(legs) < 2: drops["fewer than two legs listed"] += 1; continue
        if (m.get("allowed_leg_misses") or 0) > 0 or "MISS" in str(m.get("mve_collection_ticker", "")): drops["allows missed legs"] += 1; continue
        try: pt = _ts(t["created_time"]); price = _f(t, "yes_price")
        except (KeyError, ValueError): drops["print unreadable"] += 1; continue
        if not price or not 0 < price < 1: drops["print price not inside 0 to 1"] += 1; continue
        asks, bids, lag, st, exp, why = [], [], 0.0, [], [], None
        for l in legs:
            qs = [q for q in legq.get(l["market_ticker"], []) if q["_read_ts"] >= pt - 5]
            if not qs: why = "a leg was not read after the print"; break
            q = min(qs, key=lambda q: q["_read_ts"]); yb, ya = _f(q, "yes_bid"), _f(q, "yes_ask")
            if q.get("status") not in ("active", "open"): why = "a leg is not active"; break
            if yb is None or ya is None or yb <= 0 or ya >= 1 or ya < yb: why = "a leg has no two-sided quote"; break
            lag = max(lag, q["_read_ts"] - pt)
            sel_yes = str(l.get("side", "yes")).lower() == "yes"
            asks.append(ya if sel_yes else 1 - yb); bids.append(yb if sel_yes else 1 - ya)
            ev = l.get("event_ticker") or q.get("event_ticker") or ""
            st.append(starts.get(ev))
            try: exp.append(_ts(q["expected_expiration_time"]) - 4 * 3600)
            except (KeyError, ValueError, TypeError, AttributeError): exp.append(None)
        if why: drops[why] += 1; continue
        if lag > MAX_LAG_S: drops["a leg was read more than 120 s after the print"] += 1; continue
        prod_a = prod_b = 1.0
        for a, bb in zip(asks, bids): prod_a *= a; prod_b *= bb
        keys = [(l.get("event_ticker") or "").split("-", 1)[-1] for l in legs]
        distinct = len(set(keys)) == len(keys)
        def cell(ss):
            if any(s is None for s in ss): return "no start found"
            if any(s <= pt for s in ss): return "a leg in play"
            return "A" if distinct else "B"
        rows.append({"side": side, "p": price, "n": len(legs), "prod": prod_a, "prod_bid": prod_b, "min": min(asks), "lag": round(lag, 1),
                     "cell": cell(st), "cell_proxy": cell(exp), "poll": t.get("_poll", 0),
                     "series": sorted({l["market_ticker"].split("-")[0] for l in legs}),
                     "resting": bool((_f(m, "yes_bid") or 0) > 0 and (_f(m, "yes_ask") or 1) < 1)})
    return rows, drops, len(starts), len(combos), len(first)


def _stats(rs, thirds=None):
    R = [r["p"] / r["prod"] for r in rs if r["prod"] > 0]
    if not R: return {"n": 0}
    out = {"n": len(R), "median_R": round(statistics.median(R), 4), "share_R_above_1": round(sum(x > 1 for x in R) / len(R), 3),
           "quartiles_R": [round(x, 4) for x in statistics.quantiles(R, n=4)] if len(R) >= 4 else None}
    if len(R) >= 20:
        rng = random.Random(12); meds = sorted(statistics.median(rng.choices(R, k=len(R))) for _ in range(2000))
        out["bootstrap_95"] = [round(meds[49], 4), round(meds[1949], 4)]
    if thirds:
        out["median_R_by_third"] = [round(statistics.median(x), 4) if x else None for x in
                                    ([r["p"] / r["prod"] for r in rs if r["poll"] * 3 // thirds == k] for k in range(3))]
    return out


def summarize(out_dir, run=None):
    raw = os.path.join(out_dir, "raw"); rows, drops, n_starts, n_combos, n_first = _rows(raw)
    yes = [r for r in rows if r["side"] == "yes"]; no = [r for r in rows if r["side"] == "no"]
    polls = max([r["poll"] for r in rows] + [0]) + 1
    A = [r for r in yes if r["cell"] == "A"]; s = _stats(A, polls)
    passed = None
    if s["n"] >= 100:
        th = [x for x in s.get("median_R_by_third", []) if x is not None]
        passed = bool(s["median_R"] >= 1.02 and s.get("bootstrap_95", [0])[0] > 1.0 and sum(x > 1 for x in th) >= 2)
    fee = lambda p: 0.07 * p * (1 - p)
    out = {"test": "CS-012", "run": run, "combo_markets_with_a_first_print": n_first, "combo_objects_read": n_combos,
           "event_tickers_with_a_scheduled_start": n_starts, "rows_kept": len(rows), "dropped": dict(drops),
           "cell_A_taker_yes": s, "registered_verdict": {None: "inconclusive (fewer than 100 in cell A)", True: "supported", False: "not supported"}[passed],
           "cell_B_taker_yes": _stats([r for r in yes if r["cell"] == "B"]),
           "in_play_taker_yes": _stats([r for r in yes if r["cell"] == "a leg in play"]),
           "no_start_found_taker_yes": _stats([r for r in yes if r["cell"] == "no start found"]),
           "proxy_cell_A_taker_yes": _stats([r for r in yes if r["cell_proxy"] == "A"], polls),
           "proxy_cell_B_taker_yes": _stats([r for r in yes if r["cell_proxy"] == "B"]),
           "by_legs_cell_A": {str(k): _stats([r for r in A if r["n"] == k]) for k in sorted({r["n"] for r in A})},
           "share_above_smallest_leg_ask_all_yes": round(sum(r["p"] > r["min"] for r in yes) / len(yes), 3) if yes else None,
           "taker_no": {"n": len(no), "median_no_price_over_one_minus_product_of_leg_bids":
                        round(statistics.median((1 - r["p"]) / (1 - r["prod_bid"]) for r in no if r["prod_bid"] < 1), 4) if no else None},
           "median_fee_share_of_price_cell_A": round(statistics.median(fee(r["p"]) / r["p"] for r in A), 4) if A else None,
           "lag_seconds_quartiles": [round(x, 1) for x in statistics.quantiles([r["lag"] for r in rows], n=4)] if len(rows) >= 4 else None,
           "share_of_combos_with_a_resting_two_sided_quote": round(sum(r["resting"] for r in rows) / len(rows), 3) if rows else None,
           "leg_series_counts": collections.Counter(x for r in rows for x in r["series"]).most_common(25),
           "rows": [[r["side"][0], round(r["p"], 4), r["n"], round(r["prod"], 5), round(r["min"], 3), r["lag"], r["cell"][0], r["cell_proxy"][0], r["poll"]]
                    for r in rows[:2500]],
           "rows_columns": ["taker side", "print price", "legs", "product of leg asks", "smallest leg ask", "lag s",
                            "cell (A, B, a = in play, n = no start)", "proxy cell", "poll"]}
    os.makedirs(os.path.join(out_dir, "summary"), exist_ok=True)
    path = os.path.join(out_dir, "summary", "cs012.json"); text = json.dumps(out)
    while len(text) > 190_000 and out["rows"]:
        out["rows"] = out["rows"][:len(out["rows"]) * 3 // 4]; out["rows_truncated"] = True; text = json.dumps(out)
    open(path, "w").write(text)
    return out
