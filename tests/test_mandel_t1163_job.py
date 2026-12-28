"""T-1163 / T-1164 / T-1041 job on a made-up venue: runs, both price routes, resuming, verdicts and ties. No network."""
import importlib
import random
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
DAYS, CUT = 60, 30
iso = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Refused(RuntimeError):
    pass


class HttpError(Exception):
    pass


@pytest.fixture(scope="module")
def J(tmp_path_factory):
    d = tmp_path_factory.mktemp("jobs")
    for f in ("ps035_job.py", "ps039_job.py", "ps039_sizes.json"):
        r = subprocess.run(["git", "show", f"origin/claude/prediction-specialist:experimental/predictionspecialist/{f}"], cwd=ROOT, capture_output=True)
        if r.returncode:
            pytest.skip("the prediction desk's branch is not fetched here")
        (d / f).write_bytes(r.stdout)
    for f in ("t1139_gap_rule.py", "t1163_fx_yields.py"):
        (d / f).write_bytes((ROOT / "mandel" / "live" / "kalshi_jobs" / f).read_bytes())
    sys.path.insert(0, str(d))
    m = importlib.import_module("t1163_fx_yields")
    m.P.nap = lambda s: None
    yield m
    sys.path.remove(str(d))
    for n in ("ps035_job", "ps039_job", "t1139_gap_rule", "t1163_fx_yields"):
        sys.modules.pop(n, None)


class Venue:
    """Price one half, 2c wide. A run of three or more reverses with `edge` more than half. Weekends are not listed."""

    def __init__(self, J, edge=0.0, decimals=4, seed=1):
        r, self.J, self.m, self.n, self.refuse_at, self.broken = random.Random(seed), J, {}, 0, None, set()
        self.cut = J.T0 + CUT * 86400
        for c, s in J.SERIES.items():
            n, d = 0, None
            for t in range(J.T0, J.T0 + DAYS * 86400, 900):
                if (t // 86400) % 7 in (2, 3):
                    n, d = 0, None
                    continue
                up = int(r.random() < 0.5) if n < 3 else (1 - d if r.random() < 0.5 + edge else d)
                n, d = (n + 1 if up == d else 1), up
                k = round(4 + r.random() / 10, decimals)
                v = k if decimals == 2 and up and r.random() < 0.2 else round(k + (0.01 if up else -0.01), decimals)
                self.m[f"{s}-{t}"] = (c, t, up, k, v)

    def candles(self, t):
        q = lambda x: dict(close_dollars=f"{x:.4f}", high_dollars=f"{x:.4f}", low_dollars=f"{x:.4f}")
        return [dict(end_period_ts=t + 60 * i, yes_bid=q(.49), yes_ask=q(.51)) for i in range(1, 16)]

    def get(self, path, q):
        self.n += 1
        if self.refuse_at and self.n >= self.refuse_at:
            raise Refused("429")
        if path == "/historical/cutoff":
            return dict(market_settled_ts=iso(self.cut))
        if path in ("/markets", "/historical/markets"):
            old = path != "/markets"
            ms = [(k, *x) for k, x in self.m.items() if k.startswith(q["series_ticker"] + "-") and (x[1] < self.cut) == old]
            a = int(q.get("cursor") or 0)
            return dict(cursor=str(a + 1000) if a + 1000 < len(ms) else "", markets=[dict(ticker=k, close_time=iso(t + 900), result="yes" if up else "no", floor_strike=s, expiration_value=str(v),
                        rules_primary="If the yield is at or above the strike, Yes.") for k, _, t, up, s, v in ms[a:a + 1000]])
        if path.startswith("/historical/"):
            k = path.split("/")[3]
            if k in self.broken:
                raise HttpError("500")
            if self.m[k][1] >= self.cut:
                raise HttpError("404 on GET: not retried")
            assert q["start_ts"] == self.m[k][1] + 60
            return dict(candlesticks=self.candles(self.m[k][1])[:3])
        ks = q["market_tickers"].split(",")
        assert len(ks) <= 40 and len(ks) * (q["end_ts"] - q["start_ts"]) / 60 < 10_000
        return dict(markets=[dict(market_ticker=k, candlesticks=self.candles(self.m[k][1])) for k in ks if self.m[k][1] >= self.cut])


def test_a_price_that_ignores_reversals_passes_and_a_fair_one_does_not(J, tmp_path):
    r = J.job(Venue(J, 0.08), tmp_path / "a")
    a = r["t1163_currencies"]
    assert r["status"] == "complete" and a["VERDICT"] == r["t1164_yields"]["VERDICT"] == "PASS" and a["pays_a_buyer_after_the_fee"]
    assert abs(a["judged"]["mean_c"] - 8) < 2.5 and a["judged"]["mid"] == 0.5 and a["judged"]["bid_filled_on_touch"]["n"] == 0
    assert abs(a["runs_of_one_or_two_after_the_cutoff"]["mean_c"]) < 3 and "not read" not in r["dropped"]
    assert r["t1041_ties"]["VERDICT"].startswith("FAIL") and r["rules"]["2y"]
    b = J.job(Venue(J, 0.0), tmp_path / "b")
    assert b["t1163_currencies"]["VERDICT"] in ("REFUTED", "INCONCLUSIVE") and not b["t1163_currencies"]["pays_a_buyer_after_the_fee"]


def test_ties_are_counted_when_values_are_coarse(J, tmp_path):
    r = J.job(Venue(J, 0.0, 2), tmp_path)["t1041_ties"]
    assert r["VERDICT"].startswith("STAGE 1 PASSED") and 8 < r["tie_share_pct"] < 12 and set(r["by_tenor"]) == set(J.YIELDS)
    assert J.number("4.125%") == (4.125, 3) and J.number("n/a") is None and J.number(4) == (4.0, 0)


def test_it_resumes_after_the_bound_a_refusal_and_broken_reads(J, monkeypatch, tmp_path):
    v = Venue(J)
    monkeypatch.setattr(J, "RUN_CALLS", 60)
    a = J.job(v, tmp_path)
    assert "bound" in a["status"] and "t1163_currencies" not in a and v.n == 60
    v.refuse_at = v.n + 20
    b = J.job(v, tmp_path)
    assert b["status"].startswith("stopped: Refused") and b["prices_read"] > a["prices_read"]
    v.refuse_at = None
    monkeypatch.setattr(J, "RUN_CALLS", 20_000)
    W = {(c, t): (k, up) for k, (c, t, up, *_) in v.m.items()}
    late = [k for k, (c, t, *_) in v.m.items() if t < v.cut and J.run_before(W, c, t)[0] >= 3][-3:]
    v.broken = set(late)
    c = J.job(v, tmp_path)
    assert c["status"].startswith("3 prices could not be read") and "t1163_currencies" not in c
    d = J.job(v, tmp_path)
    assert d["status"] == "complete" and d["without_a_candle"] == 3 and d["dropped"]["no candle at 60 s"] == 3
    n = v.n
    e = J.job(v, tmp_path)
    assert v.n == n + 1 and e["t1163_currencies"] == d["t1163_currencies"]
    whole = J.job(Venue(J), tmp_path / "whole")
    assert whole["prices_wanted"] == d["prices_wanted"] == whole["prices_read"]


def test_a_gap_in_the_listing_ends_a_run_and_a_moved_cutoff_uses_the_other_route(J, tmp_path):
    t = J.T0 + 9000
    W = {("usdjpy", t - 900 * k): ("x", 1) for k in (1, 2, 3, 5, 6)}
    assert J.run_before(W, "usdjpy", t) == (3, 1) and J.run_before(W, "usdjpy", t - 3600) == (2, 1) and J.run_before(W, "usdjpy", t - 900 * 8) == (0, None)
    v = Venue(J)
    real = v.get
    v.get = lambda p, q: dict(market_settled_ts=iso(v.cut + 3 * 86400)) if p == "/historical/cutoff" else real(p, q)
    r = J.job(v, tmp_path)
    assert r["status"] == "complete" and r["without_a_candle"] == 0 and r["prices_read"] == r["prices_wanted"]
