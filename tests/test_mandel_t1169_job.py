"""T-1169 on made-up windows: finds an underrated own move at the ask, finds nothing in a fair price, resumes, and reads nothing it should not."""
import importlib
import json
import random
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
JOBS = ROOT / "mandel" / "live" / "kalshi_jobs"


@pytest.fixture(scope="module")
def J(tmp_path_factory):
    d = tmp_path_factory.mktemp("jobs")
    for f in ("ps035_job.py", "ps039_job.py", "ps039_sizes.json"):
        r = subprocess.run(["git", "show", f"origin/claude/prediction-specialist:experimental/predictionspecialist/{f}"], cwd=ROOT, capture_output=True)
        if r.returncode:
            pytest.skip("the prediction desk's branch is not fetched here")
        (d / f).write_bytes(r.stdout)
    for f in ("t1139_gap_rule.py", "t1140_own_move.py", "t1140_moves.json", "t1169_own_price.py", "t1169_moves.json"):
        (d / f).write_bytes((JOBS / f).read_bytes())
    sys.path.insert(0, str(d))
    yield importlib.import_module("t1169_own_price")
    sys.path.remove(str(d))
    for n in ("ps035_job", "ps039_job", "t1139_gap_rule", "t1140_own_move", "t1169_own_price"):
        sys.modules.pop(n, None)


def world(J, lift, n=5700, seed=3):
    """The price allows 0.12 a unit of z; the result adds `lift` times the frozen edge on top."""
    r, W, Q, Z = random.Random(seed), {}, {}, {(c, m): [] for c in J.COINS for m in J.G.LOOKS}
    for i in range(n):
        t, f = J.T0 + 900 * i, r.gauss(0, .7)
        z = {c: max(-3, min(3, f + r.gauss(0, .7))) for c in J.COINS}
        for c in J.COINS:
            co = sum(z[x] for x in J.COINS if x != c) / 2
            p = round(min(max(.5 + .12 * z[c], .06), .94), 2)
            W[(c, t)] = (f"{c}-{t}", int(r.random() < p + lift * (J.OWN * (z[c] - co) + J.COMMON * co)))
            Q[(c, t)] = {3: [round(p - .005, 3), round(p + .005, 3)], 4: [round(p - .02, 3), round(p + .02, 3)]}
            for m in J.G.LOOKS:
                Z[(c, m)].append(z[c])
    return W, Q, Z


def test_an_underrated_move_pays_and_a_fair_price_does_not(J):
    W, Q, Z = world(J, 3)
    a = J.score(J.rows(W, Q, Z, J.T0), J.T0, J.T1)
    assert a["VERDICT"] == "PASS" and a["judged"]["n"] > 1500 and a["at_the_ask_a_minute_later"]["mean_c"] < a["judged"]["mean_c"] and a["expected_c"] > 0
    assert a["slopes"]["own"] == pytest.approx(3 * J.OWN, abs=.03)
    W, Q, Z = world(J, 0)
    b = J.score(J.rows(W, Q, Z, J.T0), J.T0, J.T1)
    assert b["VERDICT"] == "NOT SUPPORTED" and b["judged"]["mean_c"] < 0
    assert J.score([], J.T0, J.T1)["VERDICT"] == "TOO FEW"


def test_one_row_by_hand(J):
    t = J.T0 + 900 * 10
    W = {("btc", t - 900 * k): ("x", k % 2) for k in range(1, 4)} | {("btc", t): ("x", 0)}
    Z = {(c, m): [None] * 20 for c in J.COINS for m in J.G.LOOKS}
    for c, z in (("btc", -3.0), ("eth", 0.0), ("sol", 0.0)):
        Z[(c, 3)][10] = z
    r, = J.rows(W, {("btc", t): {3: [.20, .21], 4: [.18, .20]}}, Z, J.T0)
    fee = J.P.fee(.80)
    assert r["ask"] == pytest.approx(.80) and r["win"] == 1 and r["net"] == pytest.approx(.20 - fee) and r["late"] == pytest.approx(1 - .82 - J.P.fee(.82))
    assert r["said"] == pytest.approx(3 * J.OWN - .005 - fee)
    W[("btc", t - 900 * 2)] = W[("btc", t - 1800 + 900)]                   # three the same way: left out
    assert not J.rows(W, {("btc", t): {3: [.20, .21]}}, Z, J.T0)


class Reader:
    def __init__(self, W, Q, cut, stop=None):
        self.at, self.cut, self.stop, self.n, self.paths = {W[h][0]: (h[1], Q[h]) for h in Q}, cut, stop, 0, []

    def get(self, path, p):
        self.n += 1
        self.paths.append(path)
        if path == "/historical/cutoff":
            return dict(market_settled_ts=datetime.fromtimestamp(self.cut, timezone.utc).isoformat())
        if self.stop and self.n > self.stop:
            raise type("Refused", (Exception,), {})("429")
        q = lambda x: str(round(x, 4))
        ks = lambda k: [dict(end_period_ts=self.at[k][0] + 60 * m, yes_bid=dict(close_dollars=q(v[0])), yes_ask=dict(close_dollars=q(v[1]))) for m, v in self.at[k][1].items() if p["start_ts"] <= self.at[k][0] + 60 * m <= p["end_ts"]]
        if path == "/markets/candlesticks":
            names = p["market_tickers"].split(",")
            assert len(names) <= 33 and p["end_ts"] - p["start_ts"] <= 10 * 900 + 60
            return dict(markets=[dict(market_ticker=k, candlesticks=ks(k)) for k in names])
        return dict(candlesticks=ks(path.split("/")[3]))


def test_the_job_reads_both_routes_stops_and_goes_on(J, tmp_path, monkeypatch):
    W, Q, Z = world(J, 0, 600)
    monkeypatch.setattr(J, "load_moves", lambda: Z)
    raw = tmp_path / "raw" / "ps039"
    raw.mkdir(parents=True)
    (tmp_path / "raw" / "t1139").mkdir()
    (tmp_path / "raw" / "t1139" / "prices.jsonl").write_text("")
    (raw / "pages.jsonl").write_text("\n".join(json.dumps(dict(c=c, rows=[[t, k, u] for (x, t), (k, u) in W.items() if x == c])) for c in J.COINS))
    a = J.job(Reader(W, Q, J.T0 + 900 * 50, 40), tmp_path)
    assert a["status"].startswith("stopped: Refused") and "score" not in a and a["prices_read"] == 39
    R = Reader(W, Q, J.T0 + 900 * 50)
    b = J.job(R, tmp_path)
    assert b["status"] == "complete" and b["prices_read"] == b["windows_wanted"] > 1000 and b["without_a_price"] == 0 and R.n < 220
    assert b["score"]["coin_windows"] == b["windows_wanted"] and set(R.paths) >= {"/historical/cutoff", "/markets/candlesticks"}
    assert J.job(Reader(W, Q, J.T0), tmp_path)["calls_total"] == b["calls_total"] + 1


def test_the_move_file_is_the_registered_one(J):
    Z = J.load_moves()
    assert all(len(v) == (J.T1 - J.T0) // 900 and sum(x is None for x in v) < 700 for v in Z.values())
