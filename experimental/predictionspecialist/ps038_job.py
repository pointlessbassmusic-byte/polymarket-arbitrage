"""PS-038 job (the read for Mandel's T-1071) for the box's signed read-only Kalshi reader (mandel/live/kalshi_read.py).

    job(reader, out_dir)      uses only reader.get(path, params), GET under /trade-api/v2; stops on Refused.

Question: PS-035's steps on SOL and XRP. After five or more hours in a row that settled the same way, does buying the
other side of the next hour's KXSOLD or KXXRPD ladder, at the strike nearest the last settlement and at the ask that
closes the minute ending 60 s in, pay after the fee? Research only: public market data in, files out. No order, no
account endpoint, no key handling.

Needs ps035_job.py (approved, sha256 3e636e9e...) beside it: the parsing, fee, candle, run and clustering code is that file's.
Routes, all signed already: /historical/cutoff, /historical/markets, /markets, /historical/markets/{ticker}/candlesticks,
/markets/candlesticks.
Calls: the whole ladder history in pages of 1,000 markets (no order of the pages is assumed), then one candle read for each
hour after a run of three or more (about 3,700), then a direct look at hours the pages did not show. Bounds, RUN_CALLS a
run and MAX_CALLS in all, are ps035_job's; resumable. Raw files stay on the box in out_dir/raw/ps038. The BTC and ETH runs
come from PS-035's own raw file on the box, not from the venue. The summary carries counts only until every price is read.
"""
import json
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

import ps035_job as P

SERIES = {"sol": "KXSOLD", "xrp": "KXXRPD"}
P.SERIES.update(SERIES)                  # event names only
T0, T1 = P.T0, P.T1
LONG, SHORT, MIN_N, SAMPLE = 5, 3, 300, 40
OLD_PAGES = 5                            # pages in a row with nothing after T0, once the span has been seen, before a listing ends
nap = P.nap
day = lambda t: datetime.fromtimestamp(t, timezone.utc)


def patient(fn, st):
    """fn() with PS-035's tries. A refusal, a bound and a ValueError are never tried again."""
    for go in range(P.TRIES):
        try:
            return fn()
        except Exception as e:
            k = type(e).__name__
            if k in ("Refused", "Budget", "ValueError"):
                raise
            st["failed"][k] = st["failed"].get(k, 0) + 1
            st["last_error"] = (k + ": " + str(e))[:200]
            nap(10)
    raise P.Budget("a read failed three times: " + st["last_error"])


def compact(coin, ms):
    """[close, value, strike, ticker, result] of the hourly Above markets inside the span."""
    out = []
    for m in ms:
        t = int(round(P.ts(m["close_time"])))
        if T0 < t <= T1 and t % 3600 == 0 and m["ticker"].startswith(P.event(coin, t) + "-"):
            k = m.get("floor_strike")
            good = k is not None and m.get("cap_strike") is None and m.get("result") in ("yes", "no")
            out.append([t, P.value(m.get("expiration_value")), float(k) if good else None, m["ticker"], m.get("result")])
    return out


def pages(c, st, f, coin, src, save):
    """Every page of one listing, saved as it is read; a restart goes on from the saved cursor."""
    p = st["list"].setdefault(f"{coin}:{src}", dict(cur="", old=0, seen=False, n=0, done=False))
    while not p["done"]:
        q = dict(series_ticker=SERIES[coin], limit=1000)
        if src == "live":
            q.update(min_close_ts=T0, max_close_ts=T1 + 1)
        if p["cur"]:
            q["cursor"] = p["cur"]
        j = patient(lambda: c.get("/markets" if src == "live" else "/historical/markets", q), st)
        ms = j.get("markets") or []
        f.write(json.dumps(dict(c=coin, rows=compact(coin, ms))) + "\n")
        f.flush()
        p["n"] += 1
        p["seen"] = p["seen"] or any(T0 < P.ts(m["close_time"]) <= T1 for m in ms)
        p["old"] = p["old"] + 1 if p["seen"] and all(P.ts(m["close_time"]) <= T0 for m in ms) else 0
        p["cur"] = j.get("cursor") or ""
        p["done"] = not p["cur"] or not ms or p["old"] >= OLD_PAGES
        save()


def lines(f):
    if f.exists():
        with f.open() as h:
            for l in h:
                yield json.loads(l)


def values(pf):
    """(coin, close) -> dict(v), and [agreeing, all] of results against the value."""
    V, chk = defaultdict(Counter), [0, 0]
    for p in lines(pf):
        for t, v, k, _, res in p["rows"]:
            if v is not None:
                V[(p["c"], t)][v] += 1
                if k is not None and k != v:
                    chk[0] += (v > k) == (res == "yes")
                    chk[1] += 1
    return {h: dict(v=x.most_common(1)[0][0]) for h, x in V.items()}, chk


def signals(pf, H):
    """Hours after a run of SHORT or more, each with the strike nearest the last settlement (the lower one on a tie)."""
    S = {}
    for (coin, t), h in H.items():
        n, up = P.run_before(H, coin, t)
        if n >= SHORT:
            s = H[(coin, t - 3600)]["v"]
            S[(coin, t)] = dict(c=coin, t=t, v=h["v"], s=s, n=n, up=up, rev=(h["v"] >= s) != up)
    for p in lines(pf):
        for t, _, k, tick, res in p["rows"]:
            r = S.get((p["c"], t))
            if r and k is not None:
                d = (round(abs(k - r["s"]), 6), k)
                if "d" not in r or d < r["d"]:
                    r.update(d=d, k=k, tick=tick, res=res)
    return {h: r for h, r in S.items() if "d" in r}


def score(R, first, big):
    half = (min(first.values()) + T1) // 2

    def rows(sub, off=60):
        out = []
        for r in sub:
            e = P.entry(r, off)
            if e:
                ask, bid, yes = e
                win = (r["res"] == "yes") == yes
                later = [k for k in r["q"] if off < k[0] <= P.REST]
                thru = any((k[4] is not None and k[4] < bid - 1e-9) if yes else (k[3] is not None and 1 - k[3] < bid - 1e-9) for k in later)
                out.append(dict(c=r["c"], t=r["t"], up=r["up"], day=r["t"] // 86400, ask=ask, win=win, net=win - ask - P.fee(ask), over=win - (ask + bid) / 2, mk=win - bid, thru=thru))
        return out

    def show(x):
        if not x:
            return dict(n=0)
        d = P.cmean([(r["net"], r["day"]) for r in x])
        d.update(ask=round(sum(r["ask"] for r in x) / len(x), 4), win=round(sum(r["win"] for r in x) / len(x), 4), win_minus_mid=P.cmean([(r["over"], r["day"]) for r in x]))
        return d

    sig = [r for r in R if r["n"] >= LONG]
    J = rows(sig)
    shared = lambda r: any(big.get((b, r["t"]), (0, None))[0] >= LONG and big[(b, r["t"])][1] == r["up"] for b in ("btc", "eth"))
    known = lambda r: any((b, r["t"]) in big for b in ("btc", "eth"))
    late = int(datetime(2026, 10, 1, tzinfo=timezone.utc).timestamp())
    month = lambda r: day(r["t"]).strftime("%Y-%m")
    out = dict(judged=show(J), halves_split_at=day(half).strftime("%Y-%m-%d"), first_half=show([r for r in J if r["t"] < half]), second_half=show([r for r in J if r["t"] >= half]),
               **{c: show([r for r in J if r["c"] == c]) for c in SERIES},
               without_a_btc_or_eth_long_run=show([r for r in J if known(r) and not shared(r)]), with_a_btc_or_eth_long_run=show([r for r in J if known(r) and shared(r)]),
               btc_eth_runs_unknown=sum(not known(r) for r in J),
               before_2026_10=show([r for r in J if r["t"] < late]), from_2026_10=show([r for r in J if r["t"] >= late]),
               run_3=show(rows([r for r in R if r["n"] == 3])), run_4=show(rows([r for r in R if r["n"] == 4])),
               rest_every_bid=P.cmean([(r["mk"], r["day"]) for r in J]), rest_through=P.cmean([(r["mk"], r["day"]) for r in J if r["thru"]]),
               ask_at_5_min=show(rows(sig, 300)), ask_at_10_min=show(rows(sig, 600)),
               signal_hours=len(sig), signal_hours_without_a_usable_book_at_60_s=len(sig) - len(J),
               reversal_rate_all_signal_hours=round(sum(r["rev"] for r in sig) / max(len(sig), 1), 4),
               by_month={m: P.cmean([(r["net"], r["day"]) for r in J if month(r) == m]) for m in sorted({month(r) for r in J})})
    j = out["judged"]
    if j["n"] < MIN_N:
        out["VERDICT"] = "TOO FEW"
    else:
        ok = j["mean_c"] > 0 and (j["t"] or 0) >= 2.5 and all(out[h].get("mean_c", -1) > 0 for h in ("first_half", "second_half")) and all(out[c].get("mean_c", -9) > -1 for c in SERIES)
        out["VERDICT"] = "PASS: a candidate for a paper arm" if ok else "NOT SUPPORTED"
    return out


def job(reader, out_dir):
    out_dir = Path(out_dir)
    raw = out_dir / "raw" / "ps038"
    raw.mkdir(parents=True, exist_ok=True)
    (out_dir / "summary").mkdir(parents=True, exist_ok=True)
    sf, pf, cf = raw / "state.json", raw / "pages.jsonl", raw / "prices.jsonl"
    st = json.loads(sf.read_text()) if sf.exists() else dict(k=0, failed={}, list={}, looked={}, found=0)
    save = lambda: sf.write_text(json.dumps(st))
    c, status, H, S, chk, first = P.Reads(reader, st), "complete", {}, {}, [0, 0], {}
    Q = {(r["c"], r["t"]): r["q"] for r in lines(cf)}
    try:
        cut = P.ts(patient(lambda: c.get("/historical/cutoff"), st)["market_settled_ts"])
        with pf.open("a") as f:
            for coin in SERIES:
                for src in ("live", "history"):
                    pages(c, st, f, coin, src, save)
        H, chk = values(pf)
        first = {k: min((t for x, t in H if x == k), default=None) for k in SERIES}
        if None in first.values():
            raise P.Budget("no hourly market with a value for one of the coins")
        # hours the pages did not show: ask for an even sample by name; if one of them exists, ask for all of them
        miss = [(k, t) for k in SERIES for t in range(first[k], T1 + 1, 3600) if (k, t) not in H]
        st.setdefault("missing_at_first", len(miss))
        step = max(1, len(miss) // (SAMPLE * len(SERIES)))
        with pf.open("a") as f:
            for want in (miss[::step], miss):
                for coin, t in want if want is not miss or st["found"] else []:
                    if f"{coin}:{t}" in st["looked"]:
                        continue
                    got = []
                    for path in ("/historical/markets", "/markets"):
                        got = compact(coin, patient(lambda: c.get(path, dict(event_ticker=P.event(coin, t), limit=1000)), st).get("markets") or [])
                        if got:
                            break
                    f.write(json.dumps(dict(c=coin, rows=got)) + "\n")
                    f.flush()
                    st["looked"][f"{coin}:{t}"] = len(got)
                    st["found"] += any(r[1] is not None for r in got)
                    save()
        H, chk = values(pf)
        S = signals(pf, H)
        with cf.open("a") as f:
            for (coin, t), r in sorted(S.items(), key=lambda x: x[0][1]):
                if (coin, t) not in Q:
                    Q[(coin, t)] = patient(lambda: P.candles(c, cut, r["tick"], t), st)
                    f.write(json.dumps(dict(c=coin, t=t, q=Q[(coin, t)])) + "\n")
                    f.flush()
    except P.Budget as e:
        status = str(e) or "stopped at a call bound; rerun to resume"
    except Exception as e:
        if type(e).__name__ not in ("Refused", "ValueError"):
            raise
        status = "stopped: " + (type(e).__name__ + " " + str(e))[:160]
    big = {(r["c"], r["t"]): (r["n"], r.get("up")) for r in lines(out_dir / "raw" / "ps035" / "hours.jsonl") if r.get("v") is not None}
    out = dict(test="PS-038 / T-1071", status=status, calls_total=st["k"], pages={k: v["n"] for k, v in st["list"].items()}, hours_with_a_value=dict(Counter(k for k, _ in H)),
               first_hour_with_a_value={k: v and day(v).strftime("%Y-%m-%d %H:%MZ") for k, v in first.items()}, hours_missing_from_the_pages=st.get("missing_at_first"),
               missing_hours_looked_up=len(st["looked"]), missing_hours_that_existed=st["found"], signal_hours_run_3_or_more=len(S), prices_read=len(Q),
               btc_eth_hours_from_ps035=len(big), results_agree_with_value=round(chk[0] / chk[1], 5) if chk[1] else None, failed_reads=st["failed"], last_error=st.get("last_error"))
    if status == "complete":
        out["score"] = score([dict(r, q=Q[h]) for h, r in S.items()], first, big) if chk[1] and chk[0] / chk[1] >= 0.99 else dict(VERDICT="VOID: published results and values disagree")
    (out_dir / "summary" / "ps038.json").write_text(json.dumps(out, indent=1))
    save()
    return out
