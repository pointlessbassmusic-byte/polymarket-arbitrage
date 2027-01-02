"""Batch 66 on made-up prices: same windows as batch 60, a random walk gives no gain at quarter hours, and the fund gap is read right."""
import numpy as np

from mandel.experiments import batch60_seconds as S, batch66_frozen_curve as B


def tape(days=30, seed=1):
    r = np.random.default_rng(seed)
    return S.Tape(50000 + np.cumsum(r.standard_normal(days * 86400) * 3.0), np.zeros(days * 86400, bool))


def test_rows_are_batch_60s():
    tp = tape()
    T, p, y = S.lead_rows(tp, 30)
    r = B.rows(tp, 30)
    assert (r["T"] == T).all() and np.allclose(S.ndtr(r["z"]), p) and (r["lost"] == y).all()
    assert abs((r["err"] ** 2).mean() - 1) < 0.1
    assert (B.rows(tp, 30, 180)["T"] % 900 == 180).all()


def test_curve():
    z = np.linspace(0, 4, 9)
    assert np.allclose(B.curve(z, 0.0, 0.0), S.ndtr(z)) and (B.curve(z[6:], 0.0, 0.5) < S.ndtr(z[6:])).all()
    r = {"z": np.full(4000, 1.5), "day": np.arange(4000) // 40, "lost": (np.random.default_rng(0).random(4000) < 0.02).astype(float)}
    assert B.gain(r, (-0.4, 0.0))["low95"] > 0 > B.gain(r, (0.4, 0.0))["mean"]


def test_shift_read_finds_a_planted_gap():
    g = np.random.default_rng(3)
    def side(k):
        z = g.uniform(1.3, 2.3, 40000)
        return {"z": z, "lost": (g.random(40000) < k * (1 - S.ndtr(z))).astype(float), "day": np.arange(40000) // 60, "err": g.standard_normal(40000)}
    a = B.shift_read({0: side(0.5), **{o: side(1.0) for o in B.SHIFTS}})
    b = B.shift_read({0: side(1.0), **{o: side(1.0) for o in B.SHIFTS}})
    assert a["difference"] < -0.4 and a["high"] < 0 and abs(b["difference"]) < 0.1


class Fake:
    def __init__(self, fee):
        r = np.random.default_rng(2)
        from datetime import date, timedelta
        D = [d for d in (date(2012, 11, 1) + timedelta(days=i) for i in range(5200)) if d.weekday() < 5]
        x = r.normal(0, 0.002, len(D))
        self.b = {}
        for s, f in {"SCHP": 0.0, "TIP": fee, "STIP": 0.0, "VTIP": 0.0}.items():
            p = 100 * np.exp(np.cumsum(x - f / 252 + r.normal(0, 1e-5, len(D))))
            self.b[f"daily-history-{s}"] = [{"observed_at": d.isoformat(), "value": {"close": float(q), "adjclose": float(q)}} for d, q in zip(D, p)]
            self.b[f"daily-events-{s}"] = []

    def get(self, n):
        return self.b[n]

    def load(self, n):
        return iter(self.b[n])


def test_linker_fee():
    a, z = B.b66_linker_fee(Fake(0.0015)), B.b66_linker_fee(Fake(0.0))
    assert a[2] == "supported" and abs(a[0]["all"]["b"] - 0.0015) < 2e-4 and z[2] == "not_supported"
