"""PS-031 job for the box's signed read-only Kalshi reader (contract: mandel/live/kalshi_read.py).

    job(reader, out_dir)      uses only reader.get(path, params), GET under /trade-api/v2; stops on Refused.

What it does: the queue-counted follow-up of PS-001. At 1, 4 and 7 minutes into every live BTC and ETH 15-minute window
it reads the order book once and writes down two SHADOW bids of one contract, one on each side, each joining the BACK of
the best level. After the window it reads the public prints of the next 120 s and decides which bids would have filled.
Research only: public market data in, files out. No order is sent, no account endpoint, no key handling.

Bounds: at most MAX_CALLS reader.get calls in total across reruns (state.json), no new window after MAX_H hours of
a run (the open one is still settled, at most half an hour more), about 20 to 60 calls a window. Resumable: one row per window in out_dir/raw/ps031/windows.jsonl (stays on the box). The summary
out_dir/summary/ps031.json carries counts only until the registered minimum is reached; then it carries the score once.
"""
import json
import math
import time
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ET = ZoneInfo("America/New_York")
SERIES = {"btc": "KXBTC15M", "eth": "KXETH15M"}
ENTRY = (60, 240, 420)       # seconds into the window
LIFE, LAG = 120, 1.0         # a bid rests 120 s; prints in the first second after the book read are not counted
MAX_PAGES = 8                # 1,000 prints a page for the whole 120 s; busier spans are read in time order instead
SLICE, SLICE_PAGES = 10, 60  # those spans: 10 s at a time until both bids are decided, 60 pages at most, else dropped
MAX_CALLS, MAX_H = 40_000, 19
MIN_WINDOWS, MIN_ORDERS = 500, 4_000
now, nap = time.time, time.sleep      # replaced in the self-test


def ticker(coin, w):
    c = datetime.fromtimestamp(w + 900, ET)
    return f"{SERIES[coin]}-" + c.strftime("%y%b%d%H%M").upper() + c.strftime("-%M")


def ts(s):
    return datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp()


def num(d, *names):
    for n in names:
        if d.get(n) not in (None, ""):
            return float(d[n])
    return None


def dollars(d, name):
    v = num(d, name + "_dollars")
    if v is None:
        v = num(d, name)
        v = v / 100 if v is not None else None
    return v


def best(ob, side):
    lv = [(float(p), float(q)) for p, q in ((ob.get("orderbook_fp") or {}).get(side + "_dollars") or [])]
    if not lv:
        lv = [(float(p) / 100, float(q)) for p, q in ((ob.get("orderbook") or {}).get(side) or [])]
    lv = [x for x in lv if x[1] > 0]
    return max(lv) if lv else None


def fill(side, price, queue, t0, prints):
    """Time of the strict fill of one contract at the back of the level, or None.
    prints: [(t, yes_price, contracts, taker_side)]. A YES bid is hit by takers of NO, a NO bid by takers of YES. No
    credit is given for orders ahead that cancel. A print beyond our price means our whole level was taken."""
    done = 0.0
    for t, y, n, taker in sorted(prints):
        if not (t0 + LAG <= t <= t0 + LIFE) or taker == side:
            continue
        p = y if side == "yes" else 1 - y             # the price paid by the resting side
        if p < price - 1e-6:
            return t
        if abs(p - price) <= 1e-6:
            done += n
            if done >= queue + 1:
                return t
    return None


def mid_at(cs, t, close):
    """First 1-minute candle ending in [t, t+180 s] and not after the close. An empty side counts as 0 (bid) or 1 (ask):
    dropping it, as PS-001 did, would drop exactly the windows that ran away."""
    for e, b, a in cs:
        if t <= e <= min(t + 180, close):
            return ((b or 0.0) + (a if a else 1.0)) / 2
    return None


class Reads:
    def __init__(self, reader, st):
        self.r, self.st = reader, st

    def get(self, path, params=None):
        self.st["k"] += 1
        return self.r.get(path, params or {})


def prints_of(c, tick, lo, hi, pages=MAX_PAGES):
    """Public prints of the span, block prints left out and counted; None when they do not fit in `pages`."""
    seen = c.st.setdefault("prints", dict(read=0, with_block_flag=0, block_left_out=0))
    out, cur = [], None
    for _ in range(pages):
        j = c.get("/markets/trades", dict(ticker=tick, min_ts=int(lo), max_ts=int(hi) + 1, limit=1000, **({"cursor": cur} if cur else {})))
        for p in j.get("trades") or []:
            seen["read"] += 1
            seen["with_block_flag"] += "is_block_trade" in p
            if p.get("is_block_trade"):
                seen["block_left_out"] += 1
                continue
            y, n = dollars(p, "yes_price"), num(p, "count_fp", "count")
            side = p.get("taker_outcome_side") or p.get("taker_side")     # the second name is deprecated
            if y is not None and n and side in ("yes", "no"):
                out.append((ts(p["created_time"]), y, n, side))
            else:
                seen["unreadable"] = seen.get("unreadable", 0) + 1
        cur = j.get("cursor")
        if not cur or not j.get("trades"):
            return out
    return None


def busy_prints(c, tick, t0, bids):
    """Prints of a busy span from its start, one slice at a time, stopping once every bid has filled: later prints cannot
    change a fill that has happened. None only when SLICE_PAGES is not enough."""
    out, k0 = [], c.st["k"]
    for i in range(LIFE // SLICE):
        a, left = t0 + i * SLICE, SLICE_PAGES - (c.st["k"] - k0)
        b = a + SLICE if i < LIFE // SLICE - 1 else t0 + LIFE + 1
        got = prints_of(c, tick, a, b, left) if left > 0 else None
        if got is None:
            return None
        out += [x for x in got if a <= x[0] < b]
        if all(fill(s, p, q, t0, out) is not None for s, p, q in bids):
            break
    return out


def settle_window(c, w, books):
    """books: [(coin, offset, t_read, yes_best, no_best)] -> the window's row, read after its close."""
    row, close = dict(w=w, orders=[], drops=Counter()), w + 900
    for coin in SERIES:
        mine = [b for b in books if b[0] == coin]
        if not mine:
            continue
        tick = ticker(coin, w)
        ms = c.get("/markets", dict(series_ticker=SERIES[coin], min_close_ts=close - 60, max_close_ts=close + 60, limit=100)).get("markets") or []
        res = next((m.get("result") for m in ms if m.get("ticker") == tick), None)
        if res not in ("yes", "no"):
            row["drops"]["no result yet"] += 2 * len(mine)
            continue
        cs = []
        for m in c.get("/markets/candlesticks", dict(market_tickers=tick, start_ts=w, end_ts=close, period_interval=1)).get("markets") or []:
            for k in m.get("candlesticks") or []:
                cs.append((k["end_period_ts"], dollars(k.get("yes_bid") or {}, "close"), dollars(k.get("yes_ask") or {}, "close")))
        cs.sort()
        for _, off, t0, yb, nb in mine:
            if not yb or not nb:
                row["drops"]["one-sided book"] += 2
                continue
            pr = prints_of(c, tick, t0, t0 + LIFE)
            if pr is None:
                row["busy"] = row.get("busy", 0) + 1
                pr = busy_prints(c, tick, t0, [(s, p, q) for s, (p, q) in (("yes", yb), ("no", nb)) if 0.10 <= p <= 0.90])
            if pr is None:
                row["drops"]["too many prints"] += 2
                continue
            for side, (p, q) in (("yes", yb), ("no", nb)):
                if not (0.10 <= p <= 0.90):
                    row["drops"]["price outside 0.10-0.90"] += 1
                    continue
                f = fill(side, p, q, t0, pr)
                o = dict(c=coin, off=off, s=side, p=p, q=q, spread=round(1 - yb[0] - nb[0], 4), f=None, mk=None, st=None)
                if f is not None:
                    m = mid_at(cs, f + 300, close)
                    if m is None:
                        row["drops"]["filled, no +5 min candle"] += 1
                        continue
                    o.update(f=round(f - t0, 1), mk=round((m if side == "yes" else 1 - m) - p, 5), st=round(float(res == side) - p, 5))
                row["orders"].append(o)
    row["drops"] = dict(row["drops"])
    return row


def cmean(v):
    """[(x, cluster)] -> mean with a cluster-robust standard error, in cents."""
    if not v:
        return dict(n=0)
    m, g = sum(x for x, _ in v) / len(v), defaultdict(float)
    for x, k in v:
        g[k] += x - m
    G = len(g)
    se = math.sqrt(sum(e * e for e in g.values()) * G / max(G - 1, 1)) / len(v)
    return dict(n=len(v), windows=G, mean_c=round(100 * m, 3), se_c=round(100 * se, 3), t=round(m / se, 2) if se else None)


def score(rows):
    O = [(o, r["w"]) for r in rows for o in r["orders"]]
    per = lambda key, sub: cmean([((o[key] if o["f"] is not None else 0.0), w) for o, w in sub])    # noqa: E731
    ws = sorted({w for _, w in O})
    half = ws[len(ws) // 2]
    fl = [(o, w) for o, w in O if o["f"] is not None]
    out = dict(primary_per_order_5min=per("mk", O), per_order_settled=per("st", O),
               first_half=per("mk", [x for x in O if x[1] < half]), second_half=per("mk", [x for x in O if x[1] >= half]),
               per_fill_5min=cmean([(o["mk"], w) for o, w in fl]), per_fill_settled=cmean([(o["st"], w) for o, w in fl]),
               fill_share=round(len(fl) / len(O), 4), median_queue=sorted(o["q"] for o, _ in O)[len(O) // 2],
               missed_would_need="orders not filled earn 0; their side is not scored")
    for c in SERIES:
        out[c] = per("mk", [x for x in O if x[0]["c"] == c])
    for off in ENTRY:
        out[f"entry_{off}s"] = per("mk", [x for x in O if x[0]["off"] == off])
    for lab, lo, hi in (("spread_1c", 0, 0.015), ("spread_over_1c", 0.015, 9)):
        out[lab] = per("mk", [x for x in O if lo <= x[0]["spread"] < hi])
    p, s = out["primary_per_order_5min"], out["per_order_settled"]
    out["pass"] = bool(p["mean_c"] > 0 and (p["t"] or 0) >= 2.5 and s["mean_c"] > 0
                       and all(out[k]["n"] and out[k]["mean_c"] > 0 for k in ("first_half", "second_half", "btc", "eth")))
    return out


def job(reader, out_dir):
    out_dir = Path(out_dir)
    raw = out_dir / "raw" / "ps031v3"        # the first sample dropped the busiest spans; it is set aside unscored
    raw.mkdir(parents=True, exist_ok=True)
    (out_dir / "summary").mkdir(parents=True, exist_ok=True)
    sf, wf = raw / "state.json", raw / "windows.jsonl"
    st = json.loads(sf.read_text()) if sf.exists() else dict(k=0, failed={})
    rows = [json.loads(x) for x in wf.read_text().splitlines()] if wf.exists() else []
    c, start, pend, status, lost = Reads(reader, st), now(), {}, "running", 0

    def enough():
        return sum(bool(r["orders"]) for r in rows) >= MIN_WINDOWS and sum(len(r["orders"]) for r in rows) >= MIN_ORDERS

    def summary(status):
        drops = Counter()
        for r in rows:
            drops.update(r["drops"])
        s = dict(test="PS-031", status=status, calls_total=st["k"], windows=sum(bool(r["orders"]) for r in rows),
                 orders=sum(len(r["orders"]) for r in rows), drops=dict(drops), busy_spans=sum(r.get("busy", 0) for r in rows), version=3, failed_reads=st["failed"], last_error=st.get("last_error"), prints=st.get("prints"))
        if status == "complete":
            s["score"] = score(rows)
        (out_dir / "summary" / "ps031.json").write_text(json.dumps(s, indent=1))
        sf.write_text(json.dumps(st))
        return s

    def attempt(f, *a):
        """One read; anything but the reader's Refused is counted and gives None (that order or window is lost)."""
        try:
            return f(*a)
        except Exception as e:
            if type(e).__name__ == "Refused":
                raise
            k = type(e).__name__
            st["failed"][k] = st["failed"].get(k, 0) + 1
            st["last_error"] = (k + ": " + str(e))[:200]
            return None

    try:
        summary(status)
        while True:
            t = now()
            if enough():
                status = "complete"
                break
            over = t - start > MAX_H * 3600 or st["k"] >= MAX_CALLS
            if over and not any(k != "done" for k in pend):       # the window still open is settled first
                status = "stopped at a bound; rerun to continue"
                break
            w, did = int(t // 900) * 900, False
            for off in ENTRY:
                if (not over or w in pend) and 0 <= t - (w + off) <= 10 and (w, off) not in pend.setdefault("done", set()):
                    pend["done"].add((w, off))
                    did = True
                    for coin in SERIES:
                        ob = attempt(c.get, f"/markets/{ticker(coin, w)}/orderbook")
                        if ob is not None:
                            pend.setdefault(w, []).append((coin, off, now(), best(ob, "yes"), best(ob, "no")))
            # the previous window is settled in the quiet stretch at 9 minutes, when its result has been published
            for old in [k for k in pend if k != "done" and k < w and 540 <= t - w <= 840]:
                did, books = True, pend.pop(old)
                row = attempt(settle_window, c, old, books)
                lost = 0 if row else lost + 1
                if row:
                    rows.append(row)
                    with wf.open("a") as f:
                        f.write(json.dumps(row) + "\n")
                summary("running")
            if lost >= 4:                             # one bad read loses one window; four in a row is a fault of this job
                status = "stopped: four windows in a row could not be settled"
                break
            if not did:
                nap(2)
    except Exception as e:
        if type(e).__name__ != "Refused":
            summary("error: " + type(e).__name__)
            raise
        status = "stopped: " + str(e)[:120]
    return summary(status)
