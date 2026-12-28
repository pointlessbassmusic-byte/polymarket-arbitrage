"""T-1140 / T-1142 job on made-up windows with known answers. No network, and the job itself asks for nothing."""
import importlib
import json
import math
import random
import subprocess
import sys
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
    for f in ("t1139_gap_rule.py", "t1140_own_move.py", "t1140_moves.json"):
        (d / f).write_bytes((JOBS / f).read_bytes())
    sys.path.insert(0, str(d))
    yield importlib.import_module("t1140_own_move")
    sys.path.remove(str(d))
    for n in ("ps035_job", "ps039_job", "t1139_gap_rule", "t1140_own_move"):
        sys.modules.pop(n, None)


def world(J, own, common, n=20000, seed=2):
    """The price allows 0.2 a unit of z; the result adds `own` and `common` on top."""
    r, W, Q = random.Random(seed), {}, {}
    Z = {(c, m): [] for c in J.COINS for m in J.G.LOOKS}
    for i in range(n):
        t, f = J.G.T0 + 900 * i, r.gauss(0, 0.4)
        z = {c: f + r.gauss(0, 0.4) for c in J.COINS}
        for c in J.COINS:
            co = sum(z[x] for x in J.COINS if x != c) / 2
            p = min(max(0.5 + 0.2 * z[c], 0.05), 0.95)
            W[(c, t)] = ("x", int(r.random() < p + own * (z[c] - co) + common * co))
            Q[(c, t)] = {m: [p - .01, p + .01, p - .01, p + .01] for m in range(2, 7)}
            for m in J.G.LOOKS:
                Z[(c, m)].append(z[c])
    return W, Q, Z


def test_an_own_move_the_price_underrates_is_found_and_nothing_is_found_in_a_fair_price(J, monkeypatch):
    monkeypatch.setattr(J.G, "T1", J.G.T0 + 900 * 20000)
    a = J.t1140(*world(J, 0.08, 0.0))
    assert a["VERDICT"] == "PASS" and abs(a["judged"]["own"] - 0.08) < 0.02 and abs(a["judged"]["common"]) < 0.02 and a["judged"]["n"] > 30000
    assert abs(a["placebo_window_before"]["own_t"]) < 3.5
    b = J.t1140(*world(J, 0.0, 0.0))
    assert b["VERDICT"] == "NOT SUPPORTED" and abs(b["judged"]["own_t"]) < 3.5
    assert J.t1140(*world(J, 0.0, 0.08))["VERDICT"] == "NOT SUPPORTED"


def test_the_fit_agrees_with_a_plain_solution(J):
    np = pytest.importorskip("numpy")
    r = random.Random(4)
    R = [dict(t=i // 3, own=r.gauss(0, 1), common=r.gauss(0, 1), y=r.gauss(0, 1)) for i in range(900)]
    f = J.fit(R, lambda x: x["y"])
    X, y = np.array([[1, q["own"], q["common"]] for q in R]), np.array([q["y"] for q in R])
    b, V = np.linalg.solve(X.T @ X, X.T @ y), np.linalg.inv(X.T @ X)
    e = X * (y - X @ b)[:, None]
    S = e.reshape(300, 3, 3).sum(1)
    C = V @ (S.T @ S) @ V * 300 / 299
    assert abs(f["own"] - b[1]) < 1e-4 and abs(f["own_t"] - b[1] / math.sqrt(C[1, 1])) < 0.02
    assert abs(f["own_less_common_t"] - (b[1] - b[2]) / math.sqrt(C[1, 1] + C[2, 2] - 2 * C[1, 2])) < 0.02


def test_left_behind_gaps_are_told_from_own_moves_inside_the_same_prices(J, monkeypatch):
    n = 12000
    monkeypatch.setattr(J.G, "T1", J.G.T0 + 900 * n)
    for hurt, verdict in ((0.12, "PASS"), (0.0, "NOT SUPPORTED")):
        r, W, Q, Z = random.Random(6), {}, {}, {(c, m): [] for c in J.COINS for m in J.G.LOOKS}
        for i in range(n):
            t, left = J.G.T0 + 900 * i, r.random() < 0.5
            p = dict(btc=0.75, eth=0.5, sol=0.5)
            z = dict(btc=0.0, eth=-1.0, sol=-1.0) if left else dict(btc=1.0, eth=0.0, sol=0.0)
            for c in J.COINS:
                W[(c, t)] = ("x", int(r.random() < p[c] - (hurt if left and c == "btc" else 0)))
                Q[(c, t)] = {m: [p[c] - .01, p[c] + .01, p[c] - .01, p[c] + .01] for m in range(2, 7)}
                for m in J.G.LOOKS:
                    Z[(c, m)].append(z[c])
        d = J.t1142(W, Q, Z)
        assert d["VERDICT"] == verdict and abs(d["difference"]["mean_c"] + 100 * hurt) < 5 and min(d["left_behind"]["n"], d["own_move"]["n"]) > 1000


def test_it_waits_for_the_first_verdict_and_asks_for_nothing(J, tmp_path):
    assert J.job(None, tmp_path)["status"].startswith("waiting")
    f = tmp_path / "summary" / "t1139.json"
    f.write_text(json.dumps(dict(status="stopped at a call bound; rerun to resume")))
    assert J.job(None, tmp_path)["status"].startswith("waiting")
    f.write_text(json.dumps(dict(status="complete", score=dict(VERDICT="INCONCLUSIVE"))))
    r = J.job(None, tmp_path)
    assert r["status"] == "complete" and r["t1140"]["VERDICT"] == r["t1142"]["VERDICT"] == "TOO FEW"


def test_the_move_file_is_whole_and_moves_are_measured_as_registered(J):
    Z = J.load_moves()
    assert all(len(v) == (J.G.T1 - J.G.T0) // 900 for v in Z.values())
    assert all(sum(x is None for x in v) < 200 for (c, _), v in Z.items())
    sys.path.insert(0, str(ROOT))
    K = importlib.import_module("mandel.live.kalshi_jobs.t1140_moves")
    t = 900 * 1000
    value = {t - 900 * k: 100 * math.exp(0.001 * (k % 2)) for k in range(97)}
    z = K.moves(value, {t + 180: 100 * math.exp(0.002)}, t)
    assert z[0] is None and abs(z[1] - 2 / math.sqrt(0.8)) < 1e-9
    assert (K.code(None), K.code(0), K.code(0.5), K.code(99), K.code(-99)) == (0, 128, 138, 255, 1)
    del value[t - 900 * 50]
    assert K.moves(value, {}, t) == [None] * 3
