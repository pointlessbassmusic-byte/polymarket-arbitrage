"""Offline tests of ps038_job.py: python3 test_ps038_job.py (made-up venue, no network)."""
import json
import random
import tempfile
from pathlib import Path

import ps038_job as J
import test_ps035_job as old

P = J.P
J.nap = lambda s: None
iso = old.iso


class Venue:
    """Hourly SOL and XRP ladders with a planted reversal after `after` same-way hours; every book is 49/51 at the last value."""
    def __init__(self, lift, after=5, order="new", hide=0, fail_at=(), refuse_at=0):
        rg, self.n, self.fail_at, self.refuse_at, self.V = random.Random(4), 0, fail_at, refuse_at, {}
        self.cut, self.all, self.paths = J.T1 - 60 * 86400, {}, set()
        for c in J.SERIES:
            v, run, d, ms = 50000.0, 0, None, []
            for t in range(J.T0 - 90 * 86400, J.T1 + 1, 3600):        # history starts before the span
                p = 0.5 if run < after else (0.5 - lift if d else 0.5 + lift)
                up = rg.random() < p
                run, d = (run + 1, d) if up == d else (1, up)
                s, v = v, round(v + rg.uniform(1, 200) * (1 if up else -1), 2)
                self.V[(c, t)] = v
                if t % (97 * 3600):                                   # some hours are missing at the venue
                    ms += [dict(ticker=f"{P.event(c, t)}-T{k}", close_time=iso(t), t=t, expiration_value=f"{v:,.2f}", floor_strike=k, result="yes" if v > k else "no")
                           for k in [round(s + 250 * i, 2) for i in (-2, -1, 0, 1, 2)]]
                    if t % (24 * 3600) == 0:                          # a range market and a longer event in the same series are not ladder hours
                        ms += [dict(ticker=f"{P.event(c, t)}-B1", close_time=iso(t), t=t, expiration_value=f"{v:,.2f}", floor_strike=s, cap_strike=s + 1, result="no"),
                               dict(ticker="KXOTHER-T1", close_time=iso(t), t=t, expiration_value="1", floor_strike=s, result="no")]
            if order == "new":
                ms.reverse()
            elif order == "mixed":
                random.Random(9).shuffle(ms)
            self.all[c] = ms
        self.hidden = set(rg.sample(sorted({m["ticker"].rsplit("-", 1)[0] for m in self.all["sol"] if J.T0 < m["t"] < self.cut and "OTHER" not in m["ticker"]}), hide)) if hide else set()
        self.lists = {(c, h): [m for m in self.all[c] if (m["t"] < self.cut) == h] for c in J.SERIES for h in (True, False)}
        self.byev = {}
        for (c, h), ms in self.lists.items():
            for m in ms:
                self.byev.setdefault((h, m["ticker"].rsplit("-", 1)[0]), []).append(m)

    def get(self, path, p=None):
        assert old.ROUTES.fullmatch(path), path
        p, self.n = p or {}, self.n + 1
        if self.n in self.fail_at:
            raise RuntimeError("503")
        if self.n == self.refuse_at:
            raise type("Refused", (RuntimeError,), {})("429")
        if path == "/historical/cutoff":
            return dict(market_settled_ts=iso(self.cut))
        h = path.startswith("/historical")
        if path.endswith("/markets"):
            assert sum(x in p for x in ("event_ticker", "series_ticker", "tickers")) == 1
            if "event_ticker" in p:
                return dict(markets=self.byev.get((h, p["event_ticker"]), []), cursor="")
            assert not h or not {"min_close_ts", "max_close_ts"} & set(p)
            ms, i = self.lists[({v: k for k, v in J.SERIES.items()}[p["series_ticker"]], h)], int(p.get("cursor") or 0)
            return dict(markets=[m for m in ms[i:i + 1000] if m["ticker"].rsplit("-", 1)[0] not in self.hidden], cursor=str(i + 1000) if i + 1000 < len(ms) else "")
        assert p["end_ts"] - p["start_ts"] == 540
        q = lambda b, a: dict(yes_bid=dict(close=b, high=b), yes_ask=dict(close=a, low=a)) if h else dict(yes_bid=dict(close_dollars=b, high_dollars=b), yes_ask=dict(close_dollars=a, low_dollars=a))
        ks = [dict(end_period_ts=p["start_ts"] + 60 * i, **q("0.4900", "0.5100")) for i in range(10)]
        return dict(candlesticks=ks) if h else dict(markets=[dict(candlesticks=ks)])


def run(v, d, tries=6):
    for i in range(tries):
        s = J.job(v, d)
        if s["status"] == "complete":
            break
    return s


def test_fair_any_page_order():
    seen = []
    for order in ("new", "old", "mixed"):
        with tempfile.TemporaryDirectory() as d:
            s = run(Venue(0.0, order=order), d)
            q = s["score"]
            assert q["VERDICT"] == "NOT SUPPORTED" and abs(q["judged"]["mean_c"] + 2.8) < 8 and s["results_agree_with_value"] == 1.0, s
            assert s["missing_hours_that_existed"] == 0 and q["btc_eth_runs_unknown"] == q["judged"]["n"]
            seen.append(json.dumps(q, sort_keys=True))
            print("  ", order, {k: q["judged"][k] for k in ("n", "mean_c", "t")}, "calls", s["calls_total"], s["pages"])
    assert len(set(seen)) == 1


def test_same_signals_as_ps035():
    """The hours, strikes and runs must be what ps035_job reads one hour at a time from the same venue."""
    v = Venue(0.1)
    with tempfile.TemporaryDirectory() as d:
        run(v, d)
        pf = Path(d) / "raw" / "ps038" / "pages.jsonl"
        H, _ = J.values(pf)
        S = J.signals(pf, H)
    G, n = {}, 0
    c = P.Reads(v, dict(k=0))
    for t in range(J.T0 + 3600, J.T0 + 90 * 86400, 3600):
        r = dict(c="sol", t=t, v=None, n=0, q=[])
        P.read_hour(c, v.cut, G, r)
        G[("sol", t)] = r
        a = S.get(("sol", t))
        assert (r["n"] >= 3 and "res" in r) == bool(a), t
        if a:
            n += 1
            assert (a["k"], a["s"], a["res"], a["n"], a["up"], a["rev"]) == tuple(r[x] for x in ("k", "s", "res", "n", "up", "rev"))
    print("   compared", n)


def test_planted_overlap_errors_hidden():
    with tempfile.TemporaryDirectory() as d:
        v = Venue(0.2, hide=30, fail_at=(50, 900, 901))
        raw = Path(d) / "raw" / "ps035"
        raw.mkdir(parents=True)
        with (raw / "hours.jsonl").open("w") as f:                    # BTC in a long up run on even days, no run on odd days
            for t in range(J.T0 + 3600, J.T1 + 1, 3600):
                f.write(json.dumps(dict(c="btc", t=t, v=1.0, n=6 if t // 86400 % 2 == 0 else 0, up=True)) + "\n")
        s = run(v, d)
        q = s["score"]
        a, b = q["without_a_btc_or_eth_long_run"], q["with_a_btc_or_eth_long_run"]
        assert q["VERDICT"].startswith("PASS") and s["failed_reads"] == {"RuntimeError": 3}, q["judged"]
        assert a["n"] + b["n"] == q["judged"]["n"] and b["n"] > 50 and q["btc_eth_runs_unknown"] == 0
        assert s["missing_hours_that_existed"] in (0, 30), s
        print("   planted:", {k: q["judged"][k] for k in ("n", "mean_c", "t", "win")}, "run_3", q["run_3"]["mean_c"], "hidden hours found", s["missing_hours_that_existed"])


def test_resume_and_refusal():
    with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as e:
        whole = run(Venue(0.1), d)
        keep, P.RUN_CALLS = P.RUN_CALLS, 700
        s = J.job(Venue(0.1), e)
        assert "score" not in s and "bound" in s["status"]
        s = run(Venue(0.1), e, 20)
        P.RUN_CALLS = keep
        assert s["score"] == whole["score"]
    with tempfile.TemporaryDirectory() as d:
        s = J.job(Venue(0, refuse_at=20), d)
        assert "Refused" in s["status"] and "score" not in s and s["calls_total"] == 20


if __name__ == "__main__":
    import sys
    for n, f in list(globals().items()):
        if n.startswith("test_") and (len(sys.argv) < 2 or sys.argv[1] in n):
            f()
            print("ok", n)
