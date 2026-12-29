"""T-1166: a head start the price already holds fails, one it ignores passes. No network; the reader is never touched."""
import importlib
import json
import random
import subprocess
import sys
from pathlib import Path

import pytest

from mandel.live.kalshi_jobs import t1166_scores as X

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
    for f in ("t1166_turn_price.py", "t1166_scores.json"):
        (d / f).write_bytes((JOBS / f).read_bytes())
    sys.path.insert(0, str(d))
    yield importlib.import_module("t1166_turn_price")
    sys.path.remove(str(d))
    for n in ("ps035_job", "ps039_job", "t1166_turn_price"):
        sys.modules.pop(n, None)


def test_the_byte_holds_the_chance_and_the_side(J):
    h = bytes([0, X.code(0.55, True), X.code(0.60, False), X.code(0.99, True)]).hex()
    c = J.chance(dict(t0=0, step=900, codes=dict(btc=h)))
    assert c == {("btc", 900): (pytest.approx(.55), True), ("btc", 1800): (pytest.approx(.60), False), ("btc", 2700): (pytest.approx(.66), True)}
    f = json.loads((JOBS / "t1166_scores.json").read_text())
    assert f["t0"] == J.L.T0 and set(f["codes"]) == set(J.L.SERIES) and all(len(v) == (X.T1 - X.T0) // 900 * 2 for v in f["codes"].values())


def store(J, out, priced):
    """Four-window blocks: three the same way, then one that turns with the model's chance; the price holds that chance or a flat one."""
    r, sizes = random.Random(4), J.L.load_sizes()
    x = json.loads((JOBS / "t1166_scores.json").read_text())
    rows, prices, codes = {c: [] for c in J.L.SERIES}, [], {}
    for c in J.L.SERIES:
        n = (X.T1 - X.T0) // 900
        v = bytearray(n)
        for i in range(0, n - 4, 5):
            up = i // 5 % 2
            for k in range(3):
                rows[c].append([X.T0 + 900 * (i + k), f"{c}{i + k}", up])
            q = r.choice((0.45, 0.55, 0.65))
            v[i + 3] = X.code(q, bool(up))
            turned = r.random() < q
            rows[c].append([X.T0 + 900 * (i + 3), f"{c}{i + 3}", int(turned != bool(up))])
            m = q if priced else 0.55
            m = 1 - m if up else m
            prices.append(dict(c=c, t=X.T0 + 900 * (i + 3), q=[round(m - .01, 4), round(m + .01, 4)]))
        codes[c] = v.hex()                                    # the fifth window of a block is not listed, so every run starts afresh
    raw = out / "raw" / "ps039"
    raw.mkdir(parents=True)
    (out / "summary").mkdir()
    (raw / "pages.jsonl").write_text("\n".join(json.dumps(dict(c=c, rows=v)) for c, v in rows.items()))
    (raw / "prices.jsonl").write_text("\n".join(map(json.dumps, prices)))
    (out / "summary" / "ps039.json").write_text('{"status": "complete"}')
    Path(J.__file__).with_name("t1166_scores.json").write_text(json.dumps(dict(x, codes=codes)))


def test_a_priced_head_start_fails_and_an_ignored_one_passes(J, tmp_path, monkeypatch):
    monkeypatch.setattr(J.L, "third", lambda *a: 2)
    store(J, tmp_path / "a", False)
    a = J.job(None, tmp_path / "a")
    assert a["status"] == "complete" and a["VERDICT"] == "SUPPORTED" and a["calls_total"] == 0 and a["scored"] == a["stored_prices"] and not a["left_out"]
    assert abs(a["top"]["mean_c"] - 10) < 2.5 and abs(a["top_less_bottom"]["mean_c"] - 20) < 3 and a["top"]["rest_if_every_bid_filled"]["mean_c"] > a["top"]["mean_c"]
    store(J, tmp_path / "b", True)
    b = J.job(None, tmp_path / "b")
    assert b["VERDICT"].startswith("NOT SUPPORTED") and abs(b["top_less_bottom"]["mean_c"]) < 4
    assert json.loads((tmp_path / "b" / "summary" / "t1166.json").read_text())["VERDICT"] == b["VERDICT"]


def test_it_waits_for_the_stored_prices(J, tmp_path):
    (tmp_path / "summary").mkdir()
    (tmp_path / "summary" / "ps039.json").write_text('{"status": "stopped"}')
    assert "not complete" in J.job(None, tmp_path)["status"]
