"""PS-035 job (the read for Mandel's T-1070) for the box's signed read-only Kalshi reader (mandel/live/kalshi_read.py).

    job(reader, out_dir)      uses only reader.get(path, params), GET under /trade-api/v2; stops on Refused.

Question: after three or more hours in a row that settled the same way, does buying the other side of the next hour's
KXBTCD or KXETHD ladder, at the strike nearest the last settlement and at the ask that closes the minute ending 60 s in,
pay after the fee? Research only: public market data in, files out. No order, no account endpoint, no key handling.

Routes: /historical/cutoff, /markets, /markets/candlesticks, and TWO THAT THE READER MUST BE GIVEN FIRST:
/historical/markets and /historical/markets/{ticker}/candlesticks (closed markets before the cutoff are only there).
Calls: one listing for each coin and hour (about 18,500), one candle read for each signal hour (about 4,600) and for every
fourth hour after a run of one or two (about 3,500). At most RUN_CALLS a run and MAX_CALLS in all; resumable, one row an
hour in out_dir/raw/ps035/hours.jsonl (stays on the box). The summary carries counts only until every hour is read.
"""
import json
import math
import time
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
SERIES = {"btc": "KXBTCD", "eth": "KXETHD"}
T0 = int(datetime(2025, 12, 1, tzinfo=timezone.utc).timestamp())
T1 = int(datetime(2026, 12, 21, tzinfo=timezone.utc).timestamp())      # last close read
HALF = (T0 + T1) // 2
RUN_CALLS, MAX_CALLS = 9_500, 34_000
TRIES, MAX_LOST = 3, 20      # tries an hour, and hours a run that may be lost before it stops
nap = time.sleep             # replaced in the self-test
WIDE, REST = 0.05, 600       # widest book taken; a resting bid lives to B + 600 s


class Budget(RuntimeError):
    pass


def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def px(d, name="close"):
    d = d or {}
    v = d.get(name + "_dollars")
    if v in (None, ""):
        v = d.get(name)
        if isinstance(v, int):       # the older live form is whole cents; the history form is a dollar string
            v = v / 100
    return float(v) if v not in (None, "") else None


def value(s):
    try:
        v = float(str(s).replace(",", "").replace("$", ""))
        return v if v > 0 else None
    except ValueError:
        return None


def event(coin, close):
    return f"{SERIES[coin]}-" + datetime.fromtimestamp(close, ET).strftime("%y%b%d%H").upper()


def fee(p):
    return math.ceil(7 * 10 * p * (1 - p) - 1e-9) / 1000        # dollars a contract, 10 contracts, rounded up to the cent


class Reads:
    def __init__(self, reader, st):
        self.r, self.st, self.run = reader, st, 0

    def get(self, path, params=None):
        if self.run >= RUN_CALLS or self.st["k"] >= MAX_CALLS:
            raise Budget()
        self.run += 1
        self.st["k"] += 1
        return self.r.get(path, params or {})


def listing(c, cut, coin, close):
    """(settlement value, [(strike, ticker, result)], result check) of one hour, or None when the venue has no such hour."""
    ms = []
    for path in (("/historical/markets", "/markets") if close < cut else ("/markets", "/historical/markets")):
        ms = [m for m in c.get(path, dict(event_ticker=event(coin, close), limit=1000)).get("markets") or [] if abs(ts(m["close_time"]) - close) < 1]
        if ms:
            break
    vals = Counter(value(m.get("expiration_value")) for m in ms)
    vals.pop(None, None)
    if not vals:
        return None
    v = vals.most_common(1)[0][0]
    rows = [(float(m["floor_strike"]), m["ticker"], m.get("result")) for m in ms
            if m.get("floor_strike") is not None and m.get("cap_strike") is None and m.get("result") in ("yes", "no")]
    return v, sorted(rows), [sum((v > k) == (r == "yes") for k, _, r in rows if k != v), sum(k != v for k, _, r in rows)]


def candles(c, cut, tick, close):
    b = close - 3600
    q = dict(start_ts=b + 60, end_ts=b + REST, period_interval=1)
    got = []
    for hist in ((True, False) if close < cut else (False, True)):
        if hist:
            got = c.get(f"/historical/markets/{tick}/candlesticks", q).get("candlesticks") or []
        else:
            got = [k for m in c.get("/markets/candlesticks", dict(market_tickers=tick, **q)).get("markets") or [] for k in m.get("candlesticks") or []]
        if got:
            break
    return [[k["end_period_ts"] - b, px(k.get("yes_bid")), px(k.get("yes_ask")), px(k.get("yes_bid"), "high"), px(k.get("yes_ask"), "low")] for k in got]


def run_before(hours, coin, close):
    """(length, direction up) of the run of same-way hours that ends at this hour's start B; (0, None) without one."""
    n, d, b = 0, None, close - 3600
    while n < 12:
        a, z = hours.get((coin, b - 3600)), hours.get((coin, b))
        if not a or not z or a["v"] is None or z["v"] is None:
            break
        up = z["v"] >= a["v"]
        if d is None:
            d = up
        if up != d:
            break
        n, b = n + 1, b - 3600
    return n, d


def read_hour(c, cut, H, r):
    coin, t = r["c"], r["t"]
    L = listing(c, cut, coin, t)
    if not L:
        return
    v, ks, chk = L
    H[(coin, t)] = dict(v=v)                            # needed to look back from this hour
    n, up = run_before(H, coin, t)
    r.update(v=v, chk=chk, n=n, up=up)
    if ks and (n >= 3 or n >= 1 and (t // 3600) % 4 == 0):
        s = H[(coin, t - 3600)]["v"]
        k, tick, res = min(ks, key=lambda z: (round(abs(z[0] - s), 6), z[0]))
        r.update(k=k, s=s, res=res, rev=(v >= s) != up, q=candles(c, cut, tick, t))


def cmean(v):
    """[(x in dollars, cluster)] -> cents, clustered by UTC day."""
    if not v:
        return dict(n=0)
    m, g = sum(x for x, _ in v) / len(v), defaultdict(float)
    for x, k in v:
        g[k] += x - m
    G = len(g)
    se = math.sqrt(sum(e * e for e in g.values()) * G / max(G - 1, 1)) / len(v)
    return dict(n=len(v), days=G, mean_c=round(100 * m, 3), se_c=round(100 * se, 3), t=round(m / se, 2) if se else None)


def entry(r, off, exact=True):
    """The reversal side at the candle ending B+off: (ask, bid, side is yes) or None. exact=False takes the next two too."""
    for k in sorted(r["q"]):
        if (k[0] == off if exact else off <= k[0] <= off + 120) and k[1] and k[2] and 0 < k[1] < k[2] < 1:
            if k[2] - k[1] > WIDE + 1e-9:
                return None
            yes = not r["up"]
            return (k[2], k[1], True) if yes else (1 - k[1], 1 - k[2], False)
    return None


def score(R):
    def rows(sub, off=60, exact=True):
        out = []
        for r in sub:
            e = entry(r, off, exact)
            if not e:
                continue
            ask, bid, yes = e
            win = (r["res"] == "yes") == yes
            later = [k for k in r["q"] if off < k[0] <= REST]
            thru = any((k[4] is not None and k[4] < bid - 1e-9) if yes else (k[3] is not None and 1 - k[3] < bid - 1e-9) for k in later)
            out.append(dict(c=r["c"], t=r["t"], day=r["t"] // 86400, ask=ask, win=win, net=win - ask - fee(ask), over=win - (ask + bid) / 2, mk=win - bid, thru=thru))
        return out

    def show(x):
        if not x:
            return dict(n=0)
        d = cmean([(r["net"], r["day"]) for r in x])
        d.update(ask=round(sum(r["ask"] for r in x) / len(x), 4), win=round(sum(r["win"] for r in x) / len(x), 4), win_minus_mid=cmean([(r["over"], r["day"]) for r in x]))
        return d

    sig, ctl = [r for r in R if r["n"] >= 3], [r for r in R if 1 <= r["n"] <= 2]
    J = rows(sig)
    out = dict(judged=show(J), first_half=show([r for r in J if r["t"] < HALF]), second_half=show([r for r in J if r["t"] >= HALF]),
               **{c: show([r for r in J if r["c"] == c]) for c in SERIES},
               rest_every_bid=cmean([(r["mk"], r["day"]) for r in J]), rest_through=cmean([(r["mk"], r["day"]) for r in J if r["thru"]]),
               run_1_or_2=show(rows(ctl)), ask_at_5_min=show(rows(sig, 300)), ask_at_10_min=show(rows(sig, 600)),
               first_quote_within_3_min=show(rows(sig, 60, False)),
               **{f"run_{n}{'_or_more' if n == 5 else ''}": show(rows([r for r in sig if r["n"] == n or n == 5 <= r["n"]])) for n in (3, 4, 5)},
               signal_hours=len(sig), signal_hours_without_a_usable_book_at_60_s=len(sig) - len(J),
               reversal_rate_all_signal_hours=round(sum(r["rev"] for r in sig) / max(len(sig), 1), 4),
               reversal_rate_where_a_book_was_usable=round(sum(r["rev"] for r in sig if entry(r, 60)) / max(len(J), 1), 4),
               by_month={m: cmean([(r["net"], r["day"]) for r in J if datetime.fromtimestamp(r["t"], timezone.utc).strftime("%Y-%m") == m])
                         for m in sorted({datetime.fromtimestamp(r["t"], timezone.utc).strftime("%Y-%m") for r in J})})
    j = out["judged"]
    if j["n"] < 2000:
        out["VERDICT"] = "TOO FEW"
    else:
        ok = j["mean_c"] > 0 and (j["t"] or 0) >= 2.5 and all(out[h].get("mean_c", -1) > 0 for h in ("first_half", "second_half")) and all(out[c].get("mean_c", -9) > -0.5 for c in SERIES)
        out["VERDICT"] = "PASS: a candidate for a paper arm" if ok else "NOT SUPPORTED"
    return out


def job(reader, out_dir):
    out_dir = Path(out_dir)
    raw = out_dir / "raw" / "ps035"
    raw.mkdir(parents=True, exist_ok=True)
    (out_dir / "summary").mkdir(parents=True, exist_ok=True)
    sf, hf = raw / "state.json", raw / "hours.jsonl"
    st = json.loads(sf.read_text()) if sf.exists() else dict(k=0, failed={})
    H = {}
    for x in (hf.read_text().splitlines() if hf.exists() else []):
        r = json.loads(x)
        H[(r["c"], r["t"])] = r
    c, lost, status = Reads(reader, st), 0, "complete"
    todo = [(k, t) for t in range(T0 + 3600, T1 + 1, 3600) for k in SERIES if (k, t) not in H]
    try:
        cut = ts(c.get("/historical/cutoff")["market_settled_ts"]) if todo else 0
        with hf.open("a") as f:
            for coin, t in todo:
                for go in range(TRIES):
                    r = dict(c=coin, t=t, v=None, n=0, q=[])
                    try:
                        read_hour(c, cut, H, r)
                        break
                    except Exception as e:
                        H.pop((coin, t), None)
                        k = type(e).__name__
                        if k in ("Refused", "Budget", "ValueError"):
                            raise
                        st["failed"][k] = st["failed"].get(k, 0) + 1
                        st["last_error"] = (k + ": " + str(e))[:200]
                        nap(10)
                else:                                                   # an hour that cannot be read is missing: it breaks the run
                    r = dict(c=coin, t=t, v=None, n=0, q=[], lost=True)
                    lost += 1
                    if lost > MAX_LOST:
                        raise Budget("too many hours could not be read: " + st["last_error"])
                H[(coin, t)] = r
                f.write(json.dumps(r) + "\n")
    except Budget as e:
        status = str(e) or "stopped at a call bound; rerun to resume"
    except Exception as e:
        if type(e).__name__ not in ("Refused", "ValueError"):
            raise
        status = "stopped: " + (type(e).__name__ + " " + str(e))[:160]
    R = [r for r in H.values() if r.get("t")]
    val = [r for r in R if r["v"] is not None]
    a, b = sum(r["chk"][0] for r in val), sum(r["chk"][1] for r in val)
    first = {k: min((r["t"] for r in val if r["c"] == k), default=None) for k in SERIES}
    out = dict(test="PS-035 / T-1070", status=status, calls_total=st["k"], hours_read=len(R), hours_wanted=len(range(T0 + 3600, T1 + 1, 3600)) * len(SERIES), hours_with_a_value=len(val), hours_lost=sum(bool(r.get("lost")) for r in R),
               first_hour_with_a_value={k: v and datetime.fromtimestamp(v, timezone.utc).strftime("%Y-%m-%d %H:%MZ") for k, v in first.items()},
               signal_hours=sum(r["n"] >= 3 and "res" in r for r in R), results_agree_with_value=round(a / b, 5) if b else None, failed_reads=st["failed"], last_error=st.get("last_error"))
    if status == "complete":
        out["score"] = score([r for r in R if "res" in r]) if b and a / b >= 0.99 else dict(VERDICT="VOID: published results and values disagree")
    (out_dir / "summary" / "ps035.json").write_text(json.dumps(out, indent=1))
    sf.write_text(json.dumps(st))
    return out
