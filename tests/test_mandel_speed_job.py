"""T-976 / T-977 / T-982: our chance of Up never sees the future, and the job finds a slow price but not a fair one. No network."""
import base64
import importlib
import json
import math
import random
import subprocess
import sys
import zlib
from datetime import datetime, timezone
from pathlib import Path

import pytest

from mandel.live.kalshi_jobs import speed_fair as SF

ROOT = Path(__file__).resolve().parents[1]
iso = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
B = SF.T0 + 90000


def seconds(seed=1, sd=5e-5):
    r, p, out = random.Random(seed), 50_000.0, {}
    for t in range(B - 5000, B + 1000):
        p *= math.exp(r.gauss(0, sd))
        out[t] = p
    return out


def test_a_chance_uses_only_candles_that_had_ended():
    c = seconds()
    last, first, _ = SF.boundary(c, B)
    for n in (50, 20, 4):                              # with n seconds left: candles that opened at b-n or later are unknown
        d = {t: p * (3 if t >= B - n else 1) for t, p in c.items()}
        assert SF.boundary(d, B)[0][: SF.LEFT.index(n) + 1] == last[: SF.LEFT.index(n) + 1]
        d[B - n - 1] *= 1.05                           # the newest one that is known does count
        assert SF.boundary(d, B)[0][SF.LEFT.index(n)] == 250
    d = {t: p * (3 if t >= B + 10 else 1) for t, p in c.items()}
    assert SF.boundary(d, B)[1][:11] == first[:11] and SF.boundary(d, B)[1][11] == 250
    assert SF.boundary({t: p for t, p in c.items() if t != B - 700}, B) == (bytes(55), bytes(31), 0)


def test_the_chances_are_calibrated_on_a_random_walk():
    r, hit, exp, n = random.Random(3), 0, 0.0, 0
    for s in range(250):
        c = seconds(s)
        up = sum(c[B - 60 + i] for i in range(60)) >= sum(c[B - 960 + i] for i in range(60))
        x = SF.boundary(c, B)[0][SF.LEFT.index(50)]
        exp, hit, n = exp + (x - 1) / 249, hit + up, n + 1
    assert abs(hit - exp) / n < 0.06


def test_a_jump_is_signed_and_dated_by_its_end():
    c = seconds(2, 2e-5)
    d = {t: p * (1.002 if t >= B - 18 else 1) for t, p in c.items()}      # inside the candle that ends 17 s before the close
    assert SF.boundary(c, B)[2] == 0 and SF.boundary(d, B)[2] == 17


class Refused(RuntimeError):
    pass


@pytest.fixture(scope="module")
def J(tmp_path_factory):
    d = tmp_path_factory.mktemp("jobs")
    for f in ("ps035_job.py", "ps039_job.py", "ps039_sizes.json"):
        r = subprocess.run(["git", "show", f"origin/claude/prediction-specialist:experimental/predictionspecialist/{f}"], cwd=ROOT, capture_output=True)
        if r.returncode:
            pytest.skip("the prediction desk's branch is not fetched here")
        (d / f).write_bytes(r.stdout)
    for f in ("t1139_gap_rule.py", "speed_prints.py"):
        (d / f).write_bytes((ROOT / "mandel" / "live" / "kalshi_jobs" / f).read_bytes())
    sys.path.insert(0, str(d))
    m = importlib.import_module("speed_prints")
    m.P.nap = lambda s: None
    yield m
    sys.path.remove(str(d))
    for n in ("ps035_job", "ps039_job", "t1139_gap_rule", "speed_prints"):
        sys.modules.pop(n, None)


class Venue:
    """Every window has a true chance q, one value to the last minute and one to the opening. slow: Kalshi's trades stand at a half."""

    def __init__(self, J, folder, slow, n=900, seed=5):
        r, self.J, self.n, self.refuse_at, self.broken, self.m = random.Random(seed), J, 0, None, set(), {}
        t0, step, coins = 1_795_132_800, 900, {}
        for c, s in J.SERIES.items():
            q = [r.choice((0.3, 0.7)) for _ in range(n + 1)]
            for i in range(n + 1):
                o = t0 + step * (i - 1)
                self.m[f"{s}-{o}"] = (o, int(r.random() < q[i]), q[i], slow)
            byte = lambda p: 1 + round(249 * p)
            coins[c] = dict(last=self.pack([byte(q[i])] * 55 for i in range(n)), first=self.pack([byte(q[i + 1])] * 31 for i in range(n)), jumps=[0] * n)
        folder.mkdir(parents=True, exist_ok=True)
        (Path(J.__file__).with_name("speed_fair.json")).write_text(json.dumps(dict(t0=t0, t1=t0 + n * step, step=step, left=[57, 3], since=[0, 30], coins=coins)))

    @staticmethod
    def pack(rows):
        return base64.b64encode(zlib.compress(b"".join(map(bytes, rows)))).decode()

    def get(self, path, q):
        self.n += 1
        if self.refuse_at and self.n >= self.refuse_at:
            raise Refused("429")
        if "series_ticker" in q:
            ms = [(k, x) for k, x in self.m.items() if k.startswith(q["series_ticker"] + "-")]
            a = int(q.get("cursor") or 0)
            return dict(cursor=str(a + 1000) if a + 1000 < len(ms) else "", markets=[dict(ticker=k, close_time=iso(x[0] + 900), result="yes" if x[1] else "no") for k, x in ms[a:a + 1000]])
        if q["ticker"] in self.broken:
            raise OSError("cut off")
        o, _, p, slow = self.m[q["ticker"]]
        late = lambda t: p if not slow or o + 45 <= t < o + 800 else 0.5         # a slow price has caught up 45 s after the open
        ts = [t + 0.25 * i for t in range(q["min_ts"], q["max_ts"] + 1) for i in range(4)]
        a = int(q.get("cursor") or 0)
        page = [dict(created_time=iso(t), yes_price_dollars=f"{late(t):.4f}", taker_outcome_side="yes" if int(4 * t) % 2 else "no") for t in ts[a:a + 150]]
        page.append(dict(created_time=iso(ts[0]), yes_price_dollars="0.0100", taker_side="no", is_block_trade=True))
        return dict(trades=page, cursor=str(a + 150) if a + 150 < len(ts) else "")


def test_a_slow_price_passes_and_a_fair_one_gives_no_signal(J, tmp_path):
    r = J.job(Venue(J, tmp_path / "x", True), tmp_path / "a")
    a, o = r["t976_last_minute"], r["t982_first_seconds"]
    assert r["status"] == "complete" and r["read"] == r["wanted"] == 3600 and a["VERDICT"] == o["VERDICT"] == "SUPPORTED"
    assert 12 < a["all"]["mean_c"] < 22 and abs(o["all"]["mean_c"] - 17.8) < 1 and a["brier"]["ours"] < a["brier"]["price"]
    assert r["t977_jumps"]["VERDICT"].startswith("INCONCLUSIVE")
    b = J.job(Venue(J, tmp_path / "y", False), tmp_path / "b")
    assert b["t976_last_minute"]["VERDICT"].startswith("INCONCLUSIVE") and b["t976_last_minute"]["all"]["entries"] == 0


def test_fills_come_later_and_cost_a_tick_against_the_taker(J):
    v = [(10.0, .50, 1), (11.9, .40, 1), (12.0, .52, 0), (13.0, .60, 1)]
    assert J.entry(v, lambda s: 0.9, 10, 20, 0.03) == (True, pytest.approx(.53), 12.0)
    assert J.entry(v, lambda s: 0.1, 10, 20, 0.03) == (False, pytest.approx(.48), 12.0)
    assert J.entry(v[:2], lambda s: 0.9, 10, 20, 0.03) == "none" and J.entry(v, lambda s: 0.5, 10, 11, 0.03) is None
    assert J.thin([(1.1, .1, 1), (1.2, .2, 1), (1.3, .3, 1), (1.4, .4, 0), (2.1, .5, 1)]) == [(1.1, .1, 1), (1.3, .3, 1), (1.4, .4, 0), (2.1, .5, 1)]


def test_jump_slope_is_signed(J):
    class F:
        jump = staticmethod(lambda c, b: -20)
        last = staticmethod(lambda c, b, n: 0.7 if n > 25 else 0.4)
    v = [(b, y, 1) for b, y in ((971.5, .9), (974.2, .7), (975.5, .6), (982.5, .3), (983.0, .35))]
    r = J.jump(v, F, "btc", 1000)
    assert r["x"] == pytest.approx(.3) and r["y"] == pytest.approx(.4)
    s = J.slope([dict(t=i, x=i / 10, y=2 * i / 10 + (.01 if i % 2 else -.01)) for i in range(20)])
    assert abs(s["slope"] - 2) < .02 and s["lo"] < 2 < s["hi"]


def test_it_resumes_after_the_bound_a_refusal_and_broken_reads(J, monkeypatch, tmp_path):
    v = Venue(J, tmp_path / "x", True, 60)
    monkeypatch.setattr(J, "RUN_CALLS", 50)
    a = J.job(v, tmp_path / "a")
    assert "bound" in a["status"] and "t976_last_minute" not in a and v.n == 50
    v.refuse_at = v.n + 30
    assert J.job(v, tmp_path / "a")["status"].startswith("stopped: Refused")
    v.refuse_at, v.broken = None, set(list(v.m)[20:21])
    monkeypatch.setattr(J, "RUN_CALLS", 20_000)
    c = J.job(v, tmp_path / "a")
    assert "failed; rerun" in c["status"] and "t976_last_minute" not in c
    d = J.job(v, tmp_path / "a")
    assert d["status"] == "complete" and d["read"] == 240
    n = v.n
    assert J.job(v, tmp_path / "a")["t982_first_seconds"] == d["t982_first_seconds"] and v.n == n
