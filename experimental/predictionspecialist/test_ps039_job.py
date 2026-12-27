"""Offline checks of ps039_job.py and ps039_sizes.py on a made-up venue. No network."""
import json
import math
import random
from datetime import datetime, timezone

import pytest

import ps039_job as J
import ps039_sizes as Z

iso = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
CUT = J.T0 + 60 * 86400
DAYS = 110


class Refused(RuntimeError):
    pass


class HttpError(Exception):
    pass


class Venue:
    """Results are coin flips except that a big run reverses with `edge` more; prices sit at one half, 2c wide."""

    def __init__(self, codes, edge=0.0, seed=1):
        self.calls, self.m, self.refuse_at, self.bad, self.price = [], {}, None, set(), 0.50
        rg = random.Random(seed)
        for c, s in J.SERIES.items():
            n, d = 0, None
            for t in range(J.T0, J.T0 + DAYS * 86400, 900):
                p = 0.5 + (edge if n >= 3 and J.third(codes, c, t, n) == 2 else 0)
                up = int(rg.random() < 0.5) if d is None else (1 - d if rg.random() < p else d)
                n = n + 1 if up == d else 1
                d = up
                self.m[f"{s}-{t}"] = (c, t, up)

    def get(self, path, params=None):
        q = params or {}
        self.calls.append((path, q))
        if self.refuse_at and len(self.calls) >= self.refuse_at:
            raise Refused("429")
        if path == "/historical/cutoff":
            return dict(market_settled_ts=iso(CUT))
        if path in ("/markets", "/historical/markets"):
            hist = path != "/markets"
            ms = sorted((t, k, up) for k, (c, t, up) in self.m.items() if k.startswith(q["series_ticker"] + "-") and (t < CUT) == hist)
            a = int(q.get("cursor") or 0)
            pg = ms[a:a + 1000]
            return dict(markets=[dict(ticker=k, close_time=iso(t + 900), result="yes" if up else "no") for t, k, up in pg], cursor=str(a + 1000) if a + 1000 < len(ms) else "")
        cs = lambda t: [dict(end_period_ts=t + 60 * k, yes_bid=dict(close_dollars=f"{self.price - .01 if k == 1 else .9:.4f}"),
                             yes_ask=dict(close_dollars=f"{self.price + .01 if k == 1 else .92:.4f}")) for k in range(1, 4)]
        if path.startswith("/historical/"):
            k = path.split("/")[3]
            if k in self.bad:
                raise HttpError("500")
            assert self.m[k][1] < CUT
            return dict(candlesticks=cs(self.m[k][1]))
        ks = q["market_tickers"].split(",")
        assert len(ks) <= 33 and len(ks) * (q["end_ts"] - q["start_ts"]) / 60 <= 10000
        return dict(markets=[dict(market_ticker=k, candlesticks=cs(self.m[k][1])) for k in ks if self.m[k][1] >= CUT])


@pytest.fixture
def sizes(tmp_path, monkeypatch):
    rg = random.Random(7)
    n = DAYS * 96
    codes = {c: "".join(f"{sum(rg.randrange(3) << (2 * i) for i in range(10)):05x}" for _ in range(n)) for c in J.SERIES}
    f = tmp_path / "s.json"
    f.write_text(json.dumps(dict(t0=J.T0, step=900, lens=[3, 12], cuts=[0.8217, 1.4425], codes=codes)))
    monkeypatch.setattr(J, "SIZES", f)
    monkeypatch.setattr(J.P, "nap", lambda s: None)
    monkeypatch.setattr(J, "MIN_N", 2000)
    monkeypatch.setattr(J, "T1", J.T0 + DAYS * 86400)
    return codes


def test_planted_edge_passes_and_no_edge_does_not(sizes, tmp_path):
    a = J.job(Venue(sizes, 0.12), tmp_path / "a")
    assert a["status"] == "complete" and a["score"]["VERDICT"] == "PASS"
    assert 8 < a["score"]["big"]["mean_c"] < 16 and abs(a["score"]["small"]["mean_c"]) < 5
    assert a["score"]["big_less_small"]["t"] > 3
    b = J.job(Venue(sizes, 0.0, 3), tmp_path / "b")
    assert b["score"]["VERDICT"] == "NOT SUPPORTED"


def test_only_allowed_routes_and_the_middle_third_is_priced_after_the_cutoff_only(sizes, tmp_path):
    v = Venue(sizes)
    out = J.job(v, tmp_path)
    assert all(p in ("/historical/cutoff", "/markets", "/historical/markets", "/markets/candlesticks") or p.startswith("/historical/markets/KX") for p, _ in v.calls)
    S = J.runs({(c, t): (k, up) for k, (c, t, up) in v.m.items()}, sizes)
    Q = {(r["c"], r["t"]) for r in J.lines(tmp_path / "raw" / "ps039" / "prices.jsonl")}
    assert Q == {h for h, r in S.items() if r["z"] is not None and (r["z"] != 1 or r["t"] >= CUT)}
    assert out["runs_of_3_or_more"] == len(S) and out["prices_missing"] == 0


def test_stops_on_a_refusal_without_a_score_and_resumes_to_the_same_answer(sizes, tmp_path):
    whole = J.job(Venue(sizes, 0.05), tmp_path / "w")
    v = Venue(sizes, 0.05)
    v.refuse_at = 900
    s = J.job(v, tmp_path / "r")
    assert s["status"].startswith("stopped: Refused") and "score" not in s and len(v.calls) == 900
    v.refuse_at = None
    z = J.job(v, tmp_path / "r")
    assert z["score"] == whole["score"]


def test_call_bound_holds_and_resumes(sizes, tmp_path, monkeypatch):
    monkeypatch.setattr(J.P, "RUN_CALLS", 1500)
    v = Venue(sizes)
    n = 0
    while True:
        before = len(v.calls)
        s = J.job(v, tmp_path)
        assert len(v.calls) - before <= 1500
        n += 1
        if s["status"] == "complete":
            break
        assert "score" not in s
    assert n > 1


def test_a_price_that_cannot_be_read_blocks_the_score_until_it_is_read(sizes, tmp_path):
    v = Venue(sizes)
    S = J.runs({(c, t): (k, up) for k, (c, t, up) in v.m.items()}, sizes)
    r = next(r for r in S.values() if r["z"] == 2 and r["t"] < CUT)
    v.bad = {r["tick"]}
    s = J.job(v, tmp_path)
    assert s["status"].startswith("1 prices") and "score" not in s and s["failed_reads"]["HttpError"] == 3
    k = (r["c"], r["t"])
    assert k not in {(x["c"], x["t"]) for x in J.lines(tmp_path / "raw" / "ps039" / "prices.jsonl")}
    s = J.job(v, tmp_path)                    # a second failing run writes it as missing and goes on
    assert s["status"] == "complete" and s["prices_missing"] == s["prices_lost_in_two_runs"] == 1
    v.bad = set()
    v2 = Venue(sizes)
    v2.bad = {r["tick"]}
    J.job(v2, tmp_path / "b")
    v2.bad = set()
    s = J.job(v2, tmp_path / "b")
    assert s["status"] == "complete" and s["prices_missing"] == 0


def test_side_and_spread():
    up, dn = dict(d=1), dict(d=0)
    assert J.price(up, [0.55, 0.57]) == pytest.approx((0.44, 0.43, 0.45))
    assert J.price(dn, [0.55, 0.57]) == pytest.approx((0.56, 0.55, 0.57))
    assert J.price(dn, [0.50, 0.55]) and J.price(dn, [0.50, 0.56]) is None and J.price(dn, [0, 0.03]) is None and J.price(dn, None) is None


def test_a_run_never_looks_at_its_own_window_and_a_gap_breaks_it():
    codes = {c: "00000" * 40 for c in J.SERIES}
    t = J.T0
    W = {("btc", t + 900 * i): ("x", u) for i, u in enumerate([1, 1, 1, 0, 0, 0, 0, 1])}
    S = J.runs(W, codes)
    assert {(h[1] - t) // 900: (r["n"], r["d"], r["up"]) for h, r in S.items()} == {3: (3, 1, 0), 6: (3, 0, 0), 7: (4, 0, 1)}
    del W[("btc", t + 900 * 4)]
    assert set((h[1] - t) // 900 for h in J.runs(W, codes)) == {3}


def sized_calls(v, lo, hi, step=900, BACK=96):
    """Copied from mandel/experiments/batch42_run_size.py at 574a55a."""
    import numpy as np
    out, prev, run = [], None, 0
    for t in range(lo, hi, step):
        a, b = v.get(t), v.get(t + step)
        if a is None or b is None:
            prev, run = None, 0
            continue
        up = b >= a
        if run >= 3:
            s = t - run * step
            w = [v.get(s - k * step) for k in range(BACK + 1)]
            if None not in w:
                vol = float(np.sqrt(np.mean(np.diff(np.log(np.array(w, dtype=float))) ** 2)))
                if vol > 0:
                    out.append((t, run, abs(float(np.log(a / v[s]))) / (vol * run ** 0.5), int(up != prev)))
        run = run + 1 if up == prev else 1
        prev = up
    return out


def test_sizes_match_mandels_code():
    rg, x, v = random.Random(5), 100.0, {}
    for i in range(-120, 4000):
        x *= math.exp(rg.gauss(0, 0.003))
        if i not in (900, 2500):
            v[J.T0 + 900 * i] = round(x * 1e8)
    lo, hi = J.T0, J.T0 + 900 * 3990
    calls = sized_calls(v, lo, hi)
    assert len(calls) > 500
    hexes = "".join(f"{Z.code(v, t):05x}" for t in range(lo, hi, 900))
    for t, n, z, _ in calls:
        if n <= 12:
            assert Z.size(v, t, n) == pytest.approx(z, rel=1e-9)
            assert J.third({"btc": hexes}, "btc", t, n) == Z.third(z) == Z.decode(Z.code(v, t), n)
