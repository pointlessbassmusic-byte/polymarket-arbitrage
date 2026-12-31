"""Batch 60 on made-up seconds and sessions."""
from datetime import date, timedelta

import numpy as np

from mandel.experiments import batch54_last_half_minute as L
from mandel.experiments import batch60_seconds as B


def walk(days, seed=0, sd=3.0):
    return 50000 + np.cumsum(np.random.default_rng(seed).normal(0, sd, days * 86400))


def test_fast_sums_equal_plain_ones():
    P, G = walk(1), np.zeros(86400, bool)
    G[7000:7003] = True
    tp = B.Tape(P, G)
    e = 50003
    assert np.isclose(tp.squares(e, 720), sum((P[e - 5 * i] - P[e - 5 * i - 5]) ** 2 for i in range(720)))
    assert np.isclose(tp.mean(6990, 60), P[6990:7050].mean()) and tp.gone(6990, 60) == 3


def test_lead_rows_match_batch_54_with_the_same_feed_as_index():
    P = walk(1, 2)
    T, p, lost = B.lead_rows(B.Tape(P, np.zeros(len(P), bool)), 30)
    for i in (0, 20, 60):
        e = int(T[i])
        val = lambda s: P[s - 1]
        A = {e - 31: np.mean([val(s) for s in range(e - 90, e - 30)])}
        x = L.chances(P[e - 3700:e].tolist(), e, A, np.mean([val(s) for s in range(e - 960, e - 900)]), 30)[0]
        assert np.isclose(max(x, 1 - x), p[i], atol=1e-6)


def test_a_walk_gives_ratio_one_slope_one_and_a_flat_minute():
    W = B.walk_check(600)
    assert abs(W["0.95-0.99"]["ratio"] - 1) < 0.2 and W["0.99-0.998"]["low"] < 1 < W["0.99-0.998"]["high"] + 0.3
    P = walk(400, 3)
    tp = B.Tape(P, np.zeros(len(P), bool))
    for how in ("exact", "shift", "candle", "same_quarter_hour"):
        t, z, y = B.open_rows(tp, 900, how)
        r = B.probit(z, y, t // 86400)
        assert abs(r["slope"] - 1) < 0.25, (how, r["slope"])
    t, a, h, b = B.mark_sums(tp)
    assert abs(a.sum() / h.sum() - 1) < 0.03 and abs(b.sum() / h.sum() - 1) < 0.06


def test_touches_find_the_first_second_and_a_spike_misses():
    P = np.full(31 * 86400, 50000.0)
    P[10000] = 52600                                                      # one second only
    P[20 * 86400:] = 47400                                                # a move that stays
    t0 = (date(2026, 1, 1) - date(1970, 1, 1)).days * 86400
    E = B.touches(t0, P)
    assert [(e[0] - t0, e[1], e[2]) for e in E] == [(10000, 52500.0, True), (20 * 86400, 47500.0, False)]
    assert E[0][3] is None and 40 <= E[1][3] <= 50 and E[0][4] == 2500.0
    assert np.isclose(B.trimmed(np.arange(60.0))[0], 29.5)


def test_public_only_reads_nothing_after_the_look():
    c = next(x for x in (walk(1, k)[:3700].tolist() for k in range(5, 40)) if 0.1 < B.public_only(x, 10 ** 6, 20) < 0.9)
    a = B.public_only(c, 10 ** 6, 20)
    c2 = list(c)
    for i in range(3700 - 21, 3700):
        c2[i] += 500                                                     # closes stamped end - 21 on are known only after second end - 21
    assert a == B.public_only(c2, 10 ** 6, 20) and 0 < a < 1
    c2[3700 - 22] += 1
    assert a != B.public_only(c2, 10 ** 6, 20)


def test_paper_clock_uses_the_right_bars():
    bars = [[100.0, 100.0, 1] for _ in range(390)]
    bars[10][1] = 110.0
    bars[374] = [100.5, 100.0, 1]
    b2 = [[100.0, 100.0, 1] for _ in range(390)]
    b2[3] = [102.0, 100.0, 1]
    N, K, bad = B.nights([{"day": "2026-01-05", "bars": bars}, {"day": "2026-01-06", "bars": b2}], {"2026-01-05": (100, 100.0), "2026-01-06": (101.0, 100.0)})
    assert len(N) == 1 and np.isclose(N[0][1], 1e4 * (102 / 100.5 - 1.01)) and np.allclose([k[1] for k in K], [50, 0]) and bad == 0


class Fake:
    def __init__(self, beta):
        r, d, self.b = np.random.default_rng(1), [date(2023, 1, 30) + timedelta(days=i) for i in range(1426)], {}
        d = [x.isoformat() for x in d if x.weekday() < 5]
        spy = r.normal(4e-4, 0.011, len(d))
        for s, k in (("SPY", 1), ("SPAQ", beta), ("SPCK", 0.3), ("SGOV", 0), ("BIL", 0)):
            c = 100 * np.cumprod(1 + k * spy + 1.5e-4 + r.normal(0, 3e-4 if s in ("SPAQ", "SPCK") else 1e-6, len(d)))
            self.b[f"daily-history-{s}"] = [{"observed_at": x + "T14:30:00+00:00", "value": {"adjclose": float(v), "volume": 5}} for x, v in zip(d, c)]

    def get(self, n):
        return self.b.get(n) and n

    def load(self, n):
        return iter(self.b[n])


def test_spac_fund_reads_beta():
    assert B.b60_spac_fund(Fake(0.02))[2] == "supported" and B.b60_spac_fund(Fake(0.3))[2] == "not_supported"
