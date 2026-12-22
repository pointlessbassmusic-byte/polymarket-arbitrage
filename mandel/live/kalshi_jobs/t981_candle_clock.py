"""T-981 job for the server's signed read-only Kalshi reader (contract: mandel/live/kalshi_read.py).

    job(reader, out_dir)      calls only reader.get(path, params); GET under /trade-api/v2; stops on Refused.

What it does: checks the clock of Kalshi one-minute candles against Kalshi's own trade tape, as registered in T-981.
For 120 settled KXBTC15M windows drawn with a frozen seed it reads the window's one-minute candles and the prints
60 s either side of the candle ends at minutes 5 and 10. It then finds the lag L in [-60, +60] s that minimises the
mean absolute distance between the candle's yes_bid / yes_ask close and the last print that hit the bid / lifted the
ask before end_period_ts + L, and the share of minutes whose price close equals the last print before end_period_ts.
Research only: public market data in, files out. No order, no account endpoint, no key handling, no outcome used.

Routes (three, all public market data):
  GET /markets                  series_ticker, min_close_ts, max_close_ts, limit, cursor
  GET /markets/candlesticks     market_tickers, start_ts, end_ts, period_interval
  GET /markets/trades           ticker, min_ts, max_ts, limit, cursor

Call ceiling: MAX_CALLS = 900 reader.get calls in one run. Expected about 370:
  listings   about 6 pages
  candles    one call per drawn window             = 120
  trades     one call per minute, two per window   = 240, plus extra pages on busy minutes
Order of work: the listing is read, the draw is written to out_dir/summary/t981_draw.json, and only then is the
first candle or trade request sent.
Resumable: every answer is cached under out_dir/raw/t981 (stays on the server). An unreadable cache file is treated
as absent. Every file is written whole (temporary name, then rename).
Summary: out_dir/summary/t981.json, under 190 kB, no account data.

Self-test (no network): python3 t981_candle_clock.py selftest
"""
import bisect
import calendar
import hashlib
import json
import os
import random
import time
from pathlib import Path

TEST = "T-981"
SERIES = "KXBTC15M"
T0 = calendar.timegm((2026, 10, 28, 0, 0, 0))      # windows open at or after this instant (registered start)
T1 = calendar.timegm((2026, 12, 22, 0, 0, 0))      # frozen end: windows close before this instant
SEED = 98120261222                                  # frozen before any run
N_DRAW = 120
MINUTES = (5, 10)                                   # the candles ending 5 and 10 minutes after the window opens
HALF = 60                                           # prints are read 60 s either side of end_period_ts
LAGS = list(range(-60, 61))                         # the fixed lag grid, whole seconds
STALE_S = 3.0                                       # a print more than 3 s before the test instant is dropped
MAX_CALLS = 900
MAX_PAGES = 6                                       # trade pages per minute; a minute that needs more is dropped
PAGE = 1000
MIN_PAIRS = 30                                      # a lag needs this many (candle close, print) pairs to be eligible
LARGE_MOVE = 0.05                                   # a minute whose prints span 5 cents or more is a large-move minute
BOOT = 1000                                         # bootstrap replicates, resampling windows
BOOT_SEED = 981
MIN_N = 200
PASS_LAG, PASS_CI, PASS_SHARE = 5, 10, 0.98
MAX_SUMMARY = 190000
ALPHA = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"   # row code: index = distance in whole cents

CHOICES = [
    "Population: KXBTC15M markets with result yes or no, close time a multiple of 900 s, window open at or after "
    "2026-10-28T00:00Z and close before 2026-12-22T00:00Z (frozen end, so the draw does not depend on the run date).",
    "Draw: the 120 tickers with the smallest sha256 of 'seed:ticker'. It does not depend on listing order or on the "
    "Python version. The result field is used only to keep settled markets and is not stored.",
    "Candles: one call per window on the batch candle route with one ticker. The minute-5 and minute-10 candles are "
    "the ones whose end_period_ts is the window open plus 300 s and plus 600 s.",
    "Trades: min_ts = end_period_ts - 60 and max_ts = end_period_ts + 60 exactly as registered, so lags -60 to -58 "
    "have a shortened 3 s lookback. A minute that needs more than 6 pages is dropped, not truncated.",
    "Side: taker_book_side bid means the taker bought YES (lifted the ask) and ask means the taker sold YES (hit the "
    "bid). Where a print has no taker_book_side, taker_outcome_side and then taker_side are read (yes = bought YES) "
    "and the print is counted as a fallback. Block trades are dropped. The mapping is checked on the tape: among "
    "opposite-side prints within 1 s of each other the buy must print above the sell more often than not; a run "
    "where this fails or cannot be checked gets no pass.",
    "Last print before the instant: strictly earlier than end_period_ts + L, and no more than 3 s earlier. Prints "
    "that share a timestamp keep the tape's own order (the direction of the tape is read from its first and last "
    "timestamps; a tape with one timestamp is taken as newest first), never the order of the trade ids.",
    "A lag is eligible with at least 30 pairs. The bid and the ask are pooled into one mean. Lags tied at the "
    "minimum resolve to the one furthest from zero.",
    "The minute count for min_n is the number of distinct minutes with at least one pair at the best lag.",
    "Bootstrap: 1,000 resamples of the fetched windows with replacement, percentile 95% interval with the outer "
    "order statistics (the 25th and the 976th smallest of 1,000). A replicate with no eligible lag counts as -61 for the lower end and +61 for the upper end.",
    "Price close: compared with the last print of any side in [end_period_ts - 60, end_period_ts). A minute with "
    "prints there and no price close counts as not equal. The share is also given for minutes whose last print is "
    "within 3 s of end_period_ts. The pass needs 200 minutes and 98% on the first share, and 98% on the second when "
    "it has at least 50 minutes. The registered share takes the one last print; the minutes whose last print "
    "shares its timestamp with a print at another price are counted, and the share that accepts any print of that "
    "timestamp is reported beside it and gates nothing.",
    "Large move: the prints of the 120 s span 5 cents or more. Large-move minutes and the rest are reported apart; "
    "the verdict uses all minutes as registered.",
    "A run that stopped early (refusal, call ceiling, any reader error) gets no verdict.",
    "Verdict wording: FAIL as registered is used only when a registered check is not met. When the registered checks "
    "are met and only an added check (side mapping, the 3 s share) is not, the verdict reads NOT PASSED and names it.",
]


class Budget(RuntimeError):
    pass


class DrawMismatch(RuntimeError):
    pass


def write_whole(path, text):
    """Write a file whole: a temporary name in the same directory, then a rename."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def read_json(path):
    """The JSON object in a file, or None when the file is missing, torn or not an object."""
    try:
        j = json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return None
    return j if isinstance(j, dict) else None


def iso_ts(s):
    """Seconds since the epoch of a UTC ISO time with any number of fraction digits; None when it cannot be read."""
    try:
        s = str(s).strip()
        base, rest = s[:19], s[19:]
        frac = 0.0
        if rest.startswith("."):
            d = ""
            for ch in rest[1:]:
                if not ch.isdigit():
                    break
                d += ch
            frac, rest = (float("0." + d) if d else 0.0), rest[1 + len(d):]
        if rest not in ("", "Z", "+00:00", "+0000"):
            return None
        return calendar.timegm(time.strptime(base, "%Y-%m-%dT%H:%M:%S")) + frac
    except (ValueError, TypeError):
        return None


def px(d, key="close"):
    """A candle field in dollars, from <key>_dollars or <key> (cents)."""
    if not isinstance(d, dict):
        return None
    try:
        if d.get(key + "_dollars") not in (None, ""):
            return float(d[key + "_dollars"])
        if d.get(key) not in (None, ""):
            return float(d[key]) / 100
    except (TypeError, ValueError):
        return None
    return None


def trade_px(t):
    try:
        if t.get("yes_price_dollars") not in (None, ""):
            return float(t["yes_price_dollars"])
        if t.get("yes_price") not in (None, ""):
            return float(t["yes_price"]) / 100
    except (TypeError, ValueError):
        return None
    return None


def trade_side(t):
    """(+1 the taker bought YES and lifted the ask | -1 the taker sold YES and hit the bid | 0 unknown, fallback used)."""
    b = str(t.get("taker_book_side") or "").lower()
    if b in ("bid", "ask"):
        return (1 if b == "bid" else -1), False
    for k in ("taker_outcome_side", "taker_side"):
        v = str(t.get(k) or "").lower()
        if v in ("yes", "no"):
            return (1 if v == "yes" else -1), True
    return 0, False


class Cache:
    def __init__(self, reader, raw):
        self.r, self.raw, self.calls = reader, Path(raw), 0
        self.raw.mkdir(parents=True, exist_ok=True)

    def get(self, name, path, params):
        f = self.raw / (name + ".json")
        j = read_json(f)
        if j is not None:
            return j
        if self.calls >= MAX_CALLS:
            raise Budget("call ceiling reached")
        self.calls += 1
        j = self.r.get(path, params)
        if not isinstance(j, dict):
            raise ValueError("the answer is not a JSON object")
        write_whole(f, json.dumps(j))
        if self.calls % 50 == 0:
            print("t981: %d calls this run" % self.calls, flush=True)
        return j


def listing(c):
    """Settled windows of the series in [T0, T1): {ticker: close_ts}."""
    pop, cur, page = {}, None, 0
    while True:
        p = dict(series_ticker=SERIES, min_close_ts=T0 + 900, max_close_ts=T1 - 1, limit=1000)
        if cur:
            p["cursor"] = cur
        j = c.get("list_%d" % page, "/markets", p)
        ms = j.get("markets") or []
        for m in ms:
            cl = iso_ts(m.get("close_time"))
            if m.get("result") not in ("yes", "no") or cl is None or not m.get("ticker"):
                continue
            cl = int(cl)
            if cl % 900 or cl - 900 < T0 or cl >= T1:
                continue
            pop[str(m["ticker"])] = cl
        cur, page = j.get("cursor"), page + 1
        if not cur or not ms:
            break
    return pop


def make_draw(pop):
    """The frozen draw: the N_DRAW tickers with the smallest sha256('seed:ticker'), as [[ticker, close_ts]]."""
    order = sorted(pop, key=lambda t: (hashlib.sha256(("%d:%s" % (SEED, t)).encode()).hexdigest(), t))
    return [[t, pop[t]] for t in order[:N_DRAW]]


def fetch_window(c, ticker, close):
    """The window's candles and the prints around its two test minutes -> dict(candles, trades={minute: (rows, whole)})."""
    op = close - 900
    j = c.get("cand_" + ticker, "/markets/candlesticks", dict(market_tickers=ticker, start_ts=op, end_ts=close, period_interval=1))
    cands = []
    for x in j.get("markets") or []:
        if x.get("market_ticker") in (ticker, None):
            cands += x.get("candlesticks") or []
    out = dict(candles=cands, trades={})
    for m in MINUTES:
        T = op + 60 * m
        rows, cur, page, whole = [], None, 0, True
        while True:
            p = dict(ticker=ticker, min_ts=T - HALF, max_ts=T + HALF, limit=PAGE)
            if cur:
                p["cursor"] = cur
            tj = c.get("tr_%s_%d_%d" % (ticker, m, page), "/markets/trades", p)
            got = tj.get("trades") or []
            rows += got
            cur, page = tj.get("cursor"), page + 1
            if not cur or not got:
                break
            if page >= MAX_PAGES:
                whole = False
                break
        out["trades"][m] = (rows, whole)
    return out


def last_before(times, vals, instant, stale=STALE_S):
    """The value of the last print strictly before the instant, or None when there is none within `stale` seconds."""
    i = bisect.bisect_left(times, instant) - 1
    if i < 0 or (stale is not None and instant - times[i] > stale):
        return None
    return vals[i]


def minute_row(ticker, m, T, w, counts):
    """One test minute -> row dict, or None when it cannot be scored (the reason is counted)."""
    cand = None
    for k in w["candles"]:
        if not isinstance(k, dict):
            counts["candle_entries_not_an_object"] += 1
            continue
        try:
            if int(k.get("end_period_ts")) == T:
                cand = k
        except (TypeError, ValueError):
            pass
    if cand is None:
        counts["minutes_dropped_no_candle"] += 1
        return None
    rows, whole = w["trades"][m]
    if not whole:
        counts["minutes_dropped_tape_over_page_cap"] += 1
        return None
    seen, pr = set(), []
    for t in rows:
        if not isinstance(t, dict):
            continue
        tid = t.get("trade_id")
        if tid is not None and tid in seen:
            continue
        seen.add(tid)
        if t.get("is_block_trade"):
            counts["prints_dropped_block"] += 1
            continue
        ts, p = iso_ts(t.get("created_time")), trade_px(t)
        if ts is None or p is None:
            counts["prints_dropped_unreadable"] += 1
            continue
        if not (T - HALF <= ts <= T + HALF):
            counts["prints_dropped_outside_range"] += 1
            continue
        s, fb = trade_side(t)
        if fb:
            counts["prints_side_from_fallback"] += 1
        if s == 0:
            counts["prints_without_side"] += 1
        else:
            counts["prints_side_from_taker_book_side"] += 0 if fb else 1
        pr.append((ts, len(pr), p, s))
    newest_first = not pr or pr[0][0] >= pr[-1][0]                # the tape's own direction
    pr.sort(key=lambda x: (x[0], -x[1] if newest_first else x[1]))   # same timestamp: the tape's order decides
    counts["prints_used"] += len(pr)
    bid, ask, pc = px(cand.get("yes_bid")), px(cand.get("yes_ask")), px(cand.get("price"))
    r = dict(k=ticker, m=m, T=T, b=bid, a=ask, p=pc, n=len(pr), prints=pr)
    for side, key, close in ((-1, "db", bid), (1, "da", ask)):
        ts_ = [x[0] for x in pr if x[3] == side]
        ps_ = [x[2] for x in pr if x[3] == side]
        d = []
        for L in LAGS:
            v = last_before(ts_, ps_, T + L) if close is not None and ts_ else None
            d.append(None if v is None else abs(close - v))
        r[key] = d
    at, ap = [x[0] for x in pr], [x[2] for x in pr]
    r["lp"] = last_before(at, ap, T, stale=float(HALF))            # the last print of the candle's own minute
    r["lp3"] = last_before(at, ap, T)
    i = bisect.bisect_left(at, T) - 1
    r["lps"] = sorted({x[2] for x in pr if x[0] == at[i]}) if r["lp"] is not None else []   # every price at that timestamp
    r["lpL"] = [last_before(at, ap, T + L, stale=float(HALF)) for L in LAGS]
    r["mv"] = (max(ap) - min(ap)) if len(ap) >= 2 else None
    r["large"] = r["mv"] is not None and r["mv"] >= LARGE_MOVE - 1e-9
    return r


def best_lag(S, N):
    """(lag, mean, pairs, tied lags) over eligible lags from per-lag sums and counts; lag None when none is eligible.
    Ties at the minimum go to the lag furthest from zero."""
    el = [(S[i] / N[i], i) for i in range(len(LAGS)) if N[i] >= MIN_PAIRS]
    if not el:
        return None, None, 0, []
    lo = min(x[0] for x in el)
    tied = [i for mu, i in el if mu <= lo + 1e-12]
    i = max(tied, key=lambda j: (abs(LAGS[j]), LAGS[j]))
    return LAGS[i], S[i] / N[i], N[i], [LAGS[j] for j in tied]


def sums(rows):
    """Per-window per-lag sums and counts of the pooled bid and ask distances: {ticker: (S, N)}."""
    W = {}
    for r in rows:
        S, N = W.setdefault(r["k"], ([0.0] * len(LAGS), [0] * len(LAGS)))
        for key in ("db", "da"):
            for i, d in enumerate(r[key]):
                if d is not None:
                    S[i] += d
                    N[i] += 1
    return W


def total(W, keys=None):
    S, N = [0.0] * len(LAGS), [0] * len(LAGS)
    for k in (W if keys is None else keys):
        if k in W:
            s, n = W[k]
            for i in range(len(LAGS)):
                S[i] += s[i]
                N[i] += n[i]
    return S, N


def bootstrap(W, pool, seed):
    """Resample the windows in `pool` with replacement -> dict(reps, lo, hi, no_eligible_lag)."""
    pool = sorted(pool)
    if not pool:
        return dict(reps=0, lo=None, hi=None, no_eligible_lag=0)
    rng, got, miss, n = random.Random(seed), [], 0, len(LAGS)
    for _ in range(BOOT):
        mult = {}
        for _ in range(len(pool)):
            k = pool[rng.randrange(len(pool))]
            mult[k] = mult.get(k, 0) + 1
        S, N = [0.0] * n, [0] * n
        for k, c in mult.items():
            if k in W:
                s, q = W[k]
                for i in range(n):
                    S[i] += c * s[i]
                    N[i] += c * q[i]
        L = best_lag(S, N)[0]
        if L is None:
            miss += 1
        else:
            got.append(L)
    lo_list, hi_list = sorted(got + [-61] * miss), sorted(got + [61] * miss)
    lo_i = max(0, -(-BOOT * 25 // 1000) - 1)                       # outer order statistics: 25th smallest of 1,000
    hi_i = min(BOOT - 1, BOOT * 975 // 1000)                       # and the 976th smallest of 1,000
    return dict(reps=BOOT, lo=lo_list[lo_i], hi=hi_list[hi_i], no_eligible_lag=miss)


def block(rows, pool, seed, curve=False):
    """The lag statistic on a set of minute rows, bootstrapped over the windows in `pool`."""
    W = sums(rows)
    S, N = total(W)
    L, mu, pairs, tied = best_lag(S, N)
    out = dict(minutes_in_set=len(rows), windows_in_set=len(W), best_lag_s=L,
               mean_abs_c_at_best=None if mu is None else round(100 * mu, 4), pairs_at_best=pairs, tied_lags=tied)
    i0 = LAGS.index(0)
    out["mean_abs_c_at_zero"] = round(100 * S[i0] / N[i0], 4) if N[i0] else None
    out["pairs_at_zero"] = N[i0]
    if L is not None:
        i = LAGS.index(L)
        out["minutes_at_best"] = sum(1 for r in rows if r["db"][i] is not None or r["da"][i] is not None)
    else:
        out["minutes_at_best"] = 0
    out["bootstrap"] = bootstrap(W, pool, seed)
    if curve:
        out["curve"] = [[LAGS[i], round(100 * S[i] / N[i], 4) if N[i] else None, N[i]] for i in range(len(LAGS))]
    return out


def code(d):
    return "".join("-" if x is None else ALPHA[min(int(round(100 * x)), len(ALPHA) - 1)] for x in d)


def cents(x):
    return None if x is None else round(100 * x, 2)


REGISTERED = ("at least 200 minutes at the best lag", "best lag within 5 s of zero",
              "bootstrap 95% interval inside [-10, +10] s",
              "price close equals the last print in at least 98% of at least 200 minutes")
ADDED = ("side mapping confirmed on the tape", "the same share among minutes with a print in the last 3 s (when 50 or more)")


def verdict_text(status, checks, L, bs, minutes, share):
    """The verdict wording. FAIL as registered only when a registered check is not met."""
    failed = [k for k, v in checks.items() if not v]
    reg = [k for k in failed if k in REGISTERED]
    if status != "complete":
        return "NO VERDICT: the run did not complete (" + status + "). Rerun to resume from the cache."
    if not failed:
        return "PASS as registered: best lag %+d s, interval [%+d, %+d] s, %d minutes, price close share %.4f." % (
            L, bs["lo"], bs["hi"], minutes, share)
    if minutes < MIN_N or not checks["side mapping confirmed on the tape"] or L is None:
        return "NOT PASSED, inconclusive: " + "; ".join(failed) + "."
    if not reg:
        return ("NOT PASSED: the registered checks are met (best lag %+d s, interval [%+d, %+d] s) but an added check "
                "is not: %s." % (L, bs["lo"], bs["hi"], "; ".join(failed)))
    return "FAIL as registered (measured offset %+d s, interval [%+d, %+d] s): registered checks not met: %s.%s" % (
        L, bs["lo"], bs["hi"], "; ".join(reg),
        "" if len(reg) == len(failed) else " Added checks not met: " + "; ".join(k for k in failed if k not in reg) + ".")


def analyse(draw, data, status, calls):
    counts = dict.fromkeys(("candle_entries_not_an_object", "minutes_dropped_no_candle", "minutes_dropped_tape_over_page_cap", "prints_dropped_block",
                            "prints_dropped_unreadable", "prints_dropped_outside_range", "prints_side_from_fallback",
                            "prints_without_side", "prints_side_from_taker_book_side", "prints_used"), 0)
    rows = []
    for ticker, close in draw or []:
        w = data.get(ticker)
        if w is None:
            continue
        for m in MINUTES:
            r = minute_row(ticker, m, close - 900 + 60 * m, w, counts)
            if r is not None:
                rows.append(r)
    pool = [t for t, _ in (draw or []) if t in data]
    counts.update(windows_drawn=len(draw or []), windows_fetched=len(pool), minutes_scored=len(rows),
                  minutes_without_prints=sum(1 for r in rows if not r["n"]),
                  minutes_large_move=sum(1 for r in rows if r["large"]))

    # the side mapping, checked on the tape itself
    ok = bad = 0
    for r in rows:
        pr = r["prints"]
        for i in range(1, len(pr)):
            a, b = pr[i - 1], pr[i]
            if a[3] * b[3] == -1 and b[0] - a[0] <= 1.0:
                buy, sell = (a[2], b[2]) if a[3] == 1 else (b[2], a[2])
                ok += buy > sell + 1e-9
                bad += buy < sell - 1e-9
    mapping = dict(opposite_pairs_within_1s=ok + bad, buy_above_sell=ok, buy_below_sell=bad,
                   share=round(ok / (ok + bad), 4) if ok + bad else None, checked=ok + bad >= 20)
    mapping["ok"] = bool(mapping["checked"] and ok > bad)

    stat = block(rows, pool, BOOT_SEED, curve=True)
    large = block([r for r in rows if r["large"]], pool, BOOT_SEED + 1)
    small = block([r for r in rows if not r["large"]], pool, BOOT_SEED + 2)

    def eq(a, b):
        return a is not None and b is not None and abs(a - b) < 5e-5
    pm = [r for r in rows if r["lp"] is not None]
    p3 = [r for r in rows if r["lp3"] is not None]
    by_lag = []
    for i, L in enumerate(LAGS):
        v = [r for r in rows if r["lpL"][i] is not None]
        by_lag.append([L, round(sum(eq(r["p"], r["lpL"][i]) for r in v) / len(v), 4) if v else None, len(v)])
    price = dict(minutes=len(pm), equal=sum(eq(r["p"], r["lp"]) for r in pm),
                 minutes_last_print_within_3s=len(p3), equal_within_3s=sum(eq(r["p"], r["lp3"]) for r in p3),
                 minutes_with_prints_and_no_price_close=sum(1 for r in pm if r["p"] is None),
                 minutes_last_print_shares_its_timestamp_with_another_price=sum(1 for r in pm if len(r["lps"]) > 1),
                 equal_to_any_print_at_the_last_timestamp=sum(any(eq(r["p"], v) for v in r["lps"]) for r in pm),
                 share_equal_to_last_print_before_end_plus_lag=by_lag)
    price["share"] = round(price["equal"] / len(pm), 4) if pm else None
    price["share_any_print_at_the_last_timestamp"] = round(price["equal_to_any_print_at_the_last_timestamp"] / len(pm), 4) if pm else None
    price["share_within_3s"] = round(price["equal_within_3s"] / len(p3), 4) if p3 else None

    L, bs = stat["best_lag_s"], stat["bootstrap"]
    checks = {
        "run complete": status == "complete",
        "side mapping confirmed on the tape": mapping["ok"],
        "at least 200 minutes at the best lag": stat["minutes_at_best"] >= MIN_N,
        "best lag within 5 s of zero": L is not None and abs(L) <= PASS_LAG,
        "bootstrap 95% interval inside [-10, +10] s": bs["lo"] is not None and bs["lo"] >= -PASS_CI and bs["hi"] <= PASS_CI,
        "price close equals the last print in at least 98% of at least 200 minutes":
            len(pm) >= MIN_N and price["equal"] >= PASS_SHARE * len(pm),
        "the same share among minutes with a print in the last 3 s (when 50 or more)":
            len(p3) < 50 or price["equal_within_3s"] >= PASS_SHARE * len(p3),
    }
    verdict = verdict_text(status, checks, L, bs, stat["minutes_at_best"], price["share"])

    out_rows, whole_cents, clipped = [], True, False
    for r in rows:
        for v in (r["b"], r["a"], r["p"], r["lp"]):
            if v is not None and abs(100 * v - round(100 * v)) > 1e-6:
                whole_cents = False
        for key in ("db", "da"):
            for d in r[key]:
                if d is not None:
                    clipped = clipped or round(100 * d) >= len(ALPHA) - 1
                    whole_cents = whole_cents and abs(100 * d - round(100 * d)) < 1e-6
        out_rows.append(dict(k=r["k"], m=r["m"], T=r["T"], b=cents(r["b"]), a=cents(r["a"]), p=cents(r["p"]), lp=cents(r["lp"]),
                             lp3=cents(r["lp3"]), n=r["n"], mv=cents(r["mv"]), lg=int(r["large"]), db=code(r["db"]), da=code(r["da"])))
    s = dict(test=TEST, status=status, calls_this_run=calls, call_ceiling=MAX_CALLS, seed=SEED,
             population_window=["2026-10-28T00:00Z", "2026-12-22T00:00Z"], series=SERIES,
             draw_file="t981_draw.json", counts=counts, side_mapping_check=mapping,
             statistic=stat, large_move_minutes=large, other_minutes=small, price_close=price,
             measured_offset_s=L, checks=checks, registered_checks=list(REGISTERED), added_checks=list(ADDED), verdict=verdict,
             lag_sign="a positive lag means the candle close matches the tape later than end_period_ts (the candle clock runs late)",
             registered_pass="best lag within 5 s of zero with a window-bootstrap 95% interval inside [-10, +10] s on >= 200 "
                             "minutes, and price.close equals the last print in >= 98% of minutes",
             choices=CHOICES,
             row_format="one row per scored minute. k ticker, m minute, T end_period_ts, b / a / p the candle's yes_bid, yes_ask and "
                        "price closes in cents, lp the last print before T within the minute, lp3 the same within 3 s, n prints "
                        "read, mv print range in cents, lg large move. db and da hold one character per lag from -60 to +60: the "
                        "distance in whole cents between the bid (db) or ask (da) close and the last print on that side before "
                        "T + lag as an index into 0-9a-zA-Z (the last symbol means 61 or more), '-' when there is no print within "
                        "3 s. The statistic is the lag with the smallest mean over all characters of that lag.",
             rows_exact=bool(whole_cents and not clipped), rows=out_rows,
             note="public market data only; no outcome, order or account data is read or written")
    if len(json.dumps(s, separators=(",", ":"))) > MAX_SUMMARY:
        s["rows"], s["rows_dropped_for_size"] = [], True
        s["statistic"].pop("curve", None)
        s["price_close"].pop("share_equal_to_last_print_before_end_plus_lag", None)
    return s


def job(reader, out_dir):
    out_dir = Path(out_dir)
    c = Cache(reader, out_dir / "raw" / "t981")
    status, draw, data = "complete", None, {}
    try:
        pop = listing(c)
        draw = make_draw(pop)
        rec = dict(test=TEST, seed=SEED, series=SERIES, population=len(pop), drawn=len(draw),
                   rule="the tickers with the smallest sha256 of 'seed:ticker'", windows=draw)
        f = out_dir / "summary" / "t981_draw.json"
        old = read_json(f)
        if old is not None and old.get("windows") != draw:
            raise DrawMismatch("the draw file on disk differs from the recomputed draw")
        if old is None:
            write_whole(f, json.dumps(rec, indent=1))          # before any candle or trade request
        for ticker, close in draw:
            data[ticker] = fetch_window(c, ticker, close)
    except Budget:
        status = "stopped at the call ceiling of %d; rerun to resume from the cache" % MAX_CALLS
    except DrawMismatch as e:
        status = "stopped: " + str(e)
    except Exception as e:  # noqa: BLE001 - any reader error ends the run at once; nothing is retried
        if type(e).__name__ == "Refused":
            status = "stopped: refused by the venue (" + str(e)[:100] + ")"
        else:
            status = "stopped: reader error " + type(e).__name__
    try:
        s = analyse(draw, data, status, c.calls)
    except Exception as e:  # noqa: BLE001 - an answer of an unexpected shape must still leave a summary; the cache is kept
        status = "stopped: analysis error " + type(e).__name__
        s = analyse(draw, {}, status, c.calls)
    text = json.dumps(s, separators=(",", ":"))
    write_whole(out_dir / "summary" / "t981.json", text)
    print("t981: %s; %d calls; %s (%d bytes)" % (status, c.calls, s["verdict"], len(text)), flush=True)
    return s


class _Fake:
    """A synthetic reader with a known candle lag: the candle's bid and ask closes are the quote `lag` seconds after
    end_period_ts; prints are made at the true quote, three a second. Used by the self-test and the tests."""

    def __init__(self, lag=0, page=1000, price_lag=0, flip=False, windows=None):
        self.lag, self.page, self.price_lag, self.flip, self.windows = lag, page, price_lag, flip, windows
        self.calls, self.log, self._path = 0, [], {}

    def path(self, ticker):
        if ticker not in self._path:
            rg, p, v = random.Random("q" + ticker), 50, []
            for _ in range(900 + 400):
                if rg.random() < 0.5:
                    p = min(90, max(8, p + rg.choice((-2, -1, 1, 2))))
                v.append(p)
            self._path[ticker] = v
        return self._path[ticker]

    def bid(self, ticker, sec):
        """The bid in cents during [sec, sec + 1)."""
        cl = int(ticker.rsplit("-", 1)[1])
        return self.path(ticker)[sec - (cl - 900) + 200]

    def prints(self, ticker, sec):
        rg, out = random.Random("t%s%d" % (ticker, sec)), []
        for j in range(3):
            ms = int(rg.random() * 999)
            buy = rg.random() < 0.5
            p = self.bid(ticker, sec) + (2 if buy else 0)
            side = ("bid" if buy else "ask") if not self.flip else ("ask" if buy else "bid")
            out.append(dict(trade_id="%s-%d-%d" % (ticker, sec, j), ticker=ticker, count_fp="1.00",
                            created_time=time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(sec)) + ".%03dZ" % ms,
                            yes_price_dollars="%.4f" % (p / 100), taker_book_side=side, taker_side="yes" if buy else "no",
                            _t=sec + ms / 1000))
        return out

    def get(self, path, params=None):
        self.calls += 1
        p = dict(params or {})
        self.log.append((path, p))
        if path == "/markets":
            n = self.windows if self.windows is not None else (T1 - T0) // 900
            page = int(p.get("cursor") or 0)
            ms = []
            for i in range(page * 1000, min((page + 1) * 1000, n)):
                cl = T0 + 900 * (i + 1)
                ms.append(dict(ticker="%s-%d" % (p["series_ticker"], cl), result="yes" if i % 2 else "no",
                               close_time=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(cl))))
            return dict(markets=ms, cursor=str(page + 1) if (page + 1) * 1000 < n else "")
        if path == "/markets/candlesticks":
            t = p["market_tickers"]
            cl, ks = int(t.rsplit("-", 1)[1]), []
            for k in range(1, 16):
                T = cl - 900 + 60 * k
                b = self.bid(t, T + self.lag - 1)
                last = max(self.prints(t, T + self.price_lag - 1), key=lambda x: x["_t"])
                ks.append(dict(end_period_ts=T, yes_bid=dict(close_dollars="%.4f" % (b / 100)), yes_ask=dict(close_dollars="%.4f" % ((b + 2) / 100)),
                               price=dict(close_dollars=last["yes_price_dollars"])))
            return dict(markets=[dict(market_ticker=t, candlesticks=ks)])
        if path == "/markets/trades":
            t, lo, hi = p["ticker"], int(p["min_ts"]), int(p["max_ts"])
            rows = [x for sec in range(lo, hi) for x in self.prints(t, sec)]
            rows.sort(key=lambda x: -x["_t"])
            off = int(p.get("cursor") or 0)
            size = min(self.page, int(p.get("limit") or 1000))
            part = [{k: v for k, v in x.items() if k != "_t"} for x in rows[off:off + size]]
            return dict(trades=part, cursor=str(off + size) if off + size < len(rows) else "")
        raise ValueError("unexpected path " + path)


def selftest(lag=7, boot=200):
    """Run the whole job against the fake reader with a known lag and check that the lag is recovered within a second."""
    import tempfile
    global BOOT
    keep, BOOT = BOOT, boot
    try:
        with tempfile.TemporaryDirectory() as d:
            f = _Fake(lag)
            s = job(f, d)
            got = s["statistic"]["best_lag_s"]
            assert s["status"] == "complete", s["status"]
            assert got is not None and abs(got - lag) <= 1, (got, lag)
            assert f.calls <= MAX_CALLS
            assert (Path(d) / "summary" / "t981.json").stat().st_size < MAX_SUMMARY
            return dict(planted_lag=lag, recovered_lag=got, interval=[s["statistic"]["bootstrap"]["lo"], s["statistic"]["bootstrap"]["hi"]],
                        calls=f.calls, minutes=s["statistic"]["minutes_at_best"], price_close_share=s["price_close"]["share"],
                        verdict=s["verdict"])
    finally:
        BOOT = keep


if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["selftest"]:
        for planted in (0, 7, -33):
            print(json.dumps(selftest(planted)))
        print("selftest ok")
