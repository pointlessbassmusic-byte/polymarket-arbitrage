"""T-1139 job on a made-up venue: the rule, its twins, resuming, refusals and the call bound. No network."""
import importlib
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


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
    sys.path.insert(0, str(d))
    name = "mandel.live.kalshi_jobs.t1139_gap_rule"
    sys.modules.pop(name, None)
    m = importlib.import_module(name)
    m.P.nap = lambda s: None
    yield m
    sys.path.remove(str(d))
    for n in (name, "ps035_job", "ps039_job"):
        sys.modules.pop(n, None)


class Venue:
    """Mids per coin and window; `edge` is what a gap adds to the chance that its side wins."""

    def __init__(self, J, days, edge=0.0, seed=1):
        r, self.m, self.n, self.refuse_at, self.gone = random.Random(seed), {}, 0, None, set()
        for t in range(J.T0, J.T0 + days * 86400, 900):
            base = r.uniform(0.35, 0.65)
            v = {c: min(max(base + r.gauss(0, 0.02), 0.1), 0.9) for c in J.COINS}
            odd = r.choice(J.COINS) if r.random() < 0.3 else None
            if odd:
                v[odd] = min(max(base + r.choice((-0.25, 0.25)), 0.1), 0.9)
            for c in J.COINS:
                g = v[c] - sum(v[x] for x in J.COINS if x != c) / 2
                p = v[c] + (edge if g >= 0.2 else -edge if g <= -0.2 else 0)
                self.m[f"{c}-{t}"] = (c, t, int(r.random() < p), round(v[c], 2))

    def pages(self, out, J):
        f = out / "raw" / "ps039" / "pages.jsonl"
        f.parent.mkdir(parents=True)
        f.write_text("".join(json.dumps(dict(c=c, rows=[[t, k, up] for k, (x, t, up, _) in self.m.items() if x == c])) + "\n" for c in J.COINS))

    def get(self, path, q):
        self.n += 1
        if self.refuse_at and self.n >= self.refuse_at:
            raise Refused("429")
        k = path.split("/")[3]
        if k in self.gone:
            raise HttpError("404 on GET: not retried")
        _, t, _, v = self.m[k]
        assert path.endswith("/candlesticks") and q == dict(start_ts=t + 120, end_ts=t + 360, period_interval=1)
        side = lambda x: dict(close=f"{x:.4f}", high=f"{x:.4f}", low=f"{x:.4f}")
        return dict(candlesticks=[dict(end_period_ts=t + 60 * i, yes_bid=side(v - .01), yes_ask=side(v + .01)) for i in range(2, 7)])


def shrink(J, monkeypatch, days, n=300):
    monkeypatch.setattr(J, "T1", J.T0 + days * 86400)
    monkeypatch.setattr(J, "MIN_N", n)


def test_a_planted_edge_passes_and_a_fair_price_does_not(J, monkeypatch, tmp_path):
    shrink(J, monkeypatch, 60)
    monkeypatch.setattr(J, "RUN_CALLS", 20_000)
    for name, edge, ok in (("a", 0.12, ("PASS",)), ("b", 0.0, ("INCONCLUSIVE", "REFUTED"))):
        v, out = Venue(J, 60, edge), tmp_path / name
        v.pages(out, J)
        r = J.job(v, out)
        s = r["score"]
        assert r["status"] == "complete" and s["VERDICT"] in ok and s["judged"]["n"] > 900
        assert abs(s["judged"]["mean_c"] - 100 * edge) < 4 and abs(s["less_same_price_twins"]["mean_c"] - 100 * edge) < 5
        assert abs(s["bid_every_order"]["mean_c"] - s["judged"]["mean_c"] - 1) < 0.01 and s["bid_filled_through"]["n"] == 0


def test_a_favourite_effect_is_not_taken_for_the_rule(J):
    W, Q, r = {}, {}, random.Random(3)
    for i in range(20000):
        t = J.T0 + 900 * i
        v = dict(btc=0.75, eth=0.5, sol=0.5) if i % 4 == 0 else dict(btc=0.75, eth=0.74, sol=0.76)
        for c in J.COINS:
            up = int(r.random() < v[c] + (0.05 if v[c] > 0.7 else 0))          # every favourite wins more than its price, gap or not
            W[(c, t)] = (f"{c}{t}", up)
            Q[(c, t)] = {m: [v[c] - .01, v[c] + .01, v[c] - .01, v[c] + .01] for m in range(2, 7)}
    S, T = J.rows(W, Q)
    J.twins(S, T)
    S = [s for s in S if s["c"] == "btc"]
    assert 0.03 < sum(s["over"] for s in S) / len(S) < 0.08 and abs(sum(s["twin"] for s in S) / len(S)) < 0.03


def test_the_first_look_counts_runs_and_wide_books_stay_out(J):
    t = J.T0 + 9000
    W = {(c, t - 900 * k): ("x", (k + (c == "eth") * k) % 2) for c in J.COINS for k in range(0, 4)}
    book = lambda v, w=0.02: [v - w / 2, v + w / 2, v - w / 2, v + w / 2]
    Q = {("btc", t): {2: book(.6), 3: book(.75), 4: book(.8), 5: [.70, .72, .72, .69], 6: book(.7)},
         ("eth", t): {m: book(.5) for m in range(2, 7)}, ("sol", t): {m: book(.5) for m in range(2, 7)}}
    S, _ = J.rows(W, Q)
    assert [(s["c"], s["m"], round(s["p"], 2), s["win"], s["touch"], s["thru"]) for s in S] == [("btc", 3, .75, 0, True, True)]
    Q[("eth", t)][3] = book(.5, 0.05)
    assert [s["m"] for s in J.rows(W, Q)[0]] == [4]
    for k in (1, 2, 3):
        W[("btc", t - 900 * k)] = ("x", 1)
    assert J.rows(W, Q)[0] == []
    del W[("btc", t - 900)]
    assert J.in_run(W, "btc", t) is None


def test_it_resumes_stops_at_a_refusal_and_writes_a_missing_market_once(J, monkeypatch, tmp_path):
    shrink(J, monkeypatch, 6, 10)
    v = Venue(J, 6, 0.1)
    v.pages(tmp_path, J)
    monkeypatch.setattr(J, "RUN_CALLS", 400)
    a = J.job(v, tmp_path)
    assert "bound" in a["status"] and "score" not in a and a["prices_read"] == 400 == v.n
    v.gone = {f"btc-{J.T0 + 5 * 86400 + 900 * k}" for k in range(96)}
    v.refuse_at = v.n + 11
    b = J.job(v, tmp_path)
    assert b["status"].startswith("stopped: Refused") and b["prices_read"] == 410 and "score" not in b
    v.refuse_at, n = None, v.n
    monkeypatch.setattr(J, "RUN_CALLS", 9500)
    c = J.job(v, tmp_path)
    assert c["status"] == "complete" and v.n - n == c["prices_wanted"] - 410 and c["no_such_market"] > 50 and c["score"]["judged"]["n"] > 0
    n = v.n
    assert J.job(v, tmp_path)["score"] == c["score"] and v.n == n


def test_without_the_list_of_markets_nothing_is_asked(J, tmp_path):
    v = Venue(J, 1)
    assert "not all here" in J.job(v, tmp_path)["status"] and v.n == 0
