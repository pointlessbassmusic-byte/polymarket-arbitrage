"""PS-022 job for the box's signed read-only Kalshi reader (contract: mandel/live/kalshi_read.py).

    job(reader, out_dir)      uses only reader.get (Kalshi, GET under /trade-api/v2) and reader.public_get
                              (keyless GET to gateway.polymarket.us); stops on Refused; imports no network library.

What it does: reads the Kalshi and Polymarket US books of the live BTC 15-minute Up/Down window in the same second,
about twice a minute, and scores the fee-clearing locked gap as registered in PS-022. The Polymarket US public book is
a copy refreshed every 30 s, so the job watches it once a second, and the moment its transactTime changes it reads the
Kalshi order book. Research only: public market data in, files out. No order, no account endpoint, no key handling.

Bounds (totals across reruns, kept in out_dir/raw/ps022_v3/state.json):
  Kalshi   at most 3,000 reader.get calls        (about 110 an hour)
  public   at most 25,000 reader.public_get calls (about 900 an hour, never faster than one a second)
  time     one run ends after 20 hours, or sooner once 65 windows hold a valid poll
A read that fails with an HTTP or network error other than the reader's Refused is counted (failed_reads, last_error in
the summary) and tried again 15 s later: the gateway answers 404 now and then for a window that is listed. A window is
given up after five failures in a row (windows_skipped_on_error); six such windows in a row stop the run.
It is resumable: rows append to out_dir/raw/ps022_v3/polls.jsonl (stays on the box). The summary
out_dir/summary/ps022.json holds the registered statistic only (a few kB, no account data), and is rewritten every
ten windows with COUNTS ONLY; the statistic is computed and written once, when the record is complete (65 windows and
1,000 valid polls).
"""
import json
import math
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

G = "https://gateway.polymarket.us"
ET = ZoneInfo("America/New_York")
MAX_K, MAX_P, MAX_H, WINDOWS = 3000, 25000, 20, 65
now, nap = time.time, time.sleep      # replaced in the self-test


def tts(s):
    return datetime.fromisoformat(s[:26].rstrip("Z") + "+00:00").timestamp()


def names(w):
    close = datetime.fromtimestamp(w + 900, ET)
    tick = "KXBTC15M-" + close.strftime("%y%b%d%H%M").upper() + close.strftime("-%M")
    return tick, "cpc-" + datetime.fromtimestamp(w, timezone.utc).strftime("btc-updown-15m-%Y-%m-%d-%H%Mz")


def kfee(p):
    return math.ceil(7 * 100 * p * (1 - p) - 1e-9) / 10000


def kbest(ob, side):
    """Best bid of one side of a Kalshi order book -> (price, size) or None. Accepts dollars or cents."""
    fp = ob.get("orderbook_fp") or {}
    lv = [(float(p), float(q)) for p, q in (fp.get(side + "_dollars") or [])]
    if not lv:
        lv = [(float(p) / 100, float(q)) for p, q in ((ob.get("orderbook") or {}).get(side) or [])]
    lv = [x for x in lv if x[1] > 0]
    return max(lv) if lv else None


def score(rows):
    out, drop, v = {}, Counter(), []
    for r in rows:
        yb, nb = r.get("kyes"), r.get("kno")
        if not yb or not nb or not r.get("pb") or not r.get("pa"):
            drop["one-sided"] += 1
            continue
        if not (0 <= r["k_got"] - r["tt"] <= 2.5):
            drop["copy older than 2.5 s at the Kalshi read"] += 1
            continue
        kb, kbq, ka, kaq = yb[0], yb[1], 1 - nb[0], nb[1]
        (pb, pbq), (pa, paq) = r["pb"], r["pa"]
        o = dict(w=r["w"], t=r["tt"], md=(pb + pa) / 2 - (kb + ka) / 2, ks=ka - kb, ps=pa - pb, age=r["k_got"] - r["tt"])
        for name, th in (("f11", 0.11), ("f0695", 0.0695), ("f0695r", 0.0695 * 0.3)):
            g1 = 1 - (ka + 1 - pb) - kfee(ka) - th * pb * (1 - pb)     # YES Kalshi + NO Polymarket US
            g2 = 1 - (pa + 1 - kb) - kfee(kb) - th * pa * (1 - pa)     # YES Polymarket US + NO Kalshi
            o[name], o[name + "_size"] = max(g1, g2), (min(kaq, pbq) if g1 >= g2 else min(kbq, paq))
        v.append(o)
    n = len(v)
    out.update(valid_polls=n, windows=len({o["w"] for o in v}), dropped=dict(drop))
    if not n:
        return out
    mu = sum(o["md"] for o in v) / n
    out.update(mid_diff_mean_c=round(100 * mu, 3), mid_diff_sd_c=round(100 * math.sqrt(sum((o["md"] - mu) ** 2 for o in v) / n), 3),
               spread_kalshi_c=round(100 * sum(o["ks"] for o in v) / n, 2), spread_pm_c=round(100 * sum(o["ps"] for o in v) / n, 2),
               copy_age_median_s=round(sorted(o["age"] for o in v)[n // 2], 2))
    for f in ("f11", "f0695", "f0695r"):
        hit = [o for o in v if o[f] >= 0.01]
        h10 = [o for o in hit if o[f + "_size"] >= 10]
        ts_ = sorted(o["t"] for o in hit)
        runs, cur = Counter(), 0
        for i, t in enumerate(ts_):
            cur = cur + 1 if i and t - ts_[i - 1] < 45 else 1
            if i + 1 == len(ts_) or ts_[i + 1] - t >= 45:
                runs[cur] += 1
        out[f] = dict(share_gap_pos=round(sum(o[f] > 0 for o in v) / n, 4), share_gap_1c=round(len(hit) / n, 4),
                      share_gap_1c_size10=round(len(h10) / n, 4), share_gap_1c_size100=round(sum(o[f + "_size"] >= 100 for o in hit) / n, 4),
                      windows_with_gap=len({o["w"] for o in h10}), max_gap_c=round(100 * max(o[f] for o in v), 2),
                      gap_c_sorted_top=[round(100 * o[f], 1) for o in sorted(hit, key=lambda o: -o[f])[:20]],
                      size_at_gap_median=(sorted(o[f + "_size"] for o in hit)[len(hit) // 2] if hit else None),
                      run_lengths=dict(runs))
    h = sorted(o["w"] for o in v)[n // 2]
    for lab, sub in (("first_half", [o for o in v if o["w"] < h]), ("second_half", [o for o in v if o["w"] >= h])):
        out[lab + "_share_gap_1c_size10_f11"] = round(sum(o["f11"] >= 0.01 and o["f11_size"] >= 10 for o in sub) / max(len(sub), 1), 4)
    return out


def job(reader, out_dir):
    out_dir = Path(out_dir)
    raw = out_dir / "raw" / "ps022_v3"
    raw.mkdir(parents=True, exist_ok=True)
    (out_dir / "summary").mkdir(parents=True, exist_ok=True)
    sf, pf = raw / "state.json", raw / "polls.jsonl"
    st = json.loads(sf.read_text()) if sf.exists() else dict(k=0, p=0)
    rows = [json.loads(l) for l in pf.read_text().splitlines()] if pf.exists() else []
    status, start, last_tt, last_w, done_w = "running", now(), None, None, -1
    bad_w, fails, row_err = None, 0, 0

    def summary(status):
        s = dict(test="PS-022", status=status, kalshi_calls_total=st["k"], public_calls_total=st["p"], polls=len(rows),
                 windows_skipped_on_error=st.get("skipped", 0), failed_reads=st.get("failed", 0), last_error=st.get("last_error"), windows=len({r["w"] for r in rows}))
        if status == "complete":
            s.update(score(rows))
        (out_dir / "summary" / "ps022.json").write_text(json.dumps(s, indent=1))
        sf.write_text(json.dumps(st))
        return s

    try:
        while True:
            t = now()
            w = int(t // 900) * 900
            nw = len({r["w"] for r in rows})
            if nw >= WINDOWS and t - w < 60 and score(rows)["valid_polls"] >= 1000:
                status = "complete"
                break
            if t - start > MAX_H * 3600 or st["k"] >= MAX_K or st["p"] >= MAX_P:
                status = "stopped at a bound; rerun to continue"
                break
            if not (60 <= t - w <= 835):
                nap(5)
                continue
            if w != last_w:
                last_w, last_tt, row_err = w, None, 0
                if nw // 10 > done_w:
                    done_w = nw // 10
                    summary("running")
            if w == bad_w:                                # this window already failed once: leave it alone
                nap(5)
                continue
            tick, slug = names(w)
            try:
                st["p"] += 1
                md = (reader.public_get(f"{G}/v1/markets/{slug}/book") or {}).get("marketData") or {}
                tt = md.get("transactTime")
                if not tt or last_tt is None or tt == last_tt:
                    last_tt = tt or last_tt
                    continue                              # public_get itself waits out the one-a-second spacing
                last_tt = tt
                k_sent = now()
                st["k"] += 1
                ob = reader.get(f"/markets/{tick}/orderbook")
                k_got = now()
            except Exception as e:
                if type(e).__name__ == "Refused":
                    raise
                # any other HTTP or network error (a 5xx, a timeout, or the 404 of a book listed up to 4 minutes late): try again, give up after 20 in a row, about 5 minutes
                st["failed"], row_err, last_tt = st.get("failed", 0) + 1, row_err + 1, None
                st["last_error"] = (type(e).__name__ + ": " + str(e))[:160] + f" | window {tick} / {slug}"
                if row_err < 20:
                    nap(15)
                    continue
                st["skipped"] = st.get("skipped", 0) + 1
                bad_w, fails = w, fails + 1
                if fails >= 6:
                    status = "stopped: six windows in a row failed (" + st["last_error"] + ")"
                    break
                continue
            fails = row_err = 0
            b, o = md.get("bids") or [], md.get("offers") or []
            row = dict(w=w, tt=tts(tt), seen=round(k_sent, 3), k_got=round(k_got, 3), kyes=kbest(ob, "yes"), kno=kbest(ob, "no"),
                       pb=[float(b[0]["px"]["value"]), float(b[0]["qty"])] if b else None,
                       pa=[float(o[0]["px"]["value"]), float(o[0]["qty"])] if o else None)
            rows.append(row)
            with pf.open("a") as f:
                f.write(json.dumps(row) + "\n")
            nap(26)                                       # the next copy is 30 s after this one
    except Exception as e:  # the reader's Refused (401/403/429) stops the run; the summary says so
        if type(e).__name__ != "Refused":
            summary("error: " + type(e).__name__)
            raise
        status = "stopped: " + str(e)[:120]
    return summary(status)


class _Fake:
    """Self-test reader on a simulated clock: a Polymarket US copy every 30 s, a Kalshi book that tracks it."""

    def __init__(self, clk):
        self.clk, self.calls, self.public_calls = clk, 0, 0

    def public_get(self, url, params=None):
        self.public_calls += 1
        self.clk[0] += 1.0
        if self.public_calls % 97 == 0:
            raise RuntimeError("simulated passing 404")
        c = int(self.clk[0] // 30) * 30 + 0.3
        p = 0.30 + 0.4 * ((c // 30) % 7) / 7
        return dict(marketData=dict(transactTime=datetime.fromtimestamp(c, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f") + "000Z",
                                    bids=[dict(px=dict(value=f"{p:.4f}"), qty="50")], offers=[dict(px=dict(value=f"{p + 0.02:.4f}"), qty="40")]))

    def get(self, path, params=None):
        self.calls += 1
        self.clk[0] += 0.2
        if 1797915600 + 2700 <= self.clk[0] < 1797915600 + 3600:
            raise RuntimeError("simulated 404 for one window")
        p = 0.30 + 0.4 * ((int(self.clk[0] // 30)) % 7) / 7 + (0.05 if int(self.clk[0] // 30) % 50 == 0 else 0.0)
        return dict(orderbook_fp=dict(yes_dollars=[["0.0100", "5"], [f"{p:.4f}", "300"]], no_dollars=[[f"{1 - p - 0.01:.4f}", "200"]]))


if __name__ == "__main__":
    import sys
    import tempfile
    if sys.argv[1:] == ["selftest"]:
        clk = [1797915600.0]
        now = lambda: clk[0]                              # noqa: E731

        def nap(s):
            clk[0] += s
        with tempfile.TemporaryDirectory() as d:
            f = _Fake(clk)
            s = job(f, d)
            print(json.dumps(s, indent=0)[:1800])
            print("kalshi calls", f.calls, "public calls", f.public_calls, "simulated hours", round((clk[0] - 1797915600) / 3600, 1))
